-- SporeVFX: server-side particle and prop effects for Throw Shroom.
-- Swapping SporeVFX.Textures to uploaded PVFX Foundry PNGs (rbxassetid://<id>)
-- needs no other change. Defaults are Roblox built-in particle textures.
local Debris = game:GetService("Debris")
local TweenService = game:GetService("TweenService")
local V = Vector3.new
local TAU = math.pi * 2

local SporeVFX = {}

SporeVFX.Textures = {
	spore = "rbxasset://textures/particles/sparkles_main.dds",
	puff = "rbxasset://textures/particles/smoke_main.dds",
	sparkle = "rbxasset://textures/particles/sparkles_main.dds",
	leaf = "rbxasset://textures/particles/sparkles_main.dds",
}

local C = {
	cream = Color3.fromRGB(248, 239, 213),
	white = Color3.fromRGB(255, 248, 230),
	sporeGreen = Color3.fromRGB(127, 194, 65),
	sporeYellow = Color3.fromRGB(255, 224, 102),
	lightGreen = Color3.fromRGB(196, 230, 140),
	briar = Color3.fromRGB(95, 152, 66),
	cap = Color3.fromRGB(209, 105, 62),
	ginger = Color3.fromRGB(234, 218, 180),
	ring = Color3.fromRGB(255, 207, 74),
	pink = Color3.fromRGB(240, 160, 160),
}

local FADE = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 0),
	NumberSequenceKeypoint.new(0.2, 0.1),
	NumberSequenceKeypoint.new(1, 1),
})

local function gradient(a, b)
	return ColorSequence.new({
		ColorSequenceKeypoint.new(0, a),
		ColorSequenceKeypoint.new(1, b),
	})
end

local function fadeInOut(startTransparency)
	return NumberSequence.new({
		NumberSequenceKeypoint.new(0, startTransparency),
		NumberSequenceKeypoint.new(0.2, 0),
		NumberSequenceKeypoint.new(1, 1),
	})
end

local function anchor(parent, name, position, size)
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored, part.CanCollide, part.CanQuery, part.CanTouch = true, false, false, false
	part.Transparency = 1
	part.Size = size or V(1, 1, 1)
	part.Position = position
	part.Parent = parent
	return part
end

local function emitter(parent, props)
	local e = Instance.new("ParticleEmitter")
	e.LightEmission = 0.5
	for key, value in props do
		e[key] = value
	end
	e.Parent = parent
	return e
end

-- Trail on the thrown spore projectile. Call right after creating the projectile part.
function SporeVFX.Throw(projectile)
	local trail = emitter(projectile, {
		Name = "Jejak Spora",
		Texture = SporeVFX.Textures.spore,
		Rate = 40,
		Lifetime = NumberRange.new(0.4),
		Speed = NumberRange.new(2),
		SpreadAngle = Vector2.new(20, 20),
		Drag = 2,
		Acceleration = V(0, 1.2, 0),
		Size = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.25),
			NumberSequenceKeypoint.new(0.35, 0.65),
			NumberSequenceKeypoint.new(1, 0.1),
		}),
		Transparency = fadeInOut(0.1),
		Color = gradient(C.sporeYellow, C.sporeGreen),
		Rotation = NumberRange.new(0, 360),
		RotSpeed = NumberRange.new(-90, 90),
	})
	trail:Emit(6)
	return trail
end

-- One-shot impact puff at the hit point. ~30 particles, ~0.6 s life.
function SporeVFX.Burst(position)
	local holder = anchor(workspace, "Spora Meledak", position, V(0.5, 0.5, 0.5))
	local burst = emitter(holder, {
		Name = "Ledakan Spora",
		Texture = SporeVFX.Textures.spore,
		Rate = 0,
		Lifetime = NumberRange.new(0.6),
		Speed = NumberRange.new(6),
		SpreadAngle = Vector2.new(180, 180),
		Drag = 2,
		Acceleration = V(0, -3, 0),
		Size = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.35),
			NumberSequenceKeypoint.new(0.3, 0.9),
			NumberSequenceKeypoint.new(1, 0.2),
		}),
		Transparency = fadeInOut(0),
		Color = gradient(C.cream, C.lightGreen),
		Rotation = NumberRange.new(0, 360),
		RotSpeed = NumberRange.new(-120, 120),
	})
	burst:Emit(30)
	Debris:AddItem(holder, 1.4)
	return holder
