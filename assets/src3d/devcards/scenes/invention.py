"""Invento: the bench of an inventor at a window, with a model of the wheel that turns outside in the sun."""
from kit import *


def gear(r, teeth, thick, mat, hub, spokes=6, at=(0, 0, 0), rot=(0, 0, 0), wide=0.16, turn=0.0):
    """A toothed wheel in the XY plane: rim of single teeth, spokes, hub."""
    objs = [lathe([(r * (1 - wide), -thick / 2), (r, -thick / 2), (r, thick / 2), (r * (1 - wide), thick / 2), (r * (1 - wide), -thick / 2)], mat, seg=72)]
    bevel(objs[0], thick * 0.10)
    t = []
    for k in range(teeth):
        a = 2 * math.pi * (k + turn) / teeth
        w = math.pi * r / teeth * 0.52
        m = Matrix.Rotation(a, 3, "Z")
        q = [Vector((r * 0.99, y, z)) for y, z in ((-w, -1), (w, -1))] + [Vector((r * 1.0 + w * 1.7, y * 0.62, z)) for y, z in ((w, -1), (-w, -1))]
        lo = [m @ Vector((p.x, p.y, -thick * 0.42)) for p in q]
        hi = [m @ Vector((p.x, p.y, thick * 0.42)) for p in q]
        t.append(lo + hi)
    objs.append(pieces("teeth", t, mat, w * 0.18))
    s = []
    for k in range(spokes):
        a = math.pi * k / spokes * 2
        s.append(((math.cos(a) * r * 0.48, math.sin(a) * r * 0.48, 0), (r * 0.42, r * 0.055, thick * 0.32), Matrix.Rotation(a, 3, "Z")))
    objs.append(pieces("spokes", s, mat, thick * 0.08))
    objs.append(bevel(lathe([(0.0005, -thick), (r * 0.17, -thick), (r * 0.17, thick), (0.0005, thick)], hub, seg=32), thick * 0.15))
    return group(objs, at, rot)


