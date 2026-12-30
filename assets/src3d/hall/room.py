"""The room behind the table: a low shell with a picture of the detailed room, blurred as by a lens."""
import math
from pathlib import Path

import bpy
import numpy as np

EYE = (0.0, 7.0, 14.0)  # the picture is taken from here, near the tilted camera
WALLS = (-48.0, 48.0, -44.0, 46.0)  # x0, x1, z0, z1
FLOOR, CEILING = -18.0, 52.0
WIDE, HIGH = 200.0, 100.0  # degrees that the picture covers, around -Z and the horizon


def uv(p):
    d = np.array(p, float) - EYE
    a = math.degrees(math.atan2(d[0], -d[2]))
    e = math.degrees(math.atan2(d[1], math.hypot(d[0], d[2])))
    return min(max(0.5 + a / WIDE, 0), 1), min(max(0.5 + e / HIGH, 0), 1)


def shell():
    from models import Mesh

    m = Mesh()
    x0, x1, z0, z1 = WALLS

    def plane(o, a, b, n, k):
        o, a, b = (np.array(q, float) for q in (o, a, b))
        pts = [[tuple(o + a * i / n + b * j / k) for i in range(n + 1)] for j in range(k + 1)]
        m.grid(pts, [[uv(p) for p in row] for row in pts])

    w, d, h = x1 - x0, z1 - z0, CEILING - FLOOR
    plane((x0, FLOOR, z0), (w, 0, 0), (0, h, 0), 14, 12)
    plane((x0, FLOOR, z1), (0, 0, -d), (0, h, 0), 12, 10)
    plane((x1, FLOOR, z0), (0, 0, d), (0, h, 0), 12, 10)
    plane((x0, FLOOR, z1), (w, 0, 0), (0, 0, -d), 14, 14)
    plane((x0, CEILING, z0), (w, 0, 0), (0, 0, d), 10, 10)
    return m


# ------------------------------------------------- the room that is only in the picture


def at(x, y, z):
    return (x, -z, y)


def material(name, colour, rough=0.8, glow=0.0, picture=None, size=26.0, bump=0.0, turn=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*colour, 1)
    bsdf.inputs["Roughness"].default_value = rough
    if glow:
        bsdf.inputs["Emission Color"].default_value = (*colour, 1)
        bsdf.inputs["Emission Strength"].default_value = glow
    if picture:
        where = nt.nodes.new("ShaderNodeNewGeometry")
        scale = nt.nodes.new("ShaderNodeMapping")
        scale.inputs["Scale"].default_value = (1 / size,) * 3
        if turn:
            scale.inputs["Rotation"].default_value = turn
        im = nt.nodes.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(str(Path(__file__).parent / "cc0" / picture), check_existing=True)
        im.projection, im.projection_blend = "BOX", 0.2
        tint = nt.nodes.new("ShaderNodeMix")
        tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"
        tint.inputs[0].default_value = 1
        tint.inputs[7].default_value = (*colour, 1)
        nt.links.new(where.outputs["Position"], scale.inputs["Vector"])
        nt.links.new(scale.outputs[0], im.inputs["Vector"])
        nt.links.new(im.outputs[0], tint.inputs[6])
        nt.links.new(tint.outputs[2], bsdf.inputs["Base Color"])
        if bump:
            node = nt.nodes.new("ShaderNodeBump")
            node.inputs["Strength"].default_value = bump
            node.inputs["Distance"].default_value = 0.8
            nt.links.new(im.outputs[0], node.inputs["Height"])
            nt.links.new(node.outputs[0], bsdf.inputs["Normal"])
    return mat


def solid(name, verts, faces, mat, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([at(*v) for v in verts], [], faces)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if smooth:
        me.shade_smooth()
    return ob


def box(a, b, mat, turn=0.0):
    x0, y0, z0 = a
    x1, y1, z1 = b
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    c, s = math.cos(turn), math.sin(turn)
    v = []
    for x, y, z in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                    (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)):
        dx, dz = x - cx, z - cz
        v.append((cx + dx * c + dz * s, y, cz - dx * s + dz * c))
    return solid("box", v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (0, 4, 7, 3)], mat)


