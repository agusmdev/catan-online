"""Obra: five scenes of people who build."""
from props import *


def pole(p, q, r, mat, index, bark=True):
    """A log from p to q, with pale ends."""
    p, q = Vector(p), Vector(q)
    l = (q - p).length
    o = lathe([(r * 0.93, 0), (r, 0.03), (r * 1.03, l * 0.3), (r * 0.98, l * 0.7), (r * 0.94, l - 0.03), (r * 0.88, l)], mat, seg=20)
    rough_up(o, r * 0.16, 5 / max(r, 0.05) * 0.2, 1)
    end = flat("#e2b878", 0.7, bump=0.4, bump_scale=40, vary=0.08)
    a, b = lathe([(0.0005, -0.004), (r * 0.90, -0.004), (r * 0.93, 0.004)], end, seg=20), lathe([(r * 0.88, l - 0.004), (r * 0.84, l + 0.004), (0.0005, l + 0.004)], end, seg=20)
    rings = [tube([(r * k * math.cos(t), r * k * math.sin(t), -0.006) for t in np.linspace(0, 6.283, 24, endpoint=False)], 0.0035 + r * 0.012, flat("#a8703a", 0.8), closed=True, res=4) for k in (0.28, 0.52, 0.74)]
    g = group([o, a, b] + rings)
    g.matrix_world = Matrix.Translation(p) @ (q - p).to_track_quat("Z", "Y").to_matrix().to_4x4()
    mark(index, g)
    return g


def carrier(name, at, turn, coat, hood_, index=8):
    """Somebody who walks with a load on the right shoulder. Returns the middle of the load and the way they go."""
    _, b = folk(name, dict(at=at, turn=turn, coat=coat, hose="#5a4630", length=0.30, sleeves=1.3, carved=0.6, hood=hood_,
        pose={"hips": (3, 0, 0), "chest": (6, 0, 6), "head": (4, 0, 0)}, step={"L": ((0.13, -0.26, 0.09), (0.15, -1.6, 0.6)), "R": ((-0.13, 0.26, 0.14), (-0.14, -1.4, 0.5))},
        reach={"R": ((-0.26, -0.27, 1.47), (-0.85, 0.0, 1.05)), "L": ((0.22, -0.30, 1.05), (0.8, 0.2, 0.9))}, hand={"R": GRIP}, palm={"R": ((0.05, -0.55, 0.8), (0.1, 0.8, 0.5))}), index=index)
    r = Matrix.Rotation(math.radians(turn), 3, "Z")
    return b["chest"] + r @ Vector((-0.235, 0, 0.165)), r @ Vector((0, -1, 0))


# ---- Cuadrilla de caminos ----
def road_crew():
    """A road of timber through the wood: one drives the logs home with a great maul, another brings the next one."""
    _, a = folk("m-road-maul", dict(at=(-0.36, 0.10, 0.055), turn=28, coat="#b84a1c", hose="#4a4334", length=0.30, sleeves=1.25, carved=0.8, coif="#d9c79c", hat="straw", hat_colour="#7a1c16", beard="#6a3a1c", gloves=None,
        pose={"hips": (4, 0, 0), "belly": (-2, 0, -4), "chest": (-2, -8, 0), "neck": (6, 6, 0), "head": (6, 8, 0)},
        step={"L": ((0.26, -0.30, 0.09), (0.35, -1.4, 0.5)), "R": ((-0.24, 0.20, 0.10), (-0.45, -1.3, 0.5))},
        reach={"R": ((-0.27, -0.26, 1.64), (-0.95, 0.0, 1.20)), "L": ((-0.02, -0.36, 1.46), (0.85, -0.15, 1.05))}, hand={"R": GRIP, "L": GRIP},
        palm={"R": ((0.35, -0.60, 0.70), (0.85, 0.45, -0.1)), "L": ((-0.60, -0.55, 0.55), (-0.25, 0.80, 0.4))}))
    p, q = a["grip.L"], a["grip.R"]
    d = (q - p).normalized()
    d = (d + Vector((-0.10, 0.05, 0.45))).normalized()
    c = (p + q) / 2
    top = c + d * 0.60
    mark(14, tube([c - d * 0.30, c, top + d * 0.06], 0.019, oak(1.2), res=10, taper=[1.25, 1.0, 1.0]))
    head = lathe([(0.0005, -0.19), (0.088, -0.19), (0.102, -0.165), (0.106, 0.0), (0.102, 0.165), (0.088, 0.19), (0.0005, 0.19)], oak(0.95), seg=32)
    hoops = [lathe([(0.105, s * 0.13 - 0.018), (0.112, s * 0.13 - 0.016), (0.112, s * 0.13 + 0.016), (0.105, s * 0.13 + 0.018)], iron(), seg=32) for s in (-1, 1)]
    g = group([head] + hoops)
    side = d.cross(Vector((0, 1, 0))).normalized()
    g.matrix_world = Matrix.Translation(top) @ side.to_track_quat("Z", "Y").to_matrix().to_4x4()
    mark(15, g)
    wood = scan("rough_wood", 0.7, tint="#8a5228", mix=0.55, bright=1.15, vary=0.30)
    c, ahead = carrier("m-road-log", (0.98, 2.7, 0.04), -52, "#2f6a6e", "#8c3a1e")
    pole(c + ahead * 0.62 + Vector((0, 0, 0.06)), c - ahead * 1.30 - Vector((0, 0, 0.10)), 0.098, wood, 9)
    # the road: logs side by side, away to the right
    way = lambda y: 0.05 + 0.055 * max(0, y) ** 1.75 * 0.5
    y, k = -1.35, 0
    while y < 13:
        r = rng.uniform(0.105, 0.135)
        x, half = way(y), 1.0 + rng.uniform(-0.09, 0.09)
        z = -0.035 + rng.uniform(-0.014, 0.014)
        turn = 0.06 * max(0, y) ** 0.75 * -0.5
        dx, dy = math.cos(turn) * half, math.sin(turn) * half
        if y < 6:
            pole((x - dx, y - dy, z), (x + dx, y + dy, z), r, wood, 6 if k % 2 else 7)
        else:
            mark(4, tube([(x - dx, y - dy, z), (x + dx, y + dy, z)], r, wood))
        y += r * 1.93
        k += 1
    for s in (-1, 1):  # long timbers hold the ends
        mark(8, tube([(way(y) + s * 0.93, y, 0.115) for y in np.linspace(-1.5 if s > 0 else 1.0, 12, 22)], 0.055, oak(0.75)))
    for x, y in ((-0.92, -0.72), (1.02, 0.1), (-0.85, 1.4)):
        mark(9, tube([(x, y, -0.1), (x + 0.01, y, 0.34)], 0.036, oak(1.1), taper=[1, 0.95]))
    # logs that wait
    for x, z, r in ((-1.62, 0.12, 0.12), (-1.88, 0.12, 0.12), (-1.75, 0.33, 0.115)):
        pole((x, 1.0, z), (x - 0.5, 3.4, z), r, wood, 9)
    mark(3, ground((44, 50), scan("leafy_grass", 2.6, tint="#5c6a26", mix=0.5, bright=0.85), (0, 20, -0.06), 0.14, 0.7, 7))
    mark(4, ground((3.4, 30), scan("brown_mud_03", 1.6, bright=1.0, sat=0.9), (0.6, 11, -0.055), 0.06, 1.4, 6))
    turf(150, (-3.4, 4.2, -0.6, 7), lambda x, y: abs(x - way(y)) < 1.12, size=(0.9, 1.6), index=4)
    for x, y, s in ((-1.45, 0.75, 1.2), (1.65, 1.0, 1.2), (-1.7, 4.0, 1.5), (2.3, 4.2, 1.6)):
        mark(5, prop("fern_02", (x, y, 0), (0, 0, rng.uniform(0, 360)), s, centre=True))
    for i, (x, y, h) in enumerate(((-2.7, 6.5, 6.8), (3.5, 6.0, 7.5), (-1.4, 10, 7.0), (-4.2, 9, 8.5), (5.2, 11, 9), (4.0, 15, 9), (-2.6, 15, 9.0), (0.4, 19, 8.5), (-5.5, 16, 10), (7.5, 17, 10), (-0.8, 25, 10), (3.0, 25, 10.5), (-4.0, 24, 11), (6.0, 26, 11))):
        fir((x, y, -0.1), h, 3 if y < 12 else 2, i)
    sky("belfast_sunset_puresky", 0.5, 150)
    light("SUN", (0, 0, 9), (4.6, -1.6, 5.0), 4.6, (1.0, 0.74, 0.42), size=1.2)
    only(light("AREA", (-1.6, -1.9, 2.6), (-0.3, 0.1, 1.2), 62, (1.0, 0.80, 0.52), 0.7), seen(10))
    only(light("AREA", (1.6, 1.9, 2.8), (-0.3, 0.1, 1.3), 70, (0.62, 0.76, 1.0), 0.9), seen(10))
    camera((-0.10, -4.7, 1.42), (0.0, 0.2, 1.10), 58)
    return {"back": {"at": (0.72, 0.42), "reach": 0.8, "light": "#ffe0a0", "dark": "#5d8a78"}, "mist": {"from": 11, "to": 40, "curve": 1.0, "most": 0.5}, "rays": [((0.95, 0.0), 1.2, 125, 0.10, "#ffe2a0")],
            "canvas": "#4a3a1c", "darks": "#18241c", "brush": {2: 0.9, 3: 0.85, 4: 0.75, 5: 0.6, 6: 0.5, 7: 0.5, 8: 0.5, 9: 0.45}}


