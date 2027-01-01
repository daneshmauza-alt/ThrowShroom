local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local GuiService = game:GetService("GuiService")
local Input = game:GetService("UserInputService")
local player = Players.LocalPlayer
local gui = player:WaitForChild("PlayerGui"):WaitForChild("CollectionUI")
local window = gui.Window
local config = require(game:GetService("ReplicatedStorage"):WaitForChild("AnimalConfig"))
window.GroupTransparency = 1
local collectionLayout = require(game:GetService("ReplicatedStorage"):WaitForChild("CollectionLayout"))
local speciesList = Instance.new("ScrollingFrame")
speciesList.Name = "SpeciesList"
local function resizeList()
	local cardHeight, listTop, listHeight = collectionLayout(window.AbsoluteSize.Y)
	window.Card.Visible = cardHeight > 0
	window.Card.Size = UDim2.new(1, -32, 0, cardHeight)
	speciesList.Position = UDim2.fromOffset(16, listTop)
	speciesList.Size = UDim2.new(1, -32, 0, listHeight)
end
window:GetPropertyChangedSignal("AbsoluteSize"):Connect(resizeList)
resizeList()
speciesList.CanvasSize = UDim2.new()
speciesList.AutomaticCanvasSize = Enum.AutomaticSize.Y
speciesList.ScrollBarThickness = 6
speciesList.ScrollBarImageColor3 = Color3.fromRGB(77, 104, 56)
speciesList.BackgroundColor3 = Color3.fromRGB(244, 232, 207)
speciesList.BorderSizePixel = 0
speciesList.Parent = window
local grid = Instance.new("UIGridLayout")
grid.CellSize = UDim2.new(0.5, -5, 0, 46)
grid.CellPadding = UDim2.new(0, 8, 0, 6)
grid.Parent = speciesList
local speciesLabels = {}
for _, species in config.Species do
	local card = Instance.new("TextLabel")
	card.Name = species.Name
	card.BackgroundColor3 = Color3.fromRGB(221, 204, 173)
	card.TextColor3 = Color3.fromRGB(38, 51, 31)
	card.Font = Enum.Font.GothamMedium
	card.TextSize = 14
	card.TextWrapped = true
	card.Text = species.Name .. "\n--"
	card.Parent = speciesList
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0, 6)
	corner.Parent = card
	speciesLabels[species.Name] = card
	player:GetAttributeChangedSignal("Collection_" .. species.Name):Connect(function()
		card.Text =
			string.format("%s\n%d terkumpul", species.Name, player:GetAttribute("Collection_" .. species.Name) or 0)
	end)
end
local open, activeTween = false, nil
local messages = {
	Retrying = "Menunggu data. Server akan mencoba lagi otomatis.",
	Loading = "Memuat koleksi...",
	Saved = "Koleksi tersimpan.",
	Pending = "Perubahan belum tersimpan. Simpan otomatis aktif.",
	Saving = "Menyimpan koleksi...",
	LoadError = "Data gagal dimuat atau sesi lain aktif. Coba masuk ulang.",
	SaveError = "Simpan gagal. Koleksi dijeda; server akan mencoba lagi.",
	SessionLost = "Sesi data berakhir. Masuk ulang sebelum mengoleksi.",
	Closed = "Sesi data ditutup.",
}

local function render()
	local state = player:GetAttribute("CollectionState") or "Loading"
	local message = messages[state] or messages.LoadError
	gui.DataStatus.Text = message
	window.SaveStatus.Text = message
	local count = player:GetAttribute("KelinciBriar")
	window.Card.Count.Text = if count ~= nil then tostring(count) .. " terkumpul" else "--"
	for _, species in config.Species do
		speciesLabels[species.Name].Text =
			string.format("%s\n%d terkumpul", species.Name, player:GetAttribute("Collection_" .. species.Name) or 0)
	end
end

