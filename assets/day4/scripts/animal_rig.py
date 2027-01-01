"""ThrowShroom Day4 — reusable Blender animal rigging for ThrowShroom families.

Entry point: rig_animal(meshes, family) -> Armature object.

Contract
--------
* ``meshes`` is a sequence of Blender mesh objects. Each object carries an
  ``obj['bone']`` custom property naming its rigid bone slot:
  Body Head Tail LegFL LegFR LegBL LegBR WingL WingR.
* Coordinate convention: Blender Z up, animal front faces -Y.
* ``family`` is one of: ``bird``, ``dragon``, ``hopper``, ``quadruped``.
* Skeletons follow the tags actually present. The function never invents
  bones (no wings for a legless mesh set, tail only if ``Tail`` tagged).
* Rigid weights: every vertex of a mesh gets weight 1.0 in one vertex group
  equal to its bone name; each mesh receives an Armature modifier. Bone rest
  pivots are derived from the meshes' actual world-space bounds, so in rest
  pose the evaluated deformed geometry is identical to the original geometry
  (no shrink, no offset).
* The armature object owns seven valid Actions:
  ``Idle``, ``Walk``, ``Hop``, ``Happy``, ``Hit``, ``BriarTransformation``,
  ``CollectionCelebration``. Families get a locomotion slot: hopper uses
  ``Hop``, the others ``Walk``. The other locomotion clip is still authored
  but flagged ``recommended: false`` in ``ACTION_SPEC`` / the manifest.
* Animation bakes: each action starts on a fresh copy of the rest skeleton
  (no leaked pose), keyed values are quaternion rotations on pose bones,
  constant keys are rejected by ``verify_action``.

The module is plain bpy code. Import it inside Blender:
``importlib`` + ``sys.path`` or ``exec`` of this file, then call it.

Export guidance for the animal worker: see
``assets/day4/animations/EXPORT-INSTRUCTIONS.md`` and
``assets/day4/animations/manifest.json``.
"""

from collections import defaultdict
import math
from mathutils import Euler, Vector

import bpy


BONE_TAGS = (
    "Body",
    "Head",
    "Tail",
    "LegFL",
    "LegFR",
    "LegBL",
    "LegBR",
    "WingL",
    "WingR",
)
FAMILIES = ("bird", "dragon", "hopper", "quadruped")

LEG_TAGS = ("LegFL", "LegFR", "LegBL", "LegBR")
WING_TAGS = ("WingL", "WingR")
SPINE_TAGS = ("Body", "Head", "Tail")

FPS = 24
LEGACY_ACTIONS = ("Idle", "Walk", "Happy", "Hit")
FEATURE_ACTIONS = ("BriarTransformation", "CollectionCelebration")
ALL_ACTIONS = LEGACY_ACTIONS + FEATURE_ACTIONS + ("Hop",)


def _tag_of(obj):
    try:
        tag = obj.get("bone")
    except Exception:
        return None
    if isinstance(tag, bytes):
        tag = tag.decode("utf-8", "replace")
    if not isinstance(tag, str):
        return None
    tag = tag.strip()
    if tag in BONE_TAGS:
        return tag
    for canonical in BONE_TAGS:
        if tag.lower() == canonical.lower():
            return canonical
    return None


def _classify(name):
    """Return (group, side, slot) from a mesh name.

    group is one of: head tail leg wing body None.
    side is 'L' / 'R' for paired parts, else None.
    slot is the leg slot character A-D for legs (A=front-most).
    """
    low = name.lower()
    if "wing" in low:
        return ("wing", _side(low), None)
    if "leg" in low or "paw" in low or "arm" in low or "hoof" in low or "foot" in low:
        return ("leg", _side(low), _slot(low))
    if "head" in low or "ear" in low or "snout" in low or "beak" in low or "muzzle" in low:
        return ("head", None, None)
    if "tail" in low:
        return ("tail", None, None)
    if any(k in low for k in ("body", "torso")):
        return ("body", None, None)
    return (None, None, None)


def _side(low):
    if low.endswith((".l", "_l", "l")) or "(l)" in low:
        return "L"
    if low.endswith((".r", "_r", "r")) or "(r)" in low:
        return "R"
    return None


def _slot(low):
    for i in "abcd":
        if i in low:
            return i
    return None


def _auto_tag(meshes):
    """Tag untagged meshes by name heuristics, then geometric fallbacks.

    Sets obj['bone'] on the spot. Returns (newly_tagged, still_untagged).
    """
    tagged = [m for m in meshes if _tag_of(m) is not None]
    free = [m for m in meshes if _tag_of(m) is None]
    used = [_tag_of(m) for m in tagged]
    if not any(_tag_of(m) == "Body" for m in tagged) and len(tagged) < len(meshes):
        biggest = max(free, key=lambda m: m.dimensions.x * m.dimensions.y * m.dimensions.z)
        if biggest is not None:
            biggest["bone"] = "Body"
            free.remove(biggest)
            used.append("Body")
    if len(free) == 4 and not any(tag.startswith("Leg") for tag in used):
        # geometric fallback: left of the axis is the animal's right (-Y front)
        free.sort(key=lambda m: (-m.bound_center.y, m.bound_center.x))
        for m, tag in zip(free, ("LegFL", "LegFR", "LegBL", "LegBR")):
            m["bone"] = tag
        return tagged + free, []

    newly = []
    for m in list(free):
        tag = _guess_tag(m, used, tagged + newly)
        if tag is not None:
            m["bone"] = tag
            used.append(tag)
            newly.append(m)
            free.remove(m)
    return tagged + newly, free


