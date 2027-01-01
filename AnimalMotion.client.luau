local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local player = Players.LocalPlayer
local tracked = {}
local MAX_DISTANCE = 90
local STEP = 1 / 8

local function add(model)
	if model:IsA("Model") and model:GetAttribute("Species") and model:GetAttribute("Variant") == "Wild" then
		tracked[model] = tracked[model] or {}
	end
end

for _, descendant in workspace:GetDescendants() do
	add(descendant)
end
workspace.DescendantAdded:Connect(add)
workspace.DescendantRemoving:Connect(function(descendant)
	tracked[descendant] = nil
end)

local elapsed = 0
RunService.RenderStepped:Connect(function(dt)
	elapsed += dt
	if elapsed < STEP then
		return
	end
	local now = os.clock()
	elapsed = 0
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not root then
		return
	end
	for model, state in tracked do
		if not model:IsDescendantOf(workspace) or model:GetAttribute("Variant") ~= "Wild" then
			tracked[model] = nil
		else
			local primary = model.PrimaryPart
			if primary then
				local base = state.base
				if not base then
					base = model:GetPivot()
					state.base = base
				end
				local distance = (primary.Position - root.Position).Magnitude
				if distance <= MAX_DISTANCE then
					local phase = model:GetAttribute("AnimationPhase") or 0
					local bob = math.sin(now * 2.2 + phase) * 0.12
					local sway = math.sin(now * 1.3 + phase) * 0.035
					model:PivotTo(base * CFrame.new(0, bob, 0) * CFrame.Angles(0, sway, 0))
					state.away = false
				elseif not state.away then
					model:PivotTo(base)
					state.away = true
				end
			end
		end
	end
end)
