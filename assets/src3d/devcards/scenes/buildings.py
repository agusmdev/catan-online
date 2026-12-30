"""The five buildings of the victory point cards: fountain, belfry, bridge, inn, dovecote. Each has its own hour of the day."""
from kit import *
from roads import tower
from invention import ball_at


def firs(spots, index=2):
    for x, y, z, h, p in spots:
        prop("fir_tree_01", (x, y, z), (0, 0, rng.uniform(0, 360)), h, f"fir_tree_01_{p}_LOD2", centre=True, index=index)


def turf(n, box_, avoid=lambda x, y: False, z=lambda x, y: 0, size=(1.2, 2.2), index=5):
    x0, x1, y0, y1 = box_
    while n:
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if not avoid(x, y):
            prop("grass_medium_01", (x, y, z(x, y)), (0, 0, rng.uniform(0, 360)), rng.uniform(*size), rng.choice(("tall_a_LOD1", "tall_b_LOD1", "tall_c_LOD1")), centre=True, index=index)
            n -= 1


def window(at, w, h, frame, glow=1.6, turn=0, mullions=(2, 3), depth=0.06, arch=False):
    """A lit window with lead between the panes. It faces -Y before `turn`."""
    pane = flat("#ff9a30", 0.35, glow=glow, bump_scale=5) if glow > 0 else flat("#22303a", 0.08, coat=1.0, bump_scale=4)
    objs = [box((0, 0.02, h / 2), (w, 0.03, h), pane, bev=0)]
    for k in range(mullions[0] + 1):
        objs.append(box((-w / 2 + w * k / mullions[0], -0.01, h / 2), (0.035 if k in (0, mullions[0]) else 0.018, depth, h), frame, bev=0.004))
    for k in range(mullions[1] + 1):
        objs.append(box((0, -0.01, h * k / mullions[1]), (w + 0.03, depth, 0.035 if k in (0, mullions[1]) else 0.018), frame, bev=0.004))
    return group(objs, at, (0, 0, turn))


def timber_wall(w, h, posts, rails, plaster, oak, braces=(), deep=0.12):
    """Plaster with its oak frame in front. Foot at the origin, face to -Y."""
    objs = [box((0, 0.10, h / 2), (w, 0.16, h), plaster, bev=0.01)]
    for x in posts:
        objs.append(rough_up(beam((x, 0, 0), (x + rng.uniform(-0.015, 0.015), 0, h), 0.15, oak, deep), 0.02, 4, 2))
    for z in rails:
        objs.append(rough_up(beam((-w / 2 - 0.05, -0.01, z), (w / 2 + 0.05, -0.01, z + rng.uniform(-0.015, 0.015)), 0.16, oak, deep), 0.02, 4, 2))
    for x0, z0, x1, z1 in braces:
        objs.append(rough_up(beam((x0, 0.01, z0), (x1, 0.01, z1), 0.12, oak, deep * 0.8), 0.015, 4, 2))
    return group(objs)


def cobbles(box_, size, stone, avoid=lambda x, y: False, lift=lambda x, y: 0):
    x0, x1, y0, y1 = box_
    items, y, row = [], y0, 0
    while y < y1:
        x = x0 + (size if row % 2 else 0)
        while x < x1:
            if not avoid(x, y):
                items.append(((x + rng.uniform(-0.012, 0.012), y + rng.uniform(-0.012, 0.012), -0.05 + lift(x, y) + rng.uniform(-0.012, 0.012)), (size * rng.uniform(0.84, 0.95), size * rng.uniform(0.80, 0.93), 0.06), Matrix.Rotation(rng.uniform(-0.08, 0.08), 3, "Z")))
            x += size * 2
        y += size * 1.9
        row += 1
    return pieces("cobbles", items, stone, size * 0.28, 0.010)


def dove(at, turn=0, wings=0.0, size=1.0, white=None):
    """A dove. `wings` 0 sits with closed wings, 1 flies with raised wings."""
    w = white or flat("#f4f1ea", 0.8, bump=0.3, bump_scale=60, sheen=0.4)
    objs = [lathe([(0.0008, -0.155), (0.018, -0.14), (0.045, -0.09), (0.066, -0.02), (0.066, 0.03), (0.048, 0.08), (0.032, 0.105), (0.0008, 0.112)], w, seg=20, sub=1, sx=0.92)]
    objs[0].rotation_euler = (math.radians(68 if not wings else 86), 0, 0)
    head = Vector((0, -0.118, 0.055 if not wings else 0.022))
    objs += [ball(head, 0.031, w, 16), tube([Vector((0, -0.085, 0.022)), head], 0.029, w, res=8)]
    objs.append(lathe([(0.008, 0), (0.0045, 0.012), (0.0006, 0.023)], flat("#d98a6a", 0.5), head + Vector((0, -0.028, -0.003)), 10, rot=(98, 0, 0)))
    for s in (-1, 1):
        objs.append(ball(head + Vector((s * 0.026, -0.010, 0.006)), 0.0050, flat("#2a0f0a", 0.1), 10))
    # tail: a fan
    v = [(0, 0.08, -0.01)] + [(0.30 * math.sin(a) * 0.32, 0.13 + 0.13 * math.cos(a), -0.028 + (0.02 if wings else -0.01)) for a in np.linspace(-1, 1, 9)]
    o = mesh("tail", v, [(0, i, i + 1) for i in range(1, 9)], w)
    mod(o, "SOLIDIFY", thickness=0.006, offset=0)
    objs.append(o)
    for s in (-1, 1):
        if wings:
            n = 13
            v, f = [], []
            for i in range(n):  # feathers side by side, from the body to the tip
                u = i / (n - 1)
                root = Vector((s * (0.03 + 0.22 * u), -0.05 + 0.02 * math.sin(u * 3), 0.03 + 0.20 * u * wings))
                l = 0.105 + 0.09 * math.sin(0.5 + u * 2.0) + 0.05 * u
                a = 0.05 + 1.05 * u ** 1.6
                d = Vector((s * math.sin(a), math.cos(a), 0.18 * u * wings)).normalized()
                sd = Vector((s * math.cos(a), -math.sin(a), 0.1)) * 0.016
                b = len(v)
                lift = Vector((0, 0, 0.0016 * i))
                v += [root - sd * 0.9 + lift, root + sd * 0.9 + lift, root + d * l * 0.8 + sd * 1.15 + lift, root + d * l + lift, root + d * l * 0.8 - sd * 1.15 + lift]
                f.append((b, b + 1, b + 2, b + 3, b + 4))
            o = mesh("wing", v, f, w)
            mod(o, "SOLIDIFY", thickness=0.004, offset=0)
            objs.append(o)
            objs.append(tube(smooth_path([(s * 0.03, -0.045, 0.030), (s * 0.12, -0.075, 0.035 + 0.09 * wings), (s * 0.25, -0.045, 0.035 + 0.20 * wings)], 6), 0.017, w, taper=[1.4 - 0.9 * i / 12 for i in range(13)]))
        else:
            o = lathe([(0.0008, -0.12), (0.022, -0.07), (0.036, 0.0), (0.030, 0.06), (0.0008, 0.088)], flat("#dcd8d0", 0.8, bump=0.6, bump_scale=70), (s * 0.044, 0.018, 0.014), 16, sub=1, sx=0.42)
            o.rotation_euler = (math.radians(76), 0, math.radians(-5 * s))
            objs.append(o)
    if not wings:
        for s in (-1, 1):
            objs.append(tube([(s * 0.018, 0.0, -0.04), (s * 0.018, -0.004, -0.078)], 0.0045, flat("#c8604a", 0.6)))
    return group(objs, Vector(at) + Vector((0, 0, 0.08 * size if not wings else 0)), (0, 0, turn), size)