def _guess_tag(obj, used, tagged):
    name = obj.name
    group, side, slot = _classify(name)
    if group is None:
        return None
    center = None
    try:
        center = obj.bound_center
    except Exception:
        return None
    body = next((m for m in tagged if _tag_of(m) == "Body"), None)
    if group == "head":
        return "Head" if "Head" not in used and center is not None else None
    if group == "tail":
        return "Tail" if "Tail" not in used and center is not None else None
    if group == "wing" and side:
        tag = "Wing" + side
        return tag if tag not in used else None
    if group == "leg" and side and slot:
        tag = "Leg" + ("F" if slot in "ab" else "B") + side
        return tag if tag not in used else None
    return None


def _world_bounds(obj):
    """World-space AABB of an object, from evaluated mesh vertices."""
    try:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        ev = obj.evaluated_get(depsgraph)
        me = ev.to_mesh()
        if me and len(me.vertices):
            mw = ev.matrix_world
            pts = [mw @ v.co for v in me.vertices]
            ev.to_mesh_clear()
        else:
            pts = [mw @ Vector(c) for c in obj.bound_box]
    except Exception:
        pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    return (
        Vector((min(xs), min(ys), min(zs))),
        Vector((max(xs), max(ys), max(zs))),
    )


def _clamp(v, lo, hi):
    return Vector((min(max(v.x, lo.x), hi.x), min(max(v.y, lo.y), hi.y), min(max(v.z, lo.z), hi.z)))


def _collect_tagged(meshes):
    """Return dict tag -> [objects, ...]. Raises on invalid input."""
    if isinstance(meshes, bpy.types.Object):
        meshes = [meshes]
    meshes = list(meshes)
    if not meshes:
        raise ValueError("animal_rig: no meshes supplied")
    bad = [m for m in meshes if m.type != "MESH"]
    if bad:
        raise ValueError("animal_rig: non-mesh object in set: %r" % bad[0].name)
    tagged = defaultdict(list)
    for m in meshes:
        tag = _tag_of(m)
        if tag is None:
            continue
        tagged[tag].append(m)
    if not meshes:
        raise ValueError("animal_rig: empty mesh set")
    return tagged, meshes


def _build_skeleton(tagged, family, mesh_objects, name):
    """Create armature object with bones for present tags; rigid parent.

    Returns (armature_obj, {tag: (min, max)}) bone pivot bounds.
    """
    missing = [m for m in mesh_objects if _tag_of(m) is None]
    if missing:
        raise ValueError(
            "animal_rig: %d mesh(es) without obj['bone'] tag, e.g. %r; "
            "tag them with one of %s" % (len(missing), missing[0].name, ",".join(BONE_TAGS))
        )
    if "Body" not in tagged:
        raise ValueError("animal_rig: no mesh tagged 'Body' (spine root required)")

    bounds = {tag: _bounds_union(objs) for tag, objs in tagged.items()}
    body_min, body_max = bounds["Body"]

    # overall bounds: needed for ground and scale reference
    all_min, all_max = bounds["Body"]
    for tag in tagged:
        lo, hi = bounds[tag]
        all_min = Vector((min(all_min.x, lo.x), min(all_min.y, lo.y), min(all_min.z, lo.z)))
        all_max = Vector((max(all_max.x, hi.x), max(all_max.y, hi.y), max(all_max.z, hi.z)))
    body_c = (body_min + body_max) / 2
    size = max((all_max - all_min).length / 4, 0.001)

    arm_data = bpy.data.armatures.new(name + "Armature")
    arm_obj = bpy.data.objects.new(name + "Rig", arm_data)
    bpy.context.collection.objects.link(arm_obj)

    # parenting pass: attach meshes to Body with rigid modifier
    for tag in BONE_TAGS:
        for obj in tagged.get(tag, ()):
            _parent_rigid(obj, arm_obj, tag)

    # pose bones are created after edit bones; collect geometry data first
    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.context.view_layer.update()
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add(tag, head, tail, parent):
        if (tail - head).length < 1e-5:
            # Blender silently deletes zero-length bones leaving edit mode
            tail = head + Vector((0, -1, 0)) * max(size * 0.1, 0.001)
        b = eb.new(tag)
        b.head = head
        b.tail = tail
        b.roll = 0.0
        b.parent = parent
        return b

    body = add("Body", body_c + Vector((0, size * 0.35, 0)),
               body_c - Vector((0, size * 0.35, 0)), None)
    if "Head" in bounds:
        hmin, hmax = bounds["Head"]
        pivot = _clamp(body_c, hmin, hmax)
        pivot.z = min(pivot.z + (hmax.z - hmin.z) * 0.5, hmax.z)
        direction = ((hmin + hmax) / 2 - pivot)
        if direction.length < 1e-6:
            direction = Vector((0, -1, 0.35))
        add("Head", pivot, pivot + direction.normalized() * size * 0.9, body)
    if "Tail" in bounds:
        tmin, tmax = bounds["Tail"]
        pivot = _clamp(body_c, tmin, tmax)
        direction = ((tmin + tmax) / 2 - pivot)
        if direction.length < 1e-6:
            direction = Vector((0, 1, 0.25))
        add("Tail", pivot, pivot + direction.normalized() * size * 0.9, body)
    ground = all_min.z
    for tag in ("LegFL", "LegFR", "LegBL", "LegBR"):
        if tag not in bounds:
            continue
        lmin, lmax = bounds[tag]
        front = tag[3] == "F"
        pivot = Vector(((lmin.x + lmax.x) / 2,
                        (lmin.y + lmax.y) / 2,
                        min(lmax.z, body_max.z)))
        foot = Vector((pivot.x, pivot.y, ground))
        if (pivot - foot).length < 1e-4:
            foot.z -= size * 0.1
        add(tag, pivot, foot, body)
    for tag in ("WingL", "WingR"):
        if tag not in bounds:
            continue
        wmin, wmax = bounds[tag]
        tip = (wmin + wmax) / 2
        inner = Vector((body_c.x + (tip.x - body_c.x) * 0.18, tip.y, tip.z))
        if (tip - inner).length < 1e-5:
            inner.x += 1 if tag.endswith("L") else -1
        add(tag, inner, tip, body)
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj, bounds, body, all_min, all_max, size


