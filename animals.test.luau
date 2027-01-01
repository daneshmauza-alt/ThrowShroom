local Config = require("./AnimalConfig")
local Recipes = require("./AnimalRecipes")
local expected = {
	"Rabbit",
	"Squirrel",
	"Mouse",
	"Duck",
	"Chick",
	"Frog",
	"Fox",
	"Hedgehog",
	"Raccoon",
	"Turtle",
	"Beaver",
	"Deer",
	"RedPanda",
	"Otter",
	"Owl",
	"Badger",
	"Capybara",
	"Koala",
	"Peacock",
	"Axolotl",
	"ArcticFox",
	"SnowLeopard",
	"MiniDragon",
	"SpiritDeer",
	"MoonRabbit",
	"ForestGuardian",
	"MushroomDragon",
	"CrystalFox",
	"GoldenStag",
	"AncientSproutBeast",
}
assert(#Config.Species == 30 and #expected == 30, "Exactly 30 species required")
local keys = {}
for index, name in expected do
	local species = Config.Species[index]
	assert(species.Name == name, "Species order/name mismatch at " .. index)
	assert(species.SaveKey == (if name == "Rabbit" then "BriarRabbit" else name), "Saved-key mismatch for " .. name)
	assert(not keys[species.SaveKey], "Duplicate saved key " .. species.SaveKey)
	keys[species.SaveKey] = true
	local recipe = Recipes[name]
	assert(recipe and #recipe.Wild > 0 and #recipe.Briar > 0, "Missing generated recipe for " .. name)
end
assert(Config.SaveKey("Rabbit") == "BriarRabbit", "Legacy Rabbit key must remain")
assert(Config.SaveKey("GoldenStag") == "GoldenStag", "Other species use canonical keys")
assert(Config.SaveKey("NotAnAnimal") == nil, "Unknown species cannot grant")
assert(#Config.Stations == 6 and Config.MaxActiveAnimals == 30, "Origin plus five habitats, capped at 30")
local expectedPads = { { 10, -118 }, { -10, -406 }, { 10, -694 }, { -10, -982 }, { 10, -1270 } }
local spawned = #Config.Stations * #Config.SpawnOffsets
assert(
	spawned == 30 and spawned <= Config.MaxActiveAnimals,
	"Active animal cap must cover exactly the configured spawns"
)
for index, pad in expectedPads do
	local station = Config.Stations[index + 1]
	assert(station.Pad[1] == pad[1] and station.Pad[3] == pad[2], "Habitat pad coordinate mismatch")
	assert(station.Pad[2] == 1.3, "Habitat pad must stay near ground")
	assert(station.Meadow[3] == station.Pad[3] - Config.TargetNorth, "Target must be 18 studs north")
	assert(
		station.Garden[1] == station.Pad[1] - 7 and station.Garden[3] == station.Pad[3] + 7,
		"Garden offset mismatch"
	)
	for offsetIndex = 1, #Config.SpawnOffsets do
		local x, _, z = Config.SpawnPosition(station, offsetIndex)
		local distance = math.sqrt((x - station.Pad[1]) ^ 2 + (z - station.Pad[3]) ^ 2)
		assert(distance <= 28, "Every target must remain within maximum throw distance")
	end
end
assert(Config.Stations[1].Pad[3] == 2 and Config.Stations[1].Meadow[3] == -16, "Origin starter must remain")
assert(Config.OnPad(Config.Stations[2], 10, 1.3, -118), "Pad center must be usable")
assert(not Config.OnPad(Config.Stations[2], 17, 1.3, -118), "Outside pad cannot throw")
local nearest = Config.NearestPad(11, 1.3, -117)
assert(nearest.Name == "Habitat1", "Nearest pad must select per player position")
local garden = Config.NearestGarden(-17, 1.5, -399)
assert(garden.Name == "Habitat2", "Nearest garden must select per player position")
print("Animal config tests passed: 30 species, canonical keys, six stations, cap, reach and nearest selection")
