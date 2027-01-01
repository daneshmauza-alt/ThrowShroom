# Day 4 map QA: PASS

- Blender: 4.5.18 LTS; Cycles CPU only.
- Ground bounds: X -160..160, Z -1055..145; top Y 1; size 320 x 1200 studs.
- Origin pad X/Z: 0, 2. Rabbit target X/Z: 0, -16. Spawn XYZ: 0, 1.5, 16.
- Modular assets: 76 BLEND + 76 FBX; all closed meshes.
- Foliage budget: PASS. Trees 164-620 (max 1800); bushes 524-542, flowers 148-444, mushrooms 152-456 (100-700).
- `flower_02`: 3108 to 444 triangles; `bush_02`: 1088 to 542; `mushroom_02`: 2112 to 456.
- Master reopened: all 34 foliage collections match manifest; 110 instances; zero missing collections, external libraries or boundary edges.
- FBX imports passed: tree_02 620, bush_02 542, flower_02 444, mushroom_02 456 triangles.
- Evidence: `assets/day4/map/foliage_budget_verification.json`; pre-budget backup: `assets/day4/map/_backup_pre_foliage_budget`.
- Static world: 298 anchored parts; 0 scripts; 0 unanchored parts.
- Path connectivity: 5/5 stations connected to central path and side loops.
- Throw lanes: 6 checked; solid-proxy collisions: 0.
- Habitat stations flat at Y 1; pad 18 studs north; garden offset X -7, Z +7.
- Canonical master: `assets/day4/PadangTunas_Master.blend`.
- Canonical Rojo world: `assets/day4/World.model.json`; root `World.model.json` remains a compatibility copy.
- FBX exports: `assets/day4/exports/map`.
- Previews: `assets/day4/previews/map/topdown.png`, `isometric.png`, `village.png`.

Previews were not regenerated after foliage optimization.

Limitations: Foliage PASS covers trees, bushes, flowers and mushrooms only. Roblox Rojo geometry uses editable primitive stand-ins, not generated Blender meshes, because model.json cannot carry MeshId. Blender master and FBX exports contain the generated mesh art. No Studio playtest or upload.
