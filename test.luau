local rules = require("./ThrowRules")
assert(rules.distance(0) == 8 and rules.distance(60) == 28)
assert(rules.hits(0, 18 - rules.distance(0.6)))
assert(rules.hits(rules.radius, 0) and not rules.hits(rules.radius + 0.01, 0))
assert(not rules.hits(0, 18 + rules.distance(0.6)))
print("Throw distance, target reach, edge and miss passed")

assert(rules.hitsRabbit(0, 0), "Rabbit center must hit")
assert(rules.hitsRabbit(rules.rabbitRadius, 0), "Rabbit hit boundary must count")
assert(not rules.hitsRabbit(rules.rabbitRadius + 0.01, 0), "Outside rabbit must miss")
assert(not rules.hitsRabbit(2.2, 2.2), "Diagonal outside circle must miss")
assert(rules.hits(8, 0) and not rules.hitsRabbit(8, 0), "Empty meadow must not grant a rabbit")
assert(rules.hitsRabbit(0, 18 - rules.distance(0.6)), "Rabbit must remain reachable from pad")
assert(not rules.hitsRabbit(0, 18 + rules.distance(0.6)), "Throwing backward must miss")
assert(rules.respawnTime > 0 and rules.harvestCooldown > 0)
assert(rules.rabbitRadius == 3 and rules.respawnTime == 2, "Day 2 hit radius and respawn must remain unchanged")
print("Day 2: rabbit targeting, boundaries, empty meadow and reach passed")

local fs = require("@lune/fs")
local luau = require("@lune/luau")
for _, path in
	{
		"ThrowRules.luau",
		"DayOne.server.luau",
		"Throw.client.luau",
		"SporeVFX.luau",
		"ProfileData.luau",
		"ProfileStore.luau",
		"CollectionService.luau",
		"DataConfig.luau",
		"Collection.client.luau",
		"CollectionLayout.luau",
		"AnimalConfig.luau",
		"AnimalWorld.luau",
		"AnimalMotion.client.luau",
		"AnimalRecipes.luau",
	}
do
	luau.compile(fs.readFile(path))
	print("Compile passed: " .. path)
end
require("./animals.test")
require("./persistence.test")
require("./integration.test")
require("./throw-recovery.test")