end

-- Grows the two buds on the mutated animal (pop in 0.3 s) and adds rising
-- green sparkles plus small falling leaves. Call before/after cloning the animal.
function SporeVFX.Mutate(animal, position)
	for _, side in { -1, 1 } do
		local bud = Instance.new("Part")
		bud.Name = "Tunas Briar"
		bud.Shape = Enum.PartType.Ball
		bud.Anchored, bud.CanCollide, bud.CanQuery, bud.CanTouch = true, false, false, false
		bud.Material = Enum.Material.SmoothPlastic
		bud.Color = C.sporeGreen
		bud.Size = V(0.1, 0.1, 0.1)
		bud.Position = position + V(side * 0.48, 4, 0.7)
		bud.Parent = animal
		TweenService:Create(
			bud,
			TweenInfo.new(0.3, Enum.EasingStyle.Back, Enum.EasingDirection.Out),
			{ Size = V(1.25, 0.75, 0.85) }
		):Play()
	end

	local holder = anchor(workspace, "Tunas Naik", position + V(0, 1.2, 0), V(2, 2, 2))
	emitter(holder, {
		Name = "Kilau Tunas",
		Texture = SporeVFX.Textures.sparkle,
		Rate = 25,
		Lifetime = NumberRange.new(1),
		Speed = NumberRange.new(3),
		SpreadAngle = Vector2.new(12, 12),
		Acceleration = V(0, 1.5, 0),
		Size = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.25),
			NumberSequenceKeypoint.new(0.4, 0.7),
			NumberSequenceKeypoint.new(1, 0.15),
		}),
		Transparency = fadeInOut(0),
		Color = gradient(C.sporeYellow, C.sporeGreen),
		Rotation = NumberRange.new(0, 360),
		RotSpeed = NumberRange.new(-60, 60),
	})
	emitter(holder, {
		Name = "Daun Kecil",
		Texture = SporeVFX.Textures.leaf,
		Rate = 12,
		Lifetime = NumberRange.new(1.1),
		Speed = NumberRange.new(2, 3.4),
		SpreadAngle = Vector2.new(55, 25),
		Drag = 1.5,
		Acceleration = V(0, 0.6, 0),
		Size = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.2),
			NumberSequenceKeypoint.new(0.2, 0.5),
			NumberSequenceKeypoint.new(1, 0.15),
		}),
		Transparency = fadeInOut(0),
		Color = gradient(C.sporeGreen, C.briar),
		Orientation = Enum.ParticleOrientation.VelocityPerpendicular,
		Rotation = NumberRange.new(0, 360),
		RotSpeed = NumberRange.new(-180, 180),
	})
	Debris:AddItem(holder, 1.7)
	return holder
end

