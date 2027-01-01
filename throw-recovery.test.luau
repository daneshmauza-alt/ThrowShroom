-- Run the production RemoteEvent handler with deterministic Roblox service doubles.
local luau = require("@lune/luau")
local fs = require("@lune/fs")
local roblox = require("@lune/roblox")
local rules = require("./ThrowRules")
local config = require("./AnimalConfig")
local handler
local players = { PlayerRemoving = { Connect = function() end } }
local remote = {
	OnServerEvent = { Connect = function(_, fn) handler = fn end },
	FireClient = function() end,
}
local target = { x = 0, y = 1, z = -16, species = "Rabbit" }
local fault, rewards, respawns = "", 0, 0
local world = { stations = {}, Capture = function() return target end }
function world:Claim()
	if fault == "visual" then error("Model unavailable") end
	return {}
end
function world:Respawn()
	respawns += 1
end
local collection = { Start = function() end, CanCollect = function() return true end }
function collection:Collect()
	rewards += 1
	return true
end
local parent = {
	CollectionService = collection,
	AnimalWorld = { new = function() return world end },
	FindFirstChild = function() return nil end,
}
local storage = { ThrowRules = rules, AnimalConfig = config, SporeVFX = {}, Lempar = remote }
local services = {
	Players = players, ReplicatedStorage = storage, Debris = { AddItem = function() end },
}
local delayed = {}
local run = luau.load(fs.readFile("DayOne.server.luau"), { environment = {
	game = { GetService = function(_, name) return services[name] end },
	script = { Parent = parent }, require = function(module) return module end,
	Vector3 = roblox.Vector3, Color3 = roblox.Color3, Enum = roblox.Enum,
	Instance = { new = function() return { Destroy = function() end } end },
	workspace = {}, warn = function() end,
	task = {
		wait = function() if fault == "flight" then error("Flight interrupted") end end,
		delay = function(_, fn) table.insert(delayed, fn) end,
	},
}, injectGlobals = true })
run()
local player = {
	Parent = players,
	Character = {
		FindFirstChildOfClass = function() return { Health = 100 } end,
		FindFirstChild = function() return { Position = roblox.Vector3.new(0, 3, 2) } end,
	},
	GetAttribute = function(self, key) return self[key] end,
	SetAttribute = function(self, key, value) self[key] = value end,
	Briar = 1,
}
local function throw()
	handler(player, "start")
	handler(player, "release", roblox.Vector3.new(0, 0, -1))
end
fault = "flight"
throw()
assert(player.Briar == 1 and rewards == 0 and #delayed == 0, "Failed flight must refund exactly one seed")
fault = "visual"
throw()
assert(player.Briar == 0 and rewards == 1 and #delayed == 1, "Committed reward must survive model failure without a refund")
delayed[1]()
assert(respawns == 1)
fault, player.Briar = "", 1
throw()
assert(rewards == 2 and player.Briar == 0, "Next throw must work after both kinds of failure")
print("Throw recovery passed: flight refund, committed hit, respawn and next throw")

local loadWorld = luau.load(fs.readFile("AnimalWorld.luau"), { environment = {
	game = { GetService = function() return storage end },
	require = function(module) return module end,
	Vector3 = roblox.Vector3,
}, injectGlobals = true })
local actualWorld = loadWorld()
local old = { claimed = true, model = {}, species = "Rabbit" }
local replacement
actualWorld.Respawn({ _spawn = function(_, fresh) replacement = fresh end }, old)
assert(old.claimed and replacement ~= old and not replacement.claimed and replacement.model == nil)
assert(replacement.species == old.species)
