"""Carreteras: two people lay the last stones of a road to a bridge, in the low sun. We stand behind them."""
from kit import *
from people import *

BRIDGE = (Vector((2.0, 7.5, 0)), Vector((-6.4, 12.4, 0)))  # from this bank to the other


def road_x(y):
    """The middle of the road at y: it swings right and then on to the bridge."""
    t = max(0, min(1, (y + 1) / 8.5))
    return 0.15 + 1.75 * t * t * (3 - 2 * t)


def bank(x, y):
    """The land: flat by the road, down to the river, up again with the hill of the town behind."""
    a, b = BRIDGE
    axis = (b - a).normalized()
    along = (Vector((x, y, 0)) - a).dot(axis)
    z = -0.02
    if along > -0.4:
        z -= 2.5 * min(1, (along + 0.4) / 1.6)
    if along > 7.6:
        z += 2.5 * min(1, (along - 7.6) / 1.8)
    far = max(0, y - 19)
    z += min(far * 0.16, 5.5) * (0.6 + 0.4 * math.sin(x * 0.12 + 1.0))
    side = abs(x - road_x(y)) - 1.2
    if y < 8 and side > 0:
        z += 0.10 * min(side, 2.5) * (1 if x < 0 else 0.6)
    return z


def worker(which):
    linen, brown = flat("#cdb78c", 0.9, bump=0.3, bump_scale=40, sheen=0.3), scan("brown_leather", 0.5, bright=0.7)
    if which == "kneel":
        coat = flat("#a5341f", 0.9, bump=0.35, bump_scale=42, sheen=0.35)
        f = Figure(at=(-0.42, 1.10, -0.42), turn=154, pose={"hips": (10, 0, 0), "belly": (14, 0, 0), "chest": (16, 8, 0), "neck": (6, 0, 0), "head": (8, 12, 0)},
                   step={"L": ((0.15, -0.42, 0.52), (0.25, -1.2, 1.2)), "R": ((-0.13, 0.42, 0.52), (-0.16, -0.9, 0.0))},
                   reach={"R": ((-0.42, -0.42, 1.22), (-0.9, 0.35, 1.05)), "L": ((0.12, -0.62, 0.66), (0.75, -0.1, 0.75))},
                   hand={"R": GRIP, "L": FLAT}, palm={"R": ((0.15, -0.8, 0.5), (0.9, 0.2, 0.1)), "L": ((-0.05, -0.8, -0.35), (0, 0, -1))})
        length, sleeve = 0.34, 1.55
    else:
        coat = flat("#2f5a66", 0.9, bump=0.35, bump_scale=42, sheen=0.35)
        f = Figure(at=(1.02, 2.65, 0), turn=196, pose={"hips": (4, 0, 0), "belly": (10, 0, 2), "chest": (12, -6, 3), "neck": (4, 0, 0), "head": (4, -10, 0), "collar.R": (0, 0, 8)},
                   step={"L": ((0.13, -0.20, 0.09), (0.15, -1.6, 0.6)), "R": ((-0.12, 0.20, 0.12), (-0.14, -1.4, 0.5))},
                   reach={"R": ((-0.25, -0.40, 0.98), (-0.8, 0.2, 0.8)), "L": ((0.25, -0.40, 0.98), (0.8, 0.2, 0.8))},
                   hand={"R": GRIP, "L": GRIP}, palm={"R": ((0.2, -0.9, -0.1), (0.1, 0.2, 1)), "L": ((-0.2, -0.9, -0.1), (-0.1, 0.2, 1))})
        length, sleeve = 0.36, 1.45
    dress(f, coat, sleeves=sleeve, length=length, flare=0.12, grow=0.026, frames=16, fold=0.05)
    f.region(["hips", "thigh", "shin"], 0.010, flat("#5b4a34", 0.9, bump=0.3, bump_scale=30), 1)
    f.region(["foot"], 0.012, brown, 1)
    f.region(["shin"], 0.016, brown, 1, cut=lambda p: False)
    f.hide_skin(["hips", "belly", "chest", "collar", "arm", "thigh", "shin", "foot"])
    hip, _ = f.bone("hips")
    b = lathe([(0.178, -0.022), (0.184, -0.012), (0.184, 0.018), (0.178, 0.028)], brown, seg=60, sy=0.84)
    b.matrix_world = hip @ Matrix.Translation((0, 0, 0.05)) @ Matrix.Rotation(math.radians(90), 4, "Z") if False else hip @ Matrix.Translation((0, 0, 0.05))
    # a straw hat over a linen coif
    head, n = f.bone("head")
    f.region(["head"], 0.010, linen, 1, cut=lambda p: (head.inverted() @ p).z < 0.02)
    up = head.to_3x3() @ Vector((0, 0, 1))
    if which == "kneel":
        hat = lathe([(0.225, -0.030), (0.205, -0.010), (0.155, 0.006), (0.112, 0.016), (0.106, 0.050), (0.096, 0.088), (0.066, 0.112), (0.02, 0.120), (0.0005, 0.121)], scan("thatch_roof_angled", 0.30, tint="#d8a448", mix=0.85, bright=2.19, sat=0.9), seg=56, sub=1)
        mod(hat, "SOLIDIFY", thickness=0.006)
        hat.matrix_world = Matrix.Translation(head.translation + up * 0.115) @ (up + Vector((0, 0.05, 0.1))).to_track_quat("Z", "Y").to_matrix().to_4x4()
    else:  # a hood with its shoulder cape and a tail
        red = flat("#8c3a1e", 0.9, bump=0.35, bump_scale=42, sheen=0.35)
        f.region(["head", "neck"], 0.022, red, 1, cut=lambda p: (head.inverted() @ p).z < -0.03)
        neck = f.bone("neck")[0].translation
        c = lathe([(0.075, 0.075), (0.092, 0.040), (0.140, 0.008), (0.212, -0.035), (0.256, -0.105), (0.272, -0.165)], red, seg=60, sy=0.80, sub=1)
        chest = f.bone("chest")[0].to_3x3()
        z = (chest @ Vector((0, 0, 1)) + Vector((0, 0, 0.6))).normalized()
        x = (f.world.to_3x3() @ Vector((1, 0, 0))).normalized()
        x = (x - z * x.dot(z)).normalized()
        c.matrix_world = Matrix.Translation(neck + z * 0.012) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()
        for v in c.data.vertices:
            v.co.z += 0.012 * math.sin(math.atan2(v.co.y, v.co.x) * 9) * max(0, -v.co.z / 0.17)
        mod(c, "SOLIDIFY", thickness=0.008)
        back = (f.world.to_3x3() @ Vector((0, 1, 0))).normalized()
        top = head.translation + up * 0.13 + back * 0.06
        tube(smooth_path([top, top + back * 0.07 + up * 0.02, top + back * 0.12 - up * 0.05, top + back * 0.115 - up * 0.17], 6), 0.034, red, res=10, taper=[1.5 - 1.15 * i / 18 for i in range(19)])
    m, _ = f.bone("hand.R")
    m2, _ = f.bone("hand.L")
    for s, mm in (("R", m), ("L", m2)):
        e = link(bpy.data.objects.new(f"grip.{s}", None))
        e.location = mm.translation + (mm.to_3x3() @ Vector((0, 0, 1))) * 0.085 + f.rig_state[f"palm.{s}"] * 0.030


