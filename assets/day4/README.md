# ThrowShroom Day 4 — Integration Guide

Independent-QA deliverables (worker 5). This file documents integration steps and the
limits of the delivery. Nothing here is a runtime claim.

## What you have

- **30 animal species x 2 variants (Wild/Briar) = 60 appearances**, each with a
  Blender source, an FBX export, and a PNG preview. Full rig evidence in
  `assets/day4/animals/rig-audit.json` (60 armatures, 420 actions, 2030/2030
  rigid-weighted meshes).
- **A part-based recipe** `assets/day4/AnimalParts.json` (30 species, schema-checked:
  positive 3-vector sizes, 3-vector position/rotation, colors in [0,1], shapes in
  Block/Ball/Cylinder, every appearance has a `Body` part for the rig contract).
- **76 environment props** across 13 categories (incl. 6 `terrain` = tiles), each
  with .blend + .fbx.
- **28 template animation FBX** (4 rig families x 7 actions), all reimported with
  motion (`qa/qa_reimport.json`).
- **Rojo world** `assets/day4/World.model.json` plus a byte-identical compatibility
  copy at repo root `World.model.json`.

## Critical distinction: primitive stand-ins vs Blender exports

The Rojo world currently in use contains **only primitive `Part` geometry** (297 Parts
+ 1 SpawnLocation, **0 MeshParts**). The Blender meshes are **not** imported into the
live map — there are no MeshId references. Two parallel paths therefore exist:

1. **Primitive/Part path (current, Roblox-native).** Build props and animals from
   `AnimalParts.json` and `World.model.json` using native `Part` instances
   (Block/Ball/Cylinder). No FBX import needed; this is what runs today.
2. **Blender mesh path (not yet wired).** Import the FBX files below to get the real
   sculpted meshes. Until you do, the live map shows placeholder stand-ins, and no
   rig plays in Roblox.

## Integration steps

### A. Map (primitives, ready now)
1. Use Rojo to sync the project; `World.model.json` (root compat or `assets/day4/`)
   provides the stand-in world under `Workspace`.
2. No root `default.project.json` changes were made by QA. Wire `World` into your
   project file yourself if not already referenced.

### B. Animals from recipe (native Parts)
1. Read `assets/day4/AnimalParts.json`. For each species/variant, create a `Model`
   and one `Part` per entry: map `shape` to `Enum.PartType`, apply `size` as
   `Part.Size`, `position`+`rotation` as CFrame, `color` (linear floats, convert if
   your pipeline expects sRGB) as `Part.Color`.
2. The part named `Body` is the rig anchor — keep its name.

### C. Animals from Blender FBX (rigged meshes — NOT yet tested in Studio)
1. Import `assets/day4/exports/animals/<Species>_<Variant>.fbx` via Studio Asset
   Manager → Import 3D. 60 files.
2. These carry 1 armature + 7 actions each, rigid-weighted. Verify in the Animation
   Editor; **this import has not been performed by QA** and success is unproven.
3. Action clips: Idle, Walk, Hop, Happy, Hit, BriarTransformation,
   CollectionCelebration (24 fps).

### D. Template animations
- `assets/day4/animations/qa/<family>/<family>_<Action>.fbx` (28 files). These
  roundtripped in Blender with motion. Same Studio import caveat applies.

### E. Environment FBX (optional, replaces stand-ins)
- `exports/map/<category>/<name>.fbx` (76 files). Import to replace the primitive
  stand-ins with real meshes. None imported into the live world yet.

## Validation

```bash
python assets/day4/scripts/validate_delivery.py            # full gate -> validation_inventory.json
python assets/day4/scripts/validate_delivery.py --self-test # must reject missing species + malformed dims
```

Exit code 0 = no FAIL. Findings are labeled PASS / FAIL / UNVERIFIED / MINOR / INFO.
An UNVERIFIED item is explicitly **not** a pass — see `validation_inventory.json`.

## Known limits / do-not-overclaim

- **Studio import untested** for real animal and env FBX; only 4 templates roundtripped.
- **Live map = primitive stand-ins**, 0 MeshParts. Blender meshes not wired in.
- **No performance claims** — no runtime playtest was performed.
- **flower_02** exceeds the small-foliage triangle guideline (3108 vs 700);
  simplification pending re-audit.
- **Backup** `backups/gameplay/20261223-213056/` is a rollback point; it diverged from
  current root on 10 gameplay/project files (including `default.project.json`). It is
  not a copy of current state.
- **Recipe fidelity:** dragon membranes become Block envelopes; shared anatomy across
  species; occasional low contrast (per animal worker).
- `Rabbit_Wild` audit shows `rerigged=false` (pre-existing armature accepted on counts).