def mill(at, turn=0):
    """The mill on the stream: stone foot, timber above, thatch, and the great wheel in the light."""
    stone = scan("medieval_wall_01", 2.4, tint="#6f7a80", mix=0.6, bright=0.50, moss=0.2, vary=0.15)
    plaster, oak, straw = scan("plastered_wall_04", 2.5, bright=1.25), scan("rough_wood", 1.2, tint="#7a4a24", mix=0.75, bright=0.8), scan("thatch_roof_angled", 1.6, tint="#d8a448", mix=0.85, bright=2.01)
    wet = scan("rough_wood", 0.9, tint="#b0702c", mix=0.9, bright=2.1, wet=0.3)
    objs = []
    w = wall(5.4, 2.6, stone, 0.26, 0.45, 0.4)
    objs.append(w)
    s = wall(4.4, 2.6, stone, 0.26, 0.45, 0.4)
    s.location, s.rotation_euler = (-2.7, 2.2, 0), (0, 0, math.radians(-90))
    objs.append(s)
    objs.append(box((0, 2.2, 3.7), (5.3, 4.3, 2.3), plaster, bev=0.02))
    for x in (-2.62, -1.3, 0.0, 1.3, 2.62):
        objs.append(beam((x, 0.03, 2.55), (x, 0.03, 4.9), 0.17, oak))
    for z in (2.62, 3.75, 4.85):
        objs.append(beam((-2.7, 0.02, z), (2.7, 0.02, z), 0.19, oak))
    for x0, x1 in ((-2.6, -1.3), (1.3, 2.6)):
        objs.append(beam((x0, 0.05, 2.7), (x1, 0.05, 3.7), 0.13, oak))
    for y in (0.05, 1.5, 2.9, 4.3):
        objs.append(beam((-2.66, y, 2.55), (-2.66, y, 4.9), 0.17, oak))
    for x in (-0.65, 0.66):
        objs.append(box((x, 0.0, 4.25), (0.62, 0.12, 0.72), flat("#ffb648", 0.5, glow=0.5)))
        for d in (-0.16, 0, 0.16):
            objs.append(beam((x + d, -0.07, 3.9), (x + d, -0.07, 4.6), 0.03, oak))
    e, r = 0.45, 6.9
    objs.append(thatch((-3.1, -e, 4.75), (3.1, -e, 4.75), (2.8, 2.2, r), (-2.8, 2.2, r), straw))
    objs.append(thatch((3.1, 4.4 + e, 4.75), (-3.1, 4.4 + e, 4.75), (-2.8, 2.2, r), (2.8, 2.2, r), straw))
    objs.append(mesh("gable", [(-2.65, 0, 4.8), (-2.65, 4.4, 4.8), (-2.65, 2.2, 6.95)], [(0, 1, 2)], plaster))
    # the wheel: two rims, spokes, buckets
    R, x0, wd = 2.15, -0.35, 0.85
    c = Vector((x0, -0.85, 1.65))
    ring = []
    n = 16
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        for y in (-wd / 2, wd / 2):
            q = [Vector((math.cos(a) * q0, y + d, math.sin(a) * q0)) for d in (-0.045, 0.045) for a, q0 in ((a0 + 0.01, R * 0.80), (a1 - 0.01, R * 0.80), (a1 - 0.01, R * 1.02), (a0 + 0.01, R * 1.02))]
            ring.append(q)
        m = Matrix.Rotation(-(a0 + 0.10), 3, "Y")
        ring.append((m @ Vector((R * 0.99, 0, 0)), (0.24, wd / 2, 0.035), Matrix.Rotation(-(a0 + 0.45), 3, "Y")))
        ring.append((m @ Vector((R * 0.88, 0, 0.12)), (0.03, wd / 2, 0.28), Matrix.Rotation(-(a0 + 0.18), 3, "Y")))
    for k in range(8):
        a = math.pi * 2 * k / 8 + 0.2
        for y in (-wd / 2 - 0.02, wd / 2 + 0.02):
            ring.append((Matrix.Rotation(-a, 3, "Y") @ Vector((R * 0.45, y, 0)), (R * 0.45, 0.055, 0.105), Matrix.Rotation(-a, 3, "Y")))
    wh = pieces("wheel", ring, wet, 0.012, 0.004)
    wh.location = c
    wh.name = "wheel"
    objs.append(wh)
    ax = lathe([(0.0005, -0.85), (0.27, -0.85), (0.27, 0.9), (0.0005, 0.9)], oak, c, 20, rot=(90, 0, 0))
    objs.append(ax)
    # the trough with its water, and the water that falls
    top = c.z + R + 0.12
    objs.append(pieces("trough", [((-3.4, -0.85, top + 0.12), (3.0, 0.04, 0.20), None)] + [((-3.4, -0.85 + s * 0.40, top + 0.16), (3.0, 0.03, 0.22), None) for s in (-1, 1)] + [((-3.4, -0.85, top), (3.0, 0.42, 0.04), None)], wet, 0.01))
    for x in (-5.8, -3.8, -2.6):
        for y in (-1.3, -0.4):
            objs.append(beam((x, y, -1), (x, y, top), 0.14, oak))
    foam = flat("#d6efff", 0.10, bump=0.5, bump_scale=9, glow=0.75)
    deep = flat("#6fb4d8", 0.10, bump=0.5, bump_scale=9, glow=0.30)
    drops = []
    for k in range(60):
        x = x0 + 0.10 + rng.uniform(-0.1, 0.35)
        y = -0.85 + rng.uniform(-0.36, 0.36)
        a = rng.uniform(0.3, 1.0)
        drops.append(tube(smooth_path([(x - 0.15, y, top + 0.08), (x + 0.25 * a, y, top - 0.02), (x + 0.75 * a + 0.3, y, top - 0.55), (x + 1.15 * a + 0.55, y, top - 2.2 - 1.6 * rng.random())], 5), rng.uniform(0.022, 0.045), foam if k % 5 < 3 else deep, taper=[1.0] * 13 + [0.9, 0.8, 0.7]))
    for k in range(60):
        drops.append(ball_at((x0 + rng.uniform(-1.4, 1.9), -0.85 + rng.uniform(-0.7, 0.5), -0.42 + rng.random() ** 2 * 0.5), rng.uniform(0.05, 0.17), foam))
    for d in drops:
        d.name = "foam" if d.data.materials[0] == foam else "stream"
    objs += drops
    return group(objs, at, (0, 0, turn))