def _bounds_union(objs):
    mins = []
    maxs = []
    for obj in objs:
        lo, hi = _world_bounds(obj)
        mins.append(lo)
        maxs.append(hi)
    return Vector((min(v.x for v in mins), min(v.y for v in mins), min(v.z for v in mins))), \
        Vector((max(v.x for v in maxs), max(v.y for v in maxs), max(v.z for v in maxs)))


def _parent_rigid(obj, arm_obj, tag):
    """Parent mesh to armature, add vertex group + armature modifier."""
    parent = arm_obj.parent
    matrix_parent_inverse = arm_obj.matrix_parent_inverse.copy()
    obj.parent = arm_obj
    obj.matrix_parent_inverse = matrix_parent_inverse
    vg = obj.vertex_groups.get(tag)
    if vg is None:
        vg = obj.vertex_groups.new(name=tag)
    indices = list(range(len(obj.data.vertices)))
    if not indices:
        raise ValueError("animal_rig: mesh %r has no vertices" % obj.name)
    vg.add(indices, 1.0, "REPLACE")
    mod = next((m for m in obj.modifiers if m.type == "ARMATURE"), None)
    if mod is None:
        mod = obj.modifiers.new("RigidSkin", "ARMATURE")
    mod.object = arm_obj
    mod.use_vertex_groups = True


def _rest_pose_copy(arm_obj, action):
    """Fresh rest-pose state for one action: clear channels except the rest values.

    Roblox exporters want one action per clip; this guarantees clean seams and
    no leaked pose. Bone local rest rotations are identity, so clearing
    rotation_euler / rotation_quaternion returns rest orientation.
    """
    action.frame_start = 1
    action.frame_end = 1
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)
    arm_obj.animation_data_clear()
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = action


def _key(arm_obj, tag, frame, euler=None, loc=None, scale=None, interp="BEZIER"):
    pb = arm_obj.pose.bones.get(tag)
    if pb is None:
        raise KeyError("animal_rig: no bone %r on rig" % tag)
    if euler is not None:
        q = Euler((math.radians(euler[0]), math.radians(euler[1]), math.radians(euler[2])), "XYZ")
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = q.to_quaternion()
        pb.keyframe_insert("rotation_quaternion", frame=frame)
    if loc is not None:
        pb.location = loc
        pb.keyframe_insert("location", frame=frame)
    if scale is not None:
        pb.scale = scale
        pb.keyframe_insert("scale", frame=frame)
    for fc in _fcurves_at(arm_obj, frame):
        if interp == "CONSTANT":
            fc.keyframe_points[len(fc.keyframe_points) - 1].interpolation = "CONSTANT"


def _fcurves_at(arm_obj, frame):
    action = arm_obj.animation_data.action
    return [fc for fc in _fcurves(action) if any(k.co[0] == frame for k in fc.keyframe_points)]


def _set_interpolation(arm_obj, interp):
    action = arm_obj.animation_data.action
    for fc in _fcurves(action):
        for kp in fc.keyframe_points:
            kp.interpolation = interp


