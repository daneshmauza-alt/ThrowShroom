-- Screen flash and camera shake when a giant mushroom erupts nearby.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local GuiService = game:GetService("GuiService")

local player = Players.LocalPlayer
local gui = Instance.new("ScreenGui")
gui.Name, gui.ResetOnSpawn, gui.IgnoreGuiInset = "KilatJamur", false, true
gui.Parent = player:WaitForChild("PlayerGui")
local flash = Instance.new("Frame")
flash.Size = UDim2.fromScale(1, 1)
flash.BackgroundTransparency = 1
flash.Active = false
flash.Parent = gui

local shakeUntil, strength = 0, 0
local SHAKE_SECONDS = 0.35

workspace.ChildAdded:Connect(function(child)
	if child.Name ~= "Jamur Raksasa" or GuiService.ReducedMotionEnabled then
		return
	end
	local center = child:GetAttribute("Center")
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if not center or not root or (root.Position - center).Magnitude > 45 then
		return
	end
	local rare = child:GetAttribute("Rare")
	flash.BackgroundColor3 = if rare then Color3.fromRGB(255, 207, 74) else Color3.fromRGB(255, 248, 230)
	flash.BackgroundTransparency = 0.55
	TweenService:Create(flash, TweenInfo.new(0.3), { BackgroundTransparency = 1 }):Play()
	shakeUntil, strength = os.clock() + SHAKE_SECONDS, if rare then 0.7 else 0.35
end)

RunService:BindToRenderStep("GetarJamur", Enum.RenderPriority.Camera.Value + 1, function()
	local left = shakeUntil - os.clock()
	if left <= 0 then
		return
	end
	local power = strength * left / SHAKE_SECONDS
	local camera = workspace.CurrentCamera
	camera.CFrame *= CFrame.new((math.random() - 0.5) * power, (math.random() - 0.5) * power, 0)
end)