def ball_at(at, r, mat):
    return lathe([(max(1e-4, r * math.sin(math.pi * k / 6)), -r * math.cos(math.pi * k / 6)) for k in range(7)], mat, at, 10)


def plan_sheet(size=700):
    """The drawing on the sheet: a wheel, its gears and lines of measure, in brown ink on old paper. No letters."""
    y, x = np.mgrid[0:size, 0:size] / size
    ink = np.zeros((size, size))

    def ring(cx, cy, r, w=0.0075):
        nonlocal ink
        ink = np.maximum(ink, np.clip(1 - np.abs(np.hypot(x - cx, y - cy) - r) / w, 0, 1))

    def line(x0, y0, x1, y1, w=0.0065):
        nonlocal ink
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        ink = np.maximum(ink, np.clip(1 - np.hypot(x - x0 - t * dx, y - y0 - t * dy) / w, 0, 1))
    for r in (0.27, 0.235, 0.05):
        ring(0.36, 0.42, r)
    for k in range(16):
        a = k * math.pi / 8
        line(0.36 + 0.05 * math.cos(a), 0.42 + 0.05 * math.sin(a), 0.36 + 0.235 * math.cos(a), 0.42 + 0.235 * math.sin(a), 0.0055)
        line(0.36 + 0.27 * math.cos(a), 0.42 + 0.27 * math.sin(a), 0.36 + 0.30 * math.cos(a + 0.12), 0.42 + 0.30 * math.sin(a + 0.12), 0.004)
    for r in (0.12, 0.09, 0.02):
        ring(0.76, 0.33, r)
    for k in range(10):
        a = k * math.pi / 5
        line(0.76 + 0.12 * math.cos(a), 0.33 + 0.12 * math.sin(a), 0.76 + 0.145 * math.cos(a), 0.33 + 0.145 * math.sin(a), 0.007)
    line(0.05, 0.80, 0.95, 0.80, 0.005)
    line(0.36, 0.05, 0.36, 0.84, 0.002)
    line(0.76, 0.12, 0.76, 0.84, 0.002)
    for k in range(9):
        line(0.10 + k * 0.1, 0.78, 0.10 + k * 0.1, 0.82, 0.003)
    for k in range(5):
        line(0.56, 0.60 + k * 0.03, 0.56 + 0.32 * (0.6 + 0.4 * math.sin(k * 2.1)), 0.60 + k * 0.03, 0.0025)
    r = np.random.default_rng(3)
    spots = sum(np.exp(-((x - a) ** 2 + (y - b) ** 2) / s ** 2) * p for a, b, s, p in zip(r.random(14), r.random(14), r.uniform(0.04, 0.2, 14), r.uniform(-0.10, 0.08, 14)))
    edge = np.clip(np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y)) / 0.09, 0, 1)
    base = np.array(srgb("#e6cf9c"))[None, None] * (0.72 + 0.28 * edge + spots)[..., None]
    c = base * (1 - ink[..., None] * 0.9) + np.array(srgb("#4a2208")) * ink[..., None] * 0.9
    im = bpy.data.images.new("plan", size, size, float_buffer=True)
    im.pixels.foreach_set(np.dstack([c, np.ones((size, size))]).astype(np.float32).ravel())
    im.pack()
    m = bpy.data.materials.new("plan")
    m.use_nodes = True
    t = m.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = im
    b = m.node_tree.nodes["Principled BSDF"]
    m.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    return m


