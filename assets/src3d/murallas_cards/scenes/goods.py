"""The three goods, in the family of the resource cards: glazed tiles from the kiln, ale from the barrel, steel from the forge."""
from props import *


# ---- glazed tiles ----
GLAZE = {"blue": "#17408f", "sea": "#17a0a2", "white": "#f3ead4", "honey": "#dc8f1e", "line": "#3a2413", "green": "#2c7d4a"}


def tile_picture(kind, size=420):
    """The drawing on a tile. Each colour lies between dark lines, as glazes do so that they do not run together."""
    y, x = np.mgrid[-1:1:size * 1j, -1:1:size * 1j]
    r, a = np.hypot(x, y), np.arctan2(y, x)
    c = np.zeros((size, size, 3))
    c[:] = srgb(GLAZE["white"])
    line = np.zeros((size, size), bool)

    def lay(mask, colour, w=0.030):
        """A field of one colour and the line around it. `mask` is a distance, below 0 inside."""
        nonlocal line
        c[mask < 0] = srgb(GLAZE[colour])
        line = np.where(mask < -w, False, line) | (np.abs(mask) < w)

    square = lambda s, t=0.0: np.maximum(np.abs(x * math.cos(t) + y * math.sin(t)), np.abs(-x * math.sin(t) + y * math.cos(t))) - s
    star = lambda s: np.minimum(square(s), square(s, math.pi / 4))
    if kind == "star":
        c[:] = srgb(GLAZE["blue"])
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            u, w = x - sx, y - sy
            lay(np.minimum(np.maximum(np.abs(u), np.abs(w)), (np.abs(u) + np.abs(w)) / math.sqrt(2)) - 0.36, "honey")
        lay(star(0.66), "white")
        lay(star(0.50), "sea")
        petal = r - 0.36 * (0.66 + 0.34 * np.abs(np.cos(4 * a)))
        lay(petal, "white")
        lay(r - 0.13, "honey")
    elif kind == "flower":
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            lay(np.hypot(x - sx, y - sy) - 0.62, "sea")
            lay(np.hypot(x - sx, y - sy) - 0.36, "white")
            lay(np.hypot(x - sx, y - sy) - 0.18, "honey")
        lay(np.abs(x) ** 0.62 + np.abs(y) ** 0.62 - 0.86, "blue")
        lay(r - 0.15, "honey")
    elif kind == "check":
        c[:] = np.where(((x > 0) ^ (y > 0))[..., None], srgb(GLAZE["honey"]), srgb(GLAZE["white"]))
        line |= (np.abs(x) < 0.03) | (np.abs(y) < 0.03)
        lay(square(0.42, math.pi / 4), "green")
        lay(square(0.20, math.pi / 4), "white")
    else:
        c[:] = srgb(GLAZE[kind])
    c[line] = srgb(GLAZE["line"])
    edge = np.maximum(np.abs(x), np.abs(y)) > 0.955
    c[edge] = srgb("#7a4a2a")
    r_ = np.random.default_rng(len(kind))
    for _ in range(26):  # the glaze is never even
        px, py, s = *r_.uniform(-1, 1, 2), r_.uniform(0.08, 0.35)
        c *= (1 + r_.uniform(-0.12, 0.12) * np.exp(-((x - px) ** 2 + (y - py) ** 2) / s ** 2))[..., None]
    return np.clip(c, 0, 1), line


def glazed(kind):
    key = ("glaze", kind)
    from kit import _mats
    if key in _mats:
        return _mats[key]
    c, line = tile_picture(kind)
    n = c.shape[0]
    im = bpy.data.images.new(f"glaze-{kind}", n, n, float_buffer=True)
    im.pixels.foreach_set(np.dstack([c[::-1], np.where(line[::-1], 0.0, 1.0)]).astype(np.float32).ravel())
    im.alpha_mode = "CHANNEL_PACKED"
    im.pack()
    m = bpy.data.materials.new(f"glaze-{kind}")
    m.use_nodes = True
    nt = m.node_tree
    b, t = nt.nodes["Principled BSDF"], nt.nodes.new("ShaderNodeTexImage")
    t.image = im
    nt.links.new(t.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = 0.22, 1.0, 0.06
    ns, bm, b2 = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump"), nt.nodes.new("ShaderNodeBump")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    ns.inputs["Scale"].default_value = 11
    bm.inputs["Strength"].default_value, bm.inputs["Distance"].default_value = 0.35, 0.012
    b2.inputs["Strength"].default_value, b2.inputs["Distance"].default_value = 0.8, 0.003
    nt.links.new(ns.outputs[0], bm.inputs["Height"])
    nt.links.new(t.outputs["Alpha"], b2.inputs["Height"])
    nt.links.new(bm.outputs[0], b2.inputs["Normal"])
    nt.links.new(b2.outputs[0], b.inputs["Normal"])
    nt.links.new(b2.outputs[0], b.inputs["Coat Normal"])
    _mats[key] = m
    return m


def tile(kind, size=0.30, thick=0.032):
    """Lies flat with its face up, centre of its foot at the origin."""
    body = fired("#b8623a")
    b = box((0, 0, thick / 2), (size, size, thick), body, bev=0.006)
    n, s = 10, size / 2 * 0.985
    v = [((i / n * 2 - 1) * s, (j / n * 2 - 1) * s, thick + 0.0022 + 0.004 * (1 - max(abs(i / n * 2 - 1), abs(j / n * 2 - 1)) ** 6)) for j in range(n + 1) for i in range(n + 1)]
    o = mesh("glaze", v, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)], glazed(kind), True)
    l = o.data.uv_layers.new()
    for p in o.data.polygons:
        for k in p.loop_indices:
            q = v[o.data.loops[k].vertex_index]
            l.data[k].uv = (q[0] / s / 2 + 0.5, q[1] / s / 2 + 0.5)
    return group([b, o])


