# INTEGRATION - connecting the Native Starter to your game

> Status: **v3.2 Sunny, live-tested in Roblox Studio (zero script errors or warnings).** Phones and tablets have not been device-tested; check Studio's device emulator before release. Please report anything that misbehaves.

All examples assume the ScreenGui is named `SimulatorUINative` and sits in StarterGui (it is cloned into each player's PlayerGui). They are outlines to adapt, not a finished purchase or save system.

## 1. Get the API from your own LocalScript
```lua
local Players = game:GetService("Players")
local gui = Players.LocalPlayer:WaitForChild("PlayerGui"):WaitForChild("SimulatorUINative")
local UIApi = require(gui:WaitForChild("UIApi"))
```

## 2. API reference
| Call | What it does |
|---|---|
| `UIApi.Open("ShopWindow")` | Opens a window (ShopWindow, DailyWindow, SettingsWindow, CodesWindow) and closes the others |
| `UIApi.Close()` | Closes the open window |
| `UIApi.Toggle("DailyWindow")` | Opens it, or closes it if it is already open |
| `UIApi.Notify("Quest complete!", "reward")` | Slide-in toast. Kinds: success, info, error, reward |
| `UIApi.SetCurrency("Coins", 12500)` | Animates the HUD counter to 12500 (shown as 12.5K). Rows: Coins, Gems, Rebirths |
| `UIApi.SetTheme("Ocean")` | Recolours everything, including the Settings toggles and the theme button label. Themes: Sunny, Candy, Ocean, Lava, Frost (an unknown name prints a warning and uses Sunny) |
| `UIApi.Format(1234567)` | Returns "1.2M" (999950 and above rounds up to the next unit, so 999999 gives "1M") |

Events (BindableEvents, use `.Event:Connect`):
| Event | Arguments |
|---|---|
| `UIApi.BuyRequested` | productId string (gems_500, coins_10k, luck_2x, pass_vip, potion_speed, pet_slots) |
| `UIApi.CodeSubmitted` | the text the player typed |
| `UIApi.RewardClaimed` | day number 1-7 |
| `UIApi.SettingChanged` | setting name (Music, Sfx, Shake), isOn boolean |

## 3. Examples
Open the shop with a key and show a toast:
```lua
local UserInputService = game:GetService("UserInputService")
UserInputService.InputBegan:Connect(function(input, processed)
	if processed then return end
	if input.KeyCode == Enum.KeyCode.B then UIApi.Toggle("ShopWindow") end
end)
UIApi.Notify("Welcome back!", "info")
```

Drive the HUD from leaderstats:
```lua
local stats = Players.LocalPlayer:WaitForChild("leaderstats")
local coins = stats:WaitForChild("Coins")
UIApi.SetCurrency("Coins", coins.Value)
coins:GetPropertyChangedSignal("Value"):Connect(function() UIApi.SetCurrency("Coins", coins.Value) end)
```

Change the theme:
```lua
UIApi.SetTheme("Ocean")
```

## 4. Hook a Shop buy button to your own MarketplaceService code
The starter fires an event only. It never calls MarketplaceService itself, and nothing in this kit processes purchases. Pattern: the client sends the product key to your server, the server maps it to your own developer product ID and prompts the purchase, and the server grants the reward in ProcessReceipt.

1. Delete the **DEMO BEHAVIOUR** block at the bottom of UIController. It does more than show a demo toast: it also sets the starting HUD numbers (Coins 12,500, Gems 350, Rebirths 4), shows a demo notification for every buy button, and handles the sample code WELCOME (it shows a reward toast and sets Gems to 600). Delete it before you connect your own game.
2. Create a RemoteEvent in ReplicatedStorage named `BuyProduct`.
3. Client LocalScript:
```lua
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local BuyProduct = ReplicatedStorage:WaitForChild("BuyProduct")
UIApi.BuyRequested.Event:Connect(function(productKey)
	BuyProduct:FireServer(productKey)
end)
```
4. Server Script (ServerScriptService), with your own IDs:
```lua
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local MarketplaceService = game:GetService("MarketplaceService")
local BuyProduct = ReplicatedStorage:WaitForChild("BuyProduct")

local PRODUCTS = {            -- your developer product IDs (create them in the Creator Dashboard)
	gems_500 = 0,             -- replace 0 with your ID
	coins_10k = 0,
}

BuyProduct.OnServerEvent:Connect(function(player, productKey)
	local productId = PRODUCTS[productKey]
	if productId and productId ~= 0 then
		MarketplaceService:PromptProductPurchase(player, productId)
	end
end)

MarketplaceService.ProcessReceipt = function(receipt)
	-- grant the item to the player here, save it (DataStore), then confirm.
	-- Make this safe to run twice for the same receipt.
	return Enum.ProductPurchaseDecision.PurchaseGranted
end
```
5. After the server grants the reward, update the HUD from a server-confirmed value (for example the leaderstats example above) rather than from the button click.

Never trust the client to grant items. The buy buttons only tell you which product the player clicked.

## 5. Redeem codes
```lua
UIApi.CodeSubmitted.Event:Connect(function(code)
	-- send `code` to your server with a RemoteFunction, validate there, then:
	UIApi.Notify("Code redeemed!", "reward")
end)
```

## 6. Common questions
- *Can I use my own icons?* Yes. Replace the lettered circles with ImageLabels.
- *Can I add windows?* Yes. Copy CodesWindow; see Customise in HOW-TO-USE-NATIVE-STARTER-v3.md.
- *Does it work on phones?* It uses UIScale (see the clamp in UIController) but has not been device-tested yet.