def sheet(at, w, h, turn, mat):
    """A sheet that wants to roll up again at two sides."""
    n = 40
    v, uv = [], []
    for j in range(n + 1):
        for i in range(n + 1):
            u, t = i / n, j / n
            x, z = (u - 0.5) * w, 0.004 + 0.004 * math.sin(u * 7 + t * 4)
            for s, e in ((1, u), (-1, 1 - u)):
                k = max(0, e - 0.86) / 0.14
                if k > 0:
                    a = k * 3.6
                    x = s * (0.36 * w + 0.026 * math.sin(a) * 1.0)
                    z = 0.004 + 0.026 * (1 - math.cos(a))
            v.append((x, (t - 0.5) * h, z))
            uv.append((u, 1 - t))
    f = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]
    o = mesh("sheet", v, f, mat, True)
    l = o.data.uv_layers.new()
    for p in o.data.polygons:
        for k in p.loop_indices:
            l.data[k].uv = uv[o.data.loops[k].vertex_index]
    mod(o, "SOLIDIFY", thickness=0.0015)
    o.location, o.rotation_euler = at, (0, 0, math.radians(turn))
    return o


def model(at, turn):
    """The invention: a small wheel that drives two gears and a hammer, in oak and brass."""
    oak, brass, iron = scan("oak_wood_planks", 0.45, bright=1.15, sat=1.1), flat("#d9a441", 0.24, 1.0, 0.06, 20), flat("#3a3430", 0.45, 0.8, 0.2, 20)
    objs = [box((0, 0, 0.018), (0.56, 0.28, 0.036), oak, bev=0.006)]
    for x, h in ((-0.12, 0.40), (0.15, 0.29)):
        for y in (-0.085, 0.085):
            objs.append(box((x, y, h / 2 + 0.03), (0.036, 0.024, h), oak, bev=0.004))
            objs.append(beam((x - 0.075, y, 0.035), (x, y, 0.16), 0.018, oak))
    objs.append(box((0.0, 0.085, 0.40), (0.30, 0.02, 0.03), oak, bev=0.004))
    # big wheel in front, gears behind it
    objs.append(gear(0.165, 24, 0.030, brass, iron, 6, (-0.12, -0.035, 0.285), (90, 0, 0)))
    objs.append(gear(0.072, 11, 0.030, brass, iron, 4, (0.133, -0.035, 0.262), (90, 0, 0), turn=0.5))
    objs.append(gear(0.120, 18, 0.024, oak, brass, 5, (0.150, 0.035, 0.262), (90, 0, 0)))
    for x, z in ((-0.12, 0.285), (0.142, 0.262)):
        objs.append(lathe([(0.0005, -0.15), (0.010, -0.15), (0.010, 0.13), (0.0005, 0.13)], iron, (x, 0, z), 16, rot=(90, 0, 0)))
    # crank
    objs.append(beam((-0.12, -0.138, 0.285), (-0.075, -0.138, 0.205), 0.016, iron))
    objs.append(lathe([(0.0005, 0), (0.011, 0.004), (0.014, 0.03), (0.010, 0.055), (0.0005, 0.06)], oak, (-0.075, -0.138, 0.205), 16, rot=(90, 0, 0)))
    return group(objs, at, (0, 0, turn))


def candle(at, h=0.16, r=0.022, lit=True):
    wax, brass = flat("#efe0b8", 0.45, bump=0.2, bump_scale=25), flat("#c9963a", 0.3, 1.0, 0.1, 18)
    x, y, z = at
    objs = [lathe([(0.0005, 0), (0.060, 0), (0.064, 0.006), (0.052, 0.012), (0.018, 0.016), (0.014, 0.05), (0.024, 0.058), (0.026, 0.075), (0.022, 0.075)], brass, at, 36),
            lathe([(r, 0.062), (r * 0.98, h), (r * 0.7, h + 0.004), (0.004, h - 0.004)], wax, at, 28)]
    for k in range(5):
        a = rng.uniform(0, 6.28)
        objs.append(tube([(x + r * math.cos(a), y + r * math.sin(a), z + h - 0.003), (x + r * 1.05 * math.cos(a), y + r * 1.05 * math.sin(a), z + h - rng.uniform(0.02, 0.07))], 0.005, wax))
    if lit:
        objs.append(lathe([(0.001, 0), (0.008, 0.012), (0.009, 0.022), (0.005, 0.042), (0.0006, 0.062)], flat("#ff9a34", 1, glow=11), (x, y, z + h + 0.004), 14))
        light("POINT", (x, y, z + h + 0.035), power=2.6, colour=(1, 0.58, 0.24), size=0.02)
    return objs