def set_tile(kind, at, rot, size=0.30, index=12, order="XYZ"):
    g = tile(kind, size)
    g.location, g.rotation_mode, g.rotation_euler = at, order, [math.radians(a) for a in rot]
    mark(index, g)
    return g


def tiles():
    """One great tile stands on a pile of others, before the mouth of the kiln where the next ones glow."""
    mark(6, pieces("bench", [((-0.9 + k * 0.30, 0.15, -0.03), (0.146, 0.75, 0.03), None) for k in range(7)], scan("wood_table_worn", 1.1, bright=0.8), 0.008, 0.002))
    kinds = ("sea", "flower", "check", "blue", "star", "honey", "flower")
    for k in range(5):
        set_tile(kinds[k], (-0.14 + rng.uniform(-0.018, 0.018), -0.02 + rng.uniform(-0.015, 0.015), k * 0.0375), (0, 0, 18 + rng.uniform(-7, 7)), 0.46, 14 + k)
    set_tile("star", (-0.135, 0.06, 0.200), (74, 0, 14), 0.50, 12, "XYZ")
    bpy.context.view_layer.update()
    rest_on(5 * 0.0375)
    # others lean at the right, one lies in front
    set_tile("flower", (0.33, 0.16, 0.0), (68, 0, -20), 0.36, 20)
    set_tile("honey", (0.30, 0.24, 0.0), (72, 0, -26), 0.40, 21)
    set_tile("sea", (0.20, -0.40, 0.0), (0, 0, 33), 0.28, 22)
    set_tile("check", (0.225, -0.37, 0.036), (0, 0, 12), 0.28, 23)
    kiln_mouth(0.14, 0.95)
    stage((-0.10, 0.0, 0.32), 0.85, key=1.15, rim=1.1)
    camera((-0.06, -2.05, 0.74), (0.02, 0.10, 0.345), 50)
    return {"back": {"at": (0.6, 0.3), "reach": 0.7, "light": "#5a2c1c", "dark": "#160c0c"}, "canvas": "#3a2010", "darks": "#141828", "bloom": 0.35, "saturation": 1.2,
            "brush": {3: 0.8, 4: 0.7, 5: 0.5, 6: 0.7, 7: 0.45}}


def rest_on(top):
    """The tile that stands: its lower edge rests on the pile, whatever its turn."""
    g = [o for o in bpy.context.scene.objects if o.type == "EMPTY" and o.pass_index == 12][-1]
    low = min((c.matrix_world @ Vector(p)).z for c in g.children for p in c.bound_box)
    g.location.z += top - low