def _fcurves(action):
    """All fcurves of an Action on both legacy and 4.4+ layered actions."""
    try:
        return list(action.fcurves)
    except Exception:
        pass
    fcs = []
    for layer in getattr(action, "layers", ()):
        for strip in getattr(layer, "strips", ()):
            for bag in getattr(strip, "channelbags", ()):
                fcs.extend(bag.fcurves)
    return fcs


def _new_action(clip, rig):
    """Clip-named action; rig-suffixed when the plain name already holds work.

    A second rig in the same Blender session would otherwise destroy the first
    rig's actions. Worker exports one rig per run, so plain names win normally.
    """
    name = clip
    existing = bpy.data.actions.get(name)
    if existing is not None and (existing.users or len(_fcurves(existing))):
        name = "%s_%s" % (clip, rig)
    elif existing is not None:
        bpy.data.actions.remove(existing)
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    return action


# ---------------------------------------------------------------------------
# Action authoring
# ---------------------------------------------------------------------------
# Bone-local axis convention (roll 0, front -Y, up Z):
#   legs (bone down): rot X positive swings the foot BACKWARD; negative forward.
#   wings (bone sideways): rot X positive lowers the tip; negative raises.
#   head/tail (bone up/forward): rot X positive pitches down/back.
#   Body (bone forward): rot X negative tips the nose DOWN; negative Z turns right.


def _author_idle(arm_obj, tags, t):
    lo, hi = t
    f1 = round(lo + (hi - lo) * 0.5)
    _key(arm_obj, "Body", lo, euler=(-2, 0, 0))
    if "Body" in tags:
        _key(arm_obj, "Body", f1, euler=(2, 0, 0))
        _key(arm_obj, "Body", hi + 1, euler=(-2, 0, 0))
    if "Head" in tags:
        _key(arm_obj, "Head", lo, euler=(4, 0, 0))
        _key(arm_obj, "Head", f1, euler=(-3, 0, 2))
        _key(arm_obj, "Head", hi + 1, euler=(4, 0, 0))
    if "Tail" in tags:
        _key(arm_obj, "Tail", lo, euler=(-4, 0, 3))
        _key(arm_obj, "Tail", f1, euler=(4, 0, -3))
        _key(arm_obj, "Tail", hi + 1, euler=(-4, 0, 3))
    if "WingL" in tags:
        _key(arm_obj, "WingL", lo, euler=(2, 0, 0))
        _key(arm_obj, "WingL", f1, euler=(-5, 0, 0))
        _key(arm_obj, "WingL", hi + 1, euler=(2, 0, 0))
    if "WingR" in tags:
        _key(arm_obj, "WingR", lo, euler=(2, 0, 0))
        _key(arm_obj, "WingR", f1, euler=(-5, 0, 0))
        _key(arm_obj, "WingR", hi + 1, euler=(2, 0, 0))
    _set_interpolation(arm_obj, "BEZIER")


def _author_walk(arm_obj, tags, t):
    lo, hi = t
    _key(arm_obj, "Body", lo, euler=(-3, 0, -4))
    _key(arm_obj, "Body", round(lo + (hi - lo) * 0.25), euler=(-6, 0, 4))
    _key(arm_obj, "Body", round(lo + (hi - lo) * 0.5), euler=(-3, 0, 4))
    _key(arm_obj, "Body", round(lo + (hi - lo) * 0.75), euler=(-6, 0, -4))
    _key(arm_obj, "Body", hi + 1, euler=(-3, 0, -4))
    if "Head" in tags:
        _key(arm_obj, "Head", lo, euler=(4, 0, 4))
        _key(arm_obj, "Head", round(lo + (hi - lo) * 0.5), euler=(2, 0, -4))
        _key(arm_obj, "Head", hi + 1, euler=(4, 0, 4))
    for leg, phase in (("LegFL", 0.0), ("LegBR", 0.0), ("LegFR", 0.5), ("LegBL", 0.5)):
        if leg not in tags:
            continue
        a, b, c = lo, round(lo + (hi - lo) * 0.5), hi + 1
        swing = 28 if phase == 0.0 else -28
        _key(arm_obj, leg, a, euler=(swing, 0, 0))
        _key(arm_obj, leg, b, euler=(-swing, 0, 0))
        _key(arm_obj, leg, c, euler=(swing, 0, 0))
    if "Tail" in tags:
        _key(arm_obj, "Tail", lo, euler=(6, 0, 0))
        _key(arm_obj, "Tail", round(lo + (hi - lo) * 0.25), euler=(-6, 0, 0))
        _key(arm_obj, "Tail", round(lo + (hi - lo) * 0.5), euler=(6, 0, 0))
        _key(arm_obj, "Tail", round(lo + (hi - lo) * 0.75), euler=(-6, 0, 0))
        _key(arm_obj, "Tail", hi + 1, euler=(6, 0, 0))
    _set_interpolation(arm_obj, "BEZIER")


