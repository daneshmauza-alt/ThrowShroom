# Simulator UI Kit LITE (free sample) for Roblox Studio
by Clermont Pixel Co.  |  Not affiliated with Roblox Corporation.

28 UI elements + 10 icons, in a glossy cartoon simulator style. Every file is a transparent PNG (1x and 2x) plus an editable SVG.

## What's inside

- Buttons: 7
- Close / back / plus buttons: 4
- Panels, headers and item slots: 5
- Currency and stat bars: 2
- Toggles and checkboxes: 2
- Progress bars: 2
- Notification toasts: 1
- Rarity tags: 3
- Pet and egg cards: 1
- HUD side buttons: 1
- Icons: 10 (PNG 512 / 256 / 128 px + SVG)

## Folders

- `UI/PNG@1x/<category>/`  base size (e.g. wide button 320x128, panel 512x512)
- `UI/PNG@2x/<category>/`  double size, sharper on phones and big screens (recommended, use SliceScale 0.5)
- `UI/SVG/<category>/`     editable vectors (Figma, Illustrator, Inkscape, Affinity)
- `Icons/PNG-512`, `PNG-256`, `PNG-128`, `Icons/SVG`
- `slice-margins.csv` / `slice-margins.json`  SliceCenter values for every 9-slice file

Button states: every coloured button comes as `_normal`, `_hover` and `_pressed` (same canvas size, so nothing jumps), plus grey `_disabled` versions.
Colours: green, blue, red, yellow, orange, purple, pink.

## Import into Roblox Studio

1. Open your place in Studio, then **Window > Asset Manager** (also on the Home tab).
2. Click **Import** (Bulk Import takes up to 50 files at a time) and pick the PNGs you need. Roblox reviews new images; they usually show up within a few minutes.
3. Right-click an image in Asset Manager > **Copy ID to Clipboard**.
4. In StarterGui, add a ScreenGui, then an **ImageLabel** (static art) or **ImageButton** (clickable).
5. Set `BackgroundTransparency = 1` and paste the ID into `Image` (`rbxassetid://1234567890`).

Roblox shrinks uploads larger than 1024x1024. Every file in this kit is 1024 px or smaller, so nothing gets blurred.

### Buttons with hover and pressed states

Use an ImageButton: set `Image` to the `_normal` file, `HoverImage` to `_hover` and `PressedImage` to `_pressed`. Set `AutoButtonColor = false` so Roblox doesn't tint the art.

### 9-slice (stretch panels and buttons to any size without squashing the corners)

1. Set `ScaleType = Slice`.
2. Set `SliceCenter` to the value for that file from `slice-margins.csv`.
3. If you use the **@2x** file, use the 2x SliceCenter value and set `SliceScale = 0.5`, so the borders keep the same thickness as the 1x file.

Common values (1x / 2x):

| File | Size (1x) | SliceCenter 1x | SliceCenter 2x (SliceScale 0.5) |
|---|---|---|---|
| `button_wide_*` | 320x128 | Rect.new(54, 58, 266, 62) | Rect.new(108, 116, 532, 124) |
| `button_square_*` | 128x128 | Rect.new(42, 60, 86, 72) | Rect.new(84, 120, 172, 144) |
| `panel_*` | 512x512 | Rect.new(72, 72, 440, 432) | Rect.new(144, 144, 880, 864) |
| `header_*` | 400x112 | Rect.new(50, 42, 350, 50) | Rect.new(100, 84, 700, 100) |
| `slot` | 128x128 | Rect.new(34, 34, 94, 94) | Rect.new(68, 68, 188, 188) |
| `slot_selected` | 128x128 | Rect.new(34, 34, 94, 94) | Rect.new(68, 68, 188, 188) |
| `statbar_blank` | 320x96 | Rect.new(42, 43, 278, 47) | Rect.new(84, 86, 556, 94) |
| `progress_track` | 400x64 | Rect.new(32, 29, 368, 35) | Rect.new(64, 58, 736, 70) |
| `progress_fill_*` | 400x64 | Rect.new(32, 29, 368, 35) | Rect.new(64, 58, 736, 70) |
| `toast_*` | 480x112 | Rect.new(124, 40, 440, 64) | Rect.new(248, 80, 880, 128) |

Toasts with a baked-in icon should be stretched in width only (keep the height). For taller toasts, use the `_blank` version and put the icon in its own ImageLabel.
Files without a SliceCenter (round buttons, cards, tags with text, HUD buttons, icons) should keep their shape: set `ScaleType = Fit` or add a `UIAspectRatioConstraint`.

### Text

Most blank pieces are made for your own TextLabels on top. Roblox has matching built-in fonts: **Luckiest Guy** (headings, numbers) and **Fredoka One** (body). Add a `UIStroke` (Thickness 2-3, colour #1B1030) for the outlined cartoon look.

### Layout tips

- Put each window in a Frame with `AnchorPoint = 0.5, 0.5` and `Position = {0.5,0},{0.5,0}` and add a `UIAspectRatioConstraint` so it scales on phones.
- Item grids: a ScrollingFrame + UIGridLayout with `slot_normal` cells; swap to `slot_selected` when picked.
- Progress bars: put the `progress_fill_*` ImageLabel inside the `progress_track` and tween its Size X scale from 0 to 1 (both are 9-slice).

## Native Starter v3.2 (Sunny) - no image uploads needed

`Roblox-Studio/Native-Starter/SimulatorUI-Native-Starter-v3.2-Sunny.rbxm` is a ready-made ScreenGui built from real Roblox objects and Luau: a HUD plus Shop, Daily Rewards, Settings and Codes windows. It is **v3.2 Sunny (live-tested in Roblox Studio, zero script errors)**.

1. In Roblox Studio, right-click **StarterGui** in the Explorer > **Insert from File...**
2. Pick `SimulatorUI-Native-Starter-v3.2-Sunny.rbxm`.
3. Press **Play (F5)**.

See `START-HERE-v3.md`, `Roblox-Studio/Native-Starter/HOW-TO-USE-NATIVE-STARTER-v3.md` and `INTEGRATION.md` for setup and how to connect your own game code. The PNG/SVG art kit above is separate and does need image uploads.

## License (short version)

Use it in any number of your own games, commercial ones included. Don't resell or re-share the files, and don't upload them as Creator Store/Toolbox assets. Full text in LICENSE.txt.

Questions or a missing piece? Reply to your purchase email.

**Want the rest?** The full Simulator UI Kit has 168 UI elements, 70 icons (238 assets), 6 complete screens (Shop, Inventory, Settings, Rebirth, Codes, Daily Reward) and the Native Starter v3.2 in all 5 colour themes (Sunny, Candy, Ocean, Lava, Frost).

## Get the full kit

- itch.io: https://clermontshop.itch.io/roblox-simulator-ui-kit
- Gumroad: https://clermontshop.gumroad.com/l/roblox-simulator-ui-kit
- Payhip: https://payhip.com/b/rg8nu

If this helped your game, a quick rating on itch/Gumroad helps a ton.

Thanks for trying the free sample!