def kiln_mouth(x, y):
    """The kiln at the back: an arch of bricks, embers, and tiles on edge in the heat."""
    clay = scan("clay_roof_tiles_02", 0.7, tint="#a04a2c", mix=0.85, bright=0.85, vary=0.2)
    CHUNK[0] = 0.42
    hole = inside_arch(0.36, 0.42, 0, 0.10)
    w = wall(3.0, 2.0, clay, 0.20, 0.42, 0.30, hole=lambda a, b, c, d: hole(a, b, c, d))
    w.location = (x, y, -0.05)
    a = voussoirs(0.36, 0.42, clay, 0, 0.13, 0.34, y=-0.04, n=9)
    a.location = (x, y, -0.05)
    CHUNK[0] = 1.0
    mark(4, w)
    mark(5, a)
    mark(3, box((x, y + 0.75, 0.35), (1.0, 0.03, 1.0), flat("#e8500e", 1, glow=0.55, bump_scale=3), bev=0))
    for zz in (0.27, 0.58):
        mark(7, box((x, y + 0.42, zz), (0.9, 0.36, 0.022), clay, bev=0.004))
        for k in range(6):
            set_tile(("star", "sea", "honey", "blue", "sea", "flower")[k], (x - 0.30 + k * 0.12, y + 0.40, zz + 0.012), (90, 0, 66), 0.21, 7)
    for k in range(5):
        g = set_tile(("sea", "white", "sea", "honey", "blue")[k], (x - 0.24 + k * 0.12, y + 0.36, 0.0), (90, 0, 66), 0.22, 7)
    mark(7, [ball((x + rng.uniform(-0.32, 0.32), y + rng.uniform(0.0, 0.2), -0.02), rng.uniform(0.015, 0.035), flat("#ff6a18", 1, glow=rng.uniform(1.0, 4)), 8) for _ in range(40)])
    light("POINT", (x, y + 0.28, 0.42), power=16, colour=(1, 0.46, 0.14), size=0.15)
    light("AREA", (x, y - 0.03, 0.25), (x - 0.1, y - 1, 0.05), 7, (1, 0.50, 0.18), 0.5)


# ---- ale ----
def barrel(r=0.34, l=0.80, staves=18):
    """Along Y, with its head to the front at y = 0. Staves, hoops, boards."""
    ok, hoop = scan("oak_wood_planks", 0.7, tint="#a86a34", mix=0.5, bright=1.0), flat("#4a4038", 0.38, 0.9, 0.25, 16)
    v, f = [], []
    rows = 9
    for k in range(staves):
        a0, a1 = 2 * math.pi * (k + 0.03) / staves, 2 * math.pi * (k + 0.97) / staves
        b = len(v)
        for j in range(rows):
            t = j / (rows - 1)
            q = r * (0.84 + 0.16 * math.sin(math.pi * t))
            for a in (a0, (a0 + a1) / 2, a1):
                v.append((q * math.cos(a), l * t, q * math.sin(a)))
            for a in (a0, a1):
                v.append((q * 0.90 * math.cos(a), l * t, q * 0.90 * math.sin(a)))
        for j in range(rows - 1):
            p = b + j * 5
            for s, t in ((0, 1), (1, 2), (2, 4), (4, 3), (3, 0)):
                f.append((p + s, p + t, p + 5 + t, p + 5 + s))
        f += [(b, b + 3, b + 4, b + 2, b + 1)]
    objs = [bevel(mesh("staves", v, f, ok), 0.005)]
    for t in (0.055, 0.22, 0.78, 0.945):
        q = r * (0.84 + 0.16 * math.sin(math.pi * t)) + 0.004
        o = lathe([(q, -0.026), (q + 0.008, -0.022), (q + 0.010, 0.022), (q, 0.026)], hoop, (0, l * t, 0), 64, rot=(-90, 0, 0))
        objs.append(o)
        objs += [ball(((q + 0.010) * math.cos(a), l * t, (q + 0.010) * math.sin(a)), 0.009, hoop, 10) for a in (2.2, 2.32)]
    n = 6
    boards = []
    for k in range(n):
        x0 = (k + 0.5) / n * 2 - 1
        h = math.sqrt(max(0.05, 1 - x0 * x0)) * r * 0.80
        boards.append(((x0 * r * 0.79, 0.045, 0), (r * 0.79 / n * 0.97, 0.014, h), None))
    objs.append(pieces("head", boards, ok, 0.004))
    return group(objs)


