"""Convert the VoxelCanyon Blender scene to native Roblox geometry for Rojo."""

import json
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector


OUTPUT = Path(__file__).resolve().parents[1] / "VoxelCanyon.model.json"
DEFAULT_COLOR = (0.6, 0.6, 0.6)
TERRAIN = {"Terrain", "Skywater Lagoon"}


def axes(vector):
    return Vector((vector.x, vector.z, -vector.y))


def numbers(values):
    return [round(float(value), 5) + 0.0 for value in values]


def instance(name, class_name, properties=None, children=()):
    node = {"Name": name, "ClassName": class_name}
    if properties:
        node["Properties"] = properties
    if children:
        node["Children"] = children
    return node


def frame(center, rotation=None, text=False):
    position = axes(center) - Vector((0, 1, 0))
    if rotation is None:
        return numbers(position) + [1, 0, 0, 0, 1, 0, 0, 0, 1]
    right = axes(rotation.col[0])
    up = axes(rotation.col[1 if text else 2])
    back = -axes(rotation.col[2 if text else 1])
    return numbers(position) + numbers(value for row in zip(right, up, back) for value in row)


def part(name, size, cframe, color, solid, material="SmoothPlastic", **properties):
    return instance(name, "Part", {
        "Size": numbers(max(0.05, value) for value in size),
        "CFrame": cframe,
        "Color": color,
        "Material": material,
        "Anchored": True,
        "CanCollide": solid,
        "CanQuery": solid,
        "CanTouch": False,
        **properties,
    })


def color(obj, index):
    material = obj.material_slots[index].material if index < len(obj.material_slots) else None
    if material is None:
        return DEFAULT_COLOR

    def srgb(channel):
        channel = max(0.0, min(channel, 1.0))
        return 12.92 * channel if channel < 0.0031308 else 1.055 * channel ** (1 / 2.4) - 0.055

    return numbers(srgb(channel) for channel in material.diffuse_color[:3])


def bounds(points):
    points = list(points)
    return (
        Vector(tuple(min(point[i] for point in points) for i in range(3))),
        Vector(tuple(max(point[i] for point in points) for i in range(3))),
    )


def block(obj, low, high, material_index, solid, local=False, name=None, material="SmoothPlastic"):
    center, size = (low + high) / 2, high - low
    rotation = None
    if local:
        size = [size[i] * obj.matrix_world.to_3x3().col[i].length for i in range(3)]
        center = obj.matrix_world @ center
        rotation = obj.matrix_world.to_quaternion().to_matrix()
    return part(name or obj.name, (size[0], size[2], size[1]), frame(center, rotation),
                color(obj, material_index), solid, material)


def terrain_parts(obj):
    low, high = bounds(obj.matrix_world @ Vector(corner) for corner in obj.bound_box)
    upward, sides = Counter(), Counter()
    for face in obj.data.polygons:
        if face.normal.z > 0.99:
            upward[face.material_index] += face.area
        elif abs(face.normal.z) < 0.1:
            sides[face.material_index] += face.area
    top_index = (upward or sides or Counter({0: 1})).most_common(1)[0][0]
    side_index = (sides or upward or Counter({0: 1})).most_common(1)[0][0]
    if high.z - low.z <= 2.5 or top_index == side_index:
        return [block(obj, low, high, top_index, True)]

    seam = high.z - 1
    under = high.copy()
    over = low.copy()
    under.z = over.z = seam
    return [
        block(obj, low, under, side_index, True, name="Base"),
        block(obj, over, high, top_index, True, name="Surface"),
    ]


def components(obj):
    """Find the disconnected voxel solids within a scenery object."""
    mesh = obj.data
    faces_by_vertex = [[] for _ in mesh.vertices]
    for face in mesh.polygons:
        for index in face.vertices:
            faces_by_vertex[index].append(face.index)

    pending = set(range(len(mesh.polygons)))
    for start in range(len(mesh.polygons)):
        if start not in pending:
            continue
        pending.remove(start)
        stack, vertices, materials = [start], set(), Counter()
        while stack:
            face = mesh.polygons[stack.pop()]
            materials[face.material_index] += face.area
            for index in face.vertices:
                if index in vertices:
                    continue
                vertices.add(index)
                for neighbor in faces_by_vertex[index]:
                    if neighbor in pending:
                        pending.remove(neighbor)
                        stack.append(neighbor)
        yield bounds(mesh.vertices[index].co for index in vertices), materials.most_common(1)[0][0]


def scenery_parts(obj, sample_every=1):
    return [
        block(obj, low, high, index, False, local=True, name=f"Block{number + 1}")
        for number, ((low, high), index) in enumerate(components(obj))
        if number % sample_every == 0
    ]


def sign(obj):
    low, high = bounds(Vector(corner) for corner in obj.bound_box)
    center = obj.matrix_world @ ((low + high) / 2)
    rotation = obj.matrix_world.to_quaternion().to_matrix()
    center += rotation.col[2] * 0.06
    scale = obj.matrix_world.to_scale()
    plate = part(obj.name, ((high.x - low.x) * scale.x, (high.y - low.y) * scale.y, 0.05),
                 frame(center, rotation, text=True), DEFAULT_COLOR, False, Transparency=1)
    text = instance("Lettering", "TextLabel", {
        "Size": {"UDim2": [[1, 0], [1, 0]]},
        "BackgroundTransparency": 1,
        "Text": obj.data.body,
        "TextColor3": color(obj, 0),
        "TextScaled": True,
        "Font": "GothamBold",
    })
    plate["Children"] = [instance("Sign", "SurfaceGui", {"Face": "Front", "MaxDistance": 180}, [text])]
    return plate


def convert_collection(collection):
    zones = collection.name[:2].isdigit() and "scenery" not in collection.name
    children = []
    for obj in sorted(collection.objects, key=lambda item: item.name):
        if obj.type == "FONT" and obj.data.body.strip():
            children.append(sign(obj))
        elif obj.type == "MESH":
            if " • studs" in obj.name:
                parts = scenery_parts(obj, sample_every=80)
            elif (
                (zones and "stepped entrances" not in obj.name)
                or collection.name == "Terrain"
                or (collection.name in TERRAIN and (obj.name == "Lagoon" or "Lagoon bank" in obj.name))
            ):
                parts = terrain_parts(obj)
            else:
                parts = scenery_parts(obj)
            if parts:
                children.append(instance(obj.name, "Model", children=parts))
    return instance(collection.name, "Model", children=children) if children else None


def main():
    if not bpy.data.filepath or "CourtyardGrass" not in bpy.context.scene.objects or "Sporehaven trail" not in bpy.context.scene.objects:
        raise SystemExit("Open VoxelCanyon_Realms.blend before running this converter")
    groups = [convert_collection(collection) for collection in bpy.data.collections]
    origin = instance("Origin", "Model", children=[
        part("AreaLempar", (12, 0.6, 7), frame(Vector((0, -2, 2.3))), (0.69, 0.54, 0.36), True, "WoodPlanks"),
        instance("Spawn", "SpawnLocation", {
            "Anchored": True, "Neutral": True, "Duration": 0, "Transparency": 1,
            "CanCollide": False, "Size": [6, 1, 6], "CFrame": frame(Vector((0, -15, 2.5))),
        }),
    ])
    world = instance("World", "Model", children=[origin, *(group for group in groups if group)])
    OUTPUT.write_text(json.dumps(world, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