def turned(profile, centre, mat, seg=20):
    v, f = [], []
    for r, y in profile:
        for i in range(seg):
            a = 2 * math.pi * i / seg
            v.append((centre[0] + r * math.sin(a), centre[1] + y, centre[2] + r * math.cos(a)))
    for j in range(len(profile) - 1):
        for i in range(seg):
            k = (i + 1) % seg
            f.append((j * seg + i, j * seg + k, (j + 1) * seg + k, (j + 1) * seg + i))
    return solid("turned", v, f, mat, True)


def arch(cx, half, low, spring):
    """Outline of a pointed window, from the lower left."""
    pts = [(cx - half, low), (cx + half, low)]
    r = 2 * half
    pts += [(cx - half + r * math.cos(a), spring + r * math.sin(a)) for a in np.linspace(0, math.pi / 3, 9)]
    pts += [(cx + half - r * math.cos(a), spring + r * math.sin(a)) for a in np.linspace(math.pi / 3, 0, 9)[1:]]
    return pts


def pierced(outline, holes, deep, mat, front):
    """A wall or a tracery: a flat outline with holes, `deep` thick, its face at z = front."""
    cu = bpy.data.curves.new("wall", "CURVE")
    cu.dimensions, cu.fill_mode, cu.extrude = "2D", "BOTH", deep / 2
    for ring in [outline, *holes]:
        sp = cu.splines.new("POLY")
        sp.points.add(len(ring) - 1)
        for p, (x, y) in zip(sp.points, ring):
            p.co = (x, y, 0, 1)
        sp.use_cyclic_u = True
    cu.materials.append(mat)
    ob = bpy.data.objects.new("wall", cu)
    # A mesh without a turn, because the stone is laid along the axes of the object
    from mathutils import Matrix

    me = bpy.data.meshes.new_from_object(ob)
    way = Matrix.Rotation(math.pi / 2, 4, "X")
    me.transform(Matrix.Translation(at(0, 0, front - deep / 2)) @ way)
    ob = bpy.data.objects.new("wall", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def banner(x, wide, top, low, field, charge, gold):
    """Cloth on a pole with soft folds, two tails and a plain charge."""
    z = WALLS[2]
    n, k = 72, 110
    v, f, mats = [], [], []
    for j in range(k + 1):
        for i in range(n + 1):
            s, t = i / n, j / k
            tail = 5.0 * t * abs(2 * s - 1)
            v.append((x + (s - 0.5) * wide, top - t * (top - low - 5) - tail,
                      z + 1.6 + 0.45 * math.sin(s * 13 + t * 2) * (0.3 + t)))
    for j in range(k):
        for i in range(n):
            a = j * (n + 1) + i
            f.append((a, a + n + 1, a + n + 2, a + 1))
            s, t = (i + 0.5) / n, (j + 0.5) / k
            q = abs(s - 0.5) * wide / 4.2 + abs(t - 0.74) * (top - low) / 7.5
            edge = min(s, 1 - s) < 0.09 or t > 0.93
            mats.append(2 if edge else 1 if q < 1 and (q > 0.55 or q < 0.25) else 0)
    ob = solid("banner", v, f, field, True)
    ob.data.materials.append(charge)
    ob.data.materials.append(gold)
    ob.data.polygons.foreach_set("material_index", mats)
    box((x - wide / 2 - 1, top - 0.3, z + 1.2), (x + wide / 2 + 1, top + 0.4, z + 1.9), gold)


def light(kind, name, where, colour, power, size=None, aim=None):
    li = bpy.data.lights.new(name, kind)
    li.color, li.energy = colour, power
    if kind == "SUN":
        li.angle = size
    elif kind == "AREA":
        li.shape, li.size, li.size_y = "RECTANGLE", *size
    else:
        li.shadow_soft_size = size
    ob = bpy.data.objects.new(name, li)
    ob.location = at(*where)
    if aim:
        from mathutils import Vector

        ob.rotation_euler = (Vector(at(*aim)) - Vector(at(*where))).to_track_quat("-Z", "Y").to_euler()
    ob.visible_camera = False
    bpy.context.scene.collection.objects.link(ob)
    return ob


SUN = (14, -24, 34)  # the way the light falls


def beam(cx, half, low, high):
    """Dust in the light of the window: thin sheets that only add light, and fade away from the window."""
    mat = bpy.data.materials.new("beam")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, add = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeAddShader")
    clear, glow = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission")
    fade, power = nt.nodes.new("ShaderNodeVertexColor"), nt.nodes.new("ShaderNodeMath")
    fade.layer_name = "fade"
    power.operation = "MULTIPLY"
    power.inputs[1].default_value = 0.05
    glow.inputs[0].default_value = (1.0, 0.86, 0.66, 1)
    nt.links.new(fade.outputs[0], power.inputs[0])
    nt.links.new(power.outputs[0], glow.inputs[1])
    nt.links.new(clear.outputs[0], add.inputs[0])
    nt.links.new(glow.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs[0])
    z = WALLS[2]
    n, k = 14, 8
    for i in range(n):
        x = cx + (i / (n - 1) - 0.5) * 1.7 * half
        v, tone = [], []
        for j in range(k + 1):
            t = j / k * 1.9
            for y, soft in ((low, 0.0), (low + 4, 1.0), (high - 5, 1.0), (high, 0.0)):
                v.append((x + SUN[0] * t, y + SUN[1] * t, z + SUN[2] * t))
                tone.append(soft * (1 - j / k) ** 1.3)
        f = [(j * 4 + q, j * 4 + q + 1, j * 4 + q + 5, j * 4 + q + 4) for j in range(k) for q in range(3)]
        ob = solid("beam", v, f, mat)
        at_v = ob.data.color_attributes.new("fade", "FLOAT_COLOR", "POINT")
        at_v.data.foreach_set("color", np.repeat(np.array(tone, "f"), 4))
        ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False


WINDOW = (-21.0, 6.5, -6.0, 26.0)  # middle, half width, sill, where the arch begins
HEARTH = (14.5, 8.0)  # middle, half width
BASE = FLOOR + 8  # the fire burns on a stone base, so that it is seen over the edge of the table
HEAD = BASE + 12.5  # under the mantel


def furnish(day):
    x0, x1, z0, z1 = WALLS
    stone = material("stone", (0.62, 0.56, 0.50), 0.9, picture="medieval_blocks_05_diff_1k.jpg", bump=0.7)
    ashlar = material("ashlar", (0.40, 0.35, 0.29), 0.85)
    oak = material("oak", (0.42, 0.28, 0.18), 0.55, picture="oak_wood_planks_diff_2k.jpg", size=40)
    dark = material("dark", (0.20, 0.12, 0.075), 0.5, picture="oak_wood_planks_diff_2k.jpg", size=30)
    iron = material("iron", (0.05, 0.045, 0.04), 0.4)
    soot = material("soot", (0.03, 0.025, 0.022), 0.95)
    gold = material("gold", (0.55, 0.33, 0.09), 0.5)
    madder = material("madder", (0.30, 0.035, 0.03), 0.9)
    woad = material("woad", (0.04, 0.075, 0.17), 0.9)
    clay = material("clay", (0.45, 0.17, 0.08), 0.6)
    pewter = material("pewter", (0.45, 0.45, 0.43), 0.3)
    pewter.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1
    wax = material("wax", (0.85, 0.68, 0.40), 0.5)

    cx, half, sill, spring = WINDOW
    hx, hw = HEARTH
    hole = [(hx - hw, FLOOR), (hx - hw, HEAD - 2.5), (hx - hw * 0.8, HEAD + 0.3), (hx, HEAD + 1.5), (hx + hw * 0.8, HEAD + 0.3), (hx + hw, HEAD - 2.5), (hx + hw, FLOOR)]
    wall = [(x0 - 6, FLOOR), *hole, (x1 + 6, FLOOR), (x1 + 6, CEILING), (x0 - 6, CEILING)]
    pierced(wall, [arch(cx, half, sill, spring)], 6, stone, z0)
    pierced(arch(cx, half + 1.4, sill - 1.4, spring), [arch(cx, half, sill, spring)], 1.2, ashlar, z0 + 0.8)
    # Tracery: two lancets and a round eye
    q = half / 2
    eye = [(cx + 2.5 * math.cos(a), spring + 5.6 + 2.5 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
    pierced(arch(cx, half + 0.2, sill, spring), [arch(cx - q, q - 0.35, sill + 0.3, spring - 1.6), arch(cx + q, q - 0.35, sill + 0.3, spring - 1.6), eye],
            1.2, ashlar, z0 - 2)
    for k in range(9):  # lead of the panes
        y = sill + 3 + k * 3.6
        box((cx - half, y - 0.07, z0 - 3.0), (cx + half, y + 0.07, z0 - 2.8), iron)
    for x in (cx - 1.5 * q, cx - q / 2, cx + q / 2, cx + 1.5 * q):
        box((x - 0.07, sill, z0 - 3.0), (x + 0.07, spring + 6, z0 - 2.8), iron)
    sky = material("sky", (0.55, 0.74, 1.0) if day else (0.05, 0.10, 0.26), 1, glow=5.5 if day else 0.9)
    solid("sky", [(cx - 40, -30, z0 - 25), (cx + 40, -30, z0 - 25), (cx + 40, 90, z0 - 25), (cx - 40, 90, z0 - 25)], [(0, 1, 2, 3)], sky).visible_shadow = False
    if not day:
        moon = material("moon", (0.85, 0.92, 1.0), 1, glow=9)
        turned([(1.8 * math.sin(a), -1.8 * math.cos(a)) for a in np.linspace(0, math.pi, 17)], (cx - 3.2, -1.5, z0 - 20), moon, 40)

    # Hearth: hood, mantel, jambs, fire
    for s in (-1, 1):
        box((hx + s * (hw + 1.4) - 1.6, FLOOR, z0), (hx + s * (hw + 1.4) + 1.6, HEAD, z0 + 5), ashlar)
    box((hx - hw - 4, HEAD, z0), (hx + hw + 4, HEAD + 2.3, z0 + 6.4), ashlar)
    a, b = hw + 3, hw * 0.55
    v = [(hx - a, HEAD + 2.3, z0), (hx + a, HEAD + 2.3, z0), (hx + a, HEAD + 2.3, z0 + 5.4), (hx - a, HEAD + 2.3, z0 + 5.4),
         (hx - b, CEILING, z0), (hx + b, CEILING, z0), (hx + b, CEILING, z0 + 2), (hx - b, CEILING, z0 + 2)]
    solid("hood", v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], stone)
    box((hx - hw - 1, FLOOR - 1, z0 - 10), (hx + hw + 1, HEAD + 4.5, z0 - 8.5), soot)
    box((hx - hw - 1, FLOOR - 1, z0 - 10), (hx + hw + 1, BASE + 0.7, z0 + 1), soot)
    box((hx - hw - 1, HEAD + 2.5, z0 - 10), (hx + hw + 1, HEAD + 4.5, z0 - 2), soot)
    box((hx - hw - 0.5, FLOOR, z0 - 9), (hx - hw, HEAD + 3.5, z0 - 1), soot)
    box((hx + hw, FLOOR, z0 - 9), (hx + hw + 0.5, HEAD + 3.5, z0 - 1), soot)
    box((hx - hw - 3, FLOOR, z0), (hx + hw + 3, BASE + 0.8, z0 + 6), stone)
    box((hx - hw - 3.4, BASE + 0.4, z0), (hx + hw + 3.4, BASE + 1.0, z0 + 6.4), ashlar)
    rng = np.random.default_rng(3)
    for k in range(5):
        box((hx - 5 + k * 0.4, BASE + 0.8 + k * 0.9, z0 - 5 + (k % 2) * 1.5), (hx + 4.4 + k * 0.3, BASE + 2.1 + k * 0.9, z0 - 3.8 + (k % 2) * 1.5), dark, rng.normal(0, 0.25))
    ember = material("ember", (1.0, 0.16, 0.02), 1, glow=8)
    box((hx - 4.4, BASE + 0.8, z0 - 5), (hx + 4.4, BASE + 1.3, z0 - 2.4), ember)
    fire = material("fire", (1.0, 0.36, 0.06), 1, glow=16 if day else 22)
    core = material("core", (1.0, 0.62, 0.22), 1, glow=26 if day else 34)
    for k in range(9):
        x, tall = hx - 3.6 + k * 0.9, 3.0 + 3.4 * math.exp(-((k - 4) / 2.6) ** 2) + rng.normal(0, 0.6)
        for r, h, m in ((0.95, tall, fire), (0.5, tall * 0.6, core)):
            turned([(0, 0), (r, h * 0.18), (r * 0.8, h * 0.45), (r * 0.3, h * 0.8), (0, h)], (x, BASE + 2.2, z0 - 3.6 + rng.normal(0, 0.5)), m, 10)

    banner(-3.2, 9, 32, -3.5, madder, gold, gold)
    banner(33.5, 9, 32, -3.5, woad, gold, gold)
    for k, x in enumerate((8.0, 10.6, 13.6, 19.8, 22.0)):  # on the mantel
        r = (0.95, 0.7, 1.2, 0.8, 1.05)[k]
        turned([(0, 0), (r * 0.7, 0), (r, r), (r * 0.75, r * 1.9), (r * 0.4, r * 2.4), (r * 0.6, r * 2.9), (0, r * 2.9)],
               (x, HEAD + 2.3, z0 + 3.6), (clay, pewter, clay, pewter, gold)[k])

    # Floor of boards, walls at the sides, ceiling with beams
    for k in range(16):
        x = x0 + k * 6
        box((x + 0.06, FLOOR - 1, z0 - 1), (x + 5.94, FLOOR + rng.uniform(-0.06, 0.06), z1), (oak, dark)[k % 3 == 1])
    for x in (x0 - 3, x1 + 3):  # these run along Z
        box((x - 3, FLOOR, z0 - 1), (x + 3, CEILING, z1), stone)
    box((x0 - 6, FLOOR, z1), (x1 + 6, CEILING, z1 + 2), stone)
    box((x0 - 6, CEILING, z0 - 6), (x1 + 6, CEILING + 2, z1), dark)
    for k in range(6):
        box((x0, CEILING - 6, z0 + 8 + k * 16), (x1, CEILING, z0 + 12 + k * 16), oak)
    for x in (x0 + 1, x1 - 5):
        for k in range(6):
            box((x, FLOOR, z0 + 8 + k * 16), (x + 4, CEILING, z0 + 12 + k * 16), oak)

    # Furniture: a chest under the window, a bench, barrels, a stand of candles, the bench of the players
    box((-31, FLOOR, z0 + 2), (-12, FLOOR + 8.4, z0 + 9), oak)
    box((-31.5, FLOOR + 8.4, z0 + 1.6), (-11.5, FLOOR + 9.4, z0 + 9.6), dark)
    for x in (-28, -21.5, -15):
        box((x - 0.5, FLOOR, z0 + 9), (x + 0.5, FLOOR + 9.6, z0 + 9.8), iron)
    turned([(0, 0), (2.0, 0), (2.2, 1.8), (1.2, 3.8), (0.8, 5.2), (1.2, 5.8), (0, 5.8)], (-27, FLOOR + 9.4, z0 + 5), clay)
    box((-20, FLOOR + 9.4, z0 + 4), (-15, FLOOR + 10.4, z0 + 7.5), madder, 0.2)
    box((-19.6, FLOOR + 10.4, z0 + 4), (-15.3, FLOOR + 11.2, z0 + 7.3), gold, -0.1)
    for x, z, s in ((38, z0 + 8, 1.0), (31.5, z0 + 7, 0.85), (40, z0 + 19, 0.95)):
        turned([(0, 0), (4.0 * s, 0), (5.0 * s, 6 * s), (4.0 * s, 12 * s), (3.7 * s, 12 * s), (3.7 * s, 11.4 * s), (0, 11.4 * s)], (x, FLOOR, z), oak)
        for y, r in ((1.2, 4.35), (4.0, 4.98), (8.0, 4.98), (10.8, 4.35)):
            turned([(r * s, y * s - 0.4), (r * s + 0.12, y * s - 0.4), (r * s + 0.12, y * s + 0.4), (r * s, y * s + 0.4)], (x, FLOOR, z), iron)
    glowing = material("candles", (1.0, 0.60, 0.20), 1, glow=30)
    sx, sz = -38.0, z0 + 14
    turned([(4, 0), (0.6, 1.0), (0.35, 2), (0.35, 19), (4.2, 20), (4.4, 20.8), (0, 20.4)], (sx, FLOOR, sz), iron)
    for k in range(6):
        a = k * math.pi / 3
        x, z, h = sx + 3 * math.cos(a), sz + 3 * math.sin(a), 3 + 1.2 * math.sin(k * 2)
        turned([(0.6, 0), (0.6, h), (0, h)], (x, FLOOR + 20.4, z), wax, 10)
        if not day:
            turned([(0, 0), (0.34, 0.6), (0.2, 1.4), (0, 2.1)], (x, FLOOR + 20.5 + h, z), glowing, 8)
    table = [box((-16, -1.5, -11.5), (16, -0.3, 12.5), oak)]
    bench = [box((-13, -9.2, -22), (13, -8, -16), oak)]
    for x in (-11, 10):
        bench.append(box((x, FLOOR, -21), (x + 1, -9.2, -17), oak))
    for ob in table:
        ob.visible_camera = False

    if day:
        beam(cx, half, sill, spring + 6)

    # Light
    world = bpy.data.worlds.new("w")
    bpy.context.scene.world = world
    world.color = (0, 0, 0)
    fire_at = (hx, BASE + 5.5, z0 + 0.5)
    if day:
        light("SUN", "sun", (0, 0, 0), (1.0, 0.86, 0.66), 40, 0.02, aim=SUN)
        light("AREA", "sky", (cx, 12, z0 + 1.5), (0.62, 0.79, 1.0), 26000, (12, 36), aim=(cx + 6, -4, 10))
        light("POINT", "fire", fire_at, (1.0, 0.42, 0.13), 5200, 2.2)
        light("AREA", "fill", (0, 44, 24), (1.0, 0.86, 0.70), 30000, (70, 40), aim=(0, -10, -20))
    else:
        light("SUN", "moon", (0, 0, 0), (0.50, 0.66, 1.0), 1.1, 0.03, aim=SUN)
        light("AREA", "sky", (cx, 12, z0 + 1.5), (0.32, 0.47, 1.0), 1800, (12, 36), aim=(cx + 6, -4, 10))
        light("POINT", "fire", fire_at, (1.0, 0.40, 0.11), 17000, 2.2)
        light("POINT", "stand", (sx, FLOOR + 26, sz), (1.0, 0.55, 0.20), 4200, 2.5)
        light("POINT", "table", (-5.7, 4.0, -6.0), (1.0, 0.58, 0.23), 2600, 1.0)
        light("AREA", "fill", (0, 44, 24), (1.0, 0.62, 0.36), 1500, (70, 40), aim=(0, -10, -20))


def shoot(width, height, samples, where, span):
    """A picture of what lies around a point, in linear light, rows from the top."""
    sc = bpy.context.scene
    cam = bpy.data.cameras.new("cam")
    cam.type, cam.panorama_type = "PANO", "EQUIRECTANGULAR"
    cam.clip_start, cam.clip_end = 0.1, 500
    wide, high = span
    cam.longitude_min, cam.longitude_max = -math.radians(wide / 2), math.radians(wide / 2)
    cam.latitude_min, cam.latitude_max = -math.radians(high / 2), math.radians(high / 2)
    ob = bpy.data.objects.new("cam", cam)
    ob.location = at(*where)
    # The hall is seen towards -Z. three.js wants +X in the middle of a picture for reflections
    ob.rotation_euler = (math.pi / 2, 0, 0 if wide < 360 else -math.pi / 2)
    sc.collection.objects.link(ob)
    sc.camera = ob
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples, sc.cycles.seed = samples, 7
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.glossy_bounces = 5, 4, 2
    sc.cycles.sample_clamp_indirect = 8
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = width, height, 100
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.image_settings.color_depth = "32"
    path = Path(bpy.app.tempdir) / "room.exr"
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(str(path))
    im.colorspace_settings.name = "Non-Color"
    px = np.empty(width * height * 4, "f")
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    return px.reshape(height, width, 4)[::-1, :, :3]


def lens(a, radius):
    """Blur with a round opening, so that small lights become discs."""
    h, w = a.shape[:2]
    pad = int(radius * 2 + 2)
    b = np.pad(a, ((pad, pad), (pad, pad), (0, 0)), "edge")
    y, x = np.mgrid[0 : b.shape[0], 0 : b.shape[1]]
    d = np.hypot(np.minimum(y, b.shape[0] - y), np.minimum(x, b.shape[1] - x))
    k = np.clip(radius + 0.5 - d, 0, 1)
    k = np.fft.rfft2(k / k.sum())
    out = np.stack([np.fft.irfft2(np.fft.rfft2(b[..., i]) * k, b.shape[:2]) for i in range(3)], 2)
    return np.clip(out[pad:-pad, pad:-pad], 0, None).astype("f")


def film(a, exposure):
    """From light to a picture for the screen: soft shoulder, sRGB."""
    a = a * exposure
    a = a * (1 + a / 30) / (1 + a)
    a = np.clip(a, 0, 1)
    return np.where(a < 0.0031308, a * 12.92, 1.055 * np.power(a, 1 / 2.4) - 0.055)


def rgbe(path, a):
    """Radiance .hdr with runs, 8 bits for each part, small steps dropped so that it packs well."""
    h, w = a.shape[:2]
    top = np.maximum(a.max(2), 1e-9)
    m, e = np.frexp(top)
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = np.clip(a * (m * 256 / top)[..., None], 0, 255)
    out[..., :3] &= np.array([0xF8, 0xF8, 0xF0], np.uint8)
    out[..., 3] = e + 128
    data = bytearray(f"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y {h} +X {w}\n".encode())
    for row in out:
        data += bytes((2, 2, w >> 8, w & 255))
        for c in range(4):
            line, i = row[:, c].tolist(), 0
            while i < w:
                n = 1
                while i + n < w and n < 127 and line[i + n] == line[i]:
                    n += 1
                if n > 2:
                    data += bytes((128 + n, line[i]))
                    i += n
                    continue
                j = i
                while j < w and j - i < 128 and not (j + 2 < w and line[j] == line[j + 1] == line[j + 2]):
                    j += 1
                data += bytes((j - i, *line[i:j]))
                i = j
    Path(path).write_bytes(bytes(data))


EXPOSURE = {"day": 1.0, "night": 1.15}


def render(mode, out, samples):
    import paint

    bpy.ops.wm.read_factory_settings(use_empty=True)
    furnish(mode == "day")
    seen = shoot(1536, 768, samples, EYE, (WIDE, HIGH))
    seen = film(lens(seen, 2.0), EXPOSURE[mode])
    seen = np.clip(paint.resize(seen, 1024, 2048), 0, 1)
    im = paint.image("room", seen)
    sc = bpy.context.scene
    sc.view_settings.view_transform = "Standard"
    im.filepath_raw = str(out / f"hall_{mode}.webp")
    im.file_format = "WEBP"
    im.save(quality=80)
    around = shoot(256, 128, samples, (0, 1.0, 0), (360, 180))
    around = lens(np.minimum(around, 40), 1.6)
    rgbe(out / f"hall_env_{mode}.hdr", around)
    print(f"  {mode}: middle of the light around {around.mean((0, 1)).round(3)}")