def build():
    oak = scan("wood_table_worn", 1.1, bright=0.95, sat=1.05)
    # the bench: thick planks towards the window
    mark(6, pieces("bench", [((-0.72 + k * 0.24, 0.30, -0.035), (0.117, 0.72, 0.035), None) for k in range(7)], oak, 0.008, 0.002))
    stone = scan("medieval_wall_01", 1.6, tint="#98907c", mix=0.5, bright=0.62, sat=0.8, vary=0.2)
    dressed = scan("medieval_wall_01", 1.2, bright=0.8, sat=0.8, vary=0.15)
    y = 1.05
    hole = inside_arch(0.50, 0.92, 0, 0.13)
    w = wall(3.6, 3.0, stone, 0.20, 0.34, 0.36, gap=0.008, hole=lambda x, z, a, b: hole(x + 0.05, z - 0.25, a, b) and z > 0.20)
    w.location = (0, y, -0.25)
    a = voussoirs(0.50, 0.92, dressed, 0, 0.14, 0.42, n=13, jamb=0.20)
    a.location = (-0.05, y - 0.03, 0)
    sill = box((-0.05, y + 0.10, -0.02), (1.32, 0.52, 0.09), dressed, bev=0.012)
    # mortar right behind the arch, or the day shines through the joints
    tight, v, f = inside_arch(0.50, 0.92, 0, 0.06), [], []
    for i in range(80):
        for j in range(76):
            x, z = -1.2 + i * 0.03, -0.05 + j * 0.03
            if not tight(x, z):
                b = len(v)
                v += [(x + p - 0.05, y + 0.14, z + q) for p, q in ((-0.016, -0.016), (0.016, -0.016), (0.016, 0.016), (-0.016, 0.016))]
                f.append((b, b + 1, b + 2, b + 3))
    mark(5, mesh("mortar", v, f, flat("#5a5148", 0.9)))
    mark(5, w, a, sill)
    # shutter that stands open on the left, a shelf with jars on the right
    mark(5, pieces("shutter", [((-0.68 - k * 0.012, y - 0.10 - k * 0.095, 0.52), (0.012, 0.045, 0.46), Matrix.Rotation(-0.12, 3, "Z")) for k in range(4)], oak, 0.004))
    # outside
    scene = made(mill, (0.10, 16.2, -3.35), 14)
    mark(5, scene)
    for o in scene:  # the wheel and its water are read from far: they get the fine brush and an outline of their own
        if o.name.startswith("wheel"):
            o.pass_index = 11
        if o.name.startswith("foam"):
            o.pass_index = 13
        if o.name.startswith("stream"):
            o.pass_index = 14
    mark(2, ground((60, 60), scan("leafy_grass", 3.0, tint="#6f8a2c", mix=0.45, bright=1.0), (0, 36, -3.3), 0.5, 0.35, 7, lambda x, yy: -0.5 + 0.10 * max(0, yy - 18)))
    mark(3, water((40, 11), (0, 11.5, -3.75), "#2a5550", 0.5, 1.6))
    for x, yy, h, part in ((-6.2, 21, 0.62, "a_LOD2"), (-3.8, 25, 0.70, "b_LOD2"), (5.4, 21, 0.62, "b_LOD2"), (7.6, 24, 0.75, "a_LOD2"), (2.4, 28, 0.8, "a_LOD2"), (-8.5, 28, 0.85, "a_LOD2"), (-0.8, 31, 0.85, "b_LOD2")):
        prop("fir_tree_01", (x, yy, -3.0), (0, 0, rng.uniform(0, 360)), h, f"fir_tree_01_{part}", centre=True, index=2)
    # on the bench
    mark(12, model((0.12, 0.42, 0.0), 24))
    mark(8, sheet((-0.20, 0.02, 0.001), 0.62, 0.46, 9, plan_sheet()))
    mark(9, prop("seadogs_compass", (-0.44, 0.20, 0.004), (0, 0, 30), 1.0))
    mark(9, prop("wooden_hammer_01", (0.36, 0.03, 0.02), (90, 0, 62), 0.95))
    books = ("#7a2a1c", "#2c4a5c", "#8a6a2a")
    for k, (bx, by, bz, t, c) in enumerate(((-0.50, 0.66, 0.0, 8, books[0]), (-0.49, 0.67, 0.056, -10, books[1]), (-0.50, 0.66, 0.104, 14, books[2]))):
        leather = scan("brown_leather", 0.4, tint=c, mix=0.9, bright=1.0)
        page = flat("#d9c598", 0.9, bump=0.5, bump_scale=60)
        s = (0.27 - k * 0.02, 0.20 - k * 0.012, 0.050 - k * 0.004)
        mark(8, group([box((0, 0, 0.003), (s[0], s[1], 0.006), leather, bev=0.002), box((0, 0, s[2]), (s[0], s[1], 0.006), leather, bev=0.002), box((0.004, 0, s[2] / 2), (s[0] - 0.016, s[1] - 0.014, s[2] - 0.006), page, bev=0.001), box((-s[0] / 2, 0, s[2] / 2 + 0.0015), (0.008, s[1], s[2] + 0.003), leather, bev=0.003)], (bx, by, bz), (0, 0, t)))
    mark(10, candle((-0.50, 0.66, 0.152), 0.15))
    # dividers, chips and a small gear that is not in its place yet
    brass = flat("#d9a441", 0.24, 1.0, 0.06, 20)
    mark(9, tube([(0.02, -0.12, 0.006), (0.09, 0.02, 0.012)], 0.0035, brass), tube([(0.055, -0.15, 0.006), (0.09, 0.02, 0.012)], 0.0035, brass), lathe([(0.0005, 0), (0.010, 0.002), (0.010, 0.012), (0.0005, 0.014)], brass, (0.092, 0.024, 0.006), 18))
    mark(9, gear(0.052, 12, 0.016, brass, flat("#3a3430", 0.45, 0.8), 4, (0.47, 0.27, 0.010), (4, 0, 10)))
    shav = scan("rough_wood", 0.4, bright=1.4)
    for k in range(12):
        cx, cy, r0 = rng.uniform(0.16, 0.56), rng.uniform(-0.18, 0.18), rng.uniform(0.010, 0.02)
        pts = [(cx + r0 * math.cos(t * 0.8), cy + r0 * math.sin(t * 0.8) * 0.8 + t * 0.002, 0.008 + 0.0012 * t) for t in range(9)]
        mark(7, tube(pts, 0.0035, shav))
    sky("belfast_sunset_puresky", 0.9, 200)
    # sun from the left behind falls in at the window, a warm lamp before the bench, cool fill
    outside = [o for o in bpy.data.objects if o.type in ("MESH", "CURVE") and o.name in bpy.context.scene.objects and 1 <= o.pass_index <= 4]
    only(light("SUN", (0, 0, 9), (5.2, 5.6, 4.0), 11.0, (1.0, 0.80, 0.50), size=1.2), outside)
    light("SPOT", (-1.7, 3.4, 2.7), (0.05, 0.35, 0.05), 420, (1.0, 0.78, 0.48), 0.06, 40, 0.3)
    light("AREA", (-1.3, -1.2, 1.5), (0.05, 0.3, 0.15), 17, (1.0, 0.76, 0.48), 0.5)
    light("AREA", (1.6, -0.9, 1.3), (0, 0.4, 0.2), 7, (0.55, 0.68, 1.0), 1.0)
    camera((-0.05, -1.72, 0.86), (0.0, 0.62, 0.42), 45)
    return {"back": {"at": (0.40, 0.22), "reach": 0.7, "light": "#d4ecf4", "dark": "#5f9fc8"}, "mist": {"from": 20, "to": 60, "curve": 0.9, "most": 0.6},
            "rays": [((0.20, 0.08), 0.8, 50, 0.06, "#ffe2a0")], "canvas": "#4a2f16", "darks": "#24170e"}
