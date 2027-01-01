"""Day 4 Padang Tunas world builder. Run through the mutex wrapper, never directly.
Blender 4.5: blender --background --python scripts/build_map.py -- --root D:/RobloxProjects/ThrowShroom
All geometry is original, deterministic and CPU-rendered. No Studio, upload or publish step.
"""
import argparse
import json
import math
import os
import random
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
parser = argparse.ArgumentParser()
parser.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
parser.add_argument("--no-render", action="store_true", help="Rebuild master without rendering previews.")
parser.add_argument("--assets-only", action="store_true", help="Export modular assets without rebuilding world files.")
args = parser.parse_args(ARGS)
ROOT = Path(args.root)
DAY4 = ROOT / "assets" / "day4"
KIT = DAY4 / "map"
EXPORT = DAY4 / "exports" / "map"
PREVIEW = DAY4 / "previews" / "map"
MASTER = DAY4 / "PadangTunas_Master.blend"
WORLD = DAY4 / "World.model.json"
WORLD_COMPAT = ROOT / "World.model.json"
for folder in (KIT, EXPORT, PREVIEW):
    folder.mkdir(parents=True, exist_ok=True)

BIOMES = [
    ("Desa", 45, "7fa65a"),
    ("Meadow", -145, "89ad5b"),
    ("Briarwood", -345, "507b52"),
    ("Amber Fen", -545, "a49452"),
    ("Coral Rise", -745, "b87462"),
    ("Mooncap Vale", -945, "667d82"),
]
STATIONS = [(44, -145), (-44, -345), (44, -545), (-44, -745), (44, -945)]
MATS = {}
SINGULAR = {"trees":"tree", "bushes":"bush", "flowers":"flower", "mushrooms":"mushroom",
            "rocks":"rock", "fences":"fence", "platforms":"platform", "bridges":"bridge",
            "arches":"arch", "signs":"sign", "gardens":"garden", "houses":"house", "terrain":"terrain"}
CURRENT = None
ASSETS = []
PLACEMENTS = []


def rgb(hex_color):
    h = hex_color.lstrip("#")
    values = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in values)


def material(name, color, roughness=0.82):
    key = (name, color)
    if key in MATS:
        return MATS[key]
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb(color), 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb(color), 1)
    bsdf.inputs["Roughness"].default_value = roughness
    MATS[key] = mat
    return mat


def link(obj, name, mat=None):
    global CURRENT
    obj.name = name
    obj.data.name = name
    for collection in list(obj.users_collection):
        collection.objects.unlink(obj)
    CURRENT.objects.link(obj)
    if mat:
        obj.data.materials.append(material(name.split("__")[0], mat))
    return obj


def bevel(obj, amount=0.08):
    mod = obj.modifiers.new("Hand softened edges", "BEVEL")
    mod.width = amount
    mod.segments = 1
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj


def cube(name, loc, size, color, edge=0.06):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = link(bpy.context.object, name, color)
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if edge:
        bevel(obj, min(edge, min(size) * 0.22))
    return obj


def sphere(name, loc, size, color, ico=False, segments=12, rings=8, ico_subdivisions=2):
    if ico:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=ico_subdivisions, radius=1, location=loc)
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=1, location=loc)
    obj = link(bpy.context.object, name, color)
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for poly in obj.data.polygons:
        poly.use_smooth = not ico
    return obj


def cylinder(name, loc, radius, depth, color, vertices=10, rotation=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    obj = link(bpy.context.object, name, color)
    if rotation:
        obj.rotation_euler = rotation
    return obj


def cone(name, loc, r1, r2, depth, color, vertices=10):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=r1, radius2=r2, depth=depth, location=loc)
    return link(bpy.context.object, name, color)


def branch(name, start, end, radius, color):
    a, b = Vector(start), Vector(end)
    obj = cylinder(name, (a + b) / 2, radius, (b - a).length, color, 8)
    obj.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    return obj


