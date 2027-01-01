# Day 4 rig QA — actual executed results

Blender `D:\ai-labs\blender.exe`, version 4.5.18 LTS, background, CPU only.
Every Blender invocation acquired Windows named mutex
`Global\ThrowShroomDay4Blender` via PowerShell `System.Threading.Mutex`.

Commands (run from project root, inside the mutex):

```powershell
& 'D:\ai-labs\blender.exe' -b --factory-startup --python assets\day4\qa\qa_animal_rig.py -- build
& 'D:\ai-labs\blender.exe' -b --factory-startup --python assets\day4\qa\qa_animal_rig.py -- reimport
```

## build stage — `QA_BUILD_OK` (exit 0)

Four synthetic families were built from tagged box meshes
(`obj["bone"]` set), rigged with `rig_animal(meshes, family)`, and checked by
`verify_rig`. Source `.blend` files: `assets/day4/qa/source/<family>.blend`.

| family | bones created | rigid weights | rest geometry max deviation |
|---|---|---|---|
| quadruped | Body Head Tail LegFL LegFR LegBL LegBR | pass | 1.33e-07 |
| hopper | Body Head Tail LegFL LegFR LegBL LegBR | pass | 1.69e-07 |
| bird | Body Head Tail LegFL LegFR WingL WingR | pass | 1.69e-07 |
| dragon | Body Head Tail LegFL LegFR LegBL LegBR WingL WingR | pass | 2.38e-07 |

All seven actions (Idle Walk Hop Happy Hit BriarTransformation
CollectionCelebration) passed per-action verification on every family: bone
fcurves exist, >= 2 distinct keyed frames, no CONSTANT keys, measured bone
direction changes between first and mid frame. 28/28 family-action checks pass.
Per-action details: `qa_build.json`.

Bones are only created for tags present (bird has no rear legs and still works).
Rest-geometry check disables the action AND resets pose channels before
comparing evaluated vs source vertices (tolerance 1e-6).

## reimport stage — `QA_REIMPORT_OK` (exit 0)

28 FBX files exported with the settings in
`assets/day4/animations/EXPORT-INSTRUCTIONS.md`, then each re-imported in a
fresh factory-empty Blender scene. Every file: exactly 1 armature, meshes
present, non-empty fcurves, and measured pose-matrix motion between the first
and mid frame of the imported action. 28/28 pass. Details: `qa_reimport.json`.

## Defects found and fixed during this QA

1. Body bone head == tail due to a sign error; Blender silently deletes
   zero-length bones on leaving edit mode. Fixed head/tail direction and added
   a zero-length guard in `add()`.
2. Verification initially filtered `bones["..."]` instead of the real
   `pose.bones["..."]` data paths — check bug, fixed.
3. Rest-geometry check must reset pose channels; `action = None` alone leaves
   the last authored pose applied. Fixed with `_reset_pose`.
4. `Scene.frame_set` requires int frames; `action.frame_start` is float.
5. Re-imported FBX actions report `frame_start == 0`; the real range is in
   `action.frame_range`. QA uses `frame_range`.

## Not tested

- Real worker meshes (QA used synthetic boxes with correct tags).
- Roblox Studio import, bone/Motor6D conversion, playback in game, rendering.
  No Studio session, upload, or gameplay file was touched.
- Visual quality of the clips is numerically verified for motion only; no
  rendered contact sheet was produced.