# ---- Maestros canteros ----
def masons():
    """A mason cuts the last roll of a cornice with mallet and chisel. Behind him the wall grows under a crane."""
    _, a = folk("m-mason", dict(at=(-0.24, 0.32, 0.0), turn=24, coat="#2c5f78", hose="#4a3a2a", length=0.42, sleeves=1.5, carved=0.8, apron="#a8692e", hat="cap", hat_colour="#a3271c", beard="#8a7a68", beard_down=1.0,
        pose={"hips": (6, 0, 0), "belly": (8, 0, 0), "chest": (10, -6, 0), "neck": (4, 4, 0), "head": (4, 12, 0), "collar.R": (0, 0, 10)},
        step={"L": ((0.18, -0.14, 0.085), (0.25, -1.5, 0.5)), "R": ((-0.18, 0.14, 0.085), (-0.3, -1.4, 0.5))},
        reach={"R": ((-0.36, -0.36, 1.52), (-0.95, 0.15, 1.10)), "L": ((0.17, -0.50, 1.15), (0.85, -0.05, 1.05))}, hand={"R": GRIP, "L": GRIP},
        palm={"R": ((0.12, -0.45, 0.85), (0.85, -0.4, 0.0)), "L": ((-0.55, -0.62, -0.35), (-0.25, 0.60, -0.75))}))
    g, l = a["grip.R"], a["grip.L"]
    hit = l + Vector((-0.045, 0.02, 0.13))
    d = Vector((0.10, -0.30, 0.95)).normalized()
    m = lathe([(0.016, -0.12), (0.019, 0.02), (0.016, 0.12)], oak(1.15), seg=16)
    k = lathe([(0.0005, 0.10), (0.058, 0.10), (0.078, 0.125), (0.092, 0.20), (0.090, 0.285), (0.074, 0.315), (0.0005, 0.32)], oak(1.0), seg=32)
    band = lathe([(0.093, 0.225), (0.097, 0.23), (0.097, 0.255), (0.092, 0.26)], iron(), seg=32)
    e = group([m, k, band])
    e.matrix_world = Matrix.Translation(g) @ frame_of(d, (0, 1, 0))
    mark(14, e)
    # the chisel points to the block
    point = Vector((0.20, -0.30, 0.955))
    w = (point - l).normalized()
    c = [lathe([(0.013, -0.10), (0.019, -0.095), (0.019, -0.075), (0.013, -0.06), (0.012, 0.10), (0.010, (point - l).length - 0.03)], steel(0.25), seg=12)]
    o = mesh("edge", [(-0.022, -0.003, (point - l).length), (0.022, -0.003, (point - l).length), (0.010, -0.010, (point - l).length - 0.05), (-0.010, -0.010, (point - l).length - 0.05), (-0.010, 0.010, (point - l).length - 0.05), (0.010, 0.010, (point - l).length - 0.05)], [(0, 1, 2, 3), (1, 0, 4, 5), (3, 2, 5, 4), (0, 3, 4), (1, 5, 2)], steel(0.25))
    for q in c + [o]:
        stand(q, l, w, (0, 1, 0))
    mark(15, c, o)
    block()
    wall_at_work()
    for _ in range(26):  # chips fly
        s = rng.uniform(0.006, 0.019)
        q = point + Vector((rng.uniform(-0.05, 0.34), rng.uniform(-0.28, 0.05), rng.uniform(-0.04, 0.22)))
        mark(16, pieces("chip", [(q, (s, s * 0.7, s * 0.45), Euler((rng.random() * 3, rng.random() * 3, rng.random() * 3)).to_matrix())], stone(0.6, 1.4), 0.002))
    sky("belfast_sunset_puresky", 0.5, 60)
    light("SUN", (0, 0, 9), (4.6, 1.4, 5.2), 3.6, (1.0, 0.80, 0.52), size=1.0)
    only(light("AREA", (-1.7, -1.7, 2.5), (-0.1, 0.1, 1.1), 60, (1.0, 0.80, 0.52), 0.6), seen(10))
    only(light("AREA", (1.7, 1.7, 2.4), (-0.2, 0.2, 1.3), 48, (0.58, 0.72, 1.0), 0.8), seen(10))
    camera((-0.02, -3.9, 1.50), (0.02, 0.2, 1.10), 62)
    return {"back": {"at": (0.4, 0.2), "reach": 0.9, "light": "#f6e2b4", "dark": "#5a94b8"}, "mist": {"from": 9, "to": 36, "curve": 1.0, "most": 0.45}, "canvas": "#4a3a24", "darks": "#1a2230",
            "brush": {2: 0.9, 3: 0.8, 4: 0.7, 5: 0.6, 6: 0.55, 7: 0.5, 8: 0.45, 9: 0.45}}