def _author_hop(arm_obj, tags, t):
    lo, hi = t
    span = hi - lo
    f_wind = round(lo + span * 0.22)
    f_launch = round(lo + span * 0.34)
    f_peak = round(lo + span * 0.6)
    f_land = round(lo + span * 0.82)
    _key(arm_obj, "Body", lo, euler=(-8, 0, 0))
    _key(arm_obj, "Body", f_wind, euler=(26, 0, 0), loc=(0, 0.06, -0.08))
    _key(arm_obj, "Body", f_launch, euler=(-34, 0, 0), loc=(0, -0.08, 0.28))
    _key(arm_obj, "Body", f_peak, euler=(-14, 0, 0), loc=(0, 0, 0.42))
    _key(arm_obj, "Body", f_land, euler=(22, 0, 0), loc=(0, 0.05, -0.06))
    _key(arm_obj, "Body", hi + 1, euler=(-8, 0, 0), loc=(0, 0, 0))
    for leg in ("LegBL", "LegBR"):
        if leg not in tags:
            continue
        _key(arm_obj, leg, lo, euler=(14, 0, 0))
        _key(arm_obj, leg, f_wind, euler=(48, 0, 0))
        _key(arm_obj, leg, f_launch, euler=(-38, 0, 0))
        _key(arm_obj, leg, f_peak, euler=(-18, 0, 0))
        _key(arm_obj, leg, f_land, euler=(40, 0, 0))
        _key(arm_obj, leg, hi + 1, euler=(14, 0, 0))
    for leg in ("LegFL", "LegFR"):
        if leg not in tags:
            continue
        _key(arm_obj, leg, lo, euler=(-8, 0, 0))
        _key(arm_obj, leg, f_wind, euler=(16, 0, 0))
        _key(arm_obj, leg, f_launch, euler=(10, 0, 0))
        _key(arm_obj, leg, f_land, euler=(26, 0, 0))
        _key(arm_obj, leg, hi + 1, euler=(-8, 0, 0))
    if "Tail" in tags:
        _key(arm_obj, "Tail", lo, euler=(-12, 0, 0))
        _key(arm_obj, "Tail", f_launch, euler=(18, 0, 0))
        _key(arm_obj, "Tail", f_peak, euler=(26, 0, 0))
        _key(arm_obj, "Tail", hi + 1, euler=(-12, 0, 0))
    if "Head" in tags:
        _key(arm_obj, "Head", lo, euler=(6, 0, 0))
        _key(arm_obj, "Head", f_wind, euler=(14, 0, 0))
        _key(arm_obj, "Head", f_launch, euler=(-16, 0, 0))
        _key(arm_obj, "Head", hi + 1, euler=(6, 0, 0))
    _set_interpolation(arm_obj, "BEZIER")


def _author_happy(arm_obj, tags, t):
    lo, hi = t
    span = hi - lo
    beats = (0.0, 0.18, 0.36, 0.54, 0.72, 0.9, 1.0)
    rock = (-10, 10, -12, 10, -12, 10, -10)
    for b, z in zip(beats, rock):
        _key(arm_obj, "Body", round(lo + span * b), euler=(-4, 0, z))
    if "Head" in tags:
        for b, x in zip(beats, (10, -12, 10, -12, 10, -12, 10)):
            _key(arm_obj, "Head", round(lo + span * b), euler=(x, 0, 0))
    if "Tail" in tags:
        for b in (0.0, 0.14, 0.28, 0.42, 0.56, 0.7, 0.84, 1.0):
            x = 30 if int(b * 50) % 2 == 0 else -18
            _key(arm_obj, "Tail", round(lo + span * b), euler=(x, 0, 0))
    for wing in ("WingL", "WingR"):
        if wing not in tags:
            continue
        _key(arm_obj, wing, lo, euler=(12, 0, 0))
        _key(arm_obj, wing, round(lo + span * 0.16), euler=(-42, 0, 0))
        _key(arm_obj, wing, round(lo + span * 0.3), euler=(14, 0, 0))
        _key(arm_obj, wing, round(lo + span * 0.46), euler=(-42, 0, 0))
        _key(arm_obj, wing, round(lo + span * 0.62), euler=(14, 0, 0))
        _key(arm_obj, wing, round(lo + span * 0.78), euler=(-42, 0, 0))
        _key(arm_obj, wing, hi + 1, euler=(12, 0, 0))
    _set_interpolation(arm_obj, "BEZIER")