# ---- the five ----
def fountain():
    """Morning in the square: an eight-sided basin, a column with two bowls, water in the sun."""
    pale, dressed = scan("medieval_wall_01", 1.3, bright=1.2, sat=0.55, vary=0.12, bump=0.5, moss=0.15), scan("white_sandstone_blocks_02", 2.2, bright=1.05, sat=0.7)
    marble = scan("marble_01", 1.6, bright=1.35, sat=0.5, bump=0.3, wet=0.25)
    items = []
    n, R = 8, 1.42
    for k in range(n):
        a0, a1 = 2 * math.pi * (k + 0.5) / n, 2 * math.pi * (k + 1.5) / n
        for zz, h, r0, r1 in ((0.0, 0.16, R * 0.86, R * 1.12), (0.17, 0.42, R * 0.88, R * 1.0), (0.60, 0.13, R * 0.84, R * 1.08)):
            c = [Vector((math.cos(a) * r, math.sin(a) * r, z)) for z in (zz, zz + h) for a, r in ((a0, r0), (a0, r1), (a1, r1), (a1, r0))]
            items.append(c)
    mark(11, pieces("basin", items, dressed, 0.020, 0.003))
    for k in range(n):  # a carved round on each side
        a = 2 * math.pi * (k + 1) / n
        r = R * math.cos(math.pi / n) * 1.03
        o = lathe([(0.0005, 0.035), (0.05, 0.032), (0.06, 0.012), (0.10, 0.012), (0.115, 0.030), (0.135, 0.030), (0.145, 0.0)], dressed, (math.cos(a) * r, math.sin(a) * r, 0.385), 28, rot=(90, 0, math.degrees(a) + 90))
        mark(11, o)
    w = water((2.62, 2.62), (0, 0, 0.60), "#2f6a72", 0.9, 7, 0.03, round_=8)
    mark(8, w)
    prof = [(0.34, 0.0), (0.36, 0.10), (0.26, 0.16), (0.20, 0.24), (0.17, 0.42), (0.14, 0.70), (0.16, 0.80), (0.13, 0.86), (0.20, 1.02), (0.46, 1.16), (0.66, 1.30), (0.70, 1.38), (0.68, 1.42), (0.62, 1.36), (0.12, 1.24), (0.11, 1.42), (0.09, 1.62), (0.12, 1.72), (0.08, 1.78), (0.14, 1.90), (0.30, 1.98), (0.40, 2.08), (0.41, 2.12), (0.36, 2.10), (0.07, 2.02), (0.06, 2.20), (0.09, 2.27), (0.13, 2.36), (0.12, 2.46), (0.05, 2.54), (0.02, 2.62), (0.0005, 2.66)]
    c = lathe(prof, marble, (0, 0, 0.45), 64)
    for v in c.data.vertices:  # gadroons on the bowls
        z, r = v.co.z, math.hypot(v.co.x, v.co.y)
        if (1.0 < z < 1.32 and r > 0.2) or (1.88 < z < 2.07 and r > 0.12):
            k = 1 + 0.045 * abs(math.sin(8 * math.atan2(v.co.y, v.co.x)))
            v.co.x *= k
            v.co.y *= k
    mark(12, c)
    foam = flat("#cfe9f4", 0.06, glow=0.10, coat=1.0, bump=0.6, bump_scale=18, trans=0.55)
    jets = []
    for tier, r0, z0, r1, z1, m in ((0, 0.42, 2.545, 0.60, 1.86, 16), (1, 0.70, 1.85, 1.02, 0.62, 18)):
        for k in range(m):
            a = 2 * math.pi * (k + 0.3 * rng.random()) / m
            pts = [(math.cos(a) * (r0 + (r1 - r0) * t ** 0.6), math.sin(a) * (r0 + (r1 - r0) * t ** 0.6), z0 + 0.02 - (z0 - z1) * t ** 2) for t in np.linspace(0, 1, 14)]
            jets.append(tube(pts, rng.uniform(0.010, 0.020), foam, taper=[1.3 - 0.6 * t + 0.35 * rng.random() for t in np.linspace(0, 1, 14)]))
            for _ in range(5):
                jets.append(ball_at((pts[-1][0] + rng.gauss(0, 0.04), pts[-1][1] + rng.gauss(0, 0.04), z1 + rng.uniform(0, 0.09)), rng.uniform(0.006, 0.018), foam))
    mark(10, jets)
    mark(7, dove((-1.02, -0.86, 0.735), 60), dove((-0.72, -1.12, 0.735), -140), dove((1.40, -1.95, 0.02), 70, size=1.1), dove((1.12, -2.2, 0.02), -30, size=1.1))
    mark(7, dove((-0.95, -0.30, 2.62), 118, 0.9, 1.15))
    mark(4, cobbles((-9, 9, -3.4, 10.0), 0.12, scan("medieval_wall_01", 1.4, tint="#8d8a80", mix=0.6, bright=0.80, vary=0.25), lambda x, y: math.hypot(x, y) < 1.4))
    # the square: an arcade, houses, a tower in the haze
    st, roof, oak = scan("medieval_wall_01", 2.4, bright=1.0, sat=0.9), scan("clay_roof_tiles_02", 2.0, bright=1.1, sat=1.2), scan("rough_wood", 1.0, tint="#7a4a24", mix=0.75, bright=0.8)
    cols = ("#d0a860", "#b5583a", "#e2cc9a", "#c98f4a", "#8f9a68")
    for k, (x, y, wd, h) in enumerate(((-7.6, 14.5, 3.2, 4.2), (-4.3, 17.5, 3.0, 5.4), (-1.0, 18.5, 3.2, 4.3), (2.4, 17.8, 3.2, 5.5), (5.9, 15.0, 3.2, 4.4))):
        pl = scan("plastered_wall_04", 2.5, tint=cols[k], mix=0.95, bright=0.85)
        t = timber_wall(wd, h, (-wd / 2 + 0.07, -0.05, wd / 2 - 0.07), (0.1, 2.2, h - 0.1), pl, oak, ((-wd / 2 + 0.1, 2.3, -wd / 4, h - 0.2), (wd / 2 - 0.1, 2.3, wd / 4, h - 0.2)))
        t.location = (x, y, 0)
        mark(5, t)
        for wx in (-wd / 4, wd / 4):
            mark(6, window((x + wx, y - 0.03, 2.75), 0.62, 0.95, oak, glow=0), window((x + wx, y - 0.03, 0.85), 0.62, 0.95, oak, glow=0))
        mark(7, tiled((x - wd / 2 - 0.15, y - 0.45, h - 0.1), (x + wd / 2 + 0.15, y - 0.45, h - 0.1), (x + wd / 2 + 0.15, y + 2.0, h + 2.1), (x - wd / 2 - 0.15, y + 2.0, h + 2.1), roof, 0.24, 0.34, 0.12))
    mark(2, tower((-1.8, 27, 0), 1.7, 11.5, st, roof), tower((4.4, 31, 0), 1.5, 9.5, st, roof))
    mark(4, ground((40, 40), scan("brown_mud_03", 2.0, bright=0.9), (0, 12, -0.09), 0.02, 1.0, 5))
    for tx, ty in ((-4.4, 9.6), (5.0, 9.9)):
        prop("island_tree_02", (tx, ty, 0), (0, 0, rng.uniform(0, 360)), 1.0, "island_tree_02_LOD1", centre=True, index=5)
    sky("belfast_sunset_puresky", 0.38, 60)
    light("SUN", (0, 0, 9), (6.2, 1.2, 4.4), 4.4, (1.0, 0.76, 0.46), size=1)
    light("AREA", (3.6, -3.6, 3.0), (0, 0, 1.2), 60, (0.56, 0.72, 1.0), 2.5)
    camera((-0.55, -7.2, 2.5), (0.04, 0, 1.50), 45)
    return {"back": {"at": (0.3, 0.12), "reach": 0.9, "light": "#ffe2a4", "dark": "#5c98bc"}, "mist": {"from": 18, "to": 52, "curve": 1.0, "most": 0.60}, "canvas": "#4a3a28", "darks": "#1a2230", "contrast": 0.5}