def mallet(at, up, face, wood, dark):
    h = lathe([(0.013, -0.12), (0.015, 0.0), (0.014, 0.24)], wood, seg=16)
    k = lathe([(0.0005, -0.085), (0.052, -0.085), (0.058, -0.07), (0.060, 0.0), (0.058, 0.07), (0.052, 0.085), (0.0005, 0.085)], dark, seg=28)
    k.matrix_world = Matrix.Translation((0, 0, 0.25)) @ Matrix.Rotation(math.radians(90), 4, "X")
    e = group([h, k], at)
    z = Vector(up).normalized()
    y = (Vector(face) - z * Vector(face).dot(z)).normalized()
    e.rotation_euler = Matrix((y.cross(z), y, z)).transposed().to_euler()
    return e


def paving():
    stone = scan("medieval_wall_01", 1.2, tint="#8d8a80", mix=0.6, bright=0.84, vary=0.28, bump=0.7)
    near, edge = [], []
    y = -1.6
    while y < 8.2:
        size = 0.105 if y < 4 else 0.13
        cx = road_x(y)
        half = 1.0
        # the work ends on the left in front: there the bed of sand still waits
        n = int(2 * half / (size * 2.0))
        for i in range(n + 1):
            x = cx - half + (i + 0.5 * (int(y / size / 2) % 2)) * size * 2.0 + rng.uniform(-0.010, 0.010)
            if x < -0.05 - 0.15 * math.sin(y * 3) and y < 1.05 + 0.25 * math.sin(x * 7):
                continue
            near.append(((x, y + rng.uniform(-0.01, 0.01), -0.03 + rng.uniform(-0.010, 0.012)), (size * rng.uniform(0.84, 0.95), size * rng.uniform(0.80, 0.93), 0.06), Matrix.Rotation(rng.uniform(-0.06, 0.06), 3, "Z")))
        y += size * 1.92
    pieces("cobbles", near, stone, 0.030, 0.010)
    for s in (-1, 1):  # kerbs
        y = -1.6
        while y < 8.0:
            l = rng.uniform(0.35, 0.55)
            if not (s < 0 and y < 0.9):
                x = road_x(y + l / 2) + s * 1.10
                turn = math.atan2(road_x(y + l) - road_x(y), l)
                edge.append(((x, y + l / 2, 0.02), (0.09, l / 2 - 0.01, 0.09), Matrix.Rotation(-turn, 3, "Z")))
            y += l
    pieces("kerb", edge, scan("medieval_wall_01", 1.2, bright=1.0, sat=0.7, vary=0.15), 0.022, 0.008)
    # stones that wait, in a heap and loose
    heap = []
    for k in range(34):
        r = 0.34 * math.sqrt(rng.random())
        a = rng.uniform(0, 6.28)
        z = 0.06 + max(0, 0.34 - r) * rng.uniform(0.2, 1.0)
        heap.append(((-1.42 + math.cos(a) * r * 1.3, 2.15 + math.sin(a) * r, z), (rng.uniform(0.07, 0.10), rng.uniform(0.07, 0.10), 0.06), Euler((rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), rng.uniform(0, 3))).to_matrix()))
    for x, y in ((-0.62, 0.25), (-0.80, 0.02), (-0.36, -0.02)):
        heap.append(((x, y, 0.045), (0.09, 0.085, 0.055), Euler((0, 0, rng.uniform(0, 3))).to_matrix()))
    pieces("heap", heap, stone, 0.026, 0.012)