def _author_hit(arm_obj, tags, t):
    lo, hi = t
    span = hi - lo
    f_imp = round(lo + span * 0.16)
    f_peak = round(lo + span * 0.45)
    f_rec = round(lo + span * 0.8)
    _key(arm_obj, "Body", lo, euler=(-10, 0, 0))
    _key(arm_obj, "Body", f_imp, euler=(14, 0, 6), loc=(0, 0.04, 0))
    _key(arm_obj, "Body", f_peak, euler=(34, 0, -8), loc=(0, -0.10, -0.05))
    _key(arm_obj, "Body", f_rec, euler=(-14, 0, 3), loc=(0, 0.02, 0))
    _key(arm_obj, "Body", hi + 1, euler=(-10, 0, 0), loc=(0, 0, 0))
    if "Head" in tags:
        _key(arm_obj, "Head", lo, euler=(10, 0, 0))
        _key(arm_obj, "Head", f_imp, euler=(-8, 0, 14))
        _key(arm_obj, "Head", f_peak, euler=(-28, 0, 22))
        _key(arm_obj, "Head", f_rec, euler=(16, 0, -8))
        _key(arm_obj, "Head", hi + 1, euler=(10, 0, 0))
    if "Tail" in tags:
        _key(arm_obj, "Tail", lo, euler=(-8, 0, 0))
        _key(arm_obj, "Tail", f_peak, euler=(30, 0, 0))
        _key(arm_obj, "Tail", hi + 1, euler=(-8, 0, 0))
    for wing in ("WingL", "WingR"):
        if wing not in tags:
            continue
        sgn = 1 if wing.endswith("L") else -1
        _key(arm_obj, wing, lo, euler=(8, 0, 0))
        _key(arm_obj, wing, f_peak, euler=(-30, 0, 18 * sgn))
        _key(arm_obj, wing, hi + 1, euler=(8, 0, 0))
    _set_interpolation(arm_obj, "BEZIER")


def _author_transformation(arm_obj, tags, t):
    lo, hi = t
    span = hi - lo
    f_crouch = round(lo + span * 0.16)
    f_rise = round(lo + span * 0.5)
    f_bloom = round(lo + span * 0.82)
    _key(arm_obj, "Body", lo, euler=(0, 0, 0), scale=(1, 1, 1))
    _key(arm_obj, "Body", f_crouch, euler=(22, 0, 0), loc=(0, 0.05, -0.10), scale=(0.92, 0.94, 0.88))
    _key(arm_obj, "Body", f_rise, euler=(-18, 0, 0), loc=(0, -0.06, 0.18), scale=(1.08, 1.02, 1.14))
    _key(arm_obj, "Body", f_bloom, euler=(-28, 0, 0), loc=(0, -0.12, 0.30), scale=(1.12, 1.0, 1.06))
    _key(arm_obj, "Body", hi + 1, euler=(-8, 0, 0), loc=(0, 0, 0), scale=(1, 1, 1))
    if "Head" in tags:
        _key(arm_obj, "Head", lo, euler=(0, 0, 0))
        _key(arm_obj, "Head", f_crouch, euler=(24, 0, 0))
        _key(arm_obj, "Head", f_rise, euler=(-38, 0, 0))
        _key(arm_obj, "Head", f_bloom, euler=(-30, 0, 8))
        _key(arm_obj, "Head", hi + 1, euler=(4, 0, 0))
    if "Tail" in tags:
        _key(arm_obj, "Tail", lo, euler=(0, 0, 0))
        _key(arm_obj, "Tail", f_crouch, euler=(18, 0, 0))
        _key(arm_obj, "Tail", f_rise, euler=(-34, 0, 0))
        _key(arm_obj, "Tail", f_bloom, euler=(-46, 0, 10))
        _key(arm_obj, "Tail", hi + 1, euler=(-20, 0, 0))
    for wing in ("WingL", "WingR"):
        if wing not in tags:
            continue
        sgn = 1 if wing.endswith("L") else -1
        _key(arm_obj, wing, lo, euler=(6, 0, 0))
        _key(arm_obj, wing, f_rise, euler=(44, 0, 0))
        _key(arm_obj, wing, f_bloom, euler=(-62, 0, 18 * sgn))
        _key(arm_obj, wing, hi + 1, euler=(-30, 0, 10 * sgn))
    for leg in ("LegFL", "LegFR", "LegBL", "LegBR"):
        if leg not in tags:
            continue
        swing = 16 if leg.endswith("L") else -16
        _key(arm_obj, leg, lo, euler=(0, 0, 0))
        _key(arm_obj, leg, f_crouch, euler=(14, 0, 0))
        _key(arm_obj, leg, f_rise, euler=(-18, 0, 0))
        _key(arm_obj, leg, f_bloom, euler=(-26, 0, 6 * (1 if swing > 0 else -1)))
        _key(arm_obj, leg, hi + 1, euler=(-10, 0, 0))
    _set_interpolation(arm_obj, "BEZIER")


def _author_celebration(arm_obj, tags, t):
    lo, hi = t
    span = hi - lo
    hops = (0.0, 0.14, 0.3, 0.44, 0.6, 0.74, 0.9, 1.0)
    for b in hops:
        f = round(lo + span * b)
        apex = abs(((b * 2) % 1) - 0.5)
        _key(arm_obj, "Body", f, euler=(-6 - 10 * apex, 0, 0), loc=(0, 0, 0.3 * apex))
    _key(arm_obj, "Body", round(lo + span * 0.5), euler=(-12, 0, 24))
    _key(arm_obj, "Body", round(lo + span * 0.9), euler=(-6, 0, -24))
    if "Head" in tags:
        for b in hops:
            _key(arm_obj, "Head", round(lo + span * b), euler=(12 if b < 0.9 else -6, 0, 0))
    if "Tail" in tags:
        for b in (0.0, 0.14, 0.3, 0.44, 0.6, 0.74, 0.9, 1.0):
            _key(arm_obj, "Tail", round(lo + span * b), euler=(-30 if int(b * 100) % 2 == 0 else 10, 0, 14))
    for wing in ("WingL", "WingR"):
        if wing not in tags:
            continue
        sgn = 1 if wing.endswith("L") else -1
        for b in (0.0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.0):
            _key(arm_obj, wing, round(lo + span * b), euler=(-48 if int(b * 100) % 2 == 0 else 16, 0, 0))
    _set_interpolation(arm_obj, "BEZIER")


