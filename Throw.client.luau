local Players = game:GetService("Players")
local Storage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Input = game:GetService("UserInputService")
local player = Players.LocalPlayer
local rules = require(Storage:WaitForChild("ThrowRules"))
local config = require(Storage:WaitForChild("AnimalConfig"))
local remote = Storage:WaitForChild("Lempar")
local gui = Instance.new("ScreenGui")
gui.Name, gui.ResetOnSpawn = "PadangTunas", false
gui.Parent = player:WaitForChild("PlayerGui")
local function panel(class, size, pos)
	local box = Instance.new(class)
	box.Size, box.Position = size, pos
	box.AnchorPoint = Vector2.new(0.5, 0)
	box.BackgroundColor3 = Color3.fromRGB(41, 51, 37)
	box.TextColor3 = Color3.fromRGB(248, 239, 213)
	box.Font, box.TextSize = Enum.Font.GothamMedium, 15
	box.TextWrapped = true
	box.Parent = gui
	return box
end
local status = panel("TextLabel", UDim2.new(0.9, 0, 0, 52), UDim2.fromScale(0.5, 0.02))
local button = panel("TextButton", UDim2.fromOffset(162, 50), UDim2.fromScale(0.5, 0.79))
local marker = Instance.new("Part")
marker.Name = "Perkiraan jatuh"
marker.Shape = Enum.PartType.Cylinder
marker.Size = Vector3.new(0.15, 2, 2)
marker.Orientation = Vector3.new(0, 0, 90)
marker.Material = Enum.Material.Neon
marker.Color = Color3.fromRGB(255, 205, 99)
marker.Anchored, marker.CanCollide, marker.CanTouch, marker.CanQuery = true, false, false, false
marker.Transparency = 1
marker.Parent = workspace
local held, started, message, messageUntil = nil, 0, "", 0
local function direction()
	local v = workspace.CurrentCamera.CFrame.LookVector
	local flat = Vector3.new(v.X, 0, v.Z)
	return flat.Magnitude > 0.01 and flat.Unit or Vector3.new(0, 0, -1)
end
local function cancel()
	if held then
		remote:FireServer("cancel")
	end
	held = nil
end
button.InputBegan:Connect(function(input)
	local kind = input.UserInputType
	if held or (kind ~= Enum.UserInputType.Touch and kind ~= Enum.UserInputType.MouseButton1) then
		return
	end
	held, started = input, os.clock()
	remote:FireServer("start")
end)
Input.InputEnded:Connect(function(input)
	if not held then
		return
	end
	if held.UserInputType == Enum.UserInputType.Touch then
		if input ~= held then
			return
		end
	elseif input.UserInputType ~= held.UserInputType then
		return
	end
	held = nil
	remote:FireServer("release", direction())
end)
Input.WindowFocusReleased:Connect(cancel)
player.CharacterRemoving:Connect(cancel)
remote.OnClientEvent:Connect(function(text)
	message, messageUntil = text, os.clock() + 2.5
end)
RunService.RenderStepped:Connect(function()
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	local station
	if root then
		local position = root.Position
		station = config.NearestPad(position.X, position.Y, position.Z)
	end
	local onPad = station ~= nil and config.OnPad(station, root.Position.X, root.Position.Y, root.Position.Z)
	local ready = player:GetAttribute("Briar") == 1
	local dataReady = player:GetAttribute("DataReady") == true
	button.Visible = ready and dataReady and not player:GetAttribute("CollectionOpen") and onPad
	if held and not button.Visible then
		cancel()
	end
	local humanoid = root and root.Parent and root.Parent:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.CameraOffset = onPad and Vector3.new(2.6, 1.4, 0) or Vector3.zero
	end
	local hint = "Panen jamur oranye di kebun terdekat."
	if ready then
		hint = onPad and "Arahkan kamera ke hewan. Lepas saat penanda dekat hewan."
			or "Bawa Briar ke lantai kayu AREA LEMPAR terdekat."
	end
	if not dataReady then
		hint = if player:GetAttribute("CollectionState") == "Retrying"
			then "Menunggu data. Server akan mencoba lagi otomatis."
			else "Data belum siap. Buka Koleksi untuk melihat status."
	end
	local count = player:GetAttribute("KelinciBriar") or 0
	status.Text = string.format(
		"Briar: %d   ·   Koleksi Kelinci Briar: %d\n%s",
		ready and 1 or 0,
		count,
		os.clock() < messageUntil and message or hint
	)
	button.Text = "Tahan untuk lempar"
	marker.Transparency = 1
	if held and root then
		local elapsed = os.clock() - started
		local target = root.Position + direction() * rules.distance(elapsed)
		marker.Position = Vector3.new(target.X, 1.95, target.Z)
		marker.Transparency = 0.15
		button.Text = string.format("Lepas · %d%%", math.min(100, math.floor(elapsed / rules.chargeTime * 100)))
	end
end)