def block():
    """A corner stone of a cornice: rolls and a hollow, cut at the left, still rough at the right. It lies on trestles."""
    pale = stone(1.0, 1.35, vary=0.0, sat=0.55)
    prof = [(0.0, 0.0), (-0.035, 0.0), (-0.035, 0.05), (0.0, 0.065)] + [(-0.055 * math.sin(t) - 0.0, 0.115 - 0.05 * math.cos(t)) for t in np.linspace(0, math.pi, 9)] + [(-0.012, 0.172)] + [(-0.012 - 0.075 * (1 - math.cos(t)), 0.172 + 0.085 * math.sin(t)) for t in np.linspace(0.1, math.pi / 2, 7)] + [(-0.115, 0.262), (-0.115, 0.32)]
    x0, x1, z0, y0, deep = -0.10, 0.92, 0.635, -0.27, 0.52
    v, f, n = [], [], len(prof)
    cuts = 26
    for i in range(cuts + 1):
        x = x0 + (x1 - x0) * i / cuts
        done = 1 if x < 0.30 else 0
        for y, z in prof:
            if not done:
                y = -0.105 + rng.uniform(-0.014, 0.014)
            v.append((x, y0 + y + (0 if done else rng.uniform(-0.008, 0.008)), z0 + z))
    for i in range(cuts):
        f += [(i * n + k, (i + 1) * n + k, (i + 1) * n + k + 1, i * n + k + 1) for k in range(n - 1)]
    b = len(v)
    v += [(x0, y0 + deep, z0), (x1, y0 + deep, z0), (x0, y0 + deep, z0 + 0.32), (x1, y0 + deep, z0 + 0.32)]
    f += [tuple([b] + list(range(n)) + [b + 2])[::-1], (n - 1, cuts * n + n - 1, b + 3, b + 2), tuple([b + 1] + [cuts * n + k for k in range(n)] + [b + 3]), (0, b, b + 1, cuts * n)]
    o = mesh("block", v, f, pale)
    mod(o, "BEVEL", width=0.007, segments=2, limit_method="ANGLE", angle_limit=math.radians(40))
    rough_up(o, 0.008, 12)
    o.rotation_euler = (0, 0, math.radians(-7))
    mark(12, o)
    ok = oak(0.95)
    for x in (0.10, 0.72):
        mark(9, box((x, -0.06, 0.585), (0.13, 0.78, 0.10), ok, (0, 0, -7)))
        for s in (-1, 1):
            mark(9, beam((x + s * 0.04, -0.34, 0.56), (x + s * 0.16, -0.42, 0.0), 0.075, ok), beam((x + s * 0.04, 0.22, 0.56), (x + s * 0.16, 0.30, 0.0), 0.075, ok))
    # what a mason needs lies about: a square, a trowel, chips
    mark(13, prop("trowel_01", (0.60, -0.20, 0.965), (0, 0, 150), 1.15, centre=True))
    mark(8, pieces("chips", [((rng.uniform(-0.8, 1.1), rng.uniform(-1.1, 0.3), 0.012), (rng.uniform(0.012, 0.045), rng.uniform(0.012, 0.035), 0.012), Euler((0.2, 0.3, rng.random() * 3)).to_matrix()) for _ in range(90)], stone(0.6, 1.2), 0.004, 0.006))


def wall_at_work():
    """A city wall half built, a scaffold, and a crane with a stone on its hook."""
    st, ok = stone(1.7, 0.98), oak(0.85)
    # the top runs down to the right in steps
    top = lambda x: 2.95 if x < -1.0 else 2.45 if x < -0.25 else 1.95 if x < 0.45 else 1.55
    w = wall(9, 3.0, st, 0.28, 0.48, 0.5, hole=lambda x, z, a, b: z > top(x))
    w.location = (0.2, 3.6, 0)
    for o in list(w.children):
        bpy.data.objects.remove(o)
    mark(5, w, box((0.2, 3.95, 0.8), (9, 0.4, 1.6), st, bev=0))
    # one tower stands already, with teeth
    t = wall(1.7, 3.55, stone(1.7, 0.85), 0.28, 0.44, 0.5)
    t.location = (-1.45, 4.9, 0)
    mark(6, t, pieces("teeth", [((-2.12 + k * 0.45, 4.9, 3.72), (0.14, 0.24, 0.19), None) for k in range(4)], stone(1.4, 0.95), 0.02))
    for x in (-1.5, 0.2, 1.9):
        mark(7, tube([(x, 2.7, -0.1), (x, 2.72, 2.6 if x < 0 else 2.25)], 0.050, ok), tube([(x, 2.72, 1.85), (x, 3.7, 1.85)], 0.04, ok))
    mark(7, tube([(-1.9, 2.66, 1.80), (2.7, 2.66, 1.84)], 0.042, ok), box((0.4, 3.0, 1.92), (4.4, 0.62, 0.05), ok))
    # the crane: a mast, an arm, a wheel to walk in
    before = set(bpy.data.objects)
    m = Vector((0, 0, 0))
    mark(8, beam(m, m + Vector((0, 0, 7.0)), 0.26, ok), beam(m + Vector((0.8, 0, 5.3)), m + Vector((-3.0, 0, 7.6)), 0.20, ok), beam(m + Vector((0, 0, 4.2)), m + Vector((-1.7, 0, 6.8)), 0.13, ok), beam(m + Vector((0, 0, 6.95)), m + Vector((-2.9, 0, 7.55)), 0.06, ok))
    c = m + Vector((0.35, -0.4, 3.9))
    ring = []
    for k in range(20):
        a0 = 2 * math.pi * k / 20
        for y in (-0.38, 0.38):
            ring.append((c + Vector((math.cos(a0) * 1.12, y, math.sin(a0) * 1.12)), (0.05, 0.04, 0.185), Matrix.Rotation(-a0, 3, "Y")))
        ring.append((c + Vector((math.cos(a0) * 1.06, 0, math.sin(a0) * 1.06)), (0.022, 0.38, 0.085), Matrix.Rotation(-a0, 3, "Y")))
    for k in range(6):
        a0 = math.pi * k / 3
        ring.append((c + Vector((math.cos(a0) * 0.55, -0.40, math.sin(a0) * 0.55)), (0.55, 0.03, 0.045), Matrix.Rotation(-a0, 3, "Y")))
    mark(8, pieces("wheel", ring, scan("rough_wood", 0.9, tint="#a8682e", mix=0.8, bright=1.2), 0.01))
    e = m + Vector((-2.95, 0, 7.5))
    rope_ = flat("#c8a868", 0.9)
    s = Vector((e.x, e.y, 4.75))
    mark(9, tube([e, s + Vector((0, 0, 0.75))], 0.022, rope_), tube([s + Vector((-0.38, 0, 0.12)), s + Vector((0, 0, 0.75)), s + Vector((0.38, 0, 0.12))], 0.018, rope_), box(s, (1.25, 0.7, 0.62), stone(1.0, 1.25), (0, 4, 10), 0.03))
    group([o for o in bpy.data.objects if o not in before], (1.32, 6.0, 0.10), scale=0.43)
    mark(3, ground((40, 40), scan("brown_mud_03", 2.0, bright=1.25, sat=0.8), (0, 14, -0.02), 0.06, 1.0, 6))
    mark(9, pieces("pile", [((-1.35 + rng.uniform(-0.25, 0.25), 1.75 + rng.uniform(-0.15, 0.2), 0.14 + 0.27 * k), (0.20, 0.17, 0.13), Matrix.Rotation(rng.uniform(-0.3, 0.3), 3, "Z")) for k in (0, 0, 0, 1, 1, 2)], stone(1.1, 1.15), 0.02))


