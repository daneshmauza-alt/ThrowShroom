# Day 4 animal FBX export instructions

## Interface

In Blender's Python:

```python
import sys
sys.path.insert(0, r"D:\RobloxProjects\ThrowShroom\assets\day4\scripts")
import animal_rig
```

Animal worker builds meshes and sets each mesh's `obj["bone"]` to one of:
`Body`, `Head`, `Tail`, `LegFL`, `LegFR`, `LegBL`, `LegBR`, `WingL`, `WingR`.
Then:

```python
import json
rig = animal_rig.rig_animal(meshes, family)  # family: bird dragon hopper quadruped
clips = json.loads(rig["Clips"])
spec = json.loads(rig["ActionSpec"])
```

`rig` is a real `bpy.types.Object` with an `ARMATURE` datablock. Every mesh
is parented to it and has an Armature modifier plus a single rigid vertex group.
The module derives pivots from world-space bounds, not hard-coded proportions.
Only tagged bones are created. A hopper must have `LegBL` and `LegBR`; the
quadruped walk should not be used as its locomotion clip. Use the `recommended`
flag in the action spec.

All seven actions are real Actions. Frame ranges above are the export ranges.
Looping clips duplicate their start pose at the frame after their end range.
Do not include that duplicate in FBX.

Save a `.blend` source before FBX export. Export one action per FBX. Do not
upload or open Studio from this pipeline.

## Exact export snippet

```python
import bpy
from pathlib import Path

out = Path(r"D:\RobloxProjects\ThrowShroom\assets\day4\animations\exports")
for clip, action_name in clips.items():
    action = bpy.data.actions[action_name]
    rig.animation_data.action = action
    bpy.context.scene.frame_start = int(action.frame_start)
    bpy.context.scene.frame_end = int(action.frame_end)
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    for obj in rig.children:
        if obj.type == "MESH":
            obj.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.context.scene.render.fps = 24
    target = out / rig.name / f"{rig.name}_{clip}.fbx"
    target.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.fbx(
        filepath=str(target),
        use_selection=True,
        object_types={"ARMATURE", "MESH"},
        axis_forward="-Z",
        axis_up="Y",
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_NONE",
        use_armature_deform_only=True,
        add_leaf_bones=False,
        armature_nodetype="NULL",
        bake_anim=True,
        bake_anim_use_all_actions=False,
        bake_anim_use_nla_strips=False,
        bake_anim_use_all_bones=True,
        bake_anim_force_startend_keying=True,
        bake_anim_step=1.0,
        bake_anim_simplify_factor=0.0,
    )
```

These settings bake quaternion rotations and any keyed location/scale at every
frame, with no interpolation simplification or extra end bones. They are valid
for Blender 4.5.18 LTS. CPU only; no rendering is required.

## Required QA before handing a family onward

1. `verify_rig(rig, meshes, family)` must return `ok=True` for every check.
2. Every clip must have at least two distinct keyed frames and change pose.
3. Rest geometry with the action disabled must have maximum error < 1e-6.
4. Re-import every exported FBX in a fresh Blender process; ensure an armature
   and non-empty animation curves exist. This is not the same as an exit code 0.
5. No Studio, Roblox import, or live-animation claim has been made here.

The machine-readable contract is `manifest.json` in this directory.
