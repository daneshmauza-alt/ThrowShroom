# Native Starter v3.2 (Sunny) - setup guide
by Clermont Pixel Co.  |  Not affiliated with Roblox Corporation.

> Status: **v3.2 Sunny, live-tested in Roblox Studio (zero script errors or warnings).** Phones and tablets have not been device-tested; check Studio's device emulator before release. Please report anything that misbehaves.

The Native Starter is a ScreenGui made of real Roblox objects (Frames, TextButtons, UICorner, UIStroke, UIGradient, UIScale) plus Luau scripts. Its own elements are built from objects, so the starter itself needs no image uploads (the PNG/SVG art kit in this download is separate and does need to be uploaded). It contains a HUD and four interactive windows (Shop, Daily Rewards, Settings, Codes). It is the interface only: it does not include purchase processing, data saving or a game economy.

## Install
1. Open your place in Roblox Studio.
2. In the Explorer, right-click **StarterGui** > **Insert from File...**
3. Choose the theme file from this folder: SimulatorUI-Native-Starter-v3.2-Sunny.rbxm (the LITE includes the Sunny theme only; the paid kit adds Candy, Ocean, Lava and Frost, all v3.2).
4. Run a playtest and check the Output window. If you see errors, tell us.

## What is inside
| Name | What it is |
|---|---|
| Root/HUD | Currency bars (Coins, Gems, Rebirths) and 4 side buttons |
| Root/ShopWindow | 6 sample shop cards in a scrolling grid, each with a button that fires a BuyRequested event (no purchase code included) |
| Root/DailyWindow | 7-day reward calendar (sample states) |
| Root/SettingsWindow | Music / Sound Effects / Screen Shake toggles and a theme button |
| Root/CodesWindow | Code text box and Redeem button (sample code: WELCOME) |
| Root/Toasts | Notification holder |
| Theme, UIApi (ModuleScripts), UIController (LocalScript) | Colour palettes, the API, and the wiring |

Read **INTEGRATION.md** for API examples and how to connect your own game code, including a Shop buy button to your own MarketplaceService code.

## Customise
- **Add a shop card:** duplicate Item1 inside ShopWindow/Body/Items, rename it, set the Product attribute on its BuyButton.
- **Colours:** edit a palette in Theme, or give any object a Role attribute (Primary, Secondary, Danger, Accent, Panel, Header, Card, Track).
- **Icons:** replace the lettered circles with ImageLabels. The PNG art kit in this download is designed to match, but the native elements use a flatter look than the PNG art.
- **Another window:** copy CodesWindow (it needs a Window attribute of 1, a Body frame, and a UIScale named Pop inside Body), then call UIApi.Open("YourWindow").
- **Screen sizes:** the starter uses UIScale (1280x720 design size, clamped 0.55x to 1.3x). It has not been device-tested; use Studio's device emulator and adjust the clamp in UIController.

## Troubleshooting
- Nothing appears: confirm the ScreenGui sits directly in StarterGui and ResetOnSpawn is false (the default here).
- Buttons do not respond: look for red errors in Output, and do not rename Root, Theme, UIApi or UIController.
- Fonts differ: change FontFace on the text objects.


v3.1 (Dec 15, 2026): fixes theme switching, top-bar overlap and number formatting.

v3.2 (Dec 17, 2026): layout fixes from the live Roblox Studio playtest of v3.1. The Coins, Gems and Rebirths pills are one horizontal row at the top centre; the SHOP / DAILY / CODES / MORE buttons are a rail at the bottom-left; the four windows are more compact and fitted to the safe area; toasts sit at the bottom centre. Live-tested in Roblox Studio with zero script errors or warnings. No API names changed.