def bridge():
    a, b = BRIDGE
    span = (b - a).length
    axis = (b - a).normalized()
    turn = math.atan2(axis.y, axis.x)
    stone = scan("medieval_wall_01", 1.8, bright=1.05, sat=0.8, vary=0.2, bump=0.8, moss=0.25)
    dressed = scan("medieval_wall_01", 1.5, bright=1.25, sat=0.7, vary=0.18)
    objs = []
    wide = 1.15
    arches = [(1.75, 1.15, -1.45), (4.75, 1.35, -1.45), (7.75, 1.15, -1.45)]  # middle, half width, height of the spring

    def top(x):
        return 0.42 * math.sin(math.pi * max(0, min(1, x / span)))

    tests = [(m, inside_arch(h, s, 0, 0.26)) for m, h, s in arches]
    base = -2.75

    def hole(x, z, hw, hh):
        x, z = x + span / 2, z + base
        return z - hh > top(x) + 0.05 or any(t(x - m, z, hw, hh) for m, t in tests)
    for side in (-1, 1):
        w = wall(span + 0.8, 3.4, stone, 0.21, 0.36, 0.3, gap=0.010, hole=hole, bev=0.016)
        w.location, w.rotation_euler = (span / 2, side * wide, base), (0, 0, 0 if side < 0 else math.pi)
        objs.append(w)
        for m, h, s in arches:
            v = voussoirs(h, s - base, dressed, 0, 0.24, 0.34, y=0, n=15, foot=0)
            v.location, v.rotation_euler = (m, side * (wide + 0.03), base), (0, 0, 0 if side < 0 else math.pi)
            objs.append(v)
    # cut-waters, vault, deck and parapet
    for x in (3.25, 6.25):
        for side in (-1, 1):
            y0 = side * wide
            tip = [Vector((x - 0.36, y0, 0)), Vector((x + 0.36, y0, 0)), Vector((x, y0 + side * 0.62, 0))]
            v = [p + Vector((0, 0, base)) for p in tip] + [p + Vector((0, 0, -0.75)) for p in tip] + [Vector((x, y0, -0.25))]
            objs.append(bevel(mesh("cut", v, [(0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5), (3, 4, 6), (4, 5, 6), (5, 3, 6)], stone), 0.02))
    for m, h, s in arches:
        c = arch_curve(h, s, 0, 24)
        v = [Vector((m + x, y, z)) for y in (-wide, wide) for x, z in c]
        n = len(c)
        objs.append(mesh("vault", v, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], stone, True))
    deck, cap = [], []
    k = 24
    for i in range(k):
        x0, x1 = span * i / k - (0.5 if i == 0 else 0), span * (i + 1) / k + (0.5 if i == k - 1 else 0)
        z0, z1 = top(x0), top(x1)
        deck.append([Vector((x, y, z + dz)) for dz in (-0.25, 0.02) for x, y, z in ((x0, -wide, z0), (x1, -wide, z1), (x1, wide, z1), (x0, wide, z0))])
        for side in (-1, 1):
            y0, y1 = sorted((side * (wide - 0.02), side * (wide + 0.24)))
            g = 0.008
            deck.append([Vector((x, y, z + dz)) for dz in (0.0, 0.42) for x, y, z in ((x0 + g, y0, z0), (x1 - g, y0, z1), (x1 - g, y1, z1), (x0 + g, y1, z0))])
            cap.append([Vector((x, y, z + dz)) for dz in (0.42, 0.52) for x, y, z in ((x0 + g, y0 - 0.04, z0), (x1 - g, y0 - 0.04, z1), (x1 - g, y1 + 0.04, z1), (x0 + g, y1 + 0.04, z0))])
    objs += [pieces("deck", deck, stone, 0.014, 0.004), pieces("cap", cap, dressed, 0.02, 0.006)]
    e = group(objs, a, (0, 0, math.degrees(turn)))
    return e