-- Small cream puff + a little mushroom icon that floats up. Harvest spot ~chest height.
function SporeVFX.Harvest(position)
	local holder = anchor(workspace, "Panen Jamur", position, V(1, 1, 1))
	local puff = emitter(holder, {
		Name = "Puff Panen",
		Texture = SporeVFX.Textures.puff,
		Rate = 0,
		Lifetime = NumberRange.new(0.55),
		Speed = NumberRange.new(1.8),
		SpreadAngle = Vector2.new(180, 180),
		Drag = 3,
		Size = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.4),
			NumberSequenceKeypoint.new(0.4, 1),
			NumberSequenceKeypoint.new(1, 0.4),
		}),
		Transparency = fadeInOut(0.15),
		Color = gradient(C.white, C.cream),
		Rotation = NumberRange.new(0, 360),
	})
	puff:Emit(12)
	Debris:AddItem(holder, 1.2)

	local icon = Instance.new("Model")
	icon.Name = "Ikon Jamur Melayang"
	icon.Parent = workspace
	local start = position + V(0, 0.2, 0)
	local stem = Instance.new("Part")
	stem.Name, stem.Shape = "Batang", Enum.PartType.Ball
	stem.Anchored, stem.CanCollide, stem.CanQuery, stem.CanTouch = true, false, false, false
	stem.Material, stem.Color = Enum.Material.SmoothPlastic, C.cream
	stem.Size, stem.Position = V(0.42, 0.72, 0.42), start + V(0, -0.4, 0)
	stem.Parent = icon
	local cap = Instance.new("Part")
	cap.Name, cap.Shape = "Tudung", Enum.PartType.Ball
	cap.Anchored, cap.CanCollide, cap.CanQuery, cap.CanTouch = true, false, false, false
	cap.Material, cap.Color = Enum.Material.SmoothPlastic, C.cap
	cap.Size, cap.Position = V(1.05, 0.55, 1.05), start
	cap.Parent = icon
	for _, part in { stem, cap } do
		TweenService:Create(
			part,
			TweenInfo.new(0.9, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
			{ Position = part.Position + V(0, 2.6, 0), Transparency = 1 }
		):Play()
	end
	Debris:AddItem(icon, 1.1)
	return icon
end

-- Ground light ring (16 neon specks expanding outward) + disc-shaped leaf confetti.
function SporeVFX.Collect(position)
	local holder = anchor(workspace, "Koleksi Masuk", position, V(4, 0.2, 4))
	local ring = Instance.new("Folder")
	ring.Name = "Ring Cahaya"
	ring.Parent = holder
	for i = 1, 16 do
		local angle = (i - 1) / 16 * TAU
		local dir = V(math.cos(angle), 0, math.sin(angle))
		local speck = Instance.new("Part")
		speck.Name, speck.Shape = "Cahaya", Enum.PartType.Ball
		speck.Anchored, speck.CanCollide, speck.CanQuery, speck.CanTouch = true, false, false, false
		speck.Material, speck.Color = Enum.Material.Neon, C.ring
		speck.Size = V(0.45, 0.18, 0.45)
		speck.Position = position + dir * 0.8
		speck.Parent = ring
		TweenService:Create(
			speck,
			TweenInfo.new(0.55, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
			{ Position = position + dir * 3.2, Transparency = 1, Size = V(0.12, 0.06, 0.12) }
		):Play()
	end

	local leaves = emitter(holder, {
		Name = "Konfeti Daun",
		Texture = SporeVFX.Textures.leaf,
		Rate = 0,
		Lifetime = NumberRange.new(0.9, 1.3),
		Speed = NumberRange.new(3.5, 6),
		SpreadAngle = Vector2.new(180, 180),
		Drag = 1.2,
		Acceleration = V(0, -5, 0),
		Size = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.25),
			NumberSequenceKeypoint.new(0.25, 0.6),
			NumberSequenceKeypoint.new(1, 0.2),
		}),
		Transparency = fadeInOut(0),
		Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, C.sporeYellow),
			ColorSequenceKeypoint.new(0.35, C.sporeGreen),
			ColorSequenceKeypoint.new(0.7, C.pink),
			ColorSequenceKeypoint.new(1, C.lightGreen),
		}),
		Orientation = Enum.ParticleOrientation.VelocityPerpendicular,
		Rotation = NumberRange.new(0, 360),
		RotSpeed = NumberRange.new(-200, 200),
	})
	pcall(function()
		leaves.Shape = Enum.ParticleEmitterShape.Disc
		leaves.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
		leaves.ShapeInOut = Enum.ParticleEmitterShapeInOut.Outward
		leaves.ShapePartial = 1
	end)
	leaves:Emit(50)
	Debris:AddItem(holder, 1.8)
	return holder
end

return SporeVFX