def belfry():
    """Sunset: a bell tower over red roofs, the great bell swings, swallows about it."""
    st = scan("medieval_wall_01", 1.5, bright=1.1, sat=0.9, vary=0.18, bump=0.8)
    dressed = scan("medieval_wall_01", 1.2, bright=1.3, sat=0.7, vary=0.12)
    roof, oak = scan("clay_roof_tiles_02", 1.6, bright=1.0, sat=1.25), scan("rough_wood", 0.9, tint="#7a4a24", mix=0.75, bright=0.75)
    w = 2.5
    hole = inside_arch(0.62, 1.15, 0, 0.22)
    for side in range(4):
        m = Matrix.Rotation(side * math.pi / 2, 4, "Z") @ Matrix.Translation((0, -w / 2, 0))
        low = wall(w, 4.6, st, 0.24, 0.42, 0.3)
        up = wall(w, 2.55, st, 0.22, 0.36, 0.42, hole=lambda x, z, a, b: hole(x, z - 0.22, a, b) and z > 0.22)
        v = voussoirs(0.62, 1.15, dressed, 0, 0.21, 0.50, y=-0.05, n=13, jamb=0.24)
        sill = pieces("sill", [((0, 0.16, 0), (w / 2 + 0.16, 0.30, 0.07), None), ((0, 0.12, -0.13), (w / 2 + 0.09, 0.22, 0.05), None)], dressed, 0.015)
        cor = pieces("cornice", [((0, 0.14, 0), (w / 2 + 0.22, 0.32, 0.07), None)] + [((-w / 2 + 0.12 + k * (w - 0.24) / 8, 0.05, -0.15), (0.065, 0.20, 0.09), None) for k in range(9)], dressed, 0.012)
        slit = box((0, -0.15, 2.5), (0.17, 0.06, 0.85), flat("#0c0808", 1))
        frame = pieces("slit", [((s * 0.15, -0.14, 2.5), (0.06, 0.08, 0.5), None) for s in (-1, 1)] + [((0, -0.14, 3.03), (0.21, 0.08, 0.07), None), ((0, -0.14, 1.99), (0.21, 0.10, 0.05), None)], dressed, 0.012)
        for o, z in ((low, 0), (sill, 4.68), (up, 4.75), (v, 4.97), (cor, 7.42), (slit, 0), (frame, 0)):
            o.matrix_world = m @ Matrix.Translation((0, 0, z)) @ o.matrix_world
            mark(12, o)
        # corner stones
        q = pieces("quoin", [((-w / 2 + 0.10 + (0.05 if k % 2 else 0), -0.075 + (0 if k % 2 else 0.05), 0.16 + k * 0.32), (0.17 if k % 2 else 0.12, 0.12 if k % 2 else 0.17, 0.15), None) for k in range(23)], dressed, 0.014)
        q.matrix_world = m
        mark(12, q)
        e, top = w / 2 + 0.38, 10.3
        c = [Matrix.Rotation(side * math.pi / 2, 3, "Z") @ Vector(p) for p in ((-e, -e, 7.48), (e, -e, 7.48), (0.02, -0.02, top), (-0.02, -0.02, top))]
        mark(11, tiled(*c, roof, 0.17, 0.25, 0.085))
        r = tube([c[0].lerp(c[3], t) + Vector((0, 0, 0.05)) for t in np.linspace(0, 1, 20)], 0.075, roof, res=8)
        mark(11, r)
    gold = flat("#e0aa3e", 0.22, 1.0, 0.08, 30)
    mark(13, ball((0, 0, 10.42), 0.12, gold, 20), tube([(0, 0, 10.4), (0, 0, 11.15)], 0.022, gold))
    # weather cock: a plate cut to shape
    ck = [(-0.34, 0.0), (-0.22, 0.10), (-0.32, 0.26), (-0.18, 0.24), (-0.10, 0.12), (0.06, 0.12), (0.13, 0.26), (0.20, 0.32), (0.25, 0.25), (0.33, 0.22), (0.24, 0.18), (0.21, 0.04), (0.10, -0.08), (-0.10, -0.10)]
    o = mesh("cock", [(x, 0, z + 11.08) for x, z in ck], [tuple(range(len(ck)))], gold)
    mod(o, "SOLIDIFY", thickness=0.03, offset=0)
    o.rotation_euler = (0, 0, 0.35)
    mark(13, o)
    # the bell in its yoke
    bronze = flat("#c08a3c", 0.24, 1.0, 0.12, 9)
    bell = lathe([(0.0005, 0.72), (0.12, 0.71), (0.20, 0.66), (0.235, 0.55), (0.26, 0.35), (0.31, 0.17), (0.40, 0.05), (0.435, 0.0), (0.415, -0.012), (0.37, 0.04), (0.28, 0.17), (0.0005, 0.6)], bronze, seg=56, sub=1)
    ribs = [tube([(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)], 0.010, bronze, closed=True) for r, z in ((0.250, 0.50), (0.262, 0.42), (0.360, 0.115))]
    clap = [tube([(0, 0, 0.6), (0.05, 0, 0.02)], 0.018, flat("#2c2622", 0.5, 0.8)), ball((0.052, 0, -0.03), 0.065, flat("#2c2622", 0.5, 0.8))]
    yoke = box((0, 0, 0.80), (0.95, 0.20, 0.22), oak, bev=0.03)
    mark(15, group([bell] + ribs + clap + [yoke], (0, -0.55, 5.32), (0, 17, 0), 1.22))
    mark(8, beam((-1.1, -0.55, 6.32), (1.1, -0.55, 6.32), 0.12, oak))
    light("POINT", (0.1, 0.2, 5.3), power=40, colour=(1, 0.58, 0.25), size=0.2)
    # roofs of the town at the foot
    for x, y, wd, h, t in ((-3.4, -0.6, 3.2, 0.7, 18), (3.6, 0.8, 3.4, 1.3, -14), (-3.0, 4.2, 3.6, 2.0, 5), (4.6, 5.6, 3.6, 2.1, -6), (0.9, -3.0, 2.8, -0.9, 4), (-2.1, -3.6, 2.6, -1.3, -10)):
        pl = scan("plastered_wall_04", 2.5, bright=1.05)
        objs = [box((0, 0, h / 2 - 1), (wd, 2.8, h + 2), pl, bev=0.02)]
        for s in (-1, 1):
            a = [(-wd / 2 - 0.2, s * -1.75, h - 0.12), (wd / 2 + 0.2, s * -1.75, h - 0.12), (wd / 2 + 0.2, 0, h + 1.35), (-wd / 2 - 0.2, 0, h + 1.35)]
            objs.append(tiled(*(a if s > 0 else [a[1], a[0], a[3], a[2]]), roof, 0.19, 0.28, 0.095))
        objs.append(mesh("gable", [(sx * wd / 2, yy, zz) for sx in (-1, 1) for yy, zz in ((-1.4, h), (1.4, h), (0, h + 1.25))], [(0, 1, 2), (3, 5, 4)], pl))
        objs.append(box((wd * 0.28, 0.5, h + 1.3), (0.34, 0.34, 1.1), st, bev=0.02))
        mark(6 if y < 2 else 4, group(objs, (x, y, 0), (0, 0, t)))
    for x, y, r0, h in ((-7.5, 22, 1.2, 8.5), (6.8, 26, 1.4, 9.5), (9.5, 30, 1.2, 8)):
        mark(1, tower((x, y, -2), r0, h, st, roof))
    black = flat("#1c1620", 0.9)
    for x, y, z, t, s in ((-1.75, -1.5, 7.9, 40, 1.3), (-2.25, -0.8, 7.0, 75, 1.1), (1.85, -1.2, 8.6, -50, 1.25), (2.35, -0.4, 6.4, -20, 1.0), (-1.4, 0.5, 9.8, 20, 1.0), (1.35, 0.6, 9.6, 100, 0.9)):
        mark(7, dove((x, y, z), t, rng.uniform(0.3, 1.1), s, black))
    sky("belfast_sunset_puresky", 0.55, 160)
    light("SUN", (0, 0, 9), (6.0, 3.6, 7.0), 5.6, (1.0, 0.60, 0.30), size=1.2)
    light("AREA", (6, -7, 6), (0, 0, 6), 260, (0.50, 0.60, 1.0), 4)
    camera((-2.6, -12.4, 4.4), (0.0, 0, 6.05), 47)
    return {"back": {"at": (0.18, 0.62), "reach": 1.0, "light": "#ffb35c", "dark": "#5a5a8c"}, "mist": {"from": 14, "to": 44, "curve": 0.8, "most": 0.75}, "canvas": "#5a3420", "darks": "#241830"}