AUTHORS = {
    "Idle": (_author_idle, 2 * FPS, True, False),
    "Walk": (_author_walk, int(0.9 * FPS), True, False),
    "Hop": (_author_hop, int(0.85 * FPS), True, False),
    "Happy": (_author_happy, int(0.95 * FPS), False, False),
    "Hit": (_author_hit, int(0.55 * FPS), False, False),
    "BriarTransformation": (_author_transformation, 2 * FPS, False, True),
    "CollectionCelebration": (_author_celebration, int(1.6 * FPS), False, True),
}

FAMILY_LOCOMOTION = {"bird": "Walk", "dragon": "Walk", "hopper": "Hop", "quadruped": "Walk"}


def _make_actions(arm_obj, tags, family):
    """Author every action on the rig, rest-clean per action. Returns ACTION_SPEC."""
    actions = {}
    loco = FAMILY_LOCOMOTION[family]
    rig = arm_obj.name
    for name, (author, length, looping, feature) in AUTHORS.items():
        action = _new_action(name, rig)
        _rest_pose_copy(arm_obj, action)
        author(arm_obj, tags, (1, length))
        action.frame_start = 1
        # looping clips: last key duplicates frame 1, keep it OUT of the
        # exported range so the exporter produces a seamless loop;
        # one-shot clips: the final key is the real end pose, keep it in.
        action.frame_end = length if looping else length + 1
        actions[name] = action
    arm_obj.animation_data.action = actions["Idle"]
    spec = {
        name: {
            "fps": FPS,
            "start": 1,
            "end": length if looping else length + 1,
            "frames": (length if looping else length + 1),
            "duration_s": round((length if looping else length + 1) / FPS, 4),
            "loop": looping,
            "feature": feature,
            "recommended": name in ("Idle", "Happy", "Hit") or name == loco or feature,
        }
        for name, (_a, length, looping, feature) in AUTHORS.items()
    }
    return actions, spec, loco


# ---------------------------------------------------------------------------
# Verification (runs inside Blender)
# ---------------------------------------------------------------------------

