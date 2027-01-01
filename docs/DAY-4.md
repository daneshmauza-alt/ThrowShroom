# Day 4 — Multi-species habitats

## Implemented

- `AnimalConfig.luau` defines all 30 PascalCase species, six stations, five spawn offsets per station, a 30-animal cap and nearest-pad/garden helpers.
- Rabbit remains saved as `Collection.BriarRabbit`; every other species uses its canonical PascalCase name. Schema version, store names, legacy `{KelinciBriar=N}` migration, leases and save flow remain unchanged.
- Existing profiles gain missing species counters as zero. Unknown future counters remain preserved. Unknown species cannot receive grants.
- Origin starter remains at pad Z=2 and meadow Z=-16. Added pads are `(44,-145)`, `(-44,-345)`, `(44,-545)`, `(-44,-745)`, `(44,-945)`. Targets are 18 studs north; gardens use offset `(-7,+7)`.
- Each player harvests and throws through the nearest station. The server checks prompt identity, range, pad bounds, bag state, charge, profile safety and target generation.
- One bag, server charge, 3-stud hit radius, miss refund, atomic reward, isolated VFX and 2-second respawn remain in `ThrowRules.luau`/`DayOne.server.luau`.
- `AnimalWorld.luau` builds static anchored server models. `AnimalRecipes.luau` is generated from the real `assets/day4/AnimalParts.json`: 30 species with Wild and Briar variants, 2030 part records. No asset IDs were invented.
- `AnimalMotion.client.luau` applies cosmetic bob/sway at 8 Hz within 90 studs. Server bodies remain static. Descendant-added tracking handles streamed models without waiting for a single origin model.
- Collection Rabbit viewport accepts the new streamed Rabbit models. A mobile-sized scrolling two-column list exposes all 30 authoritative `Collection_<Species>` counters; `KelinciBriar` remains compatible.
- Rojo enables Workspace streaming with minimum radius 128 and target radius 256. No runtime StreamingEnabled setter exists.

`GenerateAnimalRecipes.py` validates and deterministically converts the recipe JSON. `AnimalRecipes.luau` and its Rojo mapping are required only after generation. If the optional module is absent in another checkout, `AnimalWorld` uses a clearly marked primitive fallback and logs a warning.

The canonical map source is `assets/day4/World.model.json` (298 anchored parts, no scripts; root compatibility copy is identical). `GenerateWorldModel.py` deterministically converts its `$className` keys to `World.rojo.json`, which Rojo maps; rerun it after each map update. The map owns ground, spawn and the origin pad; duplicate Rojo ground/spawn/pad nodes were removed. Runtime gardens, meadows, mushrooms and habitat pads remain functional gameplay geometry. Map assets are primitive visual stand-ins, not final Blender imports. 

## Verification

Executed after real recipe integration:

- `lune run test.luau`: PASS; original Day 1/2 checks, all 13 shipping Luau files compiled, 30 species/recipes/layout/cap/reach checks, 17 persistence tests, integration and UI bounds.
- Rojo 7.6.1 build: PASS.
- StyLua 0.20.0 check on changed/new Luau: PASS.
- Selene shipping-file gate: PASS after scoped Lune-require suppression in `ProfileData.luau`.
- Full `selene .` remains failing on Lune-style test requires/assertions, the pre-existing unused `SporeVFX.FADE`, and backup Lua files. Baseline before edits already had 61 errors and 2 warnings.

Backups: `assets/day4/backups/gameplay/20261223-213056/`.

## Unverified runtime

No Studio, playtest, DataStore round trip, upload or publish was run. Actual model appearance, 2030-part frame cost, touch input, multi-client target races, streaming transitions, collection viewport rendering and save/rejoin behavior still require Studio/published-test verification. The rig worker reports 60 audited Blend armatures, 420 actions, 2030 weighted parts and 28 FBX template round trips. Runtime skeletal playback remains unverified; client bob/sway is independent cosmetic motion only.