def bridge():
    """Moonrise: a gate bridge with a tower stands over still water that mirrors its lamps."""
    st = scan("medieval_wall_01", 1.8, bright=0.95, sat=0.6, vary=0.18, bump=0.8, moss=0.2)
    dressed = scan("medieval_wall_01", 1.4, bright=1.1, sat=0.6, vary=0.15)
    roof, oak, iron = scan("clay_roof_tiles_02", 1.8, bright=0.8, sat=0.9), scan("rough_wood", 0.9, tint="#7a4a24", mix=0.75, bright=0.7), flat("#2a2623", 0.5, 0.8)
    wide, base = 1.1, -1.3
    arches = [(-4.6, 1.25), (-1.05, 1.55), (2.65, 1.55), (6.2, 1.25)]
    spring = 0.05

    def top(x):
        return 2.05 + 0.55 * math.cos(max(-1, min(1, (x - 0.8) / 8)) * math.pi / 2)
    tests = [(m, inside_arch(h, spring - base, 0, 0.27)) for m, h in arches]

    def hole(x, z, hw, hh):
        return z + base - hh > top(x + 0.8) or any(t(x + 0.8 - m, z, hw, hh) for m, t in tests)
    w = wall(16, 4.2, st, 0.25, 0.44, 0.35, hole=hole)
    w.location = (0.8, -wide, base)
    mark(12, w)
    for m, h in arches:
        v = voussoirs(h, spring - base, dressed, 0, 0.26, 0.42, y=-0.05, n=17)
        v.location = (m, -wide, base)
        c = arch_curve(h, spring, 0, 24)
        n = len(c)
        q = mesh("vault", [(m + x, y, z) for y in (-wide, wide) for x, z in c], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], st, True)
        mark(12, v, q)
    for x in (-2.85, 0.8, 4.45):
        y0 = -wide
        tip = [Vector((x - 0.44, y0, base)), Vector((x + 0.44, y0, base)), Vector((x, y0 - 0.85, base))]
        up = Vector((0, 0, 2.1))
        v = tip + [p + up for p in tip] + [Vector((x, y0, base + 2.75))]
        mark(12, bevel(mesh("cut", v, [(1, 0, 3, 4), (2, 1, 4, 5), (0, 2, 5, 3), (4, 3, 6), (5, 4, 6), (3, 5, 6)], dressed), 0.03))
    rail, cap = [], []
    x = -7.2
    while x < 8.8:
        z0, z1 = top(x), top(x + 0.62)
        for y in (-wide - 0.05, wide - 0.2):
            rail.append([Vector((a, b, c)) for dz in (0, 0.5) for a, b, c in ((x + 0.008, y, z0 + dz), (x + 0.612, y, z1 + dz), (x + 0.612, y + 0.25, z1 + dz), (x + 0.008, y + 0.25, z0 + dz))])
            cap.append([Vector((a, b, c)) for dz in (0.5, 0.60) for a, b, c in ((x + 0.008, y - 0.05, z0 + dz), (x + 0.612, y - 0.05, z1 + dz), (x + 0.612, y + 0.3, z1 + dz), (x + 0.008, y + 0.3, z0 + dz))])
        x += 0.62
    mark(12, pieces("rail", rail, st, 0.014, 0.004), pieces("cap", cap, dressed, 0.02, 0.005))
    # the tower over the road
    tx, tw = 0.8, 2.3
    h0 = top(tx) - 0.1
    for side, (px, py, a, hw) in enumerate(((tx, -wide - 0.12, 0, tw), (tx - tw / 2, 0, -90, 2 * wide + 0.24), (tx + tw / 2, 0, 90, 2 * wide + 0.24))):
        o = wall(hw, 4.0, st, 0.24, 0.40, 0.3)
        o.location, o.rotation_euler = (px, py, h0), (0, 0, math.radians(a))
        mark(13, o)
    mark(13, pieces("cornice", [((tx, 0, h0 + 4.05), (tw / 2 + 0.20, wide + 0.32, 0.08), None)] + [((tx - tw / 2 + 0.12 + k * (tw - 0.24) / 7, -wide - 0.20, h0 + 3.88), (0.07, 0.16, 0.10), None) for k in range(8)], dressed, 0.012))
    e = 0.36
    z0, z1 = h0 + 4.12, h0 + 6.6
    A, B, C, D = (tx - tw / 2 - e, -wide - 0.12 - e, z0), (tx + tw / 2 + e, -wide - 0.12 - e, z0), (tx + tw / 2 + e, wide + 0.12 + e, z0), (tx - tw / 2 - e, wide + 0.12 + e, z0)
    t0, t1 = (tx, -0.35, z1), (tx, 0.35, z1)
    mark(13, tiled(A, B, t0, t0, roof), tiled(D, A, t0, t1, roof), tiled(B, C, t1, t0, roof))
    gold = flat("#e0aa3e", 0.25, 1.0)
    mark(13, ball((tx, -0.3, z1 + 0.08), 0.10, gold), tube([(tx, -0.3, z1), (tx, -0.3, z1 + 0.6)], 0.018, gold))
    for zz in (1.0, 2.55):
        for xx in ((-0.5, 0.5) if zz > 2 else (0,)):
            mark(14, window((tx + xx, -wide - 0.34, h0 + zz), 0.48, 0.84, oak, glow=4.0, mullions=(2, 3)))
            mark(13, pieces("frame", [((tx + xx + s * 0.31, -wide - 0.33, h0 + zz + 0.41), (0.06, 0.08, 0.44), None) for s in (-1, 1)] + [((tx + xx, -wide - 0.33, h0 + zz + k), (0.39, 0.11, 0.06), None) for k in (-0.07, 0.91)], dressed, 0.012))
    for x in (-5.6, -2.85, -0.75, 2.4, 4.45, 7.2):  # lamps on the parapet
        z = top(x) + 0.6
        mark(14, prop("wooden_lantern_01", (x, -wide + 0.05, z), (0, 0, 20), 1.25))
        mark(14, ball((x, -wide + 0.05, z + 0.22), 0.055, flat("#ffb45a", 1, glow=26)))
        light("POINT", (x, -wide - 0.45, z + 0.3), power=60, colour=(1, 0.55, 0.22), size=0.08)
    light("POINT", (tx, -wide - 1.5, h0 + 1.9), power=45, colour=(1, 0.6, 0.28), size=0.3)
    mark(8, water((70, 60), (0, 14, -0.55), "#173a4c", 0.10, 0.9, 0.02))
    # a boat, reeds, far banks
    hull = []
    for i in range(13):
        t = i / 12 * 2 - 1
        b = 0.42 * (1 - abs(t) ** 2.4)
        for k in range(9):
            a = math.pi * k / 8
            hull.append((t * 1.35, -math.cos(a) * b, 0.30 * abs(t) ** 3 + 0.36 - math.sin(a) ** 0.7 * 0.42))
    o = mesh("boat", hull, [(i * 9 + k, i * 9 + k + 1, (i + 1) * 9 + k + 1, (i + 1) * 9 + k) for i in range(12) for k in range(8)], oak, True)
    mod(o, "SOLIDIFY", thickness=0.035)
    mark(10, group([o, box((0.3, 0, 0.27), (0.22, 0.72, 0.03), oak), box((-0.5, 0, 0.27), (0.22, 0.66, 0.03), oak), tube([(-0.9, 0.5, 0.40), (0.8, -0.62, 0.42)], 0.018, oak)], (-1.75, -4.1, -0.60), (0, 0, 28)))
    far = scan("leafy_grass", 3, tint="#2c4636", mix=0.45, bright=0.6)
    mark(1, ground((90, 24), far, (0, 27, -0.6), 0.6, 0.3, 7, lambda x, y: min(3.5, max(-0.6, (y - 16) * 0.35)) + 0.5 * math.sin(x * 0.3)))
    firs([(x, 19 + rng.uniform(0, 8), 0.4, rng.uniform(0.45, 0.75), rng.choice("abc")) for x in (-14, -11.5, -9.6, -7.5, -5, 5.2, 7.4, 9.2, 11.6, 14)], 1)
    mark(1, tower((-3.2, 34, 2), 1.3, 7, st, roof), tower((-0.6, 36, 2), 1.7, 9.5, st, roof), tower((3.0, 35, 2), 1.3, 7.5, st, roof), box((0, 35, 4), (8, 1.5, 5), st))
    for x, y in ((3.4, -4.6), (3.9, -4.3), (2.9, -5.0), (4.3, -4.9), (-4.4, -3.7), (-4.8, -4.2)):
        for _ in range(9):
            a, b, h = x + rng.gauss(0, 0.16), y + rng.gauss(0, 0.12), rng.uniform(0.7, 1.3)
            mark(9, tube(smooth_path([(a, b, -0.7), (a + 0.03, b, -0.6 + h * 0.6), (a + rng.uniform(-0.22, 0.22), b, -0.6 + h)], 4), 0.011, flat("#4c5a34", 0.8), taper=[1.0] * 5 + [0.8, 0.6, 0.4, 0.2]))
    moon = ball((4.4, 60, 29), 2.7, flat("#fff3d6", 1, glow=2.4), 40)
    mark(7, moon)
    sky(colour=(0.12, 0.19, 0.36), strength=1.5)
    light("AREA", (5, 14, 13), (0, 0, 2), 3600, (0.52, 0.68, 1.0), 4)
    light("AREA", (-9, -8, 9), (0, 0, 2.0), 1200, (0.54, 0.68, 1.0), 3)
    camera((-3.6, -13.6, 1.9), (0.45, 0, 3.35), 41)
    return {"back": {"at": (0.80, 0.16), "reach": 0.9, "light": "#7f9fd0", "dark": "#141f42"}, "mist": {"from": 15, "to": 50, "curve": 0.8, "most": 0.7}, "canvas": "#1c2234", "darks": "#101a34", "bloom": 0.45}