def jug(at, turn=0, size=1.0, colour="#b8662c", index=12):
    """A big jug with a honey glaze that ran down over the clay, with foam over its rim."""
    glaze, clay = flat(colour, 0.16, bump=0.12, bump_scale=9, coat=1.0, vary=0), scan("clay_roof_tiles_02", 0.5, tint="#d8b080", mix=0.8, bright=1.25)
    prof = [(0.0005, 0), (0.115, 0), (0.125, 0.015), (0.150, 0.06), (0.172, 0.13), (0.170, 0.20), (0.142, 0.27), (0.112, 0.32), (0.104, 0.36), (0.112, 0.41), (0.124, 0.43), (0.118, 0.436), (0.100, 0.41), (0.094, 0.36), (0.0005, 0.35)]
    cut = 6
    lo, hi = lathe(prof[:cut], clay, seg=72, sub=1), lathe(prof[cut - 1:], glaze, seg=72, sub=1)
    drip = []
    for k in range(17):  # the glaze ends in drops
        a = 2 * math.pi * k / 17
        d = rng.uniform(0.02, 0.085)
        drip.append(tube([(0.171 * math.cos(a), 0.171 * math.sin(a), 0.205), (0.173 * math.cos(a), 0.173 * math.sin(a), 0.17), (0.171 * math.cos(a), 0.171 * math.sin(a), 0.17 - d)], 0.020, glaze, res=8, taper=[1.4, 1.1, 0.8]))
    for q in hi.data.vertices:  # a lip to pour from
        if q.co.z > 0.36:
            a = math.atan2(q.co.y, q.co.x)
            k = max(0, math.cos(a - math.pi)) ** 6 * (q.co.z - 0.36) / 0.07
            q.co.x -= 0.045 * k
    handle = tube(smooth_path([(0.108, 0, 0.40), (0.20, 0, 0.415), (0.262, 0, 0.33), (0.245, 0, 0.21), (0.165, 0, 0.135)], 8), 0.021, glaze, res=10, taper=[1.15 - 0.3 * math.sin(math.pi * i / 32) for i in range(33)])
    rings = [tube([(q * math.cos(a), q * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 60, endpoint=False)], 0.0055, glaze, closed=True) for q, z in ((0.1425, 0.272), (0.128, 0.296))]
    g = group([lo, hi, handle] + drip + rings, at, (0, 0, turn), size)
    mark(index, g)
    return g


def foam(at, r=0.12, h=0.05, index=15, n=170, run=()):
    """A cap of bubbles, large and small."""
    m = flat("#fff4dc", 0.45, bump=0.3, bump_scale=40, coat=0.3, sheen=0.3, glow=0.04)
    x, y, z = at
    objs = [lathe([(r, -0.012), (r * 1.02, 0.01), (r * 0.8, h * 0.8), (r * 0.4, h * 1.15), (0.0005, h * 1.25)], m, at, 40)]
    rough_up(objs[0], 0.02, 24, 1)
    for _ in range(n):
        a, q = rng.uniform(0, 6.28), r * math.sqrt(rng.random())
        s = rng.uniform(0.006, 0.020) * r / 0.12
        objs.append(ball((x + q * math.cos(a), y + q * math.sin(a), z + h * 1.2 * (1 - (q / r) ** 2.2) + rng.uniform(-0.004, 0.006)), s, m, 10))
    for a, long in run:  # foam that runs over the rim
        for k in range(16):
            t = k / 15
            q = r * (1.04 + 0.16 * math.sin(math.pi * min(1, t * 1.2)))
            objs.append(ball((x + q * math.cos(a) + rng.uniform(-0.007, 0.007), y + q * math.sin(a) + rng.uniform(-0.007, 0.007), z + 0.012 - long * t), rng.uniform(0.012, 0.021) * (1.1 - 0.4 * t) * r / 0.12, m, 10))
    mark(index, objs)
    return objs


def barley(at, h=0.5, lean=0.0, turn=0.0, index=16):
    """An ear with long beards, on its stalk."""
    m, st = flat("#e0a83e", 0.55, vary=0.25, bump=0.3), flat("#b98a34", 0.7)
    top = Vector((math.sin(lean) * math.cos(turn), math.sin(lean) * math.sin(turn), math.cos(lean)))
    p = Vector(at)
    mid, q = p + top * h * 0.4, p + top * h * 0.62 + Vector((top.x, top.y, -0.25)) * h * 0.10
    objs = [tube(smooth_path([p, mid, q], 6), 0.0035, st)]
    way = (q - mid).normalized()
    r3 = way.to_track_quat("Z", "Y").to_matrix()
    grains, beards = [], []
    for g in range(11):
        for s in (-1, 1):
            c = q + way * 0.0125 * g + r3 @ Vector((s * 0.0085, 0, 0))
            grains.append((c, (0.0060, 0.0055, 0.0125), r3 @ Matrix.Rotation(s * 0.35, 3, "Y")))
            beards.append(tube([c, c + way * 0.13 + r3 @ Vector((s * 0.035, rng.uniform(-0.01, 0.01), 0))], 0.0011, m, res=2, taper=[1, 0.4]))
    mark(index, objs, pieces("grain", grains, m, 0.0025), beards)