# ---- Buena veta ----
def rock_sheet(shape, nu, nv, mat, amount=0.35, scale=1.3):
    o = mesh("rock", [shape(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)], [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)], mat)
    for k, (s, a) in enumerate(((scale, amount), (scale * 3.1, amount * 0.42), (scale * 8, amount * 0.14))):
        t = bpy.data.textures.new("r", "VORONOI" if k < 2 else "CLOUDS")
        t.noise_scale = 1 / s
        mod(o, "DISPLACE", texture=t, strength=a, mid_level=0.4, texture_coords="GLOBAL")
    return o


ICO = [(0, s, t * 1.618) for s in (-1, 1) for t in (-1, 1)] + [(s, t * 1.618, 0) for s in (-1, 1) for t in (-1, 1)] + [(t * 1.618, 0, s) for s in (-1, 1) for t in (-1, 1)]


def lumps(items, mat, crystal=0.25):
    """Nuggets with many small faces, and here and there a crystal with a point. An item is (place, size)."""
    v, f = [], []
    corners = [Vector(p).normalized() for p in ICO]
    near = [(i, j, k) for i in range(12) for j in range(i + 1, 12) for k in range(j + 1, 12) if all((corners[a] - corners[b]).length < 1.1 for a, b in ((i, j), (j, k), (i, k)))]
    near = [(i, j, k) if (corners[j] - corners[i]).cross(corners[k] - corners[i]).dot(corners[i]) > 0 else (i, k, j) for i, j, k in near]
    for p, s in items:
        b, turn = len(v), Euler((rng.random() * 6, rng.random() * 6, rng.random() * 6)).to_matrix()
        if rng.random() < crystal:
            l, w = s * rng.uniform(1.1, 1.8), s * 0.52
            v += [turn @ Vector((w * math.cos(a), w * math.sin(a), z)) + Vector(p) for z in (-l * 0.6, l * 0.5) for a in np.linspace(0, 2 * math.pi, 6, endpoint=False)] + [turn @ Vector((0, 0, l)) + Vector(p)]
            f += [(b + i, b + (i + 1) % 6, b + 6 + (i + 1) % 6, b + 6 + i) for i in range(6)] + [(b + 6 + i, b + 6 + (i + 1) % 6, b + 12) for i in range(6)]
        else:
            flat_ = Vector((1, rng.uniform(0.65, 1), rng.uniform(0.55, 0.9)))
            v += [turn @ Vector((c.x * flat_.x, c.y * flat_.y, c.z * flat_.z)) * s * rng.uniform(0.72, 1.18) + Vector(p) for c in corners]
            f += [(b + i, b + j, b + k) for i, j, k in near]
    return mesh("lumps", v, f, mat)


def nuggets(line, wide, n, mat, size=(0.03, 0.085), index=12, out=(0, -1, 0)):
    """Lumps and crystals of gold along a line in the rock."""
    m = len(line) - 1
    items = []
    for _ in range(n):
        u = rng.random() * m
        i = min(int(u), m - 1)
        p, t = line[i].lerp(line[i + 1], u - i), (line[i + 1] - line[i]).normalized()
        k = wide * (0.55 + 0.45 * math.sin(u * 2.3 + 1) ** 2)
        side = t.cross(Vector(out)).normalized()
        q = rng.gauss(0, 0.42)
        s = rng.uniform(*size) * (1.15 - min(0.6, abs(q) * 0.55))
        items.append((p + side * q * k + Vector(out) * rng.uniform(-0.02, 0.05), s))
    o = lumps(items, mat)
    mark(index, o)
    return o