def inn():
    """A winter night: snow on the roof, every window lit, an open door."""
    st = scan("medieval_wall_01", 1.6, tint="#98907c", mix=0.5, bright=0.85, sat=0.6, vary=0.2, bump=0.8)
    pl, oak = scan("plastered_wall_04", 2.2, bright=1.45, tint="#e2b468", mix=0.9), scan("rough_wood", 0.9, tint="#7a4a24", mix=0.75, bright=0.62)
    snow = flat("#eef3fb", 0.7, bump=0.5, bump_scale=7, sheen=0.4)
    iron = flat("#2a2623", 0.5, 0.8, 0.2, 20)
    W = 4.4
    # ground floor of stone with a door and a wide window
    door = inside_arch(0.46, 1.35, 0, 0.18)
    g = wall(W, 2.3, st, 0.22, 0.38, 0.35, hole=lambda x, z, a, b: door(x + 0.55, z, a, b) or (abs(x - 1.05) - a * 0.8 < 0.62 and 0.78 < z + b * 0.4 and z - b * 0.4 < 1.80))
    mark(11, g)
    v = voussoirs(0.46, 1.35, scan("medieval_wall_01", 1.2, bright=1.05, sat=0.7, vary=0.12), 0, 0.17, 0.42, y=-0.05, n=11)
    v.location.x = -0.55
    mark(11, v)
    mark(13, box((-0.40, 1.70, 1.0), (2.2, 0.02, 2.2), flat("#e88a3a", 1, glow=0.55, bump_scale=2)))
    mark(12, box((-0.40, 0.95, 0.02), (1.6, 1.4, 0.04), oak), box((-0.40, 1.62, 1.32), (1.5, 0.10, 0.06), oak))
    mark(14, prop("wine_barrel_01", (-0.38, 1.15, 0.05), (0, 0, 20), 0.72))
    mark(14, [ball((-0.75 + 0.17 * k, 1.56, 1.42), 0.06, flat(c, 0.35, coat=0.5), 14) for k, c in enumerate(("#7a2a1c", "#c9963a", "#2c4a5c", "#c9963a", "#7a2a1c"))])
    light("POINT", (-0.62, 0.75, 1.45), power=24, colour=(1, 0.58, 0.24), size=0.08)
    leaf = pieces("door", [((-0.95 + 0.0, -0.22 - k * 0.15, 0.90), (0.03, 0.070, 0.88), None) for k in range(5)], oak, 0.006)
    mark(12, leaf)
    mark(14, window((1.05, 0.08, 0.80), 1.15, 1.0, oak, 1.6, mullions=(4, 3)))
    mark(12, box((1.05, -0.06, 0.73), (1.45, 0.24, 0.09), oak), box((1.05, -0.06, 1.86), (1.45, 0.20, 0.11), oak))
    # two floors of timber that lean out
    u = timber_wall(W + 0.35, 2.0, (-2.2, -1.05, 0.0, 1.05, 2.2), (0.06, 1.0, 1.94), pl, oak, ((-2.15, 0.1, -1.1, 0.95), (2.15, 0.1, 1.1, 0.95)))
    u.location = (0, -0.28, 2.42)
    mark(11, u)
    mark(11, box((0, 0.12, 2.36), (W + 0.1, 0.30, 0.26), scan("dark_wood", 1.0, bright=0.35), bev=0))
    mark(12, pieces("joists", [((-2.15 + k * 0.43, -0.16, 2.34), (0.07, 0.26, 0.075), None) for k in range(11)], oak, 0.01))
    for x in (-0.52, 0.53):
        mark(14, window((x, -0.31, 3.52), 0.74, 0.76, oak, 1.7, mullions=(3, 3)))
    for x in (-1.62, 1.62):
        mark(14, window((x, -0.31, 3.52), 0.66, 0.76, oak, 1.0, mullions=(3, 3)))
    gz = 4.42
    gab = mesh("gable", [(-W / 2 - 0.30, -0.36, gz), (W / 2 + 0.30, -0.36, gz), (0, -0.36, gz + 2.95)], [(0, 1, 2)], pl)
    mark(11, gab)
    for a, b in (((-W / 2 - 0.2, gz + 0.05), (0, gz + 2.95)), ((W / 2 + 0.2, gz + 0.05), (0, gz + 2.95)), ((-1.62, gz + 0.98), (1.62, gz + 0.98)), ((0, gz + 0.98), (0, gz + 2.8)), ((-0.95, gz), (-0.95, gz + 0.98)), ((0.95, gz), (0.95, gz + 0.98)), ((-W / 2 - 0.2, gz + 0.06), (W / 2 + 0.2, gz + 0.06))):
        mark(12, rough_up(beam((a[0], -0.42, a[1]), (b[0], -0.42, b[1]), 0.15, oak, 0.12), 0.02, 4, 2))
    mark(14, window((0, -0.40, gz + 0.20), 0.62, 0.68, oak, 1.4, mullions=(2, 3)))
    # steep roof along Y, under snow
    D = 5.2
    for s in (-1, 1):
        a = [Vector((s * (W / 2 + 0.62), -0.85, gz - 0.42)), Vector((s * (W / 2 + 0.62), D, gz - 0.42)), Vector((0, D, gz + 3.12)), Vector((0, -0.85, gz + 3.12))]
        if s < 0:
            a = [a[1], a[0], a[3], a[2]]
        n = (a[1] - a[0]).cross(a[3] - a[0]).normalized()
        n = n if n.z > 0 else -n
        slab = mesh("roof", a + [p + n * 0.10 for p in a], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], scan("clay_roof_tiles_02", 1.8, bright=0.7))
        mark(12, slab)
        sn = mesh("snow", [p + n * 0.10 for p in a] + [p + n * 0.27 for p in a], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], snow)
        mod(sn, "BEVEL", width=0.075, segments=4)
        rough_up(sn, 0.12, 2.2, 5)
        mark(11, sn)
        for k in range(16):  # icicles
            t = rng.random()
            p = Vector((s * (W / 2 + 0.60), -0.80 + t * 2.4, gz - 0.40)) if k % 2 else Vector((s * (W / 2 + 0.6) * (1 - t), -0.90, gz - 0.42 + 3.5 * t))
            mark(11, lathe([(0.018, 0), (0.012, -0.08), (0.0008, -rng.uniform(0.14, 0.34))], flat("#cfe2f2", 0.08, coat=1.0, trans=0.5), p, 8))
    ch = wall(0.8, 2.4, st, 0.18, 0.28, 0.6)
    ch.location = (1.35, 1.6, gz + 1.2)
    mark(11, ch)
    sm = box((1.35, 1.85, gz + 3.66), (0.98, 0.85, 0.16), snow, bev=0.06)
    mark(11, sm)
    # sign that hangs in front: a gilded cup on a board
    mark(13, tube([(-1.62, -0.35, 2.10), (-1.62, -1.12, 2.14)], 0.022, iron), tube(smooth_path([(-1.62, -0.35, 1.72), (-1.62, -0.7, 1.80), (-1.62, -0.98, 2.12)], 6), 0.014, iron))
    mark(13, box((-1.62, -0.80, 1.66), (0.05, 0.54, 0.58), flat("#7a1c16", 0.6, bump=0.2), bev=0.01))
    light("POINT", (-2.1, -1.2, 1.9), power=9, colour=(1, 0.6, 0.28), size=0.1)
    gold = flat("#e0aa3e", 0.25, 1.0, 0.1, 20)
    for sx in (-1, 1):
        cup = [(0.10, 0.12), (0.115, 0.02), (0.09, -0.05), (0.025, -0.09), (0.02, -0.15), (0.07, -0.18)]
        v0 = [(-1.62 + sx * 0.032, -0.80 + y, 1.68 + z) for y, z in cup] + [(-1.62 + sx * 0.032, -0.80 - y, 1.68 + z) for y, z in reversed(cup)]
        o = mesh("cup", v0, [tuple(range(len(v0)))], gold)
        mod(o, "SOLIDIFY", thickness=0.012, offset=0)
        mark(14, o)
    for y in (-0.6, -1.0):
        mark(13, tube([(-1.62, y, 2.12), (-1.62, y, 1.94)], 0.008, iron))
    mark(12, prop("wooden_lantern_01", (0.16, -0.36, 1.62), (0, 0, 15), 0.95), ball((0.16, -0.36, 1.78), 0.045, flat("#ffb45a", 1, glow=30)))
    light("POINT", (0.16, -0.75, 1.80), power=26, colour=(1, 0.55, 0.22), size=0.06)
    # snow on the ground with a trodden path, barrels, a sledge of logs, fence
    mark(5, ground((40, 40), snow, (0, 6, 0), 0.16, 0.8, 8, lambda x, y: (-0.03 if abs(x + 0.55 + 0.25 * math.sin(y * 0.8)) < 0.42 and y < -0.2 else 0.12) + 0.09 * max(0, abs(x) - 2.6) + (0.12 if y > -0.6 and abs(x) < 2.6 else 0)))
    for x, y, z, r in ((2.55, -0.75, 0.05, 0), (1.95, -0.95, 0.05, 40)):
        mark(12, prop("wine_barrel_01", (x, y, z), (0, 0, r), 0.95))
        c = lathe([(0.30, 0), (0.30, 0.05), (0.22, 0.11), (0.0005, 0.13)], snow, (x, y, z + 0.80), 28, sub=1)
        mark(11, c)
    bark = scan("rough_wood", 0.5, bright=0.7)
    for k, (x, z) in enumerate(((-2.45, 0.22), (-2.75, 0.22), (-3.05, 0.22), (-2.60, 0.47), (-2.90, 0.47), (-2.75, 0.71))):
        mark(10, lathe([(0.0005, -0.55), (0.135, -0.55), (0.14, 0.55), (0.0005, 0.55)], bark, (x, -0.55, z), 18, rot=(90, 0, 0)))
    mark(10, box((-2.75, -0.55, 0.88), (0.42, 1.0, 0.10), snow, bev=0.04))
    # light on the snow from door and windows
    light("AREA", (-0.55, 0.30, 1.0), (-0.65, -2.5, 0.0), 34, (1, 0.60, 0.26), 0.8)
    light("AREA", (1.05, -0.02, 1.3), (1.2, -2.5, 0.0), 24, (1, 0.60, 0.26), 0.9)
    firs([(-4.9, 5, 0, 0.42, "a"), (5.0, 5.5, 0, 0.46, "b"), (-6.6, 9, 0, 0.55, "b"), (6.8, 10, 0, 0.58, "a"), (3.8, 13, 0, 0.62, "a"), (-3.6, 14, 0, 0.62, "a")], 3)
    for _ in range(260):  # flakes in the air
        x, y, z = rng.uniform(-4, 4), rng.uniform(-6, 2), rng.uniform(0.2, 9)
        mark(7, ball_at((x, y, z), rng.uniform(0.008, 0.018), flat("#ffffff", 0.9, glow=0.35)))
    sky(colour=(0.07, 0.12, 0.26), strength=1.0)
    light("AREA", (-7, -5, 11), (0, 0, 4), 1700, (0.60, 0.72, 1.0), 2)
    light("AREA", (6, -9, 7), (0, 0, 3), 300, (0.45, 0.56, 1.0), 6)
    camera((-3.4, -10.6, 2.6), (-0.05, 0, 3.52), 45)
    return {"back": {"at": (0.55, 0.55), "reach": 0.95, "light": "#4a6aa8", "dark": "#0c1634"}, "mist": {"from": 14, "to": 34, "curve": 0.8, "most": 0.7}, "canvas": "#20243a", "darks": "#0e1838", "bloom": 0.45}