local function setOpen(value)
	open = value
	player:SetAttribute("CollectionOpen", value)
	if activeTween then
		activeTween:Cancel()
	end
	window.Visible = true
	local target = if value then 0 else 1
	if GuiService.ReducedMotionEnabled then
		window.GroupTransparency, window.Visible = target, value
	else
		activeTween = TweenService:Create(window, TweenInfo.new(0.14), { GroupTransparency = target })
		activeTween.Completed:Once(function(state)
			if state == Enum.PlaybackState.Completed and not open then
				window.Visible = false
			end
		end)
		activeTween:Play()
	end
	gui.OpenCollection.Selectable = not value
	if Input.PreferredInput == Enum.PreferredInput.Gamepad then
		GuiService.SelectedObject = if value then window.Close else gui.OpenCollection
	elseif not value then
		GuiService.SelectedObject = nil
	end
end

for _, button in { gui.OpenCollection, window.Close } do
	local tween
	local function feedback(pressed)
		if tween then
			tween:Cancel()
		end
		tween = TweenService:Create(
			button.PressScale,
			TweenInfo.new(if GuiService.ReducedMotionEnabled then 0 else 0.08),
			{ Scale = if pressed then 0.96 else 1 }
		)
		tween:Play()
	end
	button.InputBegan:Connect(function(input)
		if
			input.UserInputType == Enum.UserInputType.Touch
			or input.UserInputType == Enum.UserInputType.MouseButton1
			or input.KeyCode == Enum.KeyCode.ButtonA
		then
			feedback(true)
		end
	end)
	button.InputEnded:Connect(function()
		feedback(false)
	end)
	button.MouseLeave:Connect(function()
		feedback(false)
	end)
end
gui.OpenCollection.Activated:Connect(function()
	setOpen(not open)
end)
window.Close.Activated:Connect(function()
	setOpen(false)
end)
Input.InputBegan:Connect(function(input, processed)
	if open and not processed and (input.KeyCode == Enum.KeyCode.Escape or input.KeyCode == Enum.KeyCode.ButtonB) then
		setOpen(false)
	end
end)
for _, attribute in { "CollectionState", "KelinciBriar" } do
	player:GetAttributeChangedSignal(attribute):Connect(render)
end
render()

-- Reuse the game's existing rabbit art, never a replacement logo or a fabricated icon.
local function preview(subject)
	local model = if subject:IsA("Model") then subject else subject:FindFirstAncestorOfClass("Model")
	if
		window.Card.RabbitPreview.CurrentCamera
		or not model
		or not (model.PrimaryPart or model:FindFirstChild("Badan"))
		or not (
			model:GetAttribute("Species") == "Rabbit"
			or model.Name == "Kelinci Meadow"
			or model.Name == "Kelinci Briar"
		)
	then
		return
	end
	local clone = model:Clone()
	for _, child in clone:GetDescendants() do
		if child:IsA("LuaSourceContainer") then
			child:Destroy()
		end
	end
	clone.Parent = window.Card.RabbitPreview
	local bounds, size = clone:GetBoundingBox()
	local camera = Instance.new("Camera")
	camera.FieldOfView = 35
	camera.CFrame = CFrame.lookAt(bounds.Position + Vector3.new(0, size.Y * 0.2, size.Magnitude * 1.8), bounds.Position)
	camera.Parent = window.Card.RabbitPreview
	window.Card.RabbitPreview.CurrentCamera = camera
end
for _, child in workspace:GetDescendants() do
	preview(child)
end
local connection
connection = workspace.DescendantAdded:Connect(function(child)
	task.defer(function()
		preview(child)
		if window.Card.RabbitPreview.CurrentCamera then
			connection:Disconnect()
		end
	end)
end)
if window.Card.RabbitPreview.CurrentCamera then
	connection:Disconnect()
end
gui.Destroying:Connect(function()
	connection:Disconnect()
	if activeTween then
		activeTween:Cancel()
	end
end)