def good_seam():
    """A miner drives the pick into a thick seam of gold. The cart behind is full already."""
    _, a = folk("m-miner", dict(at=(0.40, -0.42, 0.0), turn=-98, coat="#c26a24", hose="#4a4038", length=0.34, sleeves=1.4, carved=0.8, hood="#2a7a80", belt=True,
        pose={"hips": (4, 0, 0), "belly": (8, 0, 0), "chest": (10, 0, 0), "neck": (0, 8, 0), "head": (0, 10, 0)}, step={"L": ((0.18, -0.34, 0.085), (0.3, -1.4, 0.6)), "R": ((-0.17, 0.24, 0.10), (-0.3, -1.3, 0.4))},
        reach={"R": ((-0.12, -0.50, 1.36), (-0.95, -0.05, 1.10)), "L": ((0.06, -0.36, 1.12), (0.9, -0.05, 0.85))}, hand={"R": GRIP, "L": GRIP}, palm={"R": ((0.35, -0.75, 0.45), (0.65, 0.35, 0.3)), "L": ((-0.45, -0.75, 0.25), (-0.6, 0.35, 0.3))}))
    rock = scan("rocky_trail", 1.1, tint="#4c4658", mix=0.75, bright=0.52, sat=0.8, bump=1.0)
    hard = flat("#ffc23a", 0.24, 1.0, 0.35, 22, vary=0.30)
    # the face of the rock at the left turns round to the back
    def face(u, v):
        a = u * 1.35
        return (-1.05 + 1.9 * u * u + 0.25 * math.sin(v * 5), -1.7 + 3.4 * u - 0.6 * u * u, -0.1 + 3.4 * v)
    mark(6, rock_sheet(face, 90, 90, rock, 0.34, 1.5))
    mark(4, rock_sheet(lambda u, v: (-1.2 + 4.2 * u, 2.1 + 0.4 * math.sin(u * 5), -0.1 + 3.6 * v), 70, 60, rock, 0.5, 1.2))
    mark(4, rock_sheet(lambda u, v: (1.75 - 0.35 * v + 0.2 * math.sin(u * 6), 2.6 - 5.0 * u, -0.1 + 3.6 * v), 70, 60, rock, 0.45, 1.3))
    mark(3, rock_sheet(lambda u, v: (-1.8 + 4.0 * u, -1.6 + 4.6 * v, 2.85 - 0.5 * (2 * u - 1) ** 2), 50, 50, rock, 0.4, 1.4))
    mark(5, ground((6, 7), scan("rocky_trail", 1.4, tint="#5a5058", mix=0.5, bright=0.5), (0, 0.5, 0), 0.10, 2.0, 7))
    ray = bpy.context.evaluated_depsgraph_get()
    cam = Vector((0.0, -4.4, 1.35))
    seam = []
    for sx, sz in ((-0.60, 2.62), (-0.52, 2.25), (-0.66, 1.92), (-0.52, 1.62), (-0.56, 1.34), (-0.70, 1.06), (-0.54, 0.80), (-0.42, 0.52), (-0.58, 0.22)):
        goal = Vector((sx, 0.4, sz))  # where the eye sees it on the rock
        hit, at, normal, *_ = bpy.context.scene.ray_cast(ray, cam, (goal - cam).normalized())
        seam.append((at if hit else goal) + (cam - (at if hit else goal)).normalized() * 0.02)
    line = smooth_path(seam, 7)
    vein = join([tube(line, 0.055, hard, res=10, taper=[0.75 + 0.45 * math.sin(i * 0.9) ** 2 for i in range(len(line))])])
    rough_up(vein, 0.10, 9)
    mark(13, vein)
    nuggets(line, 0.22, 1300, hard, (0.016, 0.068), 13, (0.25, -0.95, 0.1))
    for k, i in enumerate((10, 24, 36)):  # thin veins that leave it
        s = line[i]
        b = []
        for t in np.linspace(0, 1, 6):
            goal = s + Vector(((0.62, -0.30, 0.50)[k] * t, 0, (0.40, 0.18, -0.10)[k] * t + 0.05 * math.sin(t * 9)))
            hit, at, normal, *_ = bpy.context.scene.ray_cast(ray, cam, (goal - cam).normalized())
            b.append((at if hit else goal) + (cam - (at if hit else goal)).normalized() * 0.015)
        nuggets(smooth_path(b, 5), 0.045, 130, hard, (0.010, 0.030), 13, (0.25, -0.95, 0.1))
    # the pick bites into the seam: its handle lies in both fists
    along = (a["grip.L"] - a["grip.R"]).normalized()
    pick(a["grip.R"] - along * 0.30, along, (-0.96, 0.10, -0.24), 15)
    chips = [(a["grip.R"] - along * 0.30 + Vector((-0.34 + rng.uniform(-0.10, 0.22), rng.uniform(-0.2, 0.0), rng.uniform(-0.25, 0.20))), rng.uniform(0.006, 0.018)) for _ in range(26)]
    mark(16, lumps(chips, hard))
    cart((0.60, -1.28, -0.16), 20, hard, rock)
    lantern((0.62, 0.30, 1.86), 1.35, 17, 7)
    mark(7, tube([(0.62, 0.42, 2.34), (0.62, 0.30, 2.32), (0.62, 0.30, 2.24)], 0.014, iron()))
    timber = oak(0.7)
    mark(7, beam((1.20, 0.55, -0.1), (1.12, 0.55, 2.35), 0.22, timber), beam((-1.2, 0.55, 2.42), (1.7, 0.55, 2.42), 0.24, timber), beam((1.16, 0.55, 1.70), (0.62, 0.55, 2.35), 0.14, timber))
    for k in range(9):  # sleepers and rails
        mark(6, box((0.42 + 0.045 * k * 0.5, -1.55 + k * 0.42, 0.035), (0.80, 0.13, 0.06), timber, (0, 0, 4)))
    light("AREA", (-1.5, -2.3, 2.3), (-0.20, -0.2, 1.4), 74, (1.0, 0.80, 0.50), 0.5)
    light("AREA", (1.1, -1.5, 2.3), (0.2, 0.4, 0.8), 26, (0.50, 0.62, 1.0), 0.8)
    light("POINT", (0.5, 1.5, 1.8), power=20, colour=(1, 0.56, 0.24), size=0.15)
    light("AREA", (0.3, -3.4, 1.0), (0, 0, 1), 6, (1.0, 0.8, 0.6), 1.0)
    sky(colour=(0.10, 0.11, 0.18), strength=0.4)
    camera(cam, (0.0, 0.0, 1.16), 56)
    return {"back": {"at": (0.7, 0.4), "reach": 0.8, "light": "#4a3a50", "dark": "#0c0a14"}, "canvas": "#241c2c", "darks": "#141028", "bloom": 0.5, "saturation": 1.22, "exposure": 1.1,
            "brush": {3: 0.95, 4: 0.9, 5: 0.7, 6: 0.55, 7: 0.6}}


def pick(eye_at, along, point, index, size=1.0):
    """A miner's pick: its head at `eye_at`, the handle goes away along `along`, one end looks to `point`."""
    s, ok = steel(0.30), oak(1.1)
    a = Vector(along).normalized()
    arc = smooth_path([(-0.30, 0, -0.085), (-0.16, 0, -0.015), (0, 0, 0.012), (0.16, 0, -0.015), (0.30, 0, -0.085)], 8)
    head = tube(arc, 0.027, s, res=8, taper=[0.12 + 1.0 * math.sin(math.pi * i / 32) ** 0.55 for i in range(33)])
    eye = box((0, 0, 0.005), (0.075, 0.062, 0.070), s, bev=0.010)
    h = tube([(0, 0, 0.05), (0, 0, -0.4), (0, 0, -0.82)], 0.019, ok, res=10, taper=[1.15, 0.95, 1.2])
    g = group([head, eye, h])
    z = -a
    x = Vector(point)
    x = (x - z * x.dot(z)).normalized()
    m = Matrix((x, z.cross(x), z)).transposed().to_4x4() @ Matrix.Scale(size, 4)
    g.matrix_world = Matrix.Translation(Vector(eye_at)) @ m
    mark(index, g)
    return g


def cart(at, turn, hard, rock):
    """A mine cart of planks with iron bands, heaped with ore."""
    ok, ir = scan("rough_wood", 0.7, tint="#9a5c2c", mix=0.7, bright=1.05, vary=0.12), iron()
    it = []
    for k in range(4):
        z, g = 0.27 + k * 0.105, 0.012 * k
        it += [((0, s * (0.245 + g), z), (0.40 + g, 0.018, 0.050), None) for s in (-1, 1)] + [((s * (0.40 + g), 0, z), (0.018, 0.245 + g, 0.050), None) for s in (-1, 1)]
    objs = [pieces("cart", it, ok, 0.006, 0.002)]
    objs.append(pieces("bands", [((x, s * 0.283, 0.42), (0.020, 0.010, 0.225), None) for x in (-0.36, 0.0, 0.36) for s in (-1, 1)] + [((s * 0.438, y, 0.42), (0.010, 0.020, 0.225), None) for y in (-0.2, 0.2) for s in (-1, 1)] + [((0, s * 0.290, 0.635), (0.47, 0.022, 0.016), None) for s in (-1, 1)] + [((s * 0.455, 0, 0.635), (0.022, 0.31, 0.016), None) for s in (-1, 1)] + [((0, 0, 0.20), (0.44, 0.20, 0.022), None)], ir, 0.004))
    for x in (-0.26, 0.26):
        for y in (-0.25, 0.25):
            objs.append(lathe([(0.0005, -0.026), (0.040, -0.030), (0.045, -0.016), (0.100, -0.014), (0.105, -0.022), (0.125, -0.022), (0.125, 0.022), (0.0005, 0.022)], ir, (x, y, 0.13), 28, rot=(90 if y < 0 else -90, 0, 0)))
    g = group(objs, at, (0, 0, turn))
    mark(10, g)
    ore, plain = [], []
    for _ in range(260):
        a, q = rng.uniform(0, 6.28), math.sqrt(rng.random())
        p = Vector((math.cos(a) * q * 0.40, math.sin(a) * q * 0.25, 0.60 + 0.20 * (1 - q ** 1.8) * rng.uniform(0.3, 1)))
        p = Matrix.Rotation(math.radians(turn), 3, "Z") @ p + Vector(at)
        s = rng.uniform(0.026, 0.062)
        (ore if rng.random() < 0.72 else plain).append((p, s))
    mark(12, lumps(ore, hard, 0.15))
    mark(11, lumps(plain, scan("rocky_trail", 0.5, tint="#5c5666", mix=0.7, bright=0.9), 0))


