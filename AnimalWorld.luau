local Storage = game:GetService("ReplicatedStorage")
local Config = require(Storage.AnimalConfig)
local V = Vector3.new
local World = {}
World.__index = World

local function part(parent, name, cf, size, color, shape)
	local item = Instance.new("Part")
	item.Name = name
	item.Shape = shape or Enum.PartType.Block
	item.Anchored = true
	item.CanCollide = false
	item.CanQuery = false
	item.CanTouch = false
	item.Material = Enum.Material.SmoothPlastic
	item.Size = size
	item.CFrame = cf
	item.Color = color
	item.Parent = parent
	return item
end

local function color3(rgb)
	if rgb[1] > 1 or rgb[2] > 1 or rgb[3] > 1 then
		return Color3.fromRGB(rgb[1], rgb[2], rgb[3])
	end
	return Color3.new(rgb[1], rgb[2], rgb[3])
end

local function stationPart(name, position, size, color, shape)
	return part(workspace, name, CFrame.new(V(position[1], position[2], position[3])), size, color, shape)
end

local function buildStation(info)
	if info.Name == "Starter" then
		return {
			info = info,
			pad = workspace:WaitForChild("World"):WaitForChild("Origin"):WaitForChild("AreaLempar"),
			garden = workspace:WaitForChild("Kebun"),
			meadow = workspace:WaitForChild("Meadow"),
		}
	end
	return {
		info = info,
		pad = stationPart(info.Name .. "Pad", info.Pad, V(12, 0.6, 7), Color3.fromRGB(176, 138, 92)),
		garden = stationPart(info.Name .. "Garden", info.Garden, V(7, 1, 5), Color3.fromRGB(97, 71, 48)),
		meadow = stationPart(
			info.Name .. "Meadow",
			info.Meadow,
			V(21, 1.5, 21),
			Color3.fromRGB(145, 186, 92),
			Enum.PartType.Ball
		),
	}
end

local function fallbackParts(species)
	return {
		{
			name = "Badan",
			size = { 2, 2.1, 2.6 },
			position = { 0, 1, 0 },
			color = species.FallbackColor,
			shape = "Ball",
		},
		{
			name = "Kepala",
			size = { 1.65, 1.55, 1.55 },
			position = { 0, 2, 0.8 },
			color = species.FallbackColor,
			shape = "Ball",
		},
		{
			name = "MataKiri",
			size = { 0.24, 0.27, 0.22 },
			position = { -0.49, 2.13, 1.4 },
			color = { 48, 37, 32 },
			shape = "Ball",
		},
		{
			name = "MataKanan",
			size = { 0.24, 0.27, 0.22 },
			position = { 0.49, 2.13, 1.4 },
			color = { 48, 37, 32 },
			shape = "Ball",
		},
		{
			name = "Tanda",
			size = { 0.55, 1.9, 0.5 },
			position = { 0, 3.2, 0.7 },
			color = species.FallbackColor,
			shape = "Ball",
		},
	}
end

function World:_model(target, variant)
	local species = Config.ByName[target.species]
	local recipe = self.recipes[target.species]
	local pieces = recipe and recipe[variant]
	local fallback = not pieces or #pieces == 0
	if fallback then
		pieces = fallbackParts(species)
	end
	local model = Instance.new("Model")
	model.Name = target.species .. variant
	model:SetAttribute("Species", target.species)
	model:SetAttribute("Variant", variant)
	model:SetAttribute("Habitat", target.station.info.Name)
	model:SetAttribute("RecipeSource", fallback and "Fallback" or "AnimalParts")
	model:SetAttribute("AnimationPhase", target.offsetIndex * 0.83)
	local home = CFrame.new(V(target.x, target.y, target.z))
	for index, piece in pieces do
		local rotation = piece.rotation or { 0, 0, 0 }
		local cf = home
			* CFrame.new(V(piece.position[1], piece.position[2], piece.position[3]))
			* CFrame.Angles(math.rad(rotation[1]), math.rad(rotation[2]), math.rad(rotation[3]))
		local item = part(
			model,
			piece.name,
			cf,
			V(piece.size[1], piece.size[2], piece.size[3]),
			color3(piece.color or species.FallbackColor),
			Enum.PartType[piece.shape or "Block"]
		)
		if index == 1 then
			model.PrimaryPart = item
		end
	end
	model.Parent = self.folder
	target.model = model
	return model
end

function World:_spawn(target)
	if #self.targets >= Config.MaxActiveAnimals then
		return
	end
	self:_model(target, "Wild")
	table.insert(self.targets, target)
end

function World.new(recipes)
	local self = setmetatable({ recipes = recipes or {}, targets = {}, stations = {} }, World)
	self.folder = workspace:FindFirstChild("Animals") or Instance.new("Folder")
	self.folder.Name = "Animals"
	self.folder.Parent = workspace
	for _, info in Config.Stations do
		local built = buildStation(info)
		table.insert(self.stations, built)
		for offsetIndex = 1, #Config.SpawnOffsets do
			local speciesIndex = info.FirstSpecies + offsetIndex - 1
			local species = Config.Species[speciesIndex]
			if species then
				local x, y, z = Config.SpawnPosition(info, offsetIndex)
				self:_spawn({
					species = species.Name,
					station = built,
					offsetIndex = offsetIndex,
					x = x,
					y = y,
					z = z,
					claimed = false,
				})
			end
		end
	end
	return self
end

function World:Capture(x, z, radius)
	local best, bestDistance
	for _, target in self.targets do
		local distance = (target.x - x) ^ 2 + (target.z - z) ^ 2
		if not target.claimed and distance <= radius ^ 2 and (not bestDistance or distance < bestDistance) then
			best, bestDistance = target, distance
		end
	end
	return best
end

function World:Claim(target)
	for index, active in self.targets do
		if active == target then
			table.remove(self.targets, index)
			break
		end
	end
	local animal = target.model
	target.model = nil
	local recipe = self.recipes[target.species]
	if recipe and recipe.Briar and #recipe.Briar > 0 then
		animal:Destroy()
		animal = self:_model(target, "Briar")
	else
		animal.Name = target.species .. "Briar"
	end
	return animal
end

function World:Respawn(target)
	-- An in-flight throw may still reference the claimed animal.
	local replacement = table.clone(target)
	replacement.model = nil
	replacement.claimed = false
	self:_spawn(replacement)
end

return World
