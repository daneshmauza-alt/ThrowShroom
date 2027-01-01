# Day 2 — Rabbit targeting

## Scope

Continue the local prototype. No publishing, purchases, persistence, or Git commit.

## Local asset tooling

User reports Blender updated to **4.5.18 LTS**. Verify executable path and version
before the next asset build; no Blender asset generation was needed in this slice.

## Changes

- Landing within 3 studs of the rabbit counts as a hit; empty Meadow does not.
- Mutate the existing rabbit instead of spawning a duplicate at the landing point.
- Resolve target availability after flight. A rabbit can only be collected once before respawn.
- Respawn the wild rabbit after 2 seconds. Misses still refund the mushroom.
- Isolate each VFX call so cosmetic errors cannot prevent rewards or leave the player busy.
- Prevent repeated harvest effects while the bag already contains a mushroom.
- Match touch release to the finger that started charging.
- Keep existing file names and Rojo paths for compatibility.

## Checks

`lune run test.luau` covers original throw rules, rabbit center, exact hit boundary,
outside boundary, diagonal miss, empty Meadow, forward reach, backward miss, and
compilation of all four shipping Luau files.

Studio was not connected at session start. Runtime targeting, simultaneous players,
touch hardware, VFX timing, and mobile performance remain UNTESTED.

Collection remains session-only. DayOne.rbxlx is preserved; DayTwo.rbxlx is the new local build.