# ---- Nuevo trazado ----
def arrow(l, h, mat, index, notch=True, trim=None):
    """A board with a point to +X, its root at the origin."""
    p = [(-0.10, -h / 2), (l - h * 0.55, -h / 2), (l, 0), (l - h * 0.55, h / 2), (-0.10, h / 2)] + ([(-0.03, 0)] if notch else [])
    o = mesh("board", [(x, 0, z) for x, z in p], [tuple(range(len(p)))], mat)
    mod(o, "SOLIDIFY", thickness=0.045, offset=0)
    mod(o, "BEVEL", width=0.010, segments=2, limit_method="ANGLE", angle_limit=math.radians(30))
    out = [o]
    if trim:
        q = [((x - l * 0.45) * 0.88 + l * 0.45, z * 0.74) for x, z in p[:5]]
        out.append(tube([(x, -0.026, z) for x, z in q], 0.0095, trim, closed=True))
    mark(index, out)
    return out


def new_route():
    """A signpost at a fork. The old arm hangs broken towards a road that is being taken up; the new one shows the way over the hill."""
    old, new_ = scan("rough_wood", 0.7, tint="#6f6a62", mix=0.85, bright=0.85), scan("rough_wood", 0.7, tint="#c9853a", mix=0.65, bright=1.35)
    post = scan("rough_wood", 0.6, tint="#7a4e28", mix=0.7, bright=1.0)
    x0 = -0.36
    mark(12, rough_up(beam((x0, 0, -0.2), (x0 + 0.015, 0, 2.62), 0.150, post, bev=0.018), 0.018, 5, 2), mesh("cap", [(x0 - 0.115 + 0.015, -0.115, 2.60), (x0 + 0.13, -0.115, 2.60), (x0 + 0.13, 0.115, 2.60), (x0 - 0.10, 0.115, 2.60), (x0 + 0.015, 0, 2.80)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)], post))
    red, au = cloth("#b3241c"), gold()
    g = group(arrow(1.08, 0.34, new_, 14, True, au), (x0 - 0.10, -0.105, 2.16), (0, -7, 0))
    mark(14, g)
    # a sign for the new road: a sun with rays, painted on the board
    sun = [ball((0.28, -0.030, 0), 0.050, au, 24, 0.5)] + [tube([(0.28 + 0.068 * math.cos(a), -0.027, 0.068 * math.sin(a)), (0.28 + 0.104 * math.cos(a), -0.027, 0.104 * math.sin(a))], 0.008, au, taper=[1, 0.4]) for a in np.linspace(0, 6.283, 10, endpoint=False)]
    for o in sun:
        o.parent = g
        o.pass_index = 14
    e = group(arrow(0.86, 0.29, old, 13, True), (x0 + 0.02, -0.10, 1.60), (0, 68, 0))
    mark(13, e)
    for z, r in ((2.16, 14), (1.60, 13)):
        mark(15, ball((x0 + (0.0 if r == 14 else 0.02), -0.140, z), 0.021, iron(), 12), ball((x0 + 0.02, -0.140, z - 0.09), 0.017, iron(), 12) if r == 14 else ball((x0 - 0.03, -0.080, 1.68), 0.017, iron(), 12))
    # stones hold the post, a mallet and pegs with red flags mark the new line
    mark(11, pieces("foot", [((x0 + 0.26 * math.cos(a) * rng.uniform(0.8, 1.1), 0.24 * math.sin(a), 0.05), (rng.uniform(0.07, 0.12), rng.uniform(0.07, 0.10), 0.085), Euler((rng.uniform(-0.2, 0.2), 0.2, a)).to_matrix()) for a in np.linspace(0, 6.28, 10, endpoint=False)], stone(1.0, 1.0, moss=0.2), 0.025, 0.012))
    land = lambda x, y: -0.02 + (0.9 * math.exp(-((x + 5) / 6) ** 2 - ((y - 16) / 7) ** 2) + 2.6 * (1 - math.exp(-max(0, y - 9) / 16)) * (0.6 + 0.4 * math.sin(x * 0.16 + 1.2)) if y > 0 else 0)
    good = lambda y: 0.30 + 0.62 * math.sin(max(0, y) * 0.23) * (1 + max(0, y) * 0.10) - 0.005 * max(0, y) ** 1.5   # x of the new road
    bad = lambda y: 0.22 - 0.02 * y - 0.115 * max(0, y + 0.3) ** 1.42
    v, f, n = [], [], 0
    for road, w, far, mat, idx in ((good, 0.52, 26, scan("brown_mud_03", 1.4, tint="#f0cc90", mix=0.75, bright=2.7), 8), (bad, 0.42, 9.5, scan("brown_mud_03", 1.4, tint="#6a5a48", mix=0.6, bright=1.05), 5)):
        ys = np.concatenate([np.linspace(-1.9, 6, 60), np.linspace(6.3, far, 60)])
        v = [(road(y) + s * w * (1 + 0.04 * math.sin(y * 3 + s)), y, land(road(y) + s * w, y) + 0.035) for y in ys for s in (-1, -0.5, 0, 0.5, 1)]
        f = [(j * 5 + i, j * 5 + i + 1, (j + 1) * 5 + i + 1, (j + 1) * 5 + i) for j in range(len(ys) - 1) for i in range(4)]
        o = mesh("road", v, f, mat, True)
        rough_up(o, 0.03, 3)
        mark(idx, o)
    ok = scan("rough_wood", 0.7, tint="#80563a", mix=0.6, bright=1.0, vary=0.15)
    for k in range(11):  # the old road: planks are torn out and lie across
        y = 1.0 + k * 0.42
        if k in (2, 3, 5, 6, 8):
            continue
        x = bad(y)
        mark(7, box((x, y, land(x, y) + 0.07), (0.84, 0.17, 0.055), ok, (0, 0, rng.uniform(12, 20)), 0.012))
    for x, y, a, t in ((-1.05, 0.35, 64, 8), (-1.22, 0.55, 40, 16), (-0.98, 0.75, 82, -6)):
        mark(9, box((x, y, 0.09), (0.86, 0.17, 0.055), ok, (0, t * 0.5, a), 0.012))
    for k, y in enumerate((0.1, 1.5, 3.4, 6.0, 9.5, 14)):  # pegs with little flags at both sides
        for s in ((1,) if k < 2 else (-1, 1)):
            x = good(y) + s * 0.72
            z = land(x, y)
            q = 1.0 + 0.05 * y
            mark(10, tube([(x, y, z - 0.05), (x, y, z + 0.66 * q)], 0.017 * q, new_), mesh("pennant", [(x, y - 0.01, z + 0.66 * q), (x + 0.30 * q, y + 0.03, z + 0.55 * q), (x, y - 0.01, z + 0.44 * q)], [(0, 1, 2)], red))
    c, ahead = carrier("m-route-plank", (0.86, 3.3, 0.0), 152, "#c25a24", "#2a7a80", 11)
    for k in range(2):
        mark(9, beam(c + ahead * 1.0 + Vector((0, 0, 0.02 + 0.06 * k)), c - ahead * 1.1 + Vector((0, 0, 0.0 + 0.06 * k)), 0.19, ok, 0.05))
    mark(9, mallet((0.74, -0.42, 0.10), (0.5, 0.1, 0.28), (0.8, -0.6, 0), new_, oak(0.8)))
    mark(3, ground((70, 60), scan("leafy_grass", 2.4, tint="#76882c", mix=0.5, bright=1.1), (0, 26, 0), 0.10, 0.8, 8, land))
    turf(330, (-3.0, 3.6, -1.2, 7), lambda x, y: abs(x - good(y)) < 0.60 or abs(x - bad(y)) < 0.52 or math.hypot(x - x0, y) < 0.3, land, (0.8, 1.6), 5)
    for x, y, h, c in ((3.6, 9, 3.6, "#6c8a2e"), (-4.6, 9.5, 4.0, "#5a7a2c"), (5.6, 14, 4.4, "#7a8f34"), (-2.2, 20, 4.2, "#6a8436"), (-8, 18, 5, "#5a7a2c")):
        leafy((x, y, land(x, y) - 0.1), h, 3, c)
    # a small town waits at the end of the new road
    town = [((good(26) - 1.4 + dx, 27 + dy, land(good(26), 26) + 0.0), w, h) for dx, dy, w, h in ((0, 0, 1.6, 2.0), (1.8, 0.6, 1.5, 1.7), (3.4, 0.2, 1.7, 2.1))]
    for (p, w, h), c in zip(town, ("#e2cc9a", "#d0a860", "#c98f4a")):
        house(p, w, h, c, 0, 4, deep=2)
    spire = good(26) + 0.6
    zt = land(good(26), 26)
    mark(4, lathe([(0.55, 0), (0.55, 4.6), (0.75, 4.7), (0.02, 7.4)], stone(1.6, 1.2), (spire, 29, zt), 4, rot=(0, 0, 45)))
    sky("belfast_sunset_puresky", 0.55, 60)
    light("SUN", (0, 0, 9), (4.4, 2.6, 2.4), 4.8, (1.0, 0.84, 0.58), size=0.9)
    only(light("AREA", (-1.7, -2.0, 3.2), (x0 + 0.2, 0, 1.8), 60, (1.0, 0.82, 0.54), 0.6), seen(11))
    only(light("AREA", (1.7, 1.6, 3.0), (x0, 0, 1.8), 42, (0.58, 0.74, 1.0), 0.8), seen(11))
    camera((0.10, -4.9, 1.62), (0.04, 0.2, 1.42), 55)
    return {"back": {"at": (0.72, 0.46), "reach": 0.95, "light": "#ffc878", "dark": "#2a659c"}, "mist": {"from": 16, "to": 80, "curve": 1.0, "most": 0.45}, "canvas": "#5a5a30", "darks": "#182430", "exposure": 0.80, "contrast": 0.60, "saturation": 1.28,
            "brush": {3: 0.85, 4: 0.7, 5: 0.7, 7: 0.5, 8: 0.7, 9: 0.45}}


