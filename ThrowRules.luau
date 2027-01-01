local Rules = { chargeTime = 1.2, radius = 10.5, rabbitRadius = 3, respawnTime = 2, harvestCooldown = 0.6 }

function Rules.distance(seconds)
	return 8 + 20 * math.clamp(seconds / Rules.chargeTime, 0, 1)
end

function Rules.hits(x, z)
	return x * x + z * z <= Rules.radius ^ 2
end

function Rules.hitsRabbit(x, z)
	return x * x + z * z <= Rules.rabbitRadius ^ 2
end

return Rules
