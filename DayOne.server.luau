local Players = game:GetService("Players")
local Storage = game:GetService("ReplicatedStorage")
local Debris = game:GetService("Debris")
local rules = require(Storage.ThrowRules)
local vfx = require(Storage.SporeVFX)
local config = require(Storage.AnimalConfig)
local collection = require(script.Parent.CollectionService)
local AnimalWorld = require(script.Parent.AnimalWorld)
collection:Start()
local remote = Storage.Lempar
local V = Vector3.new
local cream = Color3.fromRGB(234, 218, 180)
local cap = Color3.fromRGB(209, 105, 62)
local charging, busy, harvested = {}, {}, {}
local recipes = {}
local recipeModule = script.Parent:FindFirstChild("AnimalRecipes")
if recipeModule then
	local ok, result = pcall(require, recipeModule)
	if ok then
		recipes = result
	else
		warn("[AnimalWorld] recipe load failed; fallback active: " .. tostring(result))
	end
else
	warn("[AnimalWorld] AnimalParts.json not integrated; primitive fallback active")
end
local world = AnimalWorld.new(recipes)

local function effect(name, ...)
	local ok, err = pcall(vfx[name], ...)
	if not ok then
		warn("SporeVFX." .. name .. ": " .. tostring(err))
	end
end

local function oval(parent, name, position, size, color)
	local p = Instance.new("Part")
	p.Name, p.Shape = name, Enum.PartType.Ball
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch = true, false, false, false
	p.Size, p.Position, p.Color = size, position, color
	p.Parent = parent
	return p
end

local function label(part, text, offset)
	local sign = Instance.new("BillboardGui")
	sign.Size = UDim2.fromOffset(155, 26)
	sign.StudsOffsetWorldSpace = offset or V(0, 4, 0)
	sign.MaxDistance = 52
	sign.Parent = part
	local caption = Instance.new("TextLabel")
	caption.Size, caption.BackgroundTransparency = UDim2.fromScale(1, 1), 0.2
	caption.BackgroundColor3, caption.TextColor3 = Color3.fromRGB(40, 49, 34), cream
	caption.Text, caption.TextSize = text, 16
	caption.Parent = sign
end

local function rootOf(player)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	return humanoid and humanoid.Health > 0 and character:FindFirstChild("HumanoidRootPart")
end

for index, station in world.stations do
	label(station.garden, "KEBUN BRIAR")
	label(station.pad, "AREA LEMPAR", V(0, 0.4, 5.5))
	label(station.meadow, index == 1 and "MEADOW" or string.upper(station.info.Name), V(0, 7, 0))
	for _, x in { -2, 0, 2 } do
		local base = station.garden.Position + V(x, 0.9, x * 0.3)
		oval(station.garden, "Batang", base, V(0.65, 1.4, 0.65), cream)
		oval(station.garden, "Tudung", base + V(0, 0.7, 0), V(2, 0.85, 2), cap)
	end
	local harvest = Instance.new("ProximityPrompt")
	harvest.ActionText, harvest.ObjectText = "Panen gratis", "Spore Briar"
	harvest.RequiresLineOfSight = false
	harvest.MaxActivationDistance = 10
	harvest.Parent = station.garden
	harvest.Triggered:Connect(function(player)
		local root = rootOf(player)
		if not root then
			return
		end
		local position = root.Position
		local nearest, distance = config.NearestGarden(position.X, position.Y, position.Z)
		if
			nearest == station.info
			and distance <= config.HarvestRange ^ 2
			and collection:CanCollect(player)
			and not busy[player]
			and player:GetAttribute("Briar") ~= 1
			and os.clock() - (harvested[player] or -math.huge) >= rules.harvestCooldown
		then
			harvested[player] = os.clock()
			player:SetAttribute("Briar", 1)
			effect("Harvest", position + V(0, 2.4, 0))
		end
	end)
end

remote.OnServerEvent:Connect(function(player, action, aim)
	if action == "cancel" then
		charging[player] = nil
		return
	end
	local root = rootOf(player)
	if not root or not collection:CanCollect(player) or busy[player] or player:GetAttribute("Briar") ~= 1 then
		return
	end
	local position = root.Position
	local station = config.NearestPad(position.X, position.Y, position.Z)
	if not config.OnPad(station, position.X, position.Y, position.Z) then
		charging[player] = nil
		return
	end
	if action == "start" then
		charging[player] = charging[player] or os.clock()
		return
	end
	if action ~= "release" or not charging[player] or typeof(aim) ~= "Vector3" then
		return
	end
	local flat = V(aim.X, 0, aim.Z)
	if not (flat.Magnitude > 0.9 and flat.Magnitude < 1.1) then
		return
	end
	local start = position + V(0, 1, 0)
	local endXZ = position + flat.Unit * rules.distance(os.clock() - charging[player])
	local finish = V(endXZ.X, 1.9, endXZ.Z)
	local targetAtRelease = world:Capture(finish.X, finish.Z, rules.rabbitRadius)
	charging[player], busy[player] = nil, true
	player:SetAttribute("Briar", 0)
	local seed
	local hit = false
	-- pcall: an error mid-throw must never leave this player stuck as busy.
	local ok, err = pcall(function()
		seed = oval(workspace, "Spore Briar", start, V(0.85, 0.65, 0.85), cap)
		effect("Throw", seed)
		Debris:AddItem(seed, 2)
		for step = 1, 14 do
			local t = step / 14
			seed.Position = start:Lerp(finish, t) + V(0, 22 * t * (1 - t), 0)
			task.wait(0.04)
		end
		seed:Destroy()
		if player.Parent ~= Players then
			return
		end
		hit = targetAtRelease ~= nil and collection:Collect(player, targetAtRelease)
		if hit then
			local targetPosition = V(targetAtRelease.x, targetAtRelease.y, targetAtRelease.z)
			task.delay(rules.respawnTime, function()
				world:Respawn(targetAtRelease)
			end)
			local animal = world:Claim(targetAtRelease)
			Debris:AddItem(animal, rules.respawnTime)
			effect("Burst", targetPosition + V(0, 1.6, 0))
			effect("Erupt", targetPosition, targetAtRelease.species)
			effect("Mutate", animal, targetPosition)
			effect("Collect", V(targetPosition.X, 1.95, targetPosition.Z))
		else
			player:SetAttribute("Briar", 1)
		end
	end)
	busy[player] = nil
	if not ok then
		warn("[Throw] " .. tostring(err))
		if seed then
			seed:Destroy()
		end
		if not hit and player.Parent == Players then
			player:SetAttribute("Briar", 1)
		end
	end
	if player.Parent ~= Players then
		return
	end
	remote:FireClient(
		player,
		hit and targetAtRelease.species .. " masuk koleksi! Menunggu simpan otomatis."
			or (
				not ok and "Lemparan gagal. Jamur kembali ke tas."
				or collection:CanCollect(player) and "Meleset. Jamur kembali ke tas."
				or "Data belum aman. Koleksi dihentikan; coba masuk ulang."
			)
	)
end)
Players.PlayerRemoving:Connect(function(player)
	charging[player], busy[player], harvested[player] = nil, nil, nil
end)