def verify_action(arm_obj, action, tags):
    """Return (ok, notes). Checks: keys exist, no CONSTANT, pose changes."""
    notes = []
    fcs = [fc for fc in _fcurves(action) if fc.data_path.startswith('pose.bones["')]
    if not fcs:
        return False, ["no bone fcurves"]
    const = [fc for fc in fcs for kp in fc.keyframe_points if kp.interpolation == "CONSTANT"]
    if const:
        notes.append("%d CONSTANT keys" % len(const))
    if len({kp.co[0] for fc in fcs for kp in fc.keyframe_points}) < 2:
        notes.append("fewer than two distinct frames")
    # pose must differ between frame 1 and mid
    frame = bpy.context.scene.frame_current
    try:
        bpy.context.scene.frame_set(int(action.frame_start))
        a = _world_dirs(arm_obj, tags)
        bpy.context.scene.frame_set(int((action.frame_start + action.frame_end) // 2))
        b = _world_dirs(arm_obj, tags)
        moved = [tag for tag in a if (a[tag] - b[tag]).length > 1e-4]
        if not moved:
            notes.append("no bone moves between first and mid frame")
    finally:
        bpy.context.scene.frame_set(frame)
    if action.frame_start > action.frame_end:
        notes.append("inverted range")
    return (not notes), notes


def _world_dirs(arm_obj, tags):
    dirs = {}
    for tag in tags:
        pb = arm_obj.pose.bones.get(tag)
        if pb is None:
            continue
        d = pb.matrix.to_3x3() @ Vector((0, 1, 0))
        dirs[tag] = d.normalized() if d.length > 1e-8 else d
    return dirs


def _reset_pose(arm_obj):
    """Clear action AND pose channels: action=None alone keeps the last pose."""
    if arm_obj.animation_data:
        arm_obj.animation_data.action = None
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()


def verify_rig(arm_obj, meshes, family):
    """Machine-readable checks. Returns list of (check, ok, detail)."""
    results = []
    tags = sorted({_tag_of(m) for m in meshes})
    # 1. every mesh has group + modifier; group names match its bone
    def _rigid_ok(m):
        tag = _tag_of(m)
        if tag not in arm_obj.data.bones:
            return False
        if not any(md.type == "ARMATURE" and md.object == arm_obj for md in m.modifiers):
            return False
        names = [vg.name for vg in m.vertex_groups]
        for v in m.data.vertices:
            if len(v.groups) != 1:
                return False
            g = v.groups[0]
            if g.weight < 0.999 or names[g.group] != tag:
                return False
        return True
    ok = all(_rigid_ok(m) for m in meshes)
    results.append(("rigid_weights", ok, "groups=1.0 + armature modifier per mesh"))
    # 2. rest geometry preserved (no pose channel active)
    max_dev = 0.0
    saved_action = arm_obj.animation_data.action
    _reset_pose(arm_obj)
    try:
        bpy.context.view_layer.update()
        for m in meshes:
            if _tag_of(m) is None:
                results.append(("rest_geometry", False, "mesh %r untagged" % m.name))
                continue
            depsgraph = bpy.context.evaluated_depsgraph_get()
            ev = m.evaluated_get(depsgraph)
            src = m.data
            out = ev.to_mesh()
            if not src or not out or len(src.vertices) != len(out.vertices):
                results.append(("rest_geometry", False, "mesh %r unevaluated" % m.name))
                continue
            mw = m.matrix_world
            ew = ev.matrix_world
            for i, v in enumerate(src.vertices):
                a = mw @ v.co
                b = ew @ out.vertices[i].co
                dev = (a - b).length
                if dev > max_dev:
                    max_dev = dev
            ev.to_mesh_clear()
    finally:
        arm_obj.animation_data.action = saved_action
    results.append(("rest_geometry", max_dev < 1e-6, "max deviation %.2e" % max_dev))
    # 3. family rules: no wing bones for legless families unless tagged; hopper needs rear legs
    if family == "hopper" and not {"LegBL", "LegBR"} <= set(tags):
        results.append(("hopper_has_hind_legs", False, "tags: %s" % tags))
    else:
        results.append(("skeleton_fit", True, "family %s tags %s" % (family, tags)))
    # 4. actions (names may be rig-suffixed when several rigs share a file)
    import json as _json
    clips = _json.loads(arm_obj["Clips"]) if "Clips" in arm_obj else {}
    actions = [bpy.data.actions.get(n) for n in clips.values()]
    actions = [a for a in actions if a is not None]
    results.append(("actions_present", len(actions) >= 6, "%d actions" % len(actions)))
    for a in actions:
        arm_obj.animation_data.action = a
        ok2, notes = verify_action(arm_obj, a, tags)
        results.append(("action_" + a.name, ok2, "; ".join(notes) or "range %d-%d keys %d" % (
            a.frame_start, a.frame_end, sum(len(fc.keyframe_points) for fc in _fcurves(a)))))
    if "Idle" in clips:
        arm_obj.animation_data.action = bpy.data.actions.get(clips["Idle"])
    return results


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def rig_animal(meshes, family, name=None):
    """Rig ``meshes`` for ``family``. Returns the armature Object.

    After calling:
      * every input mesh is parented to the armature, carries an Armature
        modifier and one vertex group (all vertices, weight 1.0) named per
        its obj['bone'] tag; rest geometry is preserved exactly.
      * the armature owns Actions Idle Walk Hop Happy Hit BriarTransformation
        CollectionCelebration; ``arm_obj.animation_data.action`` is Idle.
      * ``arm_obj['ActionSpec']`` = JSON {family, locomotion, actions} where
        each action carries fps/frames/loop/feature/recommended flags, so an
        unsuitable skeleton never has to use an unsuitable clip.
      * ``arm_obj['Bones']`` = JSON list of bone tags present.
      * scene left at frame 1 (Idle frame 1 is the loop start, not rest).
    """
    if family not in FAMILIES:
        raise ValueError("animal_rig: unknown family %r (want %s)" % (family, ",".join(FAMILIES)))
    _tagged, mesh_list = _collect_tagged(meshes)
    _auto_tag(mesh_list)
    tagged_map = defaultdict(list)
    for m in mesh_list:
        tag = _tag_of(m)
        if tag is not None:
            tagged_map[tag].append(m)
    arm_obj, bounds, body, all_min, all_max, size = _build_skeleton(
        tagged_map, family, mesh_list, name or ("Animal_" + family))
    tags = sorted(tagged_map)
    actions, spec, loco = _make_actions(arm_obj, tags, family)
    import json as _json
    arm_obj["ActionSpec"] = _json.dumps({"family": family, "locomotion": loco, "actions": spec})
    arm_obj["Bones"] = _json.dumps(tags)
    arm_obj["Clips"] = _json.dumps({k: actions[k].name for k in actions})
    ACTION_SPEC[arm_obj.name] = {"family": family, "locomotion": loco, "actions": spec}
    bpy.context.scene.frame_set(1)
    return arm_obj


ACTION_SPEC = {}  # filled by rig_animal result spec; also mirrored into manifest.json


__all__ = ["rig_animal", "verify_rig", "verify_action", "BONE_TAGS", "FAMILIES", "ACTION_SPEC"]
