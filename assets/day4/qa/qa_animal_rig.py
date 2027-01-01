"""Day4 rig QA. Run inside Blender 4.5 (CPU, background).

  blender -b --factory-startup --python qa_animal_rig.py -- build
  blender -b --factory-startup --python qa_animal_rig.py -- reimport

build: synthesize 4 families from tagged boxes, rig, verify, save .blend,
       export all 7 actions as FBX, write qa_build.json.
reimport: fresh process, import every exported FBX, verify armature +
       non-empty animation curves + motion, write qa_reimport.json.
Both stages exit non-zero on any failed check.
"""

import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(r"D:\RobloxProjects\ThrowShroom\assets\day4")
sys.path.insert(0, str(ROOT / "scripts"))
import animal_rig  # noqa: E402

OUT = ROOT / "animations" / "qa"
QA = ROOT / "qa"

# family -> [(tag, center(x,y,z), half(x,y,z))]  front = -Y, up = Z
PARTS = {
    "quadruped": [
        ("Body", (0, 0, 1.0), (0.5, 0.9, 0.4)),
        ("Head", (0, -1.1, 1.45), (0.3, 0.35, 0.3)),
        ("Tail", (0, 1.1, 1.1), (0.1, 0.5, 0.1)),
        ("LegFL", (-0.35, -0.55, 0.4), (0.12, 0.12, 0.4)),
        ("LegFR", (0.35, -0.55, 0.4), (0.12, 0.12, 0.4)),
        ("LegBL", (-0.35, 0.55, 0.4), (0.12, 0.12, 0.4)),
        ("LegBR", (0.35, 0.55, 0.4), (0.12, 0.12, 0.4)),
    ],
    "hopper": [
        ("Body", (0, 0, 0.9), (0.4, 0.55, 0.5)),
        ("Head", (0, -0.45, 1.55), (0.3, 0.3, 0.3)),
        ("Tail", (0, 0.7, 0.75), (0.15, 0.2, 0.15)),
        ("LegFL", (-0.2, -0.35, 0.45), (0.08, 0.08, 0.2)),
        ("LegFR", (0.2, -0.35, 0.45), (0.08, 0.08, 0.2)),
        ("LegBL", (-0.3, 0.2, 0.35), (0.16, 0.3, 0.35)),
        ("LegBR", (0.3, 0.2, 0.35), (0.16, 0.3, 0.35)),
    ],
    "bird": [
        ("Body", (0, 0, 1.0), (0.35, 0.5, 0.4)),
        ("Head", (0, -0.55, 1.5), (0.22, 0.25, 0.22)),
        ("Tail", (0, 0.7, 1.1), (0.2, 0.4, 0.05)),
        ("WingL", (-0.7, 0, 1.05), (0.45, 0.35, 0.05)),
        ("WingR", (0.7, 0, 1.05), (0.45, 0.35, 0.05)),
        ("LegFL", (-0.12, 0, 0.3), (0.05, 0.05, 0.3)),
        ("LegFR", (0.12, 0, 0.3), (0.05, 0.05, 0.3)),
    ],
    "dragon": [
        ("Body", (0, 0, 1.1), (0.55, 0.9, 0.5)),
        ("Head", (0, -1.2, 1.7), (0.35, 0.45, 0.3)),
        ("Tail", (0, 1.4, 1.0), (0.15, 0.8, 0.15)),
        ("WingL", (-1.0, 0.2, 1.6), (0.6, 0.5, 0.06)),
        ("WingR", (1.0, 0.2, 1.6), (0.6, 0.5, 0.06)),
        ("LegFL", (-0.4, -0.5, 0.4), (0.14, 0.14, 0.4)),
        ("LegFR", (0.4, -0.5, 0.4), (0.14, 0.14, 0.4)),
        ("LegBL", (-0.4, 0.6, 0.4), (0.14, 0.14, 0.4)),
        ("LegBR", (0.4, 0.6, 0.4), (0.14, 0.14, 0.4)),
    ],
}


def _box(name, center, half):
    bpy.ops.mesh.primitive_cube_add(size=2, location=center)
    obj = bpy.context.object
    obj.name = name
    obj.scale = half
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return obj


def build():
    report = {"blender": bpy.app.version_string, "families": {}, "exports": []}
    ok_all = True
    for family, parts in PARTS.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        meshes = []
        for tag, center, half in parts:
            obj = _box(family + "_" + tag, center, half)
            obj["bone"] = tag
            meshes.append(obj)
        bpy.context.scene.render.fps = animal_rig.FPS
        rig = animal_rig.rig_animal(meshes, family)
        results = animal_rig.verify_rig(rig, meshes, family)
        fam_ok = all(ok for _n, ok, _d in results)
        ok_all = ok_all and fam_ok
        report["families"][family] = {
            "ok": fam_ok,
            "bones": sorted(b.name for b in rig.data.bones),
            "checks": [{"check": n, "ok": ok, "detail": d} for n, ok, d in results],
            "spec": json.loads(rig["ActionSpec"]),
        }
        # save source before exports (fake users keep all actions)
        (QA / "source").mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(QA / "source" / (family + ".blend")))
        clips = json.loads(rig["Clips"])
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
            target = OUT / family / (family + "_" + clip + ".fbx")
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
            report["exports"].append(str(target))
    (QA / "qa_build.json").write_text(json.dumps(report, indent=2))
    print("QA_BUILD_OK" if ok_all else "QA_BUILD_FAILED")
    if not ok_all:
        sys.exit(1)


def _imported_motion(arm, actions):
    """Return True if any action moves a bone between its first and mid frame."""
    for action in actions:
        if arm.animation_data is None:
            arm.animation_data_create()
        try:
            arm.animation_data.action = action
        except Exception:
            continue
        start = int(action.frame_range[0])
        end = int(action.frame_range[1])
        if end <= start:
            continue
        bpy.context.scene.frame_set(start)
        a = {pb.name: pb.matrix.copy() for pb in arm.pose.bones}
        bpy.context.scene.frame_set((start + end) // 2)
        for name, mat in a.items():
            diff = max(abs(mat[i][j] - arm.pose.bones[name].matrix[i][j])
                       for i in range(4) for j in range(4))
            if diff > 1e-4:
                return True
    return False


def reimport():
    report = {"blender": bpy.app.version_string, "files": []}
    ok_all = True
    for path in sorted(OUT.glob("*/*.fbx")):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        item = {"file": str(path), "ok": False}
        try:
            bpy.ops.import_scene.fbx(filepath=str(path))
            arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
            meshes = [o for o in bpy.data.objects if o.type == "MESH"]
            actions = list(bpy.data.actions)
            curves = sum(len(animal_rig._fcurves(a)) for a in actions)
            motion = bool(arms) and _imported_motion(arms[0], actions)
            item.update({
                "armatures": len(arms), "meshes": len(meshes),
                "actions": [a.name for a in actions], "fcurves": curves,
                "motion": motion,
            })
            item["ok"] = len(arms) == 1 and len(meshes) > 0 and curves > 0 and motion
        except Exception as exc:  # report exact error, fail file
            item["error"] = repr(exc)
        ok_all = ok_all and item["ok"]
        report["files"].append(item)
    (QA / "qa_reimport.json").write_text(json.dumps(report, indent=2))
    print("QA_REIMPORT_OK" if ok_all else "QA_REIMPORT_FAILED")
    if not ok_all:
        sys.exit(1)


if __name__ == "__main__":
    mode = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "build"
    if mode == "build":
        build()
    else:
        reimport()