def dovecote():
    """A clear noon in spring: a round white dovecote on a green hill, and doves that come home."""
    pl = scan("plastered_wall_04", 2.4, bright=1.45, sat=0.6, bump=0.5)
    st = scan("medieval_wall_01", 1.4, tint="#98907c", mix=0.5, bright=1.1, sat=0.8, vary=0.2, moss=0.25)
    roof, oak = scan("clay_roof_tiles_02", 1.4, bright=1.0, sat=1.15), scan("rough_wood", 0.8, tint="#7a4a24", mix=0.75, bright=0.8)
    R, H = 1.30, 3.7
    # foot of round stones
    items = []
    for row in range(4):
        n = 22
        for k in range(n):
            a = 2 * math.pi * (k + 0.5 * (row % 2)) / n
            if abs((math.degrees(a) - 251 + 180) % 360 - 180) < 21:  # the door
                continue
            items.append(((math.cos(a) * (R + 0.08), math.sin(a) * (R + 0.08), 0.10 + row * 0.21), (0.14, 0.175 * rng.uniform(0.9, 1.05), 0.098), Matrix.Rotation(a, 3, "Z")))
    mark(12, rough_up(pieces("foot", items, st, 0.03, 0.008), 0.02, 4))
    body = lathe([(R + 0.02, 0.84), (R, 1.2), (R * 0.985, H * 0.7), (R * 0.985, H)], pl, seg=96)
    rough_up(body, 0.03, 1.6, 1)
    mark(12, body)
    ring = lathe([(R, 0), (R + 0.12, 0.02), (R + 0.14, 0.07), (R + 0.10, 0.12), (R, 0.13)], st, (0, 0, 2.02), 72)
    mark(12, ring, lathe([(R, 0), (R + 0.14, 0.05), (R + 0.17, 0.14), (R, 0.15)], st, (0, 0, H - 0.10), 72))
    dark = flat("#120c0a", 1)
    # holes for the doves, in rows, each with a ledge
    for row, z in enumerate((2.38, 2.78, 3.18)):
        for k in range(14):
            a = 2 * math.pi * (k + 0.5 * (row % 2)) / 14
            d = Vector((math.cos(a), math.sin(a), 0))
            m = Matrix.Rotation(a + math.pi / 2, 4, "Z")
            c = arch_curve(0.085, 0.10, 0, 10)
            pts = [(-0.085, 0, 0)] + [(x, 0, y) for x, y in c] + [(0.085, 0, 0)]
            o = mesh("hole", pts, [tuple(range(len(pts)))], dark)
            o.matrix_world = Matrix.Translation(d * (R + 0.004) + Vector((0, 0, z))) @ m
            mod(o, "SOLIDIFY", thickness=0.02, offset=0)
            f = tube([(x * 1.18, 0, y) for x, y in [(-0.085, 0)] + c + [(0.085, 0)]], 0.020, st)
            f.matrix_world = Matrix.Translation(d * (R + 0.012) + Vector((0, 0, z))) @ m
            l = box((0, 0, 0), (0.27, 0.17, 0.035), oak, bev=0.006)
            l.matrix_world = Matrix.Translation(d * (R + 0.07) + Vector((0, 0, z - 0.02))) @ m
            mark(12, o, f, l)
    # roof in rings of tiles, with a lantern on top
    v, f = [], []
    ztop, r0, r1, z0 = H + 1.72, R + 0.42, 0.34, H - 0.06
    rows = 11
    for j in range(rows):
        t0, t1 = j / rows, min(1, (j + 1.25) / rows)
        ra, rb = r0 + (r1 - r0) * t0, r0 + (r1 - r0) * t1
        za, zb = z0 + (ztop - z0) * t0 ** 1.05, z0 + (ztop - z0) * t1 ** 1.05
        n = max(10, int(2 * math.pi * ra / 0.17))
        for k in range(n):
            a = 2 * math.pi * (k + 0.5 * (j % 2)) / n + rng.uniform(-0.01, 0.01)
            hw = math.pi / n * 1.04
            b = len(v)
            for r, z, lift in ((ra, za, 0.045), (rb, zb, 0.012)):
                for s in range(6):
                    th = -1 + 2 * s / 5
                    q = r + 0.055 * math.cos(th * math.pi / 2)
                    v.append((math.cos(a + th * hw) * q, math.sin(a + th * hw) * q, z + lift + 0.05 * math.cos(th * math.pi / 2)))
            f += [(b + s, b + s + 1, b + s + 7, b + s + 6) for s in range(5)]
    tl = mesh("tiles", v, f, scan("clay_roof_tiles_02", 1.1, bright=1.05, sat=1.2, vary=0.25), True)
    mod(tl, "SOLIDIFY", thickness=0.02)
    mark(13, tl)
    for k in range(6):
        a = math.pi * k / 3 + 0.3
        mark(12, beam((math.cos(a) * 0.27, math.sin(a) * 0.27, ztop - 0.02), (math.cos(a) * 0.27, math.sin(a) * 0.27, ztop + 0.46), 0.06, oak))
    mark(13, lathe([(0.46, 0.0), (0.40, 0.05), (0.20, 0.30), (0.03, 0.52), (0.0005, 0.54)], scan("clay_roof_tiles_02", 0.8, bright=1.05, sat=1.2), (0, 0, ztop + 0.44), 24))
    gold = flat("#e0aa3e", 0.25, 1.0)
    mark(13, ball((0, 0, ztop + 1.02), 0.07, gold))
    # door with steps
    mark(12, box((-0.45, -R - 0.02, 0.86), (0.70, 0.16, 1.42), oak, bev=0.02, rot=(0, 0, -19)))
    dv = voussoirs(0.36, 1.12, st, 0, 0.14, 0.30, y=0, n=9, jamb=0.24)
    dv.location, dv.rotation_euler = (-0.47, -R - 0.10, 0.18), (0, 0, math.radians(-19))
    mark(12, dv)
    for k in range(3):
        mark(11, box((-0.50 - k * 0.05, -R - 0.28 - k * 0.22, 0.14 - k * 0.07), (0.98 + k * 0.12, 0.30, 0.13), st, rot=(0, 0, -19), bev=0.03))
    # doves
    for a, row in ((-118, 0), (-92, 1), (-66, 0), (-40, 2), (-140, 2)):
        d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        z = (2.38, 2.78, 3.18)[row]
        k = round((math.radians(a) % (2 * math.pi)) / (2 * math.pi / 14) - 0.5 * (row % 2)) + 0.5 * (row % 2)
        aa = 2 * math.pi * k / 14
        d = Vector((math.cos(aa), math.sin(aa), 0))
        mark(14, dove(d * (R + 0.10) + Vector((0, 0, z)), math.degrees(aa) + 90 + rng.uniform(-50, 50), size=1.1))
    for x, y, z, t, w, s in ((-1.62, -1.5, 3.85, 105, 1.0, 1.75), (1.62, -1.3, 4.45, -100, 0.55, 1.6), (-1.55, -0.9, 5.15, 125, 0.25, 1.35), (1.95, -1.9, 2.75, -75, 1.1, 1.8), (0.95, -0.6, 5.75, -130, 0.8, 1.2)):
        mark(15, dove((x, y, z), t, w, s))
    mark(14, dove((0.95, -2.55, 0.02), 35, size=1.35), dove((1.32, -2.35, 0.02), -60, size=1.35), dove((-1.55, -2.75, 0.02), 110, size=1.3))
    hill = lambda x, y: -0.045 * (x * x + (y * 0.8) ** 2) ** 0.5 * (0.4 + 0.02 * abs(y)) if y < 8 else -1.2 + 0.05 * (y - 8)
    mark(5, ground((50, 60), scan("leafy_grass", 2.4, tint="#6c8f22", mix=0.45, bright=1.1), (0, 22, 0), 0.12, 0.6, 8, hill))
    turf(620, (-3.4, 3.4, -3.6, 2.0), lambda x, y: math.hypot(x, y) < 1.5 or abs(x + 0.62 + (y + 2) * 0.1) < 0.45 and y < -1.2, hill, (0.9, 1.7))
    petals = [flat(c, 0.7) for c in ("#f4d13c", "#f6f2ea", "#c0406a")]
    for _ in range(90):  # flowers in the grass
        x, y = rng.uniform(-3.0, 3.0), rng.uniform(-3.5, 1.0)
        if math.hypot(x, y) < 1.6 or abs(x + 0.6) < 0.45:
            continue
        z = hill(x, y) + rng.uniform(0.12, 0.26)
        mark(7, tube([(x, y, z - 0.25), (x, y, z)], 0.005, flat("#4f7a22", 0.8)), lathe([(0.0005, 0), (0.028, 0.012), (0.034, 0.02), (0.0005, 0.012)], rng.choice(petals), (x, y, z), 8))
    for x, y, h, p in ((3.6, 6.5, 1.25, 0), (-4.4, 8.5, 1.4, 0), (5.8, 13, 1.6, 0), (-7.2, 15, 1.7, 0)):
        prop("island_tree_02", (x, y, hill(x, y) - 0.05), (0, 0, rng.uniform(0, 360)), h, "island_tree_02_LOD1", centre=True, index=3)
    sky("belfast_sunset_puresky", 0.6, 60)
    light("SUN", (0, 0, 9), (4.6, 3.8, 1.2), 5.4, (1.0, 0.90, 0.72), size=0.8)
    light("AREA", (5, -6, 4), (0, 0, 2.5), 200, (0.62, 0.78, 1.0), 4)
    camera((-1.0, -10.5, 2.3), (0.02, 0, 2.74), 47)
    return {"back": {"at": (0.55, 0.80), "reach": 1.1, "light": "#a9d2e4", "dark": "#2f78b4"}, "mist": {"from": 12, "to": 44, "curve": 0.8, "most": 0.7}, "canvas": "#6a6a3c", "darks": "#1c2820"}


def build(part):
    return {"fountain": fountain, "belfry": belfry, "bridge": bridge, "inn": inn, "dovecote": dovecote}[part]()