def hops(at, n=9, index=17, seed=1):
    """Green cones with scales that overlap, on a leafy twig."""
    m = flat("#93ad3c", 0.7, vary=0.22, bump=0.3)
    leaf_ = flat("#4c7428", 0.7, vary=0.15)
    r = random.Random(seed)
    for k in range(n):
        c = Vector(at) + Vector((r.uniform(-0.13, 0.13), r.uniform(-0.07, 0.07), 0.032 + 0.045 * (k % 3 == 2)))
        turn = Euler((r.uniform(0.9, 1.9), r.uniform(-0.5, 0.5), r.uniform(0, 6.28))).to_matrix()
        v, f = [], []
        for row in range(7):
            t = row / 6
            q = 0.030 * math.sin(math.pi * (0.16 + 0.78 * t)) + 0.004
            for i in range(7):
                a = 2 * math.pi * (i + 0.5 * (row % 2)) / 7
                d, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
                z = 0.036 - 0.072 * t
                b = len(v)
                v += [d * q * 0.8 + s * 0.012 + Vector((0, 0, z + 0.010)), d * q * 0.8 - s * 0.012 + Vector((0, 0, z + 0.010)), d * q * 1.12 - s * 0.010 + Vector((0, 0, z - 0.006)), d * q * 1.2 + Vector((0, 0, z - 0.018)), d * q * 1.12 + s * 0.010 + Vector((0, 0, z - 0.006))]
                f.append((b, b + 1, b + 2, b + 3, b + 4))
        o = mesh("hop", v, f, m)
        mod(o, "SOLIDIFY", thickness=0.0015)
        o.matrix_world = Matrix.Translation(c) @ turn.to_4x4()
        mark(index, o)
    for k in range(5):
        a = r.uniform(0, 6.28)
        c = Vector(at) + Vector((0.15 * math.cos(a), 0.09 * math.sin(a), 0.012))
        pts = [(0, 0, 0)] + [((0.055 if i % 2 else 0.035) * math.cos(t), (0.055 if i % 2 else 0.035) * math.sin(t), 0.012 * (i % 2)) for i, t in enumerate(np.linspace(-2.4, 2.4, 11))]
        o = mesh("leaf", pts, [(0, i, i + 1) for i in range(1, 11)], leaf_)
        o.matrix_world = Matrix.Translation(c) @ Euler((r.uniform(-0.3, 0.3), r.uniform(-0.3, 0.3), a)).to_matrix().to_4x4()
        mark(index + 1, o)


def ale():
    """A barrel on its cradle fills a jug. Foam runs over the rim."""
    ok = scan("wood_table_worn", 1.1, bright=0.85)
    mark(6, pieces("bench", [((0, -0.45 + k * 0.22, -0.03), (1.2, 0.106, 0.03), None) for k in range(9)], ok, 0.008, 0.002))
    b = barrel(0.36, 0.85)
    b.location, b.rotation_euler = (0.17, 0.18, 0.80), (0, 0, math.radians(-13))
    mark(10, b)
    dark = oak(0.6)
    mark(8, [box((0.21, y, 0.23), (0.86, 0.10, 0.46), dark, (0, 0, -13)) for y in (0.36, 0.86)], [beam((0.21 + s * 0.40, 0.34, 0.46), (0.21 + s * 0.24, 0.34, 0.54), 0.09, dark) for s in (-1, 1)])
    # the tap, low on the head, turned to the jug
    brass = flat("#d9a03a", 0.22, 1.0, 0.06, 20)
    m = Matrix.Translation(b.location) @ Matrix.Rotation(math.radians(-13), 4, "Z")
    root = m @ Vector((-0.19, 0.04, -0.15))
    tip = root + Vector((-0.045, -0.20, 0.0))
    mark(14, tube([root, tip], 0.024, brass, res=10, taper=[1.25, 0.9]), tube(smooth_path([tip, tip + Vector((-0.006, -0.035, -0.005)), tip + Vector((-0.008, -0.045, -0.055))], 5), 0.021, brass, res=10),
         tube([root.lerp(tip, 0.62), root.lerp(tip, 0.62) + Vector((0, 0, 0.075))], 0.011, brass), tube([root.lerp(tip, 0.62) + Vector((-0.055, 0, 0.080)), root.lerp(tip, 0.62) + Vector((0.055, 0, 0.080))], 0.014, brass, taper=[1.3, 1.3]),
         lathe([(0.045, -0.012), (0.045, 0.012), (0.0005, 0.012)], brass, root, 24, rot=(90, 0, -13)))
    mouth = tip + Vector((-0.008, -0.045, -0.055))
    size = 1.16
    foot = Vector((mouth.x - 0.02, mouth.y, 0.0))
    jug(foot, 158, size)
    top = foot.z + 0.43 * size
    foam((foot.x, foot.y, top - 0.004), 0.122 * size, 0.062, n=260, run=((-1.9, 0.26), (-1.25, 0.13), (-2.6, 0.18)))
    beer = flat("#f0a020", 0.05, coat=1.0, glow=0.35, bump=0.2, bump_scale=30)
    mark(20, tube([mouth, mouth + Vector((0, -0.002, -0.04)), Vector((mouth.x, mouth.y - 0.004, top + 0.03))], 0.013, beer, res=8, taper=[1.0, 0.9, 1.05]))
    # a cup that is full already, hops, ears of barley
    mark(21, lathe([(0.0005, 0), (0.062, 0), (0.066, 0.01), (0.060, 0.09), (0.064, 0.16), (0.069, 0.165), (0.064, 0.155), (0.0005, 0.14)], scan("oak_wood_planks", 0.5, tint="#b07838", mix=0.5, bright=1.1), (0.36, -0.32, 0), 40),
         [tube([(q * math.cos(a) + 0.36, q * math.sin(a) - 0.32, z) for a in np.linspace(0, 6.283, 40, endpoint=False)], 0.006, brass, closed=True) for q, z in ((0.0665, 0.03), (0.0635, 0.125))])
    foam((0.36, -0.32, 0.155), 0.066, 0.035, 22, 70)
    hops((0.12, -0.50, 0), 11)
    for k in range(16):
        barley((-0.50 + 0.010 * k, -0.02 + 0.01 * k, 0.0), rng.uniform(0.70, 1.12), rng.uniform(-0.26, 0.10), rng.uniform(-0.4, 0.4), 19)
    # the cellar
    CHUNK[0] = 0.8
    w = wall(5, 3, stone(1.4, 0.55), 0.26, 0.45, 0.3)
    w.location = (0, 1.55, -0.2)
    mark(3, w)
    b2 = barrel(0.36, 0.8)
    b2.location = (0.95, 0.80, 0.74)
    mark(5, b2)
    stage((-0.08, 0.0, 0.50), 1.0, key=1.45, rim=1.4, fill=1.6)
    camera((-0.10, -2.45, 0.92), (0.0, 0.10, 0.50), 48)
    return {"back": {"at": (0.4, 0.3), "reach": 0.7, "light": "#4a3420", "dark": "#120e0c"}, "canvas": "#3a2410", "darks": "#141420", "bloom": 0.3, "saturation": 1.18,
            "brush": {3: 0.85, 5: 0.7, 6: 0.7, 8: 0.6}}