# ---- Hornos llenos ----
def dome_kiln(r=1.25, index=12, mouth=0.46):
    """A white kiln like a beehive, with an arched mouth to -Y and a short chimney."""
    lime = flat("#dcae70", 0.9, bump=1.0, bump_scale=5)
    n, k = 120, 60
    v, f = [], []
    prof = [(r * 1.04, 0.0), (r * 1.05, 0.30)]
    for j in range(k + 1):
        t = j / k
        if t < 0.22:
            q, z = r * (1.05 - 0.03 * t / 0.22), t / 0.22 * 0.70
        else:
            a = (t - 0.22) / 0.78 * math.pi / 2
            q, z = r * (0.16 + 0.86 * math.cos(a) ** 0.9 if a < math.pi / 2 - 1e-6 else 0.16), 0.70 + 1.42 * math.sin(a)
        for i in range(n):
            a = 2 * math.pi * i / n
            v.append((q * math.cos(a), q * math.sin(a), z))
    inside = inside_arch(mouth, 0.62, 0)
    for j in range(k):
        for i in range(n):
            c = sum((Vector(v[p]) for p in (j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)), Vector()) / 4
            if not (c.y < 0 and inside(c.x, c.z)):
                f.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    body = mesh("dome", v, f, lime, True)
    mod(body, "SOLIDIFY", thickness=0.20, offset=-1)
    rough_up(body, 0.045, 2.2)
    clay = fired()
    bare = []  # where the plaster has come off
    for a0, z0, rows, wide in ((-0.80, 0.18, 5, 4), (-2.55, 0.62, 4, 3), (-1.02, 1.30, 3, 3), (-2.05, 1.42, 2, 2), (-0.35, 0.95, 4, 3)):
        for row in range(rows):
            z = z0 + row * 0.092
            t = max(0.0, (z - 0.70) / 1.42)
            q = r * (0.16 + 0.86 * math.sqrt(max(0, 1 - t * t)) ** 0.9) if z > 0.70 else r * 1.04
            tilt = 0 if z < 0.70 else -math.asin(min(1, t)) * 0.9
            for i in range(wide + (row % 2)):
                a = a0 + (i - wide / 2 + 0.5 * (row % 2) + rng.uniform(-0.05, 0.05)) * 0.215 / q
                bare.append(((q * math.cos(a), q * math.sin(a), z), (0.050, 0.100, 0.039), Matrix.Rotation(a, 3, "Z") @ Matrix.Rotation(tilt, 3, "Y")))
    bare = pieces("bare", bare, clay, 0.010, 0.006)
    CHUNK[0] = 0.7
    a = voussoirs(mouth, 0.62, clay, 0, 0.19, 0.34, y=-r - 0.06, n=11)
    CHUNK[0] = 1.0
    hoops = [tube([(q * math.cos(t), q * math.sin(t), z) for t in np.linspace(-math.pi / 2 + 0.52, 1.5 * math.pi - 0.52, 70)], 0.030, clay) for q, z in ((r * 1.045, 0.72),)]
    n_ = 11
    ch = pieces("chimney", [((q * math.cos(a_), q * math.sin(a_), 2.02 + row * 0.082), (0.055, q * math.pi / n_ * 0.94, 0.037), Matrix.Rotation(a_, 3, "Z")) for row in range(10) for q in (0.27 if row in (8, 9) else 0.225,) for i in range(n_) for a_ in (2 * math.pi * (i + 0.5 * (row % 2)) / n_,)], clay, 0.009, 0.004)
    soot = lathe([(0.17, 1.9), (0.17, 2.70), (0.0005, 2.70)], flat("#140c0a", 1), seg=20)
    mark(index, body)
    mark(index + 1, a, hoops, ch, bare, soot)
    return [body, a, ch, bare, soot] + hoops


def smoke(at, h=2.4, r=0.22, drift=0.7, index=4, colour="#6a5a5c"):
    """It rises, leans with the wind and opens."""
    p = [Vector(at) + Vector((drift * t ** 1.5 + 0.10 * math.sin(t * 9) * t, 0, h * t)) for t in np.linspace(0, 1, 40)]
    o = join([tube(p, r, flat(colour, 1.0, bump=0.8, bump_scale=3), res=12, taper=[0.75 + 2.4 * i / 39 for i in range(40)])])
    rough_up(o, r * 1.5, 2.2, 1)
    rough_up(o, r * 0.6, 7)
    mark(index, o)