def tower(at, r, h, stone, roof, windows=True, square=False):
    seg = 4 if square else 26
    o = lathe([(r * 1.08, 0), (r, h * 0.12), (r, h), (r * 1.14, h * 1.03), (r * 1.14, h * 1.10)], stone, at, seg, rot=(0, 0, 45))
    p = lathe([(r * 1.30, h * 1.08), (r * 0.72, h * 1.08 + r * 1.2), (0.01, h * 1.08 + r * 3.0)], roof, at, seg, rot=(0, 0, 45))
    return [o, p]


def town(at, scale=1.0):
    # it stands dark against the evening sky
    stone, roof = scan("medieval_wall_01", 6, tint="#6a6480", mix=0.7, bright=0.40), scan("clay_roof_tiles_02", 4, bright=0.45, sat=0.9)
    x, y, z = at
    objs = []
    for dx, dy, r, h in ((-6.0, 0, 1.2, 7), (-1.6, 1, 1.7, 11.5), (2.6, 0.5, 1.2, 8.2), (6.0, 0, 1.3, 6.5), (0.6, 4, 1.4, 13.5)):
        objs += tower((dx, dy, 0), r, h, stone, roof)
    objs.append(box((0, 0.6, 2.2), (12, 1.0, 4.8), stone, bev=0.05))
    for k in range(18):
        objs.append(box((-5.8 + k * 0.68, 0.2, 4.85), (0.38, 0.4, 0.6), stone, bev=0.03))
    objs.append(box((0.2, 3.4, 5.0), (4.4, 3.4, 5.5), stone, bev=0.05))
    objs.append(mesh("roof", [(-2.3, 1.5, 7.6), (2.7, 1.5, 7.6), (2.7, 5.3, 7.6), (-2.3, 5.3, 7.6), (-2.3, 3.4, 10), (2.7, 3.4, 10)], [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)], roof))
    for k in range(16):  # houses under the wall
        hx, hy, w0 = -8 + k * 1.05 + rng.uniform(-0.3, 0.3), -1.6 - rng.uniform(0, 2.6), rng.uniform(0.9, 1.4)
        hz = -0.5 - (-hy - 1.6) * 0.35
        objs.append(box((hx, hy, hz + 0.8), (w0, 1.2, 2.0), scan("plastered_wall_04", 3, bright=1.1), bev=0.02))
        objs.append(mesh("roof", [(hx - w0 * 0.62, hy - 0.75, hz + 1.75), (hx + w0 * 0.62, hy - 0.75, hz + 1.75), (hx + w0 * 0.62, hy + 0.75, hz + 1.75), (hx - w0 * 0.62, hy + 0.75, hz + 1.75), (hx - w0 * 0.62, hy, hz + 2.6), (hx + w0 * 0.62, hy, hz + 2.6)], [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)], roof))
    return group(objs, at, scale=scale)


def grass(n, box_, avoid, size=(1.0, 1.8)):
    kinds = [("grass_medium_01", p) for p in ("tall_a_LOD1", "tall_b_LOD1", "tall_c_LOD1")]
    x0, x1, y0, y1 = box_
    k = 0
    while k < n:
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if avoid(x, y):
            continue
        name, part = rng.choice(kinds)
        prop(name, (x, y, bank(x, y)), (0, 0, rng.uniform(0, 360)), rng.uniform(*size), part, centre=True, index=4)
        k += 1