# ---- steel ----
def ingot(at, turn=0, l=0.40, w=0.13, h=0.085, index=12, mat=None):
    """A bar from the mould: narrower on top, a little hollow in the middle."""
    a, b = (l / 2, w / 2), (l / 2 - 0.035, w / 2 - 0.028)
    v = [(-a[0], -a[1], 0), (a[0], -a[1], 0), (a[0], a[1], 0), (-a[0], a[1], 0), (-b[0], -b[1], h), (b[0], -b[1], h), (b[0], b[1], h), (-b[0], b[1], h)]
    o = pieces("ingot", [[Vector(p) for p in v]], mat or flat("#c6d0dc", 0.24, 1.0, 0.16, 12), 0.009)
    rough_up(o, 0.006, 9, 3)
    m = box((0, 0, h + 0.0005), (b[0] * 1.35, b[1] * 0.95, 0.004), flat("#8e9aa8", 0.35, 1.0, 0.2, 14), bev=0.0015)
    g = group([o, m], at, (0, 0, turn))
    mark(index, g)
    return g


def anvil(at, turn=0, size=1.0, index=10):
    """Horn to the left, a flat face, a waist and a broad foot. 0.34 high."""
    m = flat("#6f757e", 0.34, 1.0, 0.28, 12)
    out = []
    # rows along X: (x, half width, bottom, top)
    rows = [(-0.44, 0.006, 0.300, 0.318), (-0.38, 0.030, 0.272, 0.326), (-0.30, 0.056, 0.240, 0.333), (-0.21, 0.074, 0.212, 0.337), (-0.205, 0.082, 0.205, 0.350), (0.0, 0.082, 0.19, 0.350), (0.22, 0.082, 0.205, 0.350), (0.30, 0.080, 0.262, 0.350)]
    v, f, seg = [], [], 16
    for x, w, lo, hi in rows:
        horn = x < -0.208
        for i in range(seg):
            a = 2 * math.pi * (i + 0.5) / seg
            c, s = math.cos(a), math.sin(a)
            p = 2.0 if horn else 9.0
            k = (abs(c) ** p + abs(s) ** p) ** (-1 / p)
            v.append((x, c * k * w, (lo + hi) / 2 + s * k * (hi - lo) / 2))
    for r in range(len(rows) - 1):
        f += [(r * seg + i, r * seg + (i + 1) % seg, (r + 1) * seg + (i + 1) % seg, (r + 1) * seg + i) for i in range(seg)]
    f += [tuple(range(seg)), tuple(reversed(range((len(rows) - 1) * seg, len(rows) * seg)))]
    top = mesh("anvil", v, f, m, True)
    mod(top, "EDGE_SPLIT", split_angle=math.radians(32))
    out.append(top)
    sec = [(0.0, 0.20, 0.120), (0.035, 0.195, 0.115), (0.065, 0.13, 0.080), (0.12, 0.095, 0.058), (0.17, 0.11, 0.064), (0.22, 0.17, 0.076)]
    v, f = [], []
    for z, hx, hy in sec:
        v += [(hx * a, hy * b, z) for a, b in ((-1, -0.7), (-0.8, -1), (0.8, -1), (1, -0.7), (1, 0.7), (0.8, 1), (-0.8, 1), (-1, 0.7))]
    for r in range(len(sec) - 1):
        f += [(r * 8 + i, r * 8 + (i + 1) % 8, (r + 1) * 8 + (i + 1) % 8, (r + 1) * 8 + i) for i in range(8)]
    out.append(bevel(mesh("waist", v, f, m), 0.010))
    g = group(out, at, (0, 0, turn), size)
    mark(index, g)
    return g


