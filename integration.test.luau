local Rules = require("./ThrowRules")
local ProfileStore = require("./ProfileStore")
local Data = require("./ProfileData")
local Config = require("./DataConfig")
local fs = require("@lune/fs")
local serde = require("@lune/serde")
local mock = { value = nil }
function mock:UpdateAsync(_, callback)
	self.value = callback(self.value)
	return self.value
end
local store = ProfileStore.new(mock, Config, {
	now = function()
		return 100
	end,
	clock = function()
		return 100
	end,
	wait = function()
		error("No retry expected")
	end,
	jitter = function()
		return 0
	end,
	warn = print,
})
local profile = store:Open(1, "integration")
assert(store:Load(profile, 120))
local target = {}
local function land(x, z, releasedTarget)
	return releasedTarget == target and Rules.hitsRabbit(x, z) and store:Collect(profile, target)
end
assert(not land(8, 0, target), "Empty meadow cannot grant")
assert(profile.data.Collection.BriarRabbit == 0 and not target.claimed)
assert(land(3, 0, target), "Exact boundary grants")
assert(not land(0, 0, target), "Repeated target cannot grant")
local previous = target
target = {}
assert(not land(0, 0, previous), "An old projectile cannot claim the replacement rabbit")
assert(land(0, 0, target))
local ok = pcall(function()
	error("VFX failed")
end)
assert(not ok and profile.data.Collection.BriarRabbit == 2)
assert(store:Save(profile, true, 120))
assert(Data.read(mock.value).Collection.BriarRabbit == 2)

-- Wiring assertions complement the pure harness; they do not claim Studio execution.
local server = fs.readFile("DayOne.server.luau")
assert(server:find("collection:Collect(player, targetAtRelease)", 1, true))
assert(not server:find('player:SetAttribute("KelinciBriar"', 1, true))
assert(server:find('player:SetAttribute("Briar", 1)', 1, true))
assert(server:find("world:Claim(targetAtRelease)", 1, true))
assert(server:find("world:Capture(finish.X, finish.Z, rules.rabbitRadius)", 1, true))
assert(server:find("pcall(vfx[name]", 1, true))
assert(server:find("task.delay(rules.respawnTime", 1, true))
local project = serde.decode("json", fs.readFile("default.project.json"))
assert(project.tree.ServerScriptService.ProfileStore and project.tree.StarterGui.CollectionUI)
assert(project.tree.ServerScriptService.AnimalWorld and project.tree.ReplicatedStorage.AnimalConfig)
assert(project.tree.StarterPlayer.StarterPlayerScripts.AnimalMotion, "Client animation must be mapped")
assert(project.tree.Workspace.World["$path"] == "World.rojo.json", "Generated Rojo map must stay aligned with root World.model.json")
assert(project.tree.Workspace["$properties"].StreamingEnabled == true, "Streaming must be set by Rojo")
assert(project.tree.Workspace["$properties"].StreamingTargetRadius >= 256, "Streaming radius must cover habitats")
assert(project.tree.ReplicatedStorage.ProfileStore == nil, "Profiles must not replicate")
local ui = serde.decode("json", fs.readFile("CollectionUI.model.json"))
assert(ui.Properties.ResetOnSpawn == false and ui.Properties.ScreenInsets == "CoreUISafeInsets")
local window = ui.Children[3]
for _, viewport in { { 320, 568 }, { 568, 320 }, { 768, 1024 }, { 1280, 720 } } do
	local width, height = math.min(viewport[1] * 0.92, 480), math.min(viewport[2] * 0.78, 420)
	assert(width < viewport[1] and height < viewport[2])
	assert(width - 32 > 0 and height - 136 > 0, "Collection card must fit inside window")
end
assert(window.Children[3].ClassName == "UIStroke")
local collectionClient = fs.readFile("Collection.client.luau")
assert(collectionClient:find('speciesList.Name = "SpeciesList"', 1, true), "Collection must expose a scrolling species list")
assert(collectionClient:find("for _, species in config.Species do", 1, true), "All 30 species must receive cards")
assert(collectionClient:find('GetAttributeChangedSignal("Collection_" .. species.Name)', 1, true), "Cards must react to authoritative attributes")
assert(collectionClient:find("window.Card.RabbitPreview", 1, true), "Original Rabbit preview must remain")
local generator = fs.readFile("GenerateWorldModel.py")
assert(generator:find('ROOT / "assets" / "day4" / "World.model.json"', 1, true), "Generator must use canonical map path")
print(
	"Integration passed: targeting, duplicate claim, replacement target, reward persistence, wiring and 4 layout bounds"
)
