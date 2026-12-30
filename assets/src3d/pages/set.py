"""The hall that the pages outside the game are set in: one room, one light by day and one by night.

Units and axes as in docs/ART3D.md, in Blender's way: X right, Y away from the viewer, Z up. One unit
is about 4 cm. The table stands in the middle, its top at -0.3; the floor is at FLOOR.
"""

import math
import random
import urllib.request
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
MODELS = Path.home() / ".cache/comarca-models"  # unpack.ts puts them there
CACHE = Path.home() / ".cache/comarca-textures"
FLOOR = -18.0
WALL_X, WALL_Y, CEILING = 92.0, 64.0, 74.0
TOP = -0.3
BACK, SIDE = (-54, -18, 18, 54), (-36, 0, 36)

# Poly Haven, CC0: https://polyhaven.com/license. Listed in assets/LICENSES.md.
TEXTURES = {
    "medieval_blocks_05": 34,
    "oak_wood_planks": 26,
    "dark_wood": 20,
    "white_plaster_rough_01": 40,
    "velour_velvet": 9,
}
PLAYERS = {"blue": "#0e3cc4", "red": "#b00a20", "orange": "#ff8400", "white": "#f6f2ea"}


def rgb(value, alpha=1.0):
    """sRGB hex to the linear colour that Blender wants."""
    parts = [int(value[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return (*[c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts], alpha)


def texture(name, kind):
    """The file of a texture, fetched once into the cache."""
    file = CACHE / f"{name}_{kind}_1k.jpg"
    if not file.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        url = f"https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{name}/{file.name}"
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        file.write_bytes(urllib.request.urlopen(request, timeout=60).read())
    return bpy.data.images.load(str(file), check_existing=True)


# ------------------------------------------------------------ materials

_materials = {}


def surface(name, tint="#ffffff", amount=0.0, dark=1.0, scale=1.0, turn=0.0, bump=1.0):
    """A photographed surface, laid on from all six sides, so no mesh needs a UV map. `turn=90` for upright grain."""
    key = (name, tint, amount, dark, scale, turn, bump)
    if key in _materials:
        return _materials[key]
    m = _materials[key] = bpy.data.materials.new(name)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    out = n["Principled BSDF"]
    where = n.new("ShaderNodeTexCoord")
    place = n.new("ShaderNodeMapping")
    size = 1 / (TEXTURES[name] * scale)
    place.inputs["Scale"].default_value = (size, size, size)
    place.inputs["Rotation"].default_value = (0, math.radians(turn), 0)
    link(where.outputs["Object"], place.inputs["Vector"])

    def picture(kind, data):
        node = n.new("ShaderNodeTexImage")
        node.image = texture(name, kind)
        node.image.colorspace_settings.name = "Non-Color" if data else "sRGB"
        node.projection, node.projection_blend = "BOX", 0.15
        link(place.outputs[0], node.inputs[0])
        return node.outputs[0]

    mix = n.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs["Factor"].default_value = 1
    paint = n.new("ShaderNodeMix")
    paint.data_type = "RGBA"
    paint.inputs["Factor"].default_value = amount
    link(picture("diff", False), paint.inputs["A"])
    paint.inputs["B"].default_value = rgb(tint)
    link(paint.outputs["Result"], mix.inputs["A"])
    # Wear: hands, smoke and damp leave no wall and no board the same all over.
    wear, ramp = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeMapRange")
    wear.inputs["Scale"].default_value, wear.inputs["Detail"].default_value = 0.09, 5
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.3, 0.7
    ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = 0.55 * dark, 1.2 * dark
    link(where.outputs["Object"], wear.inputs["Vector"])
    link(wear.outputs[0], ramp.inputs["Value"])
    link(ramp.outputs[0], mix.inputs["B"])
    link(mix.outputs["Result"], out.inputs["Base Color"])
    link(picture("rough", True), out.inputs["Roughness"])
    normal = n.new("ShaderNodeBump")
    normal.inputs["Strength"].default_value = 0.55 * bump
    normal.inputs["Distance"].default_value = 0.35
    grey = n.new("ShaderNodeRGBToBW")
    link(picture("diff", True), grey.inputs[0])
    link(grey.outputs[0], normal.inputs["Height"])
    link(normal.outputs[0], out.inputs["Normal"])
    return m


def plain(colour, rough=0.6, metal=0.0, glow=0.0, name="plain"):
    key = (colour, rough, metal, glow)
    if key in _materials:
        return _materials[key]
    m = _materials[key] = bpy.data.materials.new(name)
    m.use_nodes = True
    out = m.node_tree.nodes["Principled BSDF"]
    out.inputs["Base Color"].default_value = rgb(colour)
    out.inputs["Roughness"].default_value = rough
    out.inputs["Metallic"].default_value = metal
    if glow:
        out.inputs["Emission Color"].default_value = rgb(colour)
        out.inputs["Emission Strength"].default_value = glow
    return m


def oak(dark=0.55, turn=0.0, scale=1.0):
    return surface("dark_wood", "#5c3a17", 0.55, dark, scale, turn)


def iron():
    return plain("#26211e", 0.45, 0.8, name="iron")


def brass():
    return plain("#b98a3a", 0.32, 1.0, name="brass")


# --------------------------------------------------------------- shapes


def mesh(name, bm, material, bevel=0.0):
    data = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(data)
    bm.free()
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    data.materials.append(material)
    if bevel:
        m = o.modifiers.new("bevel", "BEVEL")
        m.width, m.segments, m.limit_method = bevel, 2, "ANGLE"
    return o


def put(o, x=0, y=0, z=0, turn=0, tilt=(0, 0), scale=1):
    o.location = (x, y, z)
    o.rotation_euler = (math.radians(tilt[0]), math.radians(tilt[1]), math.radians(turn))
    o.scale = (scale,) * 3
    return o


def box(x, y, z, material, bevel=0.12, name="box"):
    """Stands on Z = 0."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = (v.co.x * x, v.co.y * y, (v.co.z + 0.5) * z)
    return mesh(name, bm, material, bevel)


def sheet(outline, thick, material, bevel=0.0, name="sheet", holes=()):
    """An outline in X and Z, `thick` deep along Y, with holes cut through it."""
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions, curve.fill_mode = "2D", "BOTH"
    curve.extrude, curve.bevel_depth = thick / 2 - bevel, bevel
    for points in (outline, *holes):
        line = curve.splines.new("POLY")
        line.points.add(len(points) - 1)
        for p, (x, z) in zip(line.points, points, strict=True):
            p.co = (x, z, 0, 1)
        line.use_cyclic_u = True
    o = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(o)
    data = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    for v in data.vertices:
        v.co = (v.co.x, -v.co.z, v.co.y)
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    data.materials.clear()
    data.materials.append(material)
    return o


def turned(profile, material, sides=32, name="turned", ring=False):
    """Turned on a lathe: (radius, height) from the bottom up. A `ring` is open in the middle."""
    bm = bmesh.new()
    rings = [
        [bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for a in (math.tau * i / sides for i in range(sides))]
        for r, z in profile
    ]
    for low, high in zip(rings, rings[1:], strict=False):
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new((low[i], low[j], high[j], high[i]))
    if not ring:
        bm.faces.new(rings[-1])
        bm.faces.new(rings[0][::-1])
    o = mesh(name, bm, material)
    for f in o.data.polygons:
        f.use_smooth = len(f.vertices) == 4
    return o


def arch(width, height, spring, steps=12, x=0.0, z=0.0):
    """A pointed arch: straight to `spring`, then two circles that meet at `height`."""
    half, rise = width / 2, height - spring
    r = (half * half + rise * rise) / (2 * half)
    end = math.atan2(rise, r - half)
    right = [(half - r + r * math.cos(end * i / steps), spring + r * math.sin(end * i / steps)) for i in range(steps + 1)]
    points = [(half, 0), *right, *[(-px, pz) for px, pz in right[-2::-1]], (-half, 0)]
    return [(px + x, pz + z) for px, pz in points]


def cloth(width, height, material, wave=0.5, folds=3, seed=1, name="cloth", tail=0.0):
    """Hangs from Z = 0 down, with folds that open towards the bottom. `tail` cuts it to a point."""
    rng = random.Random(seed)
    phase = rng.uniform(0, 6)
    bm = bmesh.new()
    nx, nz = 48, 40
    rows = []
    for j in range(nz + 1):
        v = j / nz
        row = []
        for i in range(nx + 1):
            u = i / nx * 2 - 1
            low = height + tail * (1 - abs(u))
            y = wave * (0.35 + v) * math.sin(u * math.pi * folds + phase + v * 0.8)
            row.append(bm.verts.new((u * width / 2 * (1 - 0.03 * v), y, -low * v)))
        rows.append(row)
    for a, b in zip(rows, rows[1:], strict=False):
        for i in range(nx):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    o = mesh(name, bm, material)
    for f in o.data.polygons:
        f.use_smooth = True
    m = o.modifiers.new("thick", "SOLIDIFY")
    m.thickness = 0.18
    return o


# ---------------------------------------------------------------- light


def aim(o, at):
    o.rotation_euler = (Vector(at) - o.location).to_track_quat("-Z", "Y").to_euler()
    return o


def light(kind, at, colour, power, size=1.0, to=(0, 0, 0), angle=0.8):
    data = bpy.data.lights.new(kind, kind)
    data.color, data.energy = rgb(colour)[:3], power
    if kind == "AREA":
        data.size = size
    elif kind == "SUN":
        data.angle = size
    else:
        data.shadow_soft_size = size
    if kind == "SPOT":
        data.spot_size, data.spot_blend = angle, 1
    o = bpy.data.objects.new(kind, data)
    bpy.context.scene.collection.objects.link(o)
    o.location = at
    o.visible_camera = False
    return aim(o, to)


def _fire():
    """Yellow at the foot, deep orange at the tip."""
    if "fire" in _materials:
        return _materials["fire"]
    m = _materials["fire"] = bpy.data.materials.new("fire")
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    where, split, ramp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeValToRGB")
    link(where.outputs["Generated"], split.inputs[0])
    link(split.outputs["Z"], ramp.inputs[0])
    ramp.color_ramp.elements[0].color = rgb("#ffb83a")
    ramp.color_ramp.elements[1].color = rgb("#ff3a04")
    ramp.color_ramp.elements.new(0.45).color = rgb("#ff8412")
    out = n["Principled BSDF"]
    out.inputs["Base Color"].default_value = (0, 0, 0, 1)
    link(ramp.outputs[0], out.inputs["Emission Color"])
    out.inputs["Emission Strength"].default_value = 1.5
    return m


def flame(x, y, z, size=1.0, power=0.0, material=None, lean=(0, 0), thin=1.0):
    body = turned(
        [(0.02, 0), (0.13, 0.1), (0.2, 0.28), (0.21, 0.45), (0.15, 0.75), (0.07, 1.1), (0.01, 1.45)],
        material or plain("#ffb04a", glow=22), 14, "flame",
    )
    put(body, x, y, z, tilt=lean)
    body.scale = (size * thin, size * thin, size)
    if power:
        light("POINT", (x, y, z + 0.7 * size), "#ff9d45", power, 0.35 * size)


def candle(x, y, z, height=3.0, r=0.55, lit=True, power=0.0):
    wax = plain("#e9d7ae", 0.45, name="wax")
    put(turned([(r * 1.1, 0), (r, 0.2), (r * 0.97, height - 0.1), (r * 0.8, height), (r * 0.5, height - 0.12)], wax, 20), x, y, z)
    if lit:
        flame(x, y, z + height, 0.75 * r / 0.5, power)


# ------------------------------------------------------------- furniture


def chair(x=0.0, y=0.0, turn=0.0, colour=None, z=FLOOR):
    """An oak chair with a tall pointed back. `colour`: a cloth of that player over the back."""
    parts = []
    frame, panel = oak(0.75, 90), oak(0.5, 90)
    w, top = 10.5, 31.0
    outline = arch(w, top, top - 6.5)
    inner = arch(w - 2.6, top - 1.9, top - 7.2)
    inner = [(px, max(pz, 13.2)) for px, pz in inner]
    parts.append(put(sheet(outline, 1.0, frame, 0.14, "back", [inner]), 0, 4.6))
    parts.append(put(sheet(inner, 0.4, panel, 0.0, "panel"), 0, 4.8))
    for i in (-1, 0, 1):
        parts.append(put(box(0.36, 0.5, 13.5 - abs(i) * 1.4, frame, 0.1), i * 2.0, 4.45, 13.2))
    parts.append(put(box(w - 2.4, 0.7, 0.5, frame, 0.1), 0, 4.35, 24.4))
    # A carved hexagon at the head: the island's own sign.
    six = [(1.25 * math.sin(math.tau * i / 6), 1.25 * math.cos(math.tau * i / 6)) for i in range(6)]
    parts.append(put(sheet(six, 0.7, brass(), 0.12, "hexagon"), 0, 4.3, 27.0))
    for side in (-1, 1):
        ball = turned([(0.35, 0), (0.5, 0.2), (0.3, 0.45), (0.72, 0.95), (0.66, 1.5), (0.05, 2.1)], frame, 16)
        parts.append(put(ball, side * (w / 2 - 0.45), 4.6, top - 6.7))
        parts.append(put(box(1.1, 1.1, 10.6, frame), side * (w / 2 - 0.55), -4.2))
        arm = put(box(1.2, 9.4, 0.8, frame, 0.2), side * (w / 2 - 0.55), 0.2, 16.0)
        parts += [arm, put(box(0.9, 0.9, 6.0, frame), side * (w / 2 - 0.55), -4.0, 10.4)]
    parts.append(put(box(w, 9.8, 0.9, frame, 0.2), 0, 0, 9.8))
    parts.append(put(box(w - 1.6, 8.6, 0.9, surface("velour_velvet", "#5e1518", 0.9, 0.9), 0.4), 0, -0.2, 10.6))
    if colour:
        dye = surface("velour_velvet", PLAYERS[colour], 0.88, 1.0)
        parts.append(put(cloth(6.6, 11.6, dye, 0.16, 2, 3, tail=1.8), 0, 3.95, 25.4))
        parts.append(put(turned([(0.24, 0), (0.24, 7.4)], brass(), 12), -3.7, 3.95, 25.4, tilt=(0, 90)))
    root = bpy.data.objects.new("chair", None)
    bpy.context.scene.collection.objects.link(root)
    for p in parts:
        p.parent = root
    put(root, x, y, z, turn)
    return root


def load(name, only=None):
    """The nodes of a landed model, or None while it is not here."""
    file = MODELS / f"{name}.glb"
    if not file.exists():
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(file))
    new = [o for o in bpy.data.objects if o not in before]
    if only:
        for o in new:
            if o.name.split(".")[0] not in only:
                bpy.data.objects.remove(o)
        new = [o for o in bpy.data.objects if o not in before]
    return new


def table(only=("table", "candle", "map", "nuts", "coins", "tankard", "dicecup")):
    """G7's table with what lies on it."""
    found = load("hall", (*only, "flame") if "candle" in only else only)
    if found is None:
        for i in range(8):
            put(box(33, 2.96, 1, oak(0.9, 0), 0.08), 0, -10.5 + i * 3, TOP - 1)
        return
    for o in found:
        if o.name.split(".")[0] == "flame":
            o.data.materials.clear()
            o.data.materials.append(plain("#ffb04a", glow=22))


# ----------------------------------------------------------------- room


def window(x, wall, width=15.0, low=6.0, high=56.0):
    """Leaded glass in a lancet, with a stone frame. `wall`: 'back' or 'left'."""
    stone = surface("white_plaster_rough_01", "#b8a383", 0.6, 0.8)
    outer, inner = arch(width + 5, high - low + 3.2, (high - low) * 0.62), arch(width, high - low, (high - low) * 0.6)
    parts = [put(sheet(outer, 2.4, stone, 0.3, "frame", [inner]), 0, -1.6)]
    lead = iron()
    parts.append(put(box(0.8, 0.9, high - low - 0.6, stone, 0.1), 0, 1.4))
    for i in range(1, 9):
        parts.append(put(box(width, 0.3, 0.22, lead, 0), 0, 1.6, i * (high - low) / 9.5))
    for i in (-3, -2, -1, 1, 2, 3):
        length = (high - low) * (1 - 0.055 * i * i / 1.4)
        parts.append(put(box(0.18, 0.3, length, lead, 0), i * width / 7.4, 1.6))
    parts.append(put(sheet([(-width / 2 - 5, -2.2), (width / 2 + 5, -2.2), (width / 2 + 5, 0), (-width / 2 - 5, 0)], 5, stone, 0.3), 0, -2.6))
    root = bpy.data.objects.new("window", None)
    bpy.context.scene.collection.objects.link(root)
    for p in parts:
        p.parent = root
    if wall == "back":
        return put(root, x, WALL_Y, low)
    return put(root, -WALL_X, x, low, 90)


def wall_with(openings, length, material):
    outline = [(-length / 2, FLOOR), (length / 2, FLOOR), (length / 2, CEILING), (-length / 2, CEILING)]
    return sheet(outline, 5, material, 0, "wall", openings)


def shield(x, y, z, colour, size=5.0, turn=0):
    """A round shield of a player: colour, and the mark that says it without colour."""
    dye, rim = surface("dark_wood", PLAYERS[colour], 0.82, 1.0, 1.4), brass()
    parts = [
        put(turned([(size, 0), (size, 0.5), (size * 0.6, 1.1), (size * 0.2, 1.3)], dye, 40), 0, 0, 0, tilt=(90, 0)),
        put(turned([(size * 1.0, 0), (size * 1.07, 0.35), (size * 1.0, 0.75), (size * 0.93, 0.55)], iron(), 40, ring=True), 0, 0, 0, tilt=(90, 0)),
        put(turned([(size * 0.3, 1.1), (size * 0.28, 1.5), (size * 0.14, 2.0), (0.05, 2.15)], rim, 24), 0, 0, 0, tilt=(90, 0)),
    ]
    mark = plain("#f0e2be" if colour != "white" else "#2b2230", 0.6)
    s = size
    bars = {
        "blue": [(i * s * 0.36, 0, s * 0.1, s * 1.1) for i in (-1, 1)],
        "red": [(0, 0, s * 1.6, s * 0.12)],
        "orange": [(0, s * 0.5, s * 0.9, s * 0.11), (0, -s * 0.5, s * 0.9, s * 0.11)],
        "white": [(dx * s * 0.5, dz * s * 0.5, s * 0.16, s * 0.16) for dx in (-1, 1) for dz in (-1, 1)],
    }[colour]
    for bx, bz, bw, bh in bars:
        parts.append(put(box(bw, 1.2, bh, mark, 0.05), bx, -0.9, bz - bh / 2))
    root = bpy.data.objects.new("shield", None)
    bpy.context.scene.collection.objects.link(root)
    for p in parts:
        p.parent = root
    return put(root, x, y, z, turn)


def banner(x, y, z, width=13.0, height=34.0, colour="#6e1417", turn=0):
    rod = put(turned([(0.35, 0), (0.35, width + 3)], iron(), 12), x - (width + 3) / 2, y, z, tilt=(0, 90))
    rod.name = "rod"
    put(cloth(width, height, surface("velour_velvet", colour, 0.9, 0.85, 2), 0.8, 2.4, 5, tail=6), x, y - 0.2, z, turn)
    six = [(3.6 * math.sin(math.tau * i / 6), 3.6 * math.cos(math.tau * i / 6)) for i in range(6)]
    hole = [(2.6 * math.sin(math.tau * i / 6), 2.6 * math.cos(math.tau * i / 6)) for i in range(6)]
    gold = plain("#b98a3a", 0.5, 0.6)
    put(sheet(six, 0.1, gold, 0, "sign", [hole]), x, y - 2.2, z - height * 0.42)
    put(sheet([(a * 0.42, b * 0.42) for a, b in six], 0.1, gold), x, y - 2.2, z - height * 0.42)


def hearth(x, lit):
    """On the right wall: a stone fireplace with a fire at night, and embers by day."""
    stone = surface("medieval_blocks_05", "#8d7a62", 0.25, 0.75, 0.8)
    turn = -90
    mouth = arch(26, 27, 14)
    outline = [(-22, 0), (22, 0), (22, 34), (-22, 34)]
    put(sheet(outline, 9, stone, 0.3, "hearth", [mouth]), WALL_X - 6, x, FLOOR, turn)
    put(box(50, 13, 2.6, surface("white_plaster_rough_01", "#a18c6d", 0.5, 0.7), 0.3), WALL_X - 7, x, FLOOR + 34, turn)
    put(box(34, 7, CEILING, stone, 0.3), WALL_X - 3, x, FLOOR + 36, turn)
    rng = random.Random(4)
    for i in range(5):
        log = turned([(1.5, 0), (1.5, 15)], surface("dark_wood", "#1c100a", 0.6, 0.5), 10)
        put(log, WALL_X - 6 + rng.uniform(-2, 2), x - 7 + rng.uniform(-1, 1), FLOOR + 1.5 + i * 1.3, rng.uniform(-14, 14), (-90, 0))
    for _ in range(34 if lit else 9):
        out = rng.uniform(-1, 1)
        high = (1 - abs(out) ** 1.6) * rng.uniform(6, 11) + 1.5 if lit else rng.uniform(1, 2.6)
        lean = (rng.uniform(-9, 9), rng.uniform(-9, 9))
        flame(WALL_X - 6 + rng.uniform(-2.5, 1), x + out * 7.5, FLOOR + rng.uniform(4, 7), high, 0, _fire(), lean, rng.uniform(0.45, 0.8))
    if lit:
        light("POINT", (WALL_X - 13, x, FLOOR + 10), "#ff7a2a", 60000, 4)


def sconce(x, y, z, power):
    """Three candles on an iron arm of the wall."""
    put(turned([(0.5, 0), (3.4, 0.6), (3.6, 1.1), (0.4, 0.9)], iron(), 24), x, y, z)
    put(box(1.2, 5, 1, iron(), 0.2), x, y + 2, z - 0.8)
    for dx, high in ((-1.9, 3.4), (0, 4.6), (1.9, 3.0)):
        candle(x + dx, y, z + 0.9, high, 0.62)
    light("POINT", (x, y - 1.5, z + 8), "#ff9f4e", power, 1.2)


def chandelier(x, y, z, r=17.0, lit=False, power=0.0):
    ring = turned([(r, 0), (r + 0.6, 0), (r + 0.6, 1.4), (r, 1.4), (r, 0)], iron(), 48, ring=True)
    put(ring, x, y, z)
    for i in range(8):
        a = math.tau * i / 8
        px, py = x + r * math.cos(a), y + r * math.sin(a)
        put(turned([(0.3, 0), (1.3, 0.5), (1.4, 0.7)], iron(), 14), px, py, z + 1.2)
        candle(px, py, z + 1.8, 3.6, 0.6, lit)
    for i in range(4):
        a = math.tau * i / 4 + 0.4
        start, end = Vector((x + r * math.cos(a), y + r * math.sin(a), z + 1)), Vector((x, y, z + 26))
        rope = turned([(0.16, 0), (0.16, (end - start).length)], iron(), 6)
        rope.location = start
        rope.rotation_euler = (end - start).to_track_quat("Z", "Y").to_euler()
    if power:
        light("POINT", (x, y, z + 5), "#ffa24e", power, 9)


def boards(width, height, y, z=FLOOR, seed=2, x=0):
    """Upright boards, cut by hand: none has the width, the depth or the colour of the next."""
    rng = random.Random(seed)
    at = -width / 2
    while at < width / 2:
        wide = rng.uniform(5.5, 9.5)
        plank = box(wide - rng.uniform(0.15, 0.4), 1.4, height, oak(rng.choice([0.42, 0.52, 0.6, 0.72]), 90), 0.22)
        put(plank, x + at + wide / 2, y + rng.uniform(-0.25, 0.25), z)
        for part in (0.12, 0.88):
            for side in (-0.28, 0.28):
                nail = turned([(0.24, 0), (0.18, 0.16), (0.02, 0.24)], iron(), 8)
                put(nail, x + at + wide * (0.5 + side), y - 0.95, z + height * part, tilt=(90, 0))
        at += wide


def barrel(x, y, scale=1.0):
    staves = [(5.2, 0), (6.2, 4), (6.6, 8), (6.2, 12), (5.2, 16), (4.7, 16), (4.7, 15.2)]
    parts = [turned(staves, oak(0.8, 90), 28)]
    for z, r in ((1.6, 5.75), (5.2, 6.42), (10, 6.5), (13.8, 5.9)):
        parts.append(turned([(r, z), (r + 0.14, z), (r + 0.14, z + 1), (r, z + 1)], iron(), 28, ring=True))
    return group(parts, x, y, FLOOR, scale=scale)


DOOR = {"width": 40.0, "height": 62.0, "spring": 40.0}


def shell(night):
    """Walls, floor, beams, windows and what hangs there. The door is in the front wall, behind the viewer."""
    stone = surface("medieval_blocks_05", "#9a8468", 0.2, 0.62)
    lancet = [arch(15, 50, 30, x=x, z=6) for x in BACK]
    put(wall_with(lancet, WALL_X * 2 + 10, stone), 0, WALL_Y + 2.5)
    side = [arch(15, 50, 30, x=x, z=6) for x in SIDE]
    put(wall_with(side, WALL_Y * 2 + 10, stone), -WALL_X - 2.5, 0, 0, 90)
    put(wall_with([], WALL_Y * 2 + 10, stone), WALL_X + 2.5, 0, 0, 90)
    door = arch(DOOR["width"], DOOR["height"], DOOR["spring"], z=FLOOR + 0.01)
    put(wall_with([door], WALL_X * 2 + 10, stone), 0, -WALL_Y - 2.5)
    for x in BACK:
        window(x, "back")
    for y in SIDE:
        window(y, "left")
    put(box(WALL_X * 2, WALL_Y * 2, 1, surface("medieval_blocks_05", "#4a3626", 0.45, 0.45, 1.5), 0), 0, 0, FLOOR - 1)
    put(box(WALL_X * 2, WALL_Y * 2, 1, oak(0.3), 0), 0, 0, CEILING)
    for y in (-48, -16, 16, 48):
        put(box(WALL_X * 2, 6, 7, oak(0.5), 0.5), 0, y, CEILING - 9)
    for x in (-35, 0, 35):
        put(box(4, WALL_Y * 2, 4, oak(0.45, 90), 0.4), x, 0, CEILING - 4)
    # Planks up to the height of a person.
    boards(WALL_X * 2, 22, WALL_Y - 0.7)
    for x in (-74, 74):
        shelf(x, WALL_Y - 6, 6, 24, round(x))
        barrel(x - 6, WALL_Y - 9)
        barrel(x + 6, WALL_Y - 8, 0.85)
    put(box(WALL_X * 2, 2.4, 1.8, oak(0.6), 0.3), 0, WALL_Y - 1.2, FLOOR + 22)
    for x, colour in ((-36, "#6e1417"), (0, "#173a5e"), (36, "#6e1417")):
        banner(x, WALL_Y - 2, 56, 13, 30, colour)


def daylight():
    world(("#a9c4e6", 1.1))
    for x in BACK:
        light("AREA", (x, WALL_Y + 6, 38), "#f3e8d6", 42000, 20, (x * 0.5, 0, 0))
    light("SUN", (-80, 52, 62), "#ffd9a0", 9, 0.02, (0, 0, 6))
    # The high window of the contract: it falls across the table.
    light("SPOT", (-40, 26, 50), "#ffe2b4", 260000, 2.5, (0, 0, 0), 0.62)
    light("AREA", (0, 20, 68), "#ffd2a0", 60000, 90, (0, 0, 0))


def nightlight():
    world(("#1a2a52", 0.5))
    for x in BACK:
        light("AREA", (x, WALL_Y + 6, 38), "#5f83d8", 16000, 20, (x * 0.6, 0, 0))
    light("POINT", (-8.1, 7.2, 4.6), "#ff9a42", 5200, 0.6)
    light("SPOT", (-22, 12, 38), "#ffb468", 90000, 4, (0, 0, 0), 0.75)
    light("AREA", (40, -30, 20), "#ff8a3c", 6000, 26, (0, 0, 0))


def world(sky):
    w = bpy.data.worlds.new("sky")
    bpy.context.scene.world = w
    w.use_nodes = True
    ground = w.node_tree.nodes["Background"]
    ground.inputs[0].default_value, ground.inputs[1].default_value = rgb(sky[0]), sky[1]


# --------------------------------------------------------------- picture


def camera(at, to, angle, shift=(0.0, 0.0), blur=None):
    data = bpy.data.cameras.new("camera")
    data.angle, data.clip_end = math.radians(angle), 1000
    data.shift_x, data.shift_y = shift
    if blur:
        data.dof.use_dof = True
        data.dof.focus_distance, data.dof.aperture_fstop = blur
    o = bpy.data.objects.new("camera", data)
    bpy.context.scene.collection.objects.link(o)
    o.location = at
    bpy.context.scene.camera = aim(o, to)
    return o


def shoot(out, width, height, samples, exposure=0.0, clear=False):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    c = s.cycles
    c.samples, c.use_denoising, c.max_bounces, c.diffuse_bounces = samples, True, 6, 3
    c.use_adaptive_sampling, c.adaptive_threshold = True, 0.03
    c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = 4, False, False
    s.render.threads_mode, s.render.threads = "FIXED", 2
    s.render.resolution_x, s.render.resolution_y = width, height
    s.render.film_transparent = clear
    s.render.image_settings.color_mode = "RGBA" if clear else "RGB"
    s.view_settings.view_transform, s.view_settings.look = "AgX", "AgX - Medium High Contrast"
    s.view_settings.exposure = exposure
    s.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _materials.clear()


# ------------------------------------------------- places of the other pages


def writing(width, height, seed, ink="#3a2618", rows=9, name="ink"):
    """Lines of a hand that cannot be read, standing in the X Z plane."""
    rng = random.Random(seed)
    bm = bmesh.new()
    for j in range(rows):
        z, x = height / 2 - (j + 0.7) * height / rows, -width / 2
        end = width / 2 - (rng.uniform(0, width * 0.5) if j == rows - 1 else rng.uniform(0, width * 0.06))
        while x < end:
            long = min(rng.uniform(0.05, 0.16) * width, end - x)
            tall = height / rows * 0.17
            face = [bm.verts.new((x + a * long, 0, z + b * tall)) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
            bm.faces.new(face)
            x += long + 0.025 * width
    return mesh(name, bm, plain(ink, 0.9))


def group(parts, x=0, y=0, z=0, turn=0, tilt=(0, 0), scale=1):
    root = bpy.data.objects.new("group", None)
    bpy.context.scene.collection.objects.link(root)
    for p in parts:
        p.parent = root
    return put(root, x, y, z, turn, tilt, scale)


def parchment(tint="#e3cd97"):
    return surface("white_plaster_rough_01", tint, 0.86, 1.0, 0.3)


def notice(x, y, z, width, height, seed, seal="#8f1d18", turn=0):
    """A letter on the notice board: a nail at the top, wax at the foot."""
    rng = random.Random(seed)
    edge = []
    corners = [(-width / 2, -height / 2), (width / 2, -height / 2), (width / 2, height / 2), (-width / 2, height / 2)]
    for (ax, az), (bx, bz) in zip(corners, corners[1:] + corners[:1], strict=True):
        for i in range(9):
            t = i / 9
            edge.append((ax + (bx - ax) * t + rng.uniform(-0.12, 0.12), az + (bz - az) * t + rng.uniform(-0.12, 0.12)))
    parts = [
        sheet(edge, 0.12, parchment(rng.choice(["#e6d09a", "#dcc48b", "#ead9ac"])), 0, "letter"),
        put(writing(width * 0.76, height * 0.6, seed), 0, -0.1, height * 0.06),
        put(turned([(0.3, 0), (0.36, 0.2), (0.02, 0.42)], iron(), 10), 0, -0.05, height / 2 - 0.6, tilt=(90, 0)),
    ]
    if seal:
        parts.append(put(turned([(0.95, 0), (0.9, 0.24), (0.62, 0.3), (0.55, 0.2)], plain(seal, 0.3), 18), width * 0.28, -0.05, -height / 2 + 1.2, tilt=(90, 0)))
    return group(parts, x, y - 0.14 * seed, z, 0, (0, turn))


def notice_board(y):
    frame = oak(0.75)
    for i in range(10):
        put(box(6.05, 1, 36, oak(0.72 + 0.07 * (i % 3), 90), 0.18), -27 + i * 6, y, 2)
    for z in (0.5, 37.5):
        put(box(66, 2.4, 3, frame, 0.4), 0, y - 0.6, z)
    for x in (-31.5, 31.5):
        put(box(3, 2.4, 40, frame, 0.4), x, y - 0.6, 0.5)
    roof = [(-37, 0), (37, 0), (30, 7), (-30, 7)]
    put(sheet(roof, 7, oak(0.55), 0.3), 0, y - 2, 41)
    letters = [
        (-23, 26, 11, 15, "#8f1d18", 3), (-10, 29, 9, 10, None, -4), (3, 25, 13, 17, "#1d3f7a", 2),
        (17, 28, 10, 12, "#8f1d18", -2), (-20, 11, 12, 9, None, -3), (-6, 13, 9, 13, "#a9781c", 4),
        (22, 12, 12, 14, None, 3), (10, 10, 8, 8, "#8f1d18", -5),
    ]
    for i, (x, z, w, h, seal, turn) in enumerate(letters):
        notice(x, y - 0.8, z + 1, w, h, i, seal, turn)


def book(x, y, z, turn=0, scale=1.0):
    """The open ledger: two thick halves of pages that curve into the middle."""
    parts = [box(27.5, 19, 0.5, plain("#5a1c16", 0.55, name="leather"), 0.2)]
    for side in (-1, 1):
        bm = bmesh.new()
        n, rows = 22, []
        for i in range(n + 1):
            t = i / n
            high = 1.7 * math.sin(min(1, t * 3.2) * math.pi / 2) - 0.45 * t
            rows.append([bm.verts.new((side * t * 13, dy * 8.9, h)) for dy, h in ((-1, 0.5), (-1, 0.5 + high), (1, 0.5 + high), (1, 0.5))])
        for a, b in zip(rows, rows[1:], strict=False):
            for i in range(3):
                bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
        bm.faces.new(rows[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        parts.append(mesh("pages", bm, parchment("#ead8a8")))
        for k, (w, dx) in enumerate(((6.6, 5.4), (1.8, 10.9))):
            parts.append(put(writing(w, 13.5, 7 + k + side, rows=13), side * dx, -0.6, 2.27 - 0.03 * dx, tilt=(-90, side * 2)))
        parts.append(put(box(9.5, 0.1, 0.02, plain("#8f1d18", 0.8), 0), side * 7, 7.2, 2.2, tilt=(0, side * 2)))
    parts.append(put(box(0.9, 25, 0.06, surface("velour_velvet", "#8f1d18", 0.9), 0), 0.4, -3, 0.95))
    return group(parts, x, y, z, turn, scale=scale)


def quill(x, y, z):
    vane = [(0, 0), (0.7, 1.4), (1.25, 4.5), (1.15, 8), (0.3, 11.5), (-0.55, 8.4), (-0.75, 4.6), (-0.4, 1.6)]
    feather = [
        put(sheet(vane, 0.06, plain("#ece4d2", 0.8), 0, "feather"), 0, 0, 4),
        turned([(0.05, 0), (0.12, 0.8), (0.12, 5), (0.03, 15.4)], plain("#cfc0a0", 0.5), 8),
    ]
    group(feather, x, y, z + 0.6, 30, (16, 24))
    put(turned([(1.9, 0), (2.1, 0.5), (1.9, 2.2), (0.9, 2.9), (0.9, 3.5), (1.2, 3.7), (0.7, 3.6), (0.7, 2)], plain("#2d3b45", 0.25), 28), x, y, z)


def shelf(x, y, z, length, seed):
    """A board with books and jars on it."""
    rng = random.Random(seed)
    put(box(length, 9, 1.2, oak(0.7), 0.2), x, y, z)
    at = x - length / 2 + 2
    while at < x + length / 2 - 4:
        if rng.random() < 0.16:
            put(turned([(1.6, 0), (2.4, 1.2), (2.3, 4), (1.2, 5.4), (1.5, 6)], plain(rng.choice(["#7c4a2b", "#3d5a52", "#a88455"]), 0.4), 24), at + 2.4, y, z + 1.2)
            at += 6
            continue
        thick, high = rng.uniform(1.3, 2.6), rng.uniform(8, 11.5)
        skin = plain(rng.choice(["#5a1c16", "#2b3a2a", "#3a2a52", "#6b4a24", "#24364f", "#74552f"]), 0.6)
        put(box(thick, rng.uniform(5.5, 7), high, skin, 0.25), at + thick / 2, y - 0.4, z + 1.2, tilt=(0, rng.choice([0, 0, 0, 4])))
        for k in (0.2, 0.78):
            put(box(thick + 0.04, 0.1, 0.3, brass(), 0), at + thick / 2, y - 3.95, z + 1.2 + high * k)
        at += thick + 0.12


def lantern(x, y, z, lit, power):
    for i in range(6):
        a = math.tau * i / 6
        put(box(0.35, 0.35, 7, iron(), 0), x + 2.1 * math.cos(a), y + 2.1 * math.sin(a), z)
    put(turned([(2.6, 0), (2.6, 0.5)], iron(), 6), x, y, z - 0.3)
    put(turned([(2.9, 0), (2.5, 0.7), (1, 2.6), (0.4, 3), (0.4, 4)], iron(), 6), x, y, z + 7)
    candle(x, y, z + 0.2, 2.6, 0.8, lit)
    if power:
        light("POINT", (x, y - 1, z + 4), "#ff9d45", power, 1.4)


def door_leaf(side, open_by=0.0):
    """Half of the pointed oak door, hung on its own side."""
    w, h, spring = DOOR["width"], DOOR["height"], DOOR["spring"]
    right = [p for p in arch(w, h, spring) if p[0] > 0.001]
    half = [(side * px, pz) for px, pz in [*right, (0, h), (0, 0)]]
    parts = [sheet(half, 1.6, oak(0.62, 90, 1.3), 0.1, "leaf")]
    for i in range(1, 5):
        x = side * i * w / 10
        parts.append(put(box(0.22, 0.4, spring + 6, plain("#120a06", 0.9), 0), x, -0.75, 1))
    for z in (9, 26, 41):
        parts.append(put(box(w / 2 - 2.5, 0.5, 2, iron(), 0.12), side * (w / 4 + 0.6), -1, z))
        for i in range(5):
            parts.append(put(turned([(0.55, 0), (0.45, 0.4), (0.05, 0.65)], iron(), 10), side * (3.4 + i * 3.8), -1.2, z + 1, tilt=(90, 0)))
    ring = turned([(1.9, 0), (2.4, 0.25), (1.9, 0.5), (1.5, 0.25), (1.9, 0)], iron(), 28, ring=True)
    parts.append(put(ring, side * 3.6, -1.5, 21, tilt=(90, 0)))
    for p in parts:
        p.location.x -= side * w / 2
    return group(parts, side * w / 2, -WALL_Y - 2, FLOOR, side * open_by)


def playing_card(folder, name, x, y, z, turn):
    """A card of the game with its own painted face, 2 to 3."""
    file = next(iter(sorted(folder.glob(f"{name}@2x.webp"))), None)
    m = plain("#efe0b8", 0.5) if file is None else bpy.data.materials.new(name)
    if file:
        m.use_nodes = True
        n = m.node_tree.nodes
        picture = n.new("ShaderNodeTexImage")
        picture.image = bpy.data.images.load(str(file))
        m.node_tree.links.new(picture.outputs[0], n["Principled BSDF"].inputs["Base Color"])
        n["Principled BSDF"].inputs["Roughness"].default_value = 0.5
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new()
    corners = ((0, 0), (1, 0), (1, 1), (0, 1))
    face = bm.faces.new([bm.verts.new(((a - 0.5) * 1.9, (b - 0.5) * 2.85, 0)) for a, b in corners])
    for loop, at in zip(face.loops, corners, strict=True):
        loop[uv].uv = at
    o = put(mesh(name, bm, m), x, y, z, turn)
    thick = o.modifiers.new("thick", "SOLIDIFY")
    thick.thickness = 0.03
    return o