def full_kilns():
    """Dusk in the potters' yard: the kiln is open and full to the arch with shining tiles, and the first one comes out on the peel."""
    from goods import set_tile  # the same tiles as on their own card
    x0 = 0.24
    group(dome_kiln(1.08), (x0, 1.18, 0))
    mouth = Vector((x0, 0.10, 0))
    # shelves of tiles in the glow, seen face on
    kinds = ("star", "sea", "flower", "sea", "blue", "star", "honey", "sea", "flower")
    clay = fired()
    k = 0
    for row, (z, xs) in enumerate(((0.10, (-0.285, 0.0, 0.285)), (0.42, (-0.285, 0.0, 0.285)), (0.74, (-0.150, 0.150)))):
        mark(16, box((mouth.x, mouth.y + 0.24, z - 0.018), (0.92, 0.34, 0.030), clay, bev=0.005))
        for x in xs:
            set_tile(kinds[k], (mouth.x + x, mouth.y + 0.20, z + 0.135), (82, 0, 0), 0.265, 17 + k)
            k += 1
    mark(8, box((mouth.x, mouth.y + 0.75, 0.55), (1.2, 0.03, 1.2), flat("#ff7a1e", 1, glow=1.9, bump_scale=3), bev=0))
    light("AREA", (mouth.x, mouth.y + 0.10, 1.04), (mouth.x, mouth.y + 0.25, 0.3), 1.6, (1, 0.66, 0.36), 0.5)
    light("AREA", (mouth.x, mouth.y - 0.12, 0.55), (mouth.x, mouth.y - 2.0, 0.0), 46, (1, 0.48, 0.16), 0.7)
    light("POINT", (mouth.x + 0.25, mouth.y - 0.55, 0.30), power=9, colour=(1, 0.52, 0.20), size=0.2)
    # piles in front, a basket with straw, a peel against the wall
    for i, (x, y, n, t) in enumerate(((1.02, -0.36, 8, -18), (0.78, -0.86, 3, 30))):
        for j in range(n):
            set_tile(kinds[(i * 2 + j) % 9] if j == n - 1 else ("sea", "honey", "blue", "white")[(i + j) % 4], (x + rng.uniform(-0.012, 0.012), y + rng.uniform(-0.012, 0.012), 0.02 + j * 0.036), (0, 0, t + rng.uniform(-6, 6)), 0.34, 13 if j % 2 else 14)
    ok = oak(1.15)
    _, a = folk("m-potter", dict(at=(-0.66, -0.78, 0.0), turn=136, coat="#2a7f86", hose="#4a3a30", length=0.36, sleeves=1.35, carved=0.8, hat="cap", hat_colour="#d08a28", apron="#8a5a34", coif="#d8c8a0",
        pose={"hips": (4, 0, 0), "belly": (8, 0, 0), "chest": (8, -10, 0), "neck": (4, -10, 0), "head": (4, -18, 0)}, step={"L": ((0.17, -0.34, 0.085), (0.3, -1.4, 0.6)), "R": ((-0.17, 0.22, 0.10), (-0.3, -1.3, 0.4))},
        reach={"R": ((-0.24, -0.16, 1.02), (-0.8, 0.5, 1.0)), "L": ((0.06, -0.50, 0.98), (0.8, -0.05, 0.9))}, hand={"R": GRIP, "L": GRIP}, palm={"R": ((0.35, -0.9, -0.1), (0.2, 0.1, 1)), "L": ((-0.5, -0.8, 0.1), (-0.1, 0.1, 1))}), 25)
    p, q = a["grip.R"], a["grip.L"]
    end = Vector((mouth.x - 0.24, mouth.y - 0.44, 0.84))
    d = (end - q).normalized()
    mark(11, tube([q - d * 0.75, end], 0.021, ok, res=10), stand(box((0, 0, 0), (0.30, 0.022, 0.34), ok, bev=0.01), end + d * 0.13, d, (0, 0, 1)))
    turn = math.degrees(math.atan2(d.y, d.x)) - 90
    set_tile("star", end + d * 0.13 + Vector((0, 0, 0.014)), (0, 0, turn), 0.27, 15)
    smoke((x0, 1.18, 2.70), 2.6, 0.17, 1.1, 5, "#8a6a66")
    # a second kiln, a shed with wood, houses at the back
    k2 = dome_kiln(1.15, 6, 0.42)
    group(k2, (2.45, 4.6, 0), (0, 0, -28))
    mark(6, k2)
    mark(7, [ball((2.15, 3.6, 0.45), 0.36, flat("#ff7a1e", 1, glow=2.0), 20)])
    light("POINT", (2.0, 3.1, 0.5), power=30, colour=(1, 0.5, 0.18), size=0.2)
    smoke((2.45, 4.6, 2.7), 2.4, 0.17, 0.9, 4, "#6a5a6a")
    wood = scan("rough_wood", 0.6, tint="#7a4a28", mix=0.6, bright=0.9, vary=0.2)
    mark(6, [lathe([(0.0005, -0.4), (0.085, -0.4), (0.085, 0.4), (0.0005, 0.4)], wood, (-2.15 + 0.17 * (i % 6) + 0.085 * (i // 6 % 2), 2.1, 0.09 + 0.150 * (i // 6)), 12, rot=(90, 0, rng.uniform(-4, 4))) for i in range(42)])
    house((-3.6, 8.5, 0), 3.0, 2.9, "#b08a5a", 14, 4, 1.6)
    house((0.9, 11, 0), 3.0, 3.1, "#9a6a4a", -4, 4, 1.6)
    house((4.8, 11, 0), 3.0, 3.0, "#b08a5a", -14, 4, 1.6)
    mark(5, cobbles((-3.6, 4.4, -1.7, 8.0), 0.13, stone(1.4, 0.62, tint="#8d8a80", mix=0.6)))
    mark(3, ground((40, 40), scan("brown_mud_03", 2.0, bright=0.6), (0, 15, -0.08), 0.03, 1.0, 5))
    sky(colour=(0.15, 0.17, 0.36), strength=0.7)
    hero = seen(10)
    only(light("AREA", (-2.9, -2.5, 3.2), (0, 0.4, 1.2), 230, (1.0, 0.80, 0.58), 0.8), hero)
    only(light("AREA", (2.4, 3.4, 3.6), (-0.2, 1.2, 1.6), 230, (0.52, 0.60, 1.0), 1.2), hero)
    light("AREA", (-6, -4, 7), (0, 5, 1), 340, (0.52, 0.56, 1.0), 3)
    camera((0.02, -5.5, 1.75), (0.03, 0.4, 1.28), 54)
    return {"back": {"at": (0.55, 0.50), "reach": 0.8, "light": "#d8764a", "dark": "#2c2c5c"}, "mist": {"from": 11, "to": 40, "curve": 0.9, "most": 0.45}, "canvas": "#3a2430", "darks": "#1a1838", "bloom": 0.45, "saturation": 1.2,
            "brush": {3: 0.9, 4: 0.85, 5: 0.75, 6: 0.6, 7: 0.5, 8: 0.4}}


def build(part):
    return {"road-crew": road_crew, "masons": masons, "good-seam": good_seam, "new-route": new_route, "full-kilns": full_kilns}[part]()
