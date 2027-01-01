local Players = game:GetService("Players")
local DataStoreService = game:GetService("DataStoreService")
local HttpService = game:GetService("HttpService")
local RunService = game:GetService("RunService")
local Config = require(script.Parent.DataConfig)
local ProfileStore = require(script.Parent.ProfileStore)
local AnimalConfig = require(game:GetService("ReplicatedStorage").AnimalConfig)

local Service = {}
local entries = {}
local started, shuttingDown = false, false
local sessionId = HttpService:GenerateGUID(false)
local backend
local ready, initError = pcall(function()
	backend = DataStoreService:GetDataStore(if RunService:IsStudio() then Config.StudioStoreName else Config.StoreName)
end)
if not ready then
	warn("[CollectionData] initialization: " .. tostring(initError))
end
local store = ProfileStore.new(backend, Config, {
	now = os.time,
	clock = os.clock,
	wait = task.wait,
	jitter = math.random,
	warn = warn,
	budget = function()
		return DataStoreService:GetRequestBudgetForRequestType(Enum.DataStoreRequestType.UpdateAsync) > 0
	end,
})

local function publish(player, profile)
	if player.Parent ~= Players then
		return
	end
	player:SetAttribute("DataReady", store:CanCollect(profile))
	player:SetAttribute("CollectionState", profile.state)
	if profile.data then
		for _, species in AnimalConfig.Species do
			player:SetAttribute("Collection_" .. species.Name, profile.data.Collection[species.SaveKey])
		end
		player:SetAttribute("KelinciBriar", profile.data.Collection.BriarRabbit)
	end
end

-- Wait for the actual operation signal; the timer only bounds shutdown/leave waiting.
local function waitForOperation(entry, deadline)
	while entry.loading or entry.profile.busy do
		local left = deadline - os.clock()
		if left <= 0 then
			return false
		end
		local timer = task.delay(left, function()
			entry.finished:Fire()
		end)
		entry.finished.Event:Wait()
		pcall(task.cancel, timer)
	end
	return true
end

local function save(player, entry, release, deadline)
	local profile = entry.profile
	if not profile.data then
		return false
	end
	if profile.state == "Closed" then
		return true
	end
	if profile.busy then
		return false
	end
	task.defer(function()
		publish(player, profile)
	end)
	local ok, err = store:Save(profile, release, deadline)
	publish(player, profile)
	entry.finished:Fire()
	if not ok then
		warn("[CollectionData] save " .. profile.key .. ": " .. tostring(err))
	end
	return ok
end

local function close(player, entry, deadline)
	entry.profile.closing = true
	publish(player, entry.profile)
	if not waitForOperation(entry, deadline) then
		return
	end
	if entry.profile.data then
		save(player, entry, true, deadline)
	end
end

local function join(player)
	if entries[player] or shuttingDown then
		return
	end
	local entry = {
		loading = true,
		profile = store:Open(player.UserId, sessionId .. ":" .. HttpService:GenerateGUID(false)),
		finished = Instance.new("BindableEvent"),
		nextSave = os.clock() + Config.AutosaveSeconds + math.random() * 10,
	}
	entries[player] = entry
	publish(player, entry.profile)
	task.spawn(function()
		local ok, err = store:LoadOnJoin(entry.profile, function()
			publish(player, entry.profile)
		end)
		entry.loading = false
		publish(player, entry.profile)
		entry.finished:Fire()
		if not ok and not entry.profile.closing then
			warn("[CollectionData] load " .. entry.profile.key .. ": " .. tostring(err))
		end
		if entry.profile.closing or player.Parent ~= Players or shuttingDown then
			close(player, entry, os.clock() + Config.OperationSeconds)
		end
	end)
end

function Service:CanCollect(player)
	local entry = entries[player]
	return not shuttingDown and entry ~= nil and store:CanCollect(entry.profile)
end

function Service:Collect(player, target)
	local entry = entries[player]
	if shuttingDown or not entry or not store:Collect(entry.profile, target) then
		return false
	end
	local published, err = pcall(publish, player, entry.profile)
	if not published then
		warn("[CollectionData] display update: " .. tostring(err))
	end
	return true
end

function Service:Start()
	if started then
		return
	end
	started = true
	Players.PlayerAdded:Connect(join)
	Players.PlayerRemoving:Connect(function(player)
		local entry = entries[player]
		if entry then
			close(player, entry, os.clock() + Config.OperationSeconds)
		end
	end)
	for _, player in Players:GetPlayers() do
		join(player)
	end
	task.spawn(function()
		while not shuttingDown do
			task.wait(1)
			for player, entry in entries do
				local profile = entry.profile
				if profile.data and profile.expires <= os.time() and not profile.busy and not profile.closing then
					profile.state = "SessionLost"
					publish(player, profile)
				end
				if
					not entry.loading and not profile.busy
					and (
						profile.state == "Closed"
						or (profile.closing and (not profile.data or os.time() >= (profile.expires or 0)))
					)
				then
					if profile.data and profile.state ~= "Closed" then
						warn("[CollectionData] unsaved session expired: " .. profile.key)
					end
					entries[player] = nil
					entry.finished:Destroy()
				elseif not profile.busy and profile.data and os.clock() >= entry.nextSave then
					entry.nextSave = os.clock() + Config.AutosaveSeconds
					task.spawn(save, player, entry, profile.closing, os.clock() + Config.OperationSeconds)
				end
			end
		end
	end)
	game:BindToClose(function()
		shuttingDown = true
		local deadline = os.clock() + Config.ShutdownSeconds
		local finished = Instance.new("BindableEvent")
		local pending = 0
		for player, entry in entries do
			pending += 1
			entry.profile.closing = true
			task.spawn(function()
				close(player, entry, deadline)
				pending -= 1
				finished:Fire()
			end)
		end
		local timer = task.delay(math.max(0, deadline - os.clock()), function()
			finished:Fire()
		end)
		while pending > 0 and os.clock() < deadline do
			finished.Event:Wait()
		end
		pcall(task.cancel, timer)
		if pending > 0 then
			warn("[CollectionData] shutdown deadline; pending profiles: " .. pending)
		end
		-- Late DataStore callbacks may still fire this signal until Roblox ends the server.
	end)
end

return Service
