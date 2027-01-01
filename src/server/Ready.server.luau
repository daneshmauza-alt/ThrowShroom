local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local announceReady = require(Shared:WaitForChild("Ready"))

announceReady("Server")
