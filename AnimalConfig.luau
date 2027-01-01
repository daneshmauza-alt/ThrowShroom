-- Central species and habitat layout. Pure data/helpers: no Roblox datatypes.
local Config = {
	MaxActiveAnimals = 30,
	PadHalfWidth = 6.5,
	PadHalfDepth = 4,
	PadHalfHeight = 7,
	HarvestRange = 12,
	TargetNorth = 18,
	GardenOffsetX = -7,
	GardenOffsetZ = 7,
}

local names = {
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

local colors = {
	{ 234, 218, 180 },
	{ 181, 116, 66 },
	{ 164, 151, 139 },
	{ 238, 220, 130 },
	{ 245, 205, 92 },
	{ 112, 173, 92 },
	{ 205, 112, 59 },
	{ 127, 105, 80 },
	{ 126, 132, 126 },
	{ 94, 139, 102 },
	{ 137, 91, 55 },
	{ 174, 127, 78 },
	{ 197, 91, 56 },
	{ 119, 83, 57 },
	{ 157, 132, 102 },
	{ 90, 88, 78 },
	{ 155, 117, 79 },
	{ 151, 157, 151 },
	{ 55, 145, 137 },
	{ 237, 154, 173 },
	{ 224, 235, 238 },
	{ 191, 202, 211 },
	{ 129, 91, 173 },
	{ 143, 196, 157 },
	{ 226, 224, 196 },
	{ 76, 131, 75 },
	{ 191, 91, 103 },
	{ 121, 194, 214 },
	{ 222, 181, 66 },
	{ 105, 126, 69 },
}

Config.Species = {}
Config.ByName = {}
for index, name in names do
	local species = {
		Name = name,
		SaveKey = if name == "Rabbit" then "BriarRabbit" else name,
		FallbackColor = colors[index],
	}
	Config.Species[index] = species
	Config.ByName[name] = species
end

local function station(name, x, z, firstSpecies)
	return {
		Name = name,
		Pad = { x, 1.3, z },
		Garden = { x + Config.GardenOffsetX, 1.5, z + Config.GardenOffsetZ },
		Meadow = { x, 1, z - Config.TargetNorth },
		FirstSpecies = firstSpecies,
	}
end

Config.Stations = {
	station("Starter", 0, 2, 1),
	station("Habitat1", 10, -118, 6),
	station("Habitat2", -10, -406, 11),
	station("Habitat3", 10, -694, 16),
	station("Habitat4", -10, -982, 21),
	station("Habitat5", 10, -1270, 26),
}
Config.SpawnOffsets = { { 0, 0 }, { -5, -2 }, { 5, -2 }, { -5, 3 }, { 5, 3 } }

function Config.SaveKey(speciesName)
	local species = Config.ByName[speciesName]
	return species and species.SaveKey or nil
end

function Config.SpawnPosition(stationInfo, offsetIndex)
	local offset = Config.SpawnOffsets[offsetIndex]
	return stationInfo.Meadow[1] + offset[1], 1.75, stationInfo.Meadow[3] + offset[2]
end

local function nearest(kind, x, y, z)
	local best, bestDistance
	for _, stationInfo in Config.Stations do
		local point = stationInfo[kind]
		local distance = (point[1] - x) ^ 2 + (point[2] - y) ^ 2 + (point[3] - z) ^ 2
		if not bestDistance or distance < bestDistance then
			best, bestDistance = stationInfo, distance
		end
	end
	return best, bestDistance
end

function Config.NearestPad(x, y, z)
	return nearest("Pad", x, y, z)
end

function Config.NearestGarden(x, y, z)
	return nearest("Garden", x, y, z)
end

function Config.OnPad(stationInfo, x, y, z)
	local point = stationInfo.Pad
	return math.abs(point[1] - x) <= Config.PadHalfWidth
		and math.abs(point[3] - z) <= Config.PadHalfDepth
		and math.abs(point[2] - y) <= Config.PadHalfHeight
end

return Config