def roof(name, width, depth, height, z, color):
    x, y = width / 2, depth / 2
    verts = [(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z),
             (0, -y, z + height), (0, y, z + height)]
    faces = [(0, 1, 4), (3, 5, 2), (0, 4, 5, 3), (4, 1, 2, 5), (0, 3, 2, 1)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    CURRENT.objects.link(obj)
    obj.data.materials.append(material(name.split("__")[0], color))
    bevel(obj, 0.05)
    return obj


def reset_asset(name, category, biome):
    global CURRENT
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for collection in list(bpy.data.collections):
        if collection.name != "Collection":
            bpy.data.collections.remove(collection)
    base = bpy.data.collections.get("Collection")
    if base:
        bpy.data.collections.remove(base)
    CURRENT = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(CURRENT)
    ASSETS.append({"name": name, "category": category, "biome": biome})


def make_tree(i, biome):
    reset_asset(f"tree_{i:02d}", "trees", biome)
    trunk = ["76583c", "604b3b", "78543d"][i % 3]
    leaf = ["668c4b", "3e7051", "8c984d", "4e7c6c", "ad7653", "59706d", "76934f", "426450"][i - 1]
    height = 11 + (i % 4) * 1.5
    if i in (2, 6):
        branch("Trunk__wood", (0, 0, 0), (0.3, 0, height * .65), .65, trunk)
        branch("ForkL__wood", (0.2, 0, height * .42), (-2.3, .3, height * .8), .36, trunk)
        branch("ForkR__wood", (0.2, 0, height * .45), (2.1, -.2, height * .76), .34, trunk)
        sphere("CrownL__leaf", (-2.1, .2, height * .85), (3.5, 3.2, 3.3), leaf)
        sphere("CrownR__leaf", (2.0, 0, height * .82), (3.3, 3.1, 3.0), leaf)
        sphere("CrownTop__leaf", (0, 0, height), (3.8, 3.4, 3.2), leaf)
    elif i in (4, 8):
        cone("Trunk__wood", (0, 0, height * .36), .65, .35, height * .72, trunk)
        for tier in range(3):
            cone(f"Tier{tier}__leaf", (0, 0, height * (.50 + tier * .18)),
                 4.3 - tier * .9, .3, 4.6, leaf, 9)
    else:
        cylinder("Trunk__wood", (0, 0, height * .32), .65, height * .64, trunk)
        for j, (x, y, z, s) in enumerate([(0, 0, .82, 1), (-2, .4, .68, .72), (1.8, -.4, .7, .78)]):
            sphere(f"Crown{j}__leaf", (x, y, height * z), (4*s, 3.6*s, 3.8*s), leaf, i % 3 == 0)
    cylinder("RootFlare__wood", (0, 0, .35), 1.05, .7, trunk, 9)


def make_bush(i, biome):
    reset_asset(f"bush_{i:02d}", "bushes", biome)
    leaf = ["75984f", "4d7952", "6b8b61", "889a4e", "9b7259", "58797a", "648b55", "466e56"][i - 1]
    for j in range(4):
        a = j * math.tau / 4 + i * .21
        sphere(f"Lobe{j}__leaf", (math.cos(a)*1.05, math.sin(a)*1.05, 1.2 + (j%2)*.3),
               (1.6, 1.5, 1.4), leaf, j == i % 4, ico_subdivisions=1)
    if i % 2 == 0:
        for j in range(3):
            # Closed triangular berries preserve the three-point silhouette.
            cone(f"Berry{j}__fruit", ((j-1)*.8, -1.3, 1.7), .22, 0, .44, "d8a15f", 4)


def make_flower(i, biome):
    reset_asset(f"flower_{i:02d}", "flowers", biome)
    petals = ["e6b45f", "d98675", "e3d8b4", "b99bbb", "d69aa2", "d7c866"]
    petal = petals[(i - 1) % len(petals)]
    for stem in range(1 + i % 3):
        x = (stem - (i % 3) / 2) * .65
        h = 1.4 + .18 * ((i + stem) % 3)
        branch(f"Stem{stem}__stem", (x, 0, 0), (x, 0, h), .07, "527447")
        for p in range(5):
            a = p * math.tau / 5
            obj = sphere(f"Petal{stem}_{p}__petal", (x + math.cos(a)*.33, math.sin(a)*.33, h),
                         (.34, .18, .10), petal, segments=5, rings=3)
            obj.rotation_euler.z = a
        sphere(f"Heart{stem}__heart", (x, 0, h+.06), (.18, .18, .13), "725438", segments=5, rings=3)


def make_mushroom(i, biome):
    reset_asset(f"mushroom_{i:02d}", "mushrooms", biome)
    cap = ["d98952", "c66b59", "e0b568", "a7829c", "cd7f71", "8aa096"][i - 1]
    count = 1 + i % 3
    for j in range(count):
        x, y = (j - (count-1)/2) * 1.4, (j % 2) * .45
        h = 1.6 + .35 * ((i+j) % 3)
        cone(f"Stem{j}__stem", (x, y, h*.45), .24, .18, h*.9, "e1d5b7", 6)
        sphere(f"Cap{j}__cap", (x, y, h), (1.0, 1.0, .48), cap, segments=9, rings=5)
        for p in range(3):
            a = p * math.tau / 3 + j
            sphere(f"Spot{j}_{p}__spot", (x+math.cos(a)*.45, y+math.sin(a)*.45, h+.39),
                   (.13, .13, .055), "eee2c6", ico=True, ico_subdivisions=1)


def make_rock(i, biome):
    reset_asset(f"rock_{i:02d}", "rocks", biome)
    stone = ["7e8170", "657468", "8f846c", "947b6e", "66787b"][i - 1]
    for j in range(1 + i % 3):
        obj = sphere(f"Stone{j}__stone", ((j-.5)*1.4, (j%2)*.5, 1.0+j*.25),
                     (1.7-j*.15, 1.4, 1.2+j*.25), stone, True)
        obj.rotation_euler = (.12*j, .19*j, .38*i)
    sphere("Moss__moss", (-.3, -.1, 1.85), (1.0, .75, .18), "668055", True)


def make_fence(i, biome):
    reset_asset(f"fence_{i:02d}", "fences", biome)
    wood = ["77573c", "675443", "876343", "5e5043"][i - 1]
    width = 7 + i % 2
    for x in (-width/2, 0, width/2):
        cube(f"Post{x}__wood", (x, 0, 1.65), (.42, .42, 3.3), wood)
        cone(f"Cap{x}__wood", (x, 0, 3.48), .38, 0, .38, wood, 4)
    for z in (1.05, 2.3):
        cube(f"Rail{z}__wood", (0, 0, z), (width+.4, .28, .32), wood)


def make_platform(i, biome):
    reset_asset(f"platform_{i:02d}", "platforms", biome)
    wood = ["826044", "6c5947", "8c684a", "62564b"][i - 1]
    width, depth = 8 + i % 2 * 2, 7
    for p in range(7):
        cube(f"Deck{p}__wood", (0, (p-3)*depth/7, 1.0), (width, depth/7-.06, .36), wood)
    for x in (-width*.38, width*.38):
        for y in (-depth*.35, depth*.35):
            cube(f"Leg{x}_{y}__wood", (x, y, .45), (.5, .5, .9), wood)
    if i % 2:
        for x in (-width/2+.2, width/2-.2):
            cube(f"SideRail{x}__wood", (x, 0, 2.0), (.25, depth, .28), wood)


def make_bridge(i, biome):
    reset_asset(f"bridge_{i:02d}", "bridges", biome)
    wood = ["79583f", "6d5846", "8c6848", "655245", "80624c"][i - 1]
    length, width = 13 + i % 2 * 2, 6.5
    count = 11
    for p in range(count):
        y = (p-(count-1)/2) * length/count
        rise = .6 * math.sin(math.pi*p/(count-1))
        obj = cube(f"Plank{p}__wood", (0, y, .65+rise), (width, length/count-.05, .32), wood)
        obj.rotation_euler.x = .04*math.cos(math.pi*p/(count-1))
    for x in (-width/2+.2, width/2-.2):
        for y in (-length*.42, 0, length*.42):
            cube(f"RailPost{x}_{y}__wood", (x, y, 1.6), (.3, .3, 2.4), wood)
        cube(f"Handrail{x}__wood", (x, 0, 2.6), (.28, length, .28), wood)


def make_arch(i, biome):
    reset_asset(f"arch_{i:02d}", "arches", biome)
    wood = ["75553d", "5e5142", "856148", "6d5642", "735d4d", "5c5048"][i - 1]
    width = 15 if i == 1 else 19
    for x in (-width/2, width/2):
        cube(f"Pillar{x}__wood", (x, 0, 3.8), (.8, .9, 7.6), wood)
        cube(f"Foot{x}__stone", (x, 0, .4), (1.4, 1.5, .8), "807968")
    cube("Lintel__wood", (0, 0, 7.3), (width+1.4, 1.0, .8), wood)
    for x in (-width*.34, width*.34):
        branch(f"Brace{x}__wood", (x, 0, 5.4), (x*.72, 0, 7.1), .24, wood)
    if i in (2, 4, 6):
        for x in (-width*.28, 0, width*.28):
            sphere(f"Vine{x}__leaf", (x, -.6, 7.1), (1.4, .5, .6), "5f814f")


def make_sign(i, biome):
    reset_asset(f"sign_{i:02d}", "signs", biome)
    cube("Post__wood", (0, 0, 1.8), (.42, .42, 3.6), "6d513c")
    cube("Board__wood", (0, -.12, 3.25), (5.6, .42, 1.65), "8a6747")
    direction = 1 if i % 2 else -1
    cube("ArrowShaft__paint", (-.45*direction, -.38, 3.25), (2.8, .12, .34), "f0dfb8", .02)
    arrow = cone("ArrowHead__paint", (1.35*direction, -.38, 3.25), .58, 0, .85, "f0dfb8", 4)
    arrow.rotation_euler.y = direction * math.pi / 2
    cone("Finial__wood", (0, 0, 3.9), .38, 0, .5, "6d513c", 4)


def make_garden(i, biome):
    reset_asset(f"garden_{i:02d}", "gardens", biome)
    width = 8 + i
    cube("Soil__soil", (0, 0, .25), (width, 6, .5), "584435", .12)
    for y in (-3.1, 3.1):
        cube(f"BorderY{y}__wood", (0, y, .45), (width+.5, .35, .9), "806044")
    for x in (-width/2-.1, width/2+.1):
        cube(f"BorderX{x}__wood", (x, 0, .45), (.35, 6, .9), "806044")
    for row in (-1.7, 0, 1.7):
        for col in range(4):
            x = (col-1.5)*width/4.8
            branch(f"Crop{row}_{col}__stem", (x, row, .5), (x, row, 1.25), .09, "4e7448")
            sphere(f"Leaf{row}_{col}__leaf", (x, row, 1.15), (.52, .42, .35),
                   ["6f914e", "648554", "789553"][i-1])


def make_house(i, biome):
    reset_asset(f"house_{i:02d}", "houses", biome)
    wall = ["d1b884", "b7bd91", "c4987e"][i - 1]
    roof_color = ["a95f47", "71644c", "8d5d55"][i - 1]
    width, depth = 12 + i, 10
    cube("Foundation__stone", (0, 0, .45), (width+1, depth+1, .9), "827966", .12)
    cube("Walls__wall", (0, 0, 3.7), (width, depth, 6.6), wall, .14)
    roof("Roof__roof", width+2, depth+2, 5.0, 7.0, roof_color)
    cube("Door__wood", (0, -depth/2-.12, 2.25), (2.3, .28, 4.5), "694b38")
    sphere("DoorKnob__metal", (.7, -depth/2-.34, 2.3), (.12, .12, .12), "c39a50")
    for x in (-width*.3, width*.3):
        cube(f"Window{x}__dark", (x, -depth/2-.14, 4.0), (2.2, .22, 2.2), "486163")
        cube(f"Mullion{x}__wood", (x, -depth/2-.30, 4), (.15, .15, 2.3), "e1cf9f")
        cube(f"Cross{x}__wood", (x, -depth/2-.31, 4), (2.3, .15, .15), "e1cf9f")
    for x in (-width/2+.3, width/2-.3):
        cube(f"Corner{x}__wood", (x, -depth/2-.18, 3.8), (.32, .32, 6.6), "79583f")
    cube("Chimney__stone", (width*.27, 1.8, 10), (1.5, 1.5, 5), "7d7164")


def make_terrain(i, biome):
    reset_asset(f"terrain_{i:02d}", "terrain", biome)
    colors = ["7d9b56", "698956", "8f8a55", "9c765b", "697e75", "7d885c"]
    for j in range(3):
        obj = sphere(f"Hummock{j}__earth", ((j-1)*5.2, (j%2)*2.0, -.15),
                     (5.8-j*.4, 4.4+j*.3, .75+j*.18), colors[i-1], True)
        obj.rotation_euler.z = .35*j
    if i in (3, 5):
        sphere("Mineral__stone", (2.5, 1.3, .45), (1.4, 1.2, .5), "a39372", True)


BUILDERS = {
    "trees": (8, make_tree), "bushes": (8, make_bush), "flowers": (12, make_flower),
    "mushrooms": (6, make_mushroom), "rocks": (5, make_rock), "fences": (4, make_fence),
    "platforms": (4, make_platform), "bridges": (5, make_bridge), "arches": (6, make_arch),
    "signs": (6, make_sign), "gardens": (3, make_garden), "houses": (3, make_house),
    "terrain": (6, make_terrain),
}


def mesh_report(name):
    deps = bpy.context.evaluated_depsgraph_get()
    tris = 0
    vertices = 0
    open_edges = 0
    bounds = []
    for obj in CURRENT.objects:
        if obj.type != "MESH":
            continue
        evaluated = obj.evaluated_get(deps)
        mesh = evaluated.to_mesh()
        mesh.calc_loop_triangles()
        tris += len(mesh.loop_triangles)
        vertices += len(mesh.vertices)
        bounds.extend(obj.matrix_world @ Vector(v) for v in obj.bound_box)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        open_edges += sum(1 for edge in bm.edges if edge.is_boundary)
        bm.free()
        evaluated.to_mesh_clear()
    low = [min(v[i] for v in bounds) for i in range(3)]
    high = [max(v[i] for v in bounds) for i in range(3)]
    return {"name": name, "triangles": tris, "vertices": vertices,
            "boundary_edges": open_edges, "bounds_blender": [low, high],
            "size_blender": [high[i]-low[i] for i in range(3)]}


def export_assets():
    reports = []
    for category, (count, builder) in BUILDERS.items():
        for i in range(1, count + 1):
            biome = BIOMES[(i - 1) % len(BIOMES)][0]
            builder(i, biome)
            name = CURRENT.name
            report = mesh_report(name)
            if report["boundary_edges"]:
                raise RuntimeError(f"Open solid: {name}: {report['boundary_edges']} boundary edges")
            bpy.ops.object.select_all(action="DESELECT")
            for obj in CURRENT.objects:
                obj.select_set(True)
            blend_path = KIT / category / f"{name}.blend"
            fbx_path = EXPORT / category / f"{name}.fbx"
            blend_path.parent.mkdir(parents=True, exist_ok=True)
            fbx_path.parent.mkdir(parents=True, exist_ok=True)
            bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
            bpy.ops.export_scene.fbx(filepath=str(fbx_path), use_selection=True,
                                     axis_forward="-Z", axis_up="Y", apply_unit_scale=True,
                                     add_leaf_bones=False, bake_anim=False)
            report.update(next(a for a in ASSETS if a["name"] == name))
            report["blend"] = str(blend_path.relative_to(ROOT)).replace("\\", "/")
            report["fbx"] = str(fbx_path.relative_to(ROOT)).replace("\\", "/")
            reports.append(report)
            print(f"ASSET {name}: {report['triangles']} tris, closed", flush=True)
    (KIT / "asset_manifest.json").write_text(json.dumps(reports, indent=2), encoding="utf-8")
    return reports


def R(x, y, z):
    return Vector((x, z, y))


def place(name, category, x, z, yaw=0, scale=1.0):
    PLACEMENTS.append({"name": name, "category": category, "pos": [x, 1, z],
                       "yaw": yaw, "scale": scale})


def excluded(x, z, radius=3):
    if abs(x) < 11 + radius:
        return True
    if abs(x) < 28 + radius and -45 < z < 28:
        return True
    for sx, sz in STATIONS:
        if abs(x-sx) < 27+radius and abs(z-sz) < 35+radius:
            return True
        if min(0, sx)-5-radius < x < max(0, sx)+5+radius and abs(z-sz) < 7+radius:
            return True
        if min(0, sx)-5-radius < x < max(0, sx)+5+radius and abs(z-(sz-18)) < 7+radius:
            return True
    return False


def candidate(rng, occupied, biome_z, radius):
    for _ in range(500):
        x = rng.choice([-1, 1]) * rng.uniform(62, 137)
        z = biome_z + rng.uniform(-78, 78)
        if excluded(x, z, radius):
            continue
        if any(math.hypot(x-a, z-b) < radius+r+3 for a, b, r in occupied):
            continue
        occupied.append((x, z, radius))
        return x, z
    raise RuntimeError("No clear prop position")


def layout_assets():
    rng = random.Random(41204)
    occupied = []
    place("arch_01", "arches", 0, 64)
    for i, (_, z, _) in enumerate(BIOMES[1:], 2):
        place(f"arch_{i:02d}", "arches", 0, z+91)
    for i, (_, z, _) in enumerate(BIOMES[1:], 1):
        place(f"sign_{i+1:02d}", "signs", 15 if i%2 else -15, z+55, 0 if i%2 else math.pi)
    place("sign_01", "signs", 15, 44)
    for i, (x, z) in enumerate([(-43, 85), (42, 75), (-55, 25)], 1):
        place(f"garden_{i:02d}", "gardens", x, z, .08*(i-1))
        occupied.append((x, z, 7))
    for i, (x, z, yaw) in enumerate([(-113, 48, .15), (112, -294, -.2), (-115, -889, .12)], 1):
        place(f"house_{i:02d}", "houses", x, z, yaw)
        occupied.append((x, z, 10))
    for i, (_, z, _) in enumerate(BIOMES[1:], 1):
        x = -82 if i%2 else 82
        place(f"bridge_{i:02d}", "bridges", x, z+48, math.pi/2)
        occupied.append((x, z+48, 9))
    for i, (_, z, _) in enumerate(BIOMES[2:], 1):
        x = 118 if i%2 else -118
        place(f"platform_{i:02d}", "platforms", x, z+12, .12*(-1 if i%2 else 1))
        occupied.append((x, z+12, 7))
    explicit = {p["name"] for p in PLACEMENTS}
    for category, (count, _) in BUILDERS.items():
        for i in range(1, count+1):
            name = f"{SINGULAR[category]}_{i:02d}"
            if name in explicit:
                continue
            bz = BIOMES[(i-1)%len(BIOMES)][1]
            if category == "terrain" and i == 1:
                bz = 45
            radius = {"trees": 5, "houses": 9, "gardens": 7, "bridges": 9,
                      "platforms": 7, "fences": 5, "terrain": 8}.get(category, 3)
            x, z = candidate(rng, occupied, bz, radius)
            place(name, category, x, z, rng.uniform(-math.pi, math.pi), rng.uniform(.88, 1.12))
    for i in range(34):
        category = "trees" if i < 20 else "bushes"
        n = i % BUILDERS[category][0] + 1
        bz = BIOMES[i % len(BIOMES)][1]
        x, z = candidate(rng, occupied, bz, 5 if category == "trees" else 3)
        place(f"{SINGULAR[category]}_{n:02d}", category, x, z, rng.uniform(-math.pi, math.pi), rng.uniform(.85, 1.18))

def append_collection(name):
    path = KIT / category_for(name) / f"{name}.blend"
    with bpy.data.libraries.load(str(path), link=False) as (source, target):
        target.collections = [name]
    return target.collections[0]


def category_for(name):
    singular = name.rsplit("_", 1)[0]
    return next(category for category, item in SINGULAR.items() if item == singular)


def build_master(renders=True):
    global CURRENT
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for collection in list(bpy.data.collections):
        bpy.data.collections.remove(collection)
    scene = bpy.context.scene
    bpy.ops.wm.save_as_mainfile(filepath=str(MASTER))
    world_col = bpy.data.collections.new("PadangTunas_World_320x1200")
    scene.collection.children.link(world_col)
    CURRENT = world_col
    ground_colors = {name: color for name, _, color in BIOMES}
    for name, z, color in BIOMES:
        center_z, depth = (50, 190) if name == "Desa" else ((-950, 210) if name == "Mooncap Vale" else (z, 200))
        cube(f"Ground_{name}__ground", R(0, -2, center_z), (320, depth, 6), color, 0)
    cube("MainPath__path", R(0, 1.035, -455), (16, 1200, .07), "c2a77a", 0)
    for i, (x, z) in enumerate(STATIONS):
        cube(f"StationFlat_{i+1}__ground", R(x, 1.045, z), (50, 62, .09), ground_colors[BIOMES[i+1][0]], 0)
        for dz in (0, -18, 22):
            cube(f"SidePath_{i+1}_{dz}__path", R(x/2, 1.11, z+dz), (abs(x)+8, 8, .08), "bda174", 0)
        cube(f"StationLoop_{i+1}__path", R(x, 1.11, z+2), (8, 48, .08), "bda174", 0)
        # Open reserve only: gameplay worker owns pad, garden and animals.
    cube("OriginArena__path", R(0, 1.09, -5), (48, 55, .12), "9caf68", 0)
    cube("AreaLempar__wood", R(0, 1.3, 2), (12, 7, .6), "ae8957", .06)
    cylinder("RabbitMeadowReserve__ground", R(0, 1.10, -16), 10.5, .12, "91ac5c", 48)
    for p in PLACEMENTS:
        source = append_collection(p["name"])
        inst = bpy.data.objects.new(f"{p['category']}_{p['name']}_{len(world_col.objects)}", None)
        inst.instance_type = "COLLECTION"
        inst.instance_collection = source
        inst.location = R(*p["pos"])
        inst.rotation_euler.z = p["yaw"]
        inst.scale = (p["scale"],)*3
        world_col.objects.link(inst)
        p["blender_object"] = inst.name
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = min(12, os.cpu_count() or 4)
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.72, .82, 1.0, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .55
    bpy.ops.object.light_add(type="SUN", location=(0, -200, 500))
    sun = bpy.context.object
    sun.name = "LateMorningSun"
    sun.data.energy = 2.2
    sun.data.angle = math.radians(18)
    sun.rotation_euler = (math.radians(28), math.radians(-24), math.radians(-28))
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = .35
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    master = MASTER
    bpy.ops.wm.save_as_mainfile(filepath=str(master))
    if renders:
        render_view("topdown", (0, -455, 1500), (0, 0, 0), 560, 700, 1600, True)
        render_view("isometric", (980, -1420, 1020), None, 1600, 1200, 1100, False,
                    target=(0, -455, 0))
        render_view("village", (108, -108, 96), None, 180, 1000, 740, False,
                    target=(0, 28, 0))
    bpy.ops.wm.save_as_mainfile(filepath=str(master))


def build_master_no_render():
    """Reopen the saved master and reappend optimized sources without changing cameras."""
    bpy.ops.wm.open_mainfile(filepath=str(MASTER))
    world_col = bpy.data.collections["PadangTunas_World_320x1200"]
    old_names = [name for name in bpy.data.collections.keys()
                 if any(name == f"{singular}_{i:02d}"
                        for category, singular in SINGULAR.items()
                        if category in ("bushes", "flowers", "mushrooms")
                        for i in range(1, BUILDERS[category][0] + 1))]
    for name in old_names:
        bpy.data.collections.remove(bpy.data.collections[name])
    optimized = [p for p in PLACEMENTS if p["category"] in ("bushes", "flowers", "mushrooms")]
    instances = sorted((obj for obj in world_col.objects if obj.type == "EMPTY" and obj.instance_type == "COLLECTION"),
                       key=lambda obj: int(obj.name.rsplit("_", 1)[1]))
    for p in PLACEMENTS:
        p["blender_object"] = instances[PLACEMENTS.index(p)].name
    for p in optimized:
        inst = bpy.data.objects[p["blender_object"]]
        inst.instance_collection = append_collection(p["name"])
    bpy.ops.wm.save_as_mainfile(filepath=str(MASTER))


def render_view(name, location, rotation, ortho, px, py, top=False, target=None):
    scene = bpy.context.scene
    bpy.ops.object.camera_add(location=location)
    cam = bpy.context.object
    cam.name = f"Camera_{name}"
    if top:
        cam.rotation_euler = rotation
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho
    else:
        cam.rotation_euler = (Vector(target)-cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho
    cam.data.clip_end = 4000
    scene.camera = cam
    scene.render.resolution_x = px
    scene.render.resolution_y = py
    scene.render.resolution_percentage = 100
    scene.render.filepath = str(PREVIEW / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)


def cframe(x, y, z, yaw=0):
    c, s = math.cos(yaw), math.sin(yaw)
    return [x, y, z, c, 0, s, 0, 1, 0, -s, 0, c]


def rojo_color(hex_color):
    h = hex_color.lstrip("#")
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def part(name, pos, size, color, material_name="SmoothPlastic", collide=False,
         shape="Block", yaw=0, transparency=0):
    properties = {"Anchored": True, "Size": size, "CFrame": cframe(*pos, yaw),
                  "Color": rojo_color(color), "Material": material_name, "CanCollide": collide,
                  "CanTouch": collide, "CanQuery": True, "CastShadow": transparency == 0,
                  "Transparency": transparency, "TopSurface": "Smooth", "BottomSurface": "Smooth"}
    if shape != "Block":
        properties["Shape"] = shape
    if shape == "Cylinder":
        properties["Size"] = [size[1], size[0], size[2]]
        properties["CFrame"] = [pos[0], pos[1], pos[2], 0, -1, 0, 1, 0, 0, 0, 0, 1]
    return {"Name": name, "$className": "Part", "$properties": properties}


def model(name, children):
    return {"Name": name, "$className": "Model", "$children": children}


def proxy(name, pos, size, shape="Block"):
    return part(name+"_SolidProxy", pos, size, "ffffff", collide=True, shape=shape, transparency=1)


def rojo_prop(p, index):
    name = f"{SINGULAR[p['category']].title()}_{index:03d}_{p['name']}"
    x, y, z = p["pos"]
    yaw, scale = p["yaw"], p["scale"]
    children = []
    proxies = []
    cat = p["category"]
    n = int(p["name"].split("_")[-1])
    palette = ["719252", "4f7955", "8b9554", "6a8580", "a4775b", "5e7770"]
    leaf = palette[(n-1)%len(palette)]
    wood, stone = "77583e", "7d796b"
    if cat == "trees":
        h = (11+n%4*1.5)*scale
        children += [part("Trunk", (x, y+h*.28, z), [1.3*scale,h*.56,1.3*scale], wood, "Wood", yaw=yaw),
                     part("Crown", (x,y+h*.78,z), [7*scale,7*scale,7*scale], leaf, "Grass", shape="Ball")]
        proxies.append(proxy("Trunk", (x,y+h*.25,z), [1.5*scale,h*.5,1.5*scale]))
    elif cat == "bushes":
        children.append(part("Foliage", (x,y+1.3*scale,z), [3.4*scale]*3, leaf, "Grass", shape="Ball"))
    elif cat == "flowers":
        children += [part("Stem", (x,y+.75,z), [.12,1.5,.12], "527447", "Grass"),
                     part("Bloom", (x,y+1.55,z), [.75,.75,.75], "e2ae6d", shape="Ball")]
    elif cat == "mushrooms":
        children += [part("Stem", (x,y+.8,z), [.4,1.6,.4], "e1d5b7"),
                     part("Cap", (x,y+1.65,z), [1.8,1.8,1.8], "cf795c", shape="Ball")]
    elif cat == "rocks":
        children.append(part("Stone", (x,y+1.1,z), [3.4*scale,2.2*scale,2.8*scale], stone, "Slate", yaw=yaw))
        proxies.append(proxy("Stone", (x,y+1.0,z), [3.0*scale,2*scale,2.5*scale]))
    elif cat == "fences":
        for dz in (-1.0, 1.0):
            children.append(part(f"Rail{dz}", (x,y+1.6+dz*.55,z), [8*scale,.3,.3], wood, "Wood", yaw=yaw))
        proxies.append(proxy("Fence", (x,y+1.5,z), [8*scale,3, .5]))
    elif cat in ("platforms", "bridges"):
        length = 13 if cat == "bridges" else 8
        size = [7,.4,length] if cat == "bridges" else [9,.4,7]
        children.append(part("Deck", (x,y+1,z), size, "876345", "WoodPlanks", yaw=yaw))
        proxies.append(proxy("Deck", (x,y+.85,z), size))
    elif cat == "arches":
        width = 15 if n == 1 else 19
        for side in (-1,1):
            px = x + side*width/2*math.cos(yaw)
            pz = z - side*width/2*math.sin(yaw)
            children.append(part(f"Pillar{side}", (px,y+3.8,pz), [.8,7.6,.9], wood, "Wood", yaw=yaw))
            proxies.append(proxy(f"Pillar{side}", (px,y+3.8,pz), [1,7.6,1]))
        children.append(part("Lintel", (x,y+7.3,z), [width+1.4,.8,1], wood, "Wood", yaw=yaw))
    elif cat == "signs":
        children += [part("Post", (x,y+1.8,z), [.42,3.6,.42], wood, "Wood"),
                     part("Board", (x,y+3.25,z), [5.6,1.65,.42], "8a6747", "Wood", yaw=yaw)]
    elif cat == "gardens":
        children.append(part("DecorativeSoil", (x,y+.25,z), [9,.5,6], "584435", "Ground", yaw=yaw))
        for row in (-1.5,0,1.5):
            children.append(part(f"Crop{row}", (x,y+1,z+row), [7,.7,.6], "6f914e", "Grass", yaw=yaw))
    elif cat == "houses":
        children += [part("Walls", (x,y+3.7,z), [13,6.6,10], "c7b488", "WoodPlanks", yaw=yaw),
                     part("Roof", (x,y+8,z), [15,3,12], "9e654e", "Slate", yaw=yaw),
                     part("Door", (x,y+2.2,z-5.1), [2.3,4.4,.3], "694b38", "Wood", yaw=yaw)]
        proxies.append(proxy("House", (x,y+3.7,z), [13,6.6,10]))
    elif cat == "terrain":
        children.append(part("Hummock", (x,y-.1,z), [9,1.2,8], "7d9159", "Grass", shape="Ball"))
    return model(name, children + proxies)


def build_rojo():
    ground_children = []
    for name, z, color in BIOMES:
        center_z, depth = (50, 190) if name == "Desa" else ((-950, 210) if name == "Mooncap Vale" else (z, 200))
        ground_children.append(part(f"Ground_{name}", (0,-2,center_z), [320,6,depth], color, "Grass", True))
    routes = [part("CentralWidePath", (0,1.035,-455), [16,.07,1200], "c2a77a", "Ground")]
    for i, (x,z) in enumerate(STATIONS):
        routes.append(part(f"StationFlat_{i+1}", (x,1.045,z), [50,.09,62], BIOMES[i+1][2], "Grass"))
        for dz in (0,-18,22):
            routes.append(part(f"SidePath_{i+1}_{dz}", (x/2,1.11,z+dz), [abs(x)+8,.08,8], "bda174", "Ground"))
        routes.append(part(f"StationLoop_{i+1}", (x,1.11,z+2), [8,.08,48], "bda174", "Ground"))
        routes.append(part(f"HabitatReserve_{i+1}", (x,1.17,z), [46,.03,56], BIOMES[i+1][2], "Grass", transparency=1))
    origin = [part("AreaLempar", (0,1.3,2), [12,.6,7], "ae8957", "WoodPlanks", True),
              part("RabbitMeadowReserve", (0,1.1,-16), [21,.12,21], "91ac5c", "Grass", shape="Cylinder"),
              {"Name":"Spawn", "$className":"SpawnLocation", "$properties":{
                  "Anchored":True,"Neutral":True,"Duration":0,"Size":[7,1,7],
                  "CFrame":cframe(0,1.5,16),"Color":rojo_color("9a835f"),"Material":"Ground",
                  "CanCollide":True,"CanTouch":True,"CanQuery":True,"Transparency":0}}]
    boundaries = [proxy("West", (-159.5,21,-455), [1,40,1200]),
                  proxy("East", (159.5,21,-455), [1,40,1200]),
                  proxy("North", (0,21,-1054.5), [320,40,1]),
                  proxy("South", (0,21,144.5), [320,40,1])]
    biome_children = [model(p["category"].title(), []) for p in []]
    categories = []
    for cat in BUILDERS:
        props = [rojo_prop(p,i+1) for i,p in enumerate(PLACEMENTS) if p["category"] == cat]
        categories.append({"Name":cat.title(),"$className":"Folder","$children":props})
    world = model("World", [
        {"Name":"Ground","$className":"Folder","$children":ground_children},
        {"Name":"Routes","$className":"Folder","$children":routes},
        {"Name":"Origin","$className":"Folder","$children":origin},
        {"Name":"Boundaries","$className":"Folder","$children":boundaries},
        {"Name":"Biomes","$className":"Folder","$children":categories},
    ])
    serialized = json.dumps(world, indent=2)
    WORLD.write_text(serialized, encoding="utf-8")
    # Compatibility copy for gameplay integration; canonical deliverable is WORLD.
    WORLD_COMPAT.write_text(serialized, encoding="utf-8")


def walk_instances(node):
    yield node
    for child in node.get("$children", []):
        yield from walk_instances(child)


def aabb_overlap(a, b):
    return all(a[0][i] < b[1][i] and a[1][i] > b[0][i] for i in range(3))


def qa(reports):
    world = json.loads(WORLD.read_text(encoding="utf-8"))
    instances = list(walk_instances(world))
    parts = [n for n in instances if n.get("$className") in ("Part", "SpawnLocation", "WedgePart")]
    scripts = [n["Name"] for n in instances if "Script" in n.get("$className", "")]
    unanchored = [n["Name"] for n in parts if not n.get("$properties",{}).get("Anchored")]
    grounds = [n for n in parts if n["Name"].startswith("Ground_")]
    measured_low = [min(n["$properties"]["CFrame"][axis]-n["$properties"]["Size"][axis]/2 for n in grounds) for axis in range(3)]
    measured_high = [max(n["$properties"]["CFrame"][axis]+n["$properties"]["Size"][axis]/2 for n in grounds) for axis in range(3)]
    ground_bounds = [measured_low, measured_high]
    ground_ok = (len(grounds)==6 and all(n["$properties"]["CanCollide"] for n in grounds)
                 and measured_low == [-160,-5,-1055] and measured_high == [160,1,145])
    lanes = []
    for x,z in [(0,-7)] + STATIONS:
        if (x,z)==(0,-7):
            lanes.append([[ -7,1,-20],[7,8,6]])
        else:
            lanes.append([[x-7,1,z-22],[x+7,8,z+9]])
    collisions = []
    for n in parts:
        props = n["$properties"]
        if not props.get("CanCollide") or n["Name"].startswith(("Ground_","AreaLempar","Spawn")):
            continue
        pos, size = props["CFrame"][:3], props["Size"]
        if props.get("Transparency",0)==1 and n["Name"].endswith("SolidProxy"):
            box = [[pos[i]-size[i]/2 for i in range(3)],[pos[i]+size[i]/2 for i in range(3)]]
            for li,lane in enumerate(lanes):
                if aabb_overlap(box,lane):
                    collisions.append({"part":n["Name"],"lane":li})
    expected = {cat:count for cat,(count,_) in BUILDERS.items()}
    file_counts = {cat:len(list((KIT/cat).glob("*.blend"))) for cat in BUILDERS}
    fbx_counts = {cat:len(list((EXPORT/cat).glob("*.fbx"))) for cat in BUILDERS}
    missing = [r["name"] for r in reports if not (ROOT/r["blend"]).is_file() or not (ROOT/r["fbx"]).is_file()]
    nonclosed = {r["name"]:r["boundary_edges"] for r in reports if r["boundary_edges"]}
    reserve_checks = []
    route_by_name = {n["Name"]:n for n in parts}
    central = route_by_name["CentralWidePath"]["$properties"]
    central_box = [[-8,1.0,-1055],[8,1.1,145]]
    connectivity = []
    for i,(x,z) in enumerate(STATIONS):
        reserve_checks.append({"station":i+1,"center":[x,1,z],"pad_target":[x,1,z-18],
                               "garden_target":[x-7,1,z+7],"flat_top":1,"reserved_size":[50,62]})
        checks = []
        for dz in (0,-18,22):
            p = route_by_name[f"SidePath_{i+1}_{dz}"]["$properties"]
            pos,size = p["CFrame"][:3],p["Size"]
            box = [[pos[a]-size[a]/2 for a in range(3)],[pos[a]+size[a]/2 for a in range(3)]]
            checks.append(aabb_overlap(box,central_box))
        loop = route_by_name[f"StationLoop_{i+1}"]["$properties"]
        lp,ls = loop["CFrame"][:3],loop["Size"]
        loop_box = [[lp[a]-ls[a]/2 for a in range(3)],[lp[a]+ls[a]/2 for a in range(3)]]
        for dz in (0,-18,22):
            p = route_by_name[f"SidePath_{i+1}_{dz}"]["$properties"]
            pos,size = p["CFrame"][:3],p["Size"]
            box = [[pos[a]-size[a]/2 for a in range(3)],[pos[a]+size[a]/2 for a in range(3)]]
            checks.append(aabb_overlap(box,loop_box))
        connectivity.append({"station":i+1,"central_and_loop_connections":checks,"connected":all(checks)})
    all_connected = all(c["connected"] for c in connectivity)
    result = {
        "status":"PASS" if ground_ok and all_connected and not scripts and not unanchored and not collisions and not missing and not nonclosed and file_counts==expected and fbx_counts==expected else "FAIL",
        "blender":bpy.app.version_string,"render_engine":"CYCLES","render_device":"CPU",
        "deliverables":{"master":"assets/day4/PadangTunas_Master.blend","world":"assets/day4/World.model.json",
                        "world_compatibility_copy":"World.model.json","exports":"assets/day4/exports/map","previews":"assets/day4/previews/map"},
        "roblox_geometry":"editable primitive stand-ins; generated Blender geometry is in the master and FBX exports",
        "world":{"ground_bounds_min_xyz":ground_bounds[0],"ground_bounds_max_xyz":ground_bounds[1],
                 "size_studs":[320,6,1200],"ground_top_y":1,"ground_piece_count":len(grounds),
                 "origin_pad_xz":[0,2],"rabbit_xz":[0,-16],"spawn_xyz":[0,1.5,16]},
        "stations":reserve_checks,"path_connectivity":connectivity,"throw_lane_count":len(lanes),"throw_lane_proxy_collisions":collisions,
        "asset_counts":file_counts,"fbx_counts":fbx_counts,"asset_total":len(reports),
        "foliage_budget_status":"PASS" if all((100 <= r["triangles"] <= (1800 if r["category"]=="trees" else 700))
                                                  for r in reports if r["category"] in ("trees","bushes","flowers","mushrooms")) else "FAIL",
        "foliage_triangle_ranges":{cat:[min(r["triangles"] for r in reports if r["category"]==cat),max(r["triangles"] for r in reports if r["category"]==cat)]
                                      for cat in ("trees","bushes","flowers","mushrooms")},
        "missing_assets":missing,"nonclosed_assets":nonclosed,"max_asset_triangles":max(r["triangles"] for r in reports),
        "world_instances":len(instances),"world_parts":len(parts),"scripts":scripts,"unanchored_parts":unanchored,
        "placement_count":len(PLACEMENTS),"placements":[{k:v for k,v in p.items() if k!="blender_object"} for p in PLACEMENTS],
        "previews":[str((PREVIEW/f).relative_to(ROOT)).replace("\\","/") for f in ("topdown.png","isometric.png","village.png")],
        "limitations":["Rojo model.json uses editable primitive visual stand-ins; Blender/FBX carry final modular mesh art.",
                       "No Studio playtest, runtime animal/pad creation, upload or publish performed.",
                       "Numeric QA is static geometry and lane clearance; device frame rate and live collisions require Studio."]
    }
    (KIT/"qa_report.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    summary = [f"# Day 4 map QA: {result['status']}","",
               f"- Blender: {result['blender']}; Cycles CPU only.",
               "- Ground bounds: X -160..160, Z -1055..145; top Y 1; size 320 x 1200 studs.",
               "- Origin pad X/Z: 0, 2. Rabbit target X/Z: 0, -16. Spawn XYZ: 0, 1.5, 16.",
               f"- Modular assets: {len(reports)} BLEND + {len(reports)} FBX; all closed meshes.",
               f"- Foliage budget: {result['foliage_budget_status']}; ranges {result['foliage_triangle_ranges']}.",
               f"- Static world: {len(parts)} anchored parts; {len(scripts)} scripts; {len(unanchored)} unanchored parts.",
               f"- Path connectivity: {sum(c['connected'] for c in connectivity)}/5 stations connected to central path and side loops.",
               f"- Throw lanes: {len(lanes)} checked; solid-proxy collisions: {len(collisions)}.",
               "- Habitat stations flat at Y 1; pad 18 studs north; garden offset X -7, Z +7.",
               "- Canonical master: `assets/day4/PadangTunas_Master.blend`.",
               "- Canonical Rojo world: `assets/day4/World.model.json`; root `World.model.json` remains a compatibility copy.",
               "- FBX exports: `assets/day4/exports/map`.",
               "- Previews: `assets/day4/previews/map/topdown.png`, `isometric.png`, `village.png`.","",
               "Limitations: Roblox Rojo geometry uses editable primitive stand-ins, not generated Blender meshes, because model.json cannot carry MeshId. Blender master and FBX exports contain the generated mesh art. No Studio playtest or upload."]
    (KIT/"qa_summary.md").write_text("\n".join(summary)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="placements"},indent=2),flush=True)
    if result["status"] != "PASS":
        raise RuntimeError("Map QA failed")


manifest = json.loads((KIT / "asset_manifest.json").read_text(encoding="utf-8"))
if "--no-render" in ARGS:
    reports = manifest
else:
    reports = export_assets()
if "--assets-only" not in ARGS:
    layout_assets()
    build_rojo()
    qa(reports)
    print("WORLD_AND_QA_READY", flush=True)
if "--no-render" in ARGS:
    build_master(renders=False)
else:
    build_master()
if "--assets-only" not in ARGS:
    qa(reports)
print("DAY4_MAP_COMPLETE", flush=True)