def hot_blade(l=0.95, w=0.036):
    """A sword blade without a hilt. White hot at the tip, red in the middle, dark at the tang. Along X, flat side up."""
    m = bpy.data.materials.new("hot")
    m.use_nodes = True
    nt = m.node_tree
    n, k, b = nt.nodes, nt.links, nt.nodes["Principled BSDF"]
    tc, sp, rp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeValToRGB")
    k.new(tc.outputs["Object"], sp.inputs[0])
    mr = n.new("ShaderNodeMapRange")
    mr.inputs[1].default_value, mr.inputs[2].default_value = -l / 2, l / 2
    k.new(sp.outputs[0], mr.inputs[0])
    k.new(mr.outputs[0], rp.inputs[0])
    e = rp.color_ramp.elements
    e[0].position, e[0].color = 0.02, (1.0, 0.50, 0.12, 1)
    e[1].position, e[1].color = 0.92, (0.0, 0.0, 0.0, 1)
    for p, c in ((0.30, (1.0, 0.33, 0.045, 1)), (0.55, (0.72, 0.10, 0.012, 1)), (0.76, (0.14, 0.010, 0.002, 1))):
        e.new(p).color = c
    k.new(rp.outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 3.4
    b.inputs["Base Color"].default_value, b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = (0.32, 0.33, 0.36, 1), 1.0, 0.32
    v = []
    for t, s in ((0, 0.02), (0.05, 0.42), (0.14, 0.75), (0.5, 0.92), (0.80, 1.0), (0.805, 0.45), (1.0, 0.30)):
        x, h = -l / 2 + t * l, w * s
        v += [(x, -h, 0), (x, -h * 0.25, 0.007 * min(1, s * 1.4)), (x, h * 0.25, 0.007 * min(1, s * 1.4)), (x, h, 0), (x, 0, -0.007 * min(1, s * 1.4))]
    f = [(r * 5 + i, r * 5 + (i + 1) % 5, r * 5 + 5 + (i + 1) % 5, r * 5 + 5 + i) for r in range(6) for i in range(5)] + [(30, 31, 32, 33, 34)]
    return mesh("blade", v, f, m)


def steel_card():
    """Bars of steel in front, a blade that still glows on the anvil, and the fire of the forge."""
    # a block of oak carries the anvil
    ok = oak(0.8)
    mark(8, lathe([(0.0005, -0.45), (0.33, -0.45), (0.325, 0.0), (0.31, 0.012), (0.0005, 0.012)], ok, (0.10, 0.22, 0.0), 40), tube([(0.10 + 0.331 * math.cos(a), 0.22 + 0.331 * math.sin(a), -0.10) for a in np.linspace(0, 6.283, 50, endpoint=False)], 0.016, iron(), closed=True))
    anvil((0.12, 0.20, 0.012), -14, 1.0)
    b = hot_blade(0.92, 0.058)
    b.location, b.rotation_euler = (0.005, 0.09, 0.400), (math.radians(48), math.radians(9), math.radians(6))
    mark(16, b)
    mark(14, hammer((0.24, 0.24, 0.362), 38))
    # the table in front with the bars
    mark(6, pieces("bench", [((0, -0.62 + k * 0.17, -0.105), (1.1, 0.082, 0.03), None) for k in range(4)], scan("wood_table_worn", 1.1, bright=0.6), 0.008, 0.002))
    z = -0.074
    ingot((-0.235, -0.30, z), 58, index=12)
    ingot((-0.065, -0.36, z), 62, index=13)
    ingot((0.105, -0.42, z), 55, index=17)
    ingot((-0.160, -0.325, z + 0.087), 64, index=18)
    ingot((0.015, -0.385, z + 0.087), 52, index=19)
    ingot((-0.075, -0.345, z + 0.174), 70, index=20)
    # the forge
    clay = scan("medieval_blocks_05", 1.4, bright=0.45, sat=0.6, vary=0.2)
    CHUNK[0] = 0.7
    hole = inside_arch(0.42, 0.42, 0, 0.16)
    w = wall(4, 3, clay, 0.22, 0.38, 0.3, hole=lambda x, zz, a, c: hole(x + 0.10, zz - 0.42, a, c) and zz > 0.42)
    w.location = (0.0, 1.10, -0.35)
    mark(4, w)
    a = voussoirs(0.42, 0.42, stone(1.0, 0.6), 0, 0.17, 0.35, y=-0.04, n=9)
    a.location = (-0.10, 1.10, 0.07)
    mark(5, a)
    mark(3, box((-0.10, 1.9, 0.6), (1.4, 0.03, 1.6), flat("#5a1c0a", 1, glow=0.35), bev=0))
    coal = [((-0.10 + rng.uniform(-0.42, 0.42), 1.25 + rng.uniform(-0.1, 0.4), 0.10 + rng.uniform(0, 0.09)), (0.045,) * 3, Euler((rng.random() * 3, rng.random() * 3, 0)).to_matrix()) for _ in range(90)]
    mark(7, pieces("coal", coal[:55], flat("#16110f", 0.8), 0.008, 0.012), pieces("embers", coal[55:], flat("#ff5a14", 1, glow=3.2), 0.008, 0.012))
    for x, h in ((-0.32, 0.26), (-0.12, 0.40), (0.08, 0.30), (-0.22, 0.33), (0.0, 0.25)):
        flame((x, 1.30 + rng.uniform(0, 0.15), 0.16), h, 0.085, 9, 0)
    light("POINT", (-0.10, 1.12, 0.42), power=42, colour=(1, 0.42, 0.12), size=0.2)
    # sparks fly from the blade
    sp = flat("#ffb84a", 1, glow=9)
    for _ in range(34):
        a, q = rng.uniform(0.5, 2.7), rng.uniform(0.06, 0.62)
        p = Vector((0.02 + math.cos(a) * q, 0.05 + rng.uniform(-0.1, 0.1), 0.40 + math.sin(a) * q * 0.8 - 0.35 * q * q))
        d = Vector((math.cos(a), 0, math.sin(a) - 0.6 * q)).normalized()
        mark(21, tube([p, p + d * rng.uniform(0.012, 0.040)], rng.uniform(0.0022, 0.0040), sp, res=4, taper=[1, 0.3]))
    light("POINT", (-0.15, 0.0, 0.46), power=2.2, colour=(1, 0.42, 0.12), size=0.1)
    # cold light for the steel, the fire behind
    light("AREA", (-1.05, -1.15, 0.95), (-0.08, -0.25, 0.1), 26, (0.80, 0.90, 1.0), 0.45)
    light("AREA", (0.9, 0.9, 1.3), (0.05, 0.1, 0.3), 12, (1.0, 0.56, 0.24), 0.5)
    light("AREA", (0.7, -1.4, 0.3), (0, -0.2, 0.1), 2.6, (0.7, 0.8, 1.0), 0.9)
    sky(colour=(0.10, 0.13, 0.20), strength=0.35)
    camera((-0.10, -2.15, 0.74), (0.0, 0.05, 0.235), 47)
    return {"back": {"at": (0.4, 0.3), "reach": 0.7, "light": "#4a2418", "dark": "#0c0c12"}, "canvas": "#1c2030", "darks": "#0e1626", "bloom": 0.55, "saturation": 1.2,
            "brush": {3: 0.9, 4: 0.8, 5: 0.6, 6: 0.7, 7: 0.4, 8: 0.6, 9: 0.2, 16: 0.2, 21: 0.0}}


def hammer(at, turn):
    """A smith's hammer that lies on its side."""
    m = steel(0.3)
    head = pieces("head", [((0, 0, 0), (0.030, 0.075, 0.030), None)], m, 0.008)
    g = group([head, tube([(0, 0, 0), (0.17, 0, 0.0), (0.36, 0, -0.004)], 0.014, oak(1.1), res=10, taper=[0.9, 1.0, 1.2])], Vector(at) + Vector((0, 0, 0.03)), (0, 0, turn))
    return [g]


def build(part):
    return {"tile": tiles, "ale": ale, "steel": steel_card}[part]()