def build():
    kneel, stand = kept("road-kneel", worker, "kneel"), kept("road-stand", worker, "stand")
    mark(12, kneel)
    mark(14, stand)
    find = lambda objs, s: next(o.location.copy() for o in objs if o.name.startswith(f"grip.{s}"))
    wood, dark = scan("rough_wood", 0.5, bright=1.1), scan("rough_wood", 0.4, tint="#7a4a24", mix=0.75, bright=1.0)
    mark(13, mallet(find(kneel, "R"), (0.25, 0.75, 0.75), (0.5, 0.6, -0.8), wood, dark))
    # the other one carries a trug of stones before the body
    c = (find(stand, "R") + find(stand, "L")) / 2
    mark(15, prop("wicker_basket_01", c + Vector((0.0, 0.06, -0.07)), (0, 0, 16), 1.25))
    mark(15, pieces("load", [((c.x + rng.uniform(-0.14, 0.14), c.y + 0.06 + rng.uniform(-0.09, 0.09), c.z + 0.06), (0.06, 0.055, 0.05), Euler((rng.random(), rng.random(), rng.random())).to_matrix()) for _ in range(9)], scan("medieval_wall_01", 1.2, tint="#8d8a80", mix=0.6, bright=0.88, vary=0.2), 0.02, 0.008))
    old = set(bpy.data.objects)
    paving()
    new = [o for o in bpy.data.objects if o not in old]
    mark(6, new)
    # bed of sand with a cord and pegs, tools
    bed = ground((2.4, 4.2), scan("brown_mud_03", 1.6, bright=1.5, sat=0.8), (-0.35, 0.2, -0.045), 0.05, 2.0, 6)
    mark(5, bed)
    for x, y in ((-0.98, -0.9), (-0.92, 2.9)):
        mark(7, beam((x, y, -0.05), (x + 0.02, y, 0.30), 0.035, wood))
    mark(7, tube([(-0.97, -0.9, 0.24), (-0.95, 1.0, 0.215), (-0.92, 2.9, 0.24)], 0.004, flat("#e8dcc0", 0.9)))
    s = prop("rusted_spade_01", (-1.22, 1.35, 0.52), (14, 8, 60), 1.0, index=7)
    mark(5, ground((60, 74), scan("leafy_grass", 3.0, tint="#5d6b25", mix=0.45, bright=0.85), (0, 30, -0.02), 0.18, 0.5, 8, bank))
    mark(3, water((60, 14), (0, 14, -2.05), "#23434a", 0.35, 1.2))
    mark(6, bridge())
    mark(5, town((-2.4, 56, 5.0), 0.80))
    grass(420, (-3.4, 4.2, -0.6, 7.5), lambda x, y: abs(x - road_x(y)) < 1.24 or (x < -0.0 and abs(x + 0.35) < 1.0 and y < 2.4))
    for x, y, h, part in ((-6.4, 12, 0.62, "a_LOD2"), (-8.6, 17, 0.6, "b_LOD2"), (5.6, 15, 0.62, "b_LOD2"), (7.6, 21, 0.7, "a_LOD2"), (-10, 26, 0.7, "a_LOD2"), (9.5, 30, 0.7, "b_LOD2"), (4.4, 24, 0.5, "b_LOD2")):
        prop("fir_tree_01", (x, y, bank(x, y) - 0.1), (0, 0, rng.uniform(0, 360)), h, f"fir_tree_01_{part}", centre=True, index=3)
    sky("belfast_sunset_puresky", 0.55, 150)
    light("SUN", (0, 0, 9), (6.4, -2.2, 5.6), 5.6, (1.0, 0.68, 0.36), size=1.2)
    light("AREA", (1.5, -3.5, 4.4), (0.2, 2.0, 0.6), 95, (0.62, 0.74, 1.0), 3)
    camera((-0.30, -3.10, 2.02), (0.24, 3.4, 0.86), 44)
    return {"back": {"at": (0.30, 0.16), "reach": 0.75, "light": "#ffbf5c", "dark": "#4c7aa6"}, "mist": {"from": 17, "to": 80, "curve": 0.9, "most": 0.26},
            "rays": [((0.02, 0.10), 0.9, 35, 0.16, "#ffdf9a")], "canvas": "#5a3c1c", "darks": "#1c2030"}
