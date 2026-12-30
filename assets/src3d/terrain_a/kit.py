"""The things that stand on the three terrains. Each function gives one Part with its foot at Z = 0."""
import math
import random

from mesh import LEVEL, Part, ball, box, crown, kept, lathe, tube

TAU = math.tau


# ---------------------------------------------------------------- wood

@kept
def conifer(height=0.5, radius=0.125, tiers=5, tips=8, seed=0, paint="needles"):
    """Skirts of branches, each a star with hanging tips, smaller and smaller to the top."""
    rng, part, low_level = random.Random(seed), Part(), LEVEL["low"]
    if low_level:
        tiers, tips, radius = min(3, tiers - 1), 3, radius * 1.08
    if not low_level:
        part.put(lathe([(0.020, 0), (0.014, height * 0.30)], 4, "bark", seed=seed))
    foot = height * 0.13
    for i in range(tiers):
        t = i / tiers
        r = radius * (1 - t) ** 0.85 * rng.uniform(0.93, 1.07)
        low = foot + (height - foot) * t * 0.93
        top = low + (height - foot) * (1.55 / tiers) if i < tiers - 1 else height
        turn = rng.uniform(0, TAU)
        n = tips if i < tiers - 1 else min(tips, 6)
        lean = (rng.uniform(-0.006, 0.006), rng.uniform(-0.006, 0.006))
        verts, mask = [(lean[0], lean[1], min(top, height))], [0.35 + 0.4 * t]
        for j in range(n * 2):
            a = turn + TAU * j / (n * 2)
            tip = j % 2 == 0
            q = r * (rng.uniform(0.92, 1.12) if tip else (0.86 if low_level else 0.70))
            z = low + (-0.012 if tip else 0.020) + rng.uniform(-0.006, 0.006)
            verts.append((q * math.cos(a), q * math.sin(a), z))
            mask.append((0.95 if tip else 0.30) * (0.72 + 0.28 * t))
        m = n * 2
        faces = [(0, 1 + j, 1 + (j + 1) % m) for j in range(m)]
        if i == 0 and not low_level:  # only the lowest skirt is ever seen from below
            verts.append((0, 0, low + (top - low) * 0.42))
            mask.append(0.0)
            faces += [(m + 1, 1 + (j + 1) % m, 1 + j) for j in range(m)]
        part.add(verts, faces, paint, mask)
    return part


@kept
def broadleaf(height=0.42, spread=0.15, triangles=190, seed=0, paint="leaves"):
    rng, part = random.Random(seed), Part()
    fork, low = height * 0.40, LEVEL["low"]
    part.put(lathe([(0.046, 0), (0.026, 0.035), (0.022, fork), (0.018, fork + 0.05)] if not low else [(0.032, 0), (0.022, fork + 0.05)], 4 if low else 6, "bark", jitter=0.12, seed=seed))
    for a in (0.6, 2.9, 4.6) if not low else ():
        part.put(tube([(0, 0, fork * 0.75), (math.cos(a) * spread * 0.5, math.sin(a) * spread * 0.5, fork + 0.07)], [0.012, 0.007], 3, "bark"))
    balls = [(0, 0, height - spread * 0.62, spread * 0.60)]
    for i in range(5):
        a = TAU * i / 5 + rng.uniform(-0.3, 0.3)
        r = spread * rng.uniform(0.46, 0.58)
        balls.append((math.cos(a) * (spread - r), math.sin(a) * (spread - r), fork + spread * rng.uniform(0.50, 0.85), r))
    part.put(crown(balls, paint, 44 if low else triangles, voxel=spread * 0.11, lump=spread * 0.10, seed=seed))
    return part


@kept
def bush(size=0.05, triangles=40, seed=0, paint="leaves"):
    rng = random.Random(seed)
    balls = [(rng.uniform(-1, 1) * size * 0.6, rng.uniform(-1, 1) * size * 0.5, size * 0.35, size * rng.uniform(0.55, 0.8)) for _ in range(3)]
    return crown(balls, paint, triangles, voxel=size * 0.16, lump=size * 0.12, seed=seed)


@kept
def fern(seed=0):
    rng, part = random.Random(seed), Part()
    for i in range(6):
        a = TAU * i / 6 + rng.uniform(-0.2, 0.2)
        r = rng.uniform(0.040, 0.055)
        c, s = math.cos(a), math.sin(a)
        mid, tip = (c * r * 0.55, s * r * 0.55, 0.032), (c * r, s * r, 0.012)
        w = 0.010
        part.add([(0, 0, 0.004), (mid[0] - s * w, mid[1] + c * w, mid[2]), (mid[0] + s * w, mid[1] - c * w, mid[2]), tip],
                 [(0, 2, 1), (1, 2, 3)], "fern", (0, 0.6, 0.6, 1))
    return part


@kept
def stump(seed=0, height=0.055, radius=0.038):
    if LEVEL["low"]:
        return lathe([(radius * 1.3, 0), (radius, height), (0, height)], 6, ["bark", "rings"], seed=seed)
    part = lathe([(radius * 1.55, 0), (radius * 1.08, height * 0.35), (radius, height * 0.95)], 9, "bark", jitter=0.13, seed=seed)
    part.put(lathe([(radius * 1.0, height * 0.95), (radius * 0.86, height), (0, height)], 9, ["bark", "rings"], jitter=0.05, seed=seed))
    return part


@kept
def log(length=0.2, radius=0.026, seed=0, n=8):
    """Lies along X on the ground."""
    j = 0.0 if n < 6 else 0.05
    return tube([(-length / 2, 0, radius), (length / 2, 0, radius)], [radius, radius * 0.94], n, "bark", ends="rings", jitter=j, seed=seed)


@kept
def log_pile(rows=(4, 3, 2), length=0.20, radius=0.027, seed=0, n=8):
    rng, part = random.Random(seed), Part()
    if LEVEL["low"]:
        n = 4
    for level, count in enumerate(rows):
        for i in range(count):
            y = (i - (count - 1) / 2) * radius * 2.02
            part.put(log(length * rng.uniform(0.9, 1.08), radius * rng.uniform(0.92, 1.02), seed + level * 9 + i, n),
                     rng.uniform(-0.012, 0.012), y, level * radius * 1.72, turn=rng.uniform(-0.03, 0.03))
    if n > 5:
        for x in (-length * 0.3, length * 0.3):
            for s in (-1, 1):
                part.put(tube([(x, s * (rows[0] * radius + 0.006), 0), (x, s * (rows[0] * radius + 0.010), 0.085)], 0.007, 4, "wood", ends="cut"))
    return part


@kept
def axe_block(seed=3):
    part = Part().put(stump(seed, 0.075, 0.050))
    part.put(axe(), 0.004, 0.006, 0.070, turn=-0.5, tilt=(0.0, -0.50), size=1.35)
    for i, (x, y, a) in enumerate(() if LEVEL["low"] else ((0.085, -0.02, 0.4), (0.075, 0.035, 1.9), (-0.080, -0.030, 2.7))):
        part.put(tube([(-0.026, 0, 0.012), (0.026, 0, 0.012)], 0.015, 3, "cut", ends="cut", turn=0.5), x, y, 0, turn=a)
    return part


@kept
def axe():
    """Its edge is at the origin, bitten into the wood; the handle rises along +X."""
    part = Part()
    part.add([(-0.014, -0.006, 0.038), (-0.014, 0.006, 0.038), (0.026, 0.008, 0.040), (0.026, -0.008, 0.040),
              (-0.034, 0, -0.012), (0.034, 0, -0.012)],
             [(0, 3, 2, 1), (4, 5, 3, 0), (5, 4, 1, 2), (4, 0, 1), (5, 2, 3)], "steel")
    part.put(tube([(0.004, 0.0, 0.026), (0.075, 0.055, 0.064), (0.155, 0.12, 0.085)], [0.0085, 0.0075, 0.0095], 3 if LEVEL["low"] else 5, "handle", ends="cut"))
    return part


@kept
def mushroom(seed=0, size=1.0):
    part = lathe([(0.008, 0), (0.007, 0.022)], 5, "cream")
    part.put(lathe([(0.006, 0.017), (0.024, 0.021), (0.016, 0.036), (0, 0.041)], 7, ["cream", "cap", "cap"]))
    return Part().put(part, size=size)


@kept
def sawhorse():
    part = Part()
    if LEVEL["low"]:
        return part.put(log(0.21, 0.024, 5, 4), 0, 0, 0.045)
    for x in (-0.05, 0.05):
        for s in (-1, 1):
            part.put(tube([(x, s * 0.032, 0), (x, -s * 0.018, 0.085)], 0.007, 4, "wood", ends="cut"))
    part.put(log(0.21, 0.021, 5), 0, 0, 0.050)
    return part


# ---------------------------------------------------------------- clay

@kept
def bricks(nx=3, ny=2, layers=4, seed=0, missing=0):
    """A stack of real bricks, each layer laid across the one below."""
    rng, part = random.Random(seed), Part()
    L, W, H = 0.046, 0.023, 0.017
    if LEVEL["low"]:
        for i in range(2):
            h = layers * H / 2
            part.put(box(nx * L * (1 - 0.12 * i), ny * 2 * W * (1 - 0.12 * i), h, ("brick", "brick2")[i], seed=i), 0, 0, i * h)
        return part
    for k in range(layers):
        turned = k % 2 == 1
        cells = [(i, j) for i in range(nx) for j in range(ny * 2)]
        if k == layers - 1 and missing:
            rng.shuffle(cells)
            cells = sorted(cells[missing:])
        for i, j in cells:
            u, v = (i - (nx - 1) / 2) * (L + 0.002), (j - (ny * 2 - 1) / 2) * (W + 0.002)
            hidden = 0 < i < nx - 1 and 0 < j < ny * 2 - 1 and k < layers - 1
            if hidden:
                continue
            if turned and nx == ny:
                u, v = -v, u
            one = box(L, W, H, rng.choice(("brick", "brick", "brick2")), jitter=0.0010, seed=rng.random())
            part.put(one, u, v, k * (H + 0.0008), turn=(math.pi / 2 if turned and nx == ny else 0) + rng.uniform(-0.05, 0.05))
    return part


@kept
def kiln(seed=0):
    """A beehive of brick and clay with a glowing mouth towards the player and a stout chimney."""
    part, low = Part(), LEVEL["low"]
    part.put(lathe([(0.150, 0), (0.146, 0.035), (0.138, 0.037), (0.134, 0.085), (0.112, 0.145), (0.072, 0.190), (0.050, 0.200)] if not low else [(0.150, 0), (0.135, 0.085), (0.112, 0.145), (0.050, 0.200)], 8 if low else 14,
                   ["stones", "stones", "kiln", "kiln", "kiln", "kiln"] if not low else "kiln", jitter=0.018, seed=seed))
    part.put(lathe([(0.052, 0.185), (0.046, 0.275), (0.058, 0.277), (0.056, 0.302), (0.040, 0.302), (0.034, 0.262), (0, 0.262)] if not low else [(0.050, 0.185), (0.054, 0.302), (0, 0.290)], 5 if low else 9,
                   ["kiln", "stones", "stones", "stones", "soot", "soot"] if not low else ["stones", "soot"], jitter=0.02, seed=seed + 1))
    # the mouth: an arch of bricks around a dark hole with embers
    arch, hole = [], [(-0.036, -0.158, 0.0)]
    for i in range(7):
        a = math.pi * (1 - i / 6)
        arch.append((math.cos(a) * 0.050, -0.150, 0.042 + math.sin(a) * 0.046))
        hole.append((math.cos(a) * 0.036, -0.158, 0.040 + math.sin(a) * 0.034))
    hole.append((0.036, -0.158, 0.0))
    part.add(hole, [tuple(range(len(hole)))[::-1]], "ember")
    if low:
        return part
    path = [(-0.050, -0.150, 0), *arch, (0.050, -0.150, 0)]
    part.put(tube(path, 0.015, 4, "brick", turn=math.pi / 4))
    for i, (x, y) in enumerate(((-0.150, -0.075), (0.155, -0.060))):
        part.put(box(0.035, 0.07, 0.075, "stones", jitter=0.006, seed=i, taper=0.8), x, y, turn=(-0.5, 0.5)[i])
    return part


@kept
def smoke(seed=0, detail=2):
    """Carved like wool: three puffs that lean with the wind."""
    part = Part()
    for i, (x, y, z, r) in enumerate(((0.004, 0.0, 0.020, 0.030), (0.030, 0.010, 0.066, 0.042), (0.076, 0.022, 0.118, 0.052))):
        part.put(ball(r, r, r * 0.86, "smoke", detail=1 if LEVEL["low"] else detail, rough=0.22, scale=7, seed=seed + i), x, y, z)
    return part


@kept
def cart(seed=0):
    """A hand cart with two wheels, full of clay, with its shafts on the ground."""
    part = Part()
    for s in (-1, 1):
        if LEVEL["low"] and s > 0:
            continue
        wheel = tube([(0, s * 0.052, 0.040), (0, s * 0.064, 0.040)], 0.040, 6 if LEVEL["low"] else 10, "wood", ends="wheel")
        part.put(wheel)
        part.put(tube([(-0.06, s * 0.030, 0.052), (0.135, s * 0.022, 0.010)], 0.006, 4, "wood", ends="cut"))
    tray = Part()
    lo, hi = [(-0.055, -0.034), (0.050, -0.034), (0.050, 0.034), (-0.055, 0.034)], [(-0.070, -0.046), (0.062, -0.046), (0.062, 0.046), (-0.070, 0.046)]
    verts = [(x, y, 0.048) for x, y in lo] + [(x, y, 0.092) for x, y in hi] + [(x * 0.90, y * 0.86, 0.092) for x, y in hi] + [(x * 0.86, y * 0.8, 0.078) for x, y in hi]
    faces, paints = [], []
    for a, name in ((0, "wood"), (4, "cut"), (8, "wood")):
        for j in range(4):
            j2 = (j + 1) % 4
            faces.append((a + j, a + j2, a + 4 + j2, a + 4 + j))
            paints.append(name)
    tray.add(verts, faces, paints)
    part.put(tray, tilt=(0, 0.10))
    part.put(ball(0.058, 0.036, 0.036, "clay", detail=1 if LEVEL["low"] else 2, rough=0.25, seed=seed), 0.0, 0, 0.078, tilt=(0, 0.10))
    return part


@kept
def spade():
    part = tube([(0, 0, 0.03), (0, 0, 0.17)], 0.0055, 4, "handle")
    part.put(tube([(0, -0.017, 0.17), (0, 0.017, 0.17)], 0.0055, 4, "handle", ends="cut"))
    part.add([(0, -0.018, 0.046), (0, 0.018, 0.046), (0, 0.015, 0.0), (0, -0.015, 0.0), (0.006, 0, 0.040), (0.006, 0, 0.004)],
             [(0, 3, 5, 4), (4, 5, 2, 1), (0, 1, 2, 3)], "steel")
    return part


@kept
def ladder(height=0.15):
    """Leans away from the player against a step of the pit."""
    part, lean = Part(), 0.022
    for x in (-0.024, 0.024):
        part.put(tube([(x, 0, 0), (x, lean, height)], 0.0055, 4, "cut", ends="cut"))
    for i in range(1, 2 if LEVEL["low"] else 6):
        t = i / 6
        part.put(tube([(-0.026, lean * t, height * t), (0.026, lean * t, height * t)], 0.0045, 4, "wood"))
    return part


@kept
def pots():
    part = Part()
    for i, (x, y, s) in enumerate(((0, 0, 1.0), (0.052, 0.012, 0.8), (0.022, -0.036, 0.62))):
        if i and LEVEL["low"]:
            break
        part.put(lathe([(0.016, 0), (0.030, 0.026), (0.015, 0.050), (0.020, 0.058), (0.012, 0.054), (0, 0.040)], 5 if LEVEL["low"] else 9,
                       ["kiln", "kiln", "kiln", "soot", "soot"]), x, y, 0, size=s)
    return part


# ---------------------------------------------------------------- wool

@kept
def sheep(pose="graze", wool="wool", face="face", seed=0, body=2):
    """Looks towards +X. Poses: graze, stand, look, lie."""
    part = Part()
    if LEVEL["low"]:
        body = 1
    lift = 0.026 if pose == "lie" else 0.056
    part.put(ball(0.062, 0.043, 0.043, wool, detail=body, rough=0.20, scale=8, seed=seed), 0, 0, lift + 0.018)
    if pose != "lie":
        for x in (-0.034, 0.034):
            for y in (-0.020, 0.020) if body > 1 else (0.0,):
                part.put(tube([(x, y, 0), (x, y, lift)], 0.0075 if body > 1 else 0.012, 4 if body > 1 else 3, face))
    neck, nose = {"graze": ((0.058, 0, lift + 0.016), (0.094, 0.004, lift - 0.030)),
                  "stand": ((0.056, 0, lift + 0.044), (0.100, 0.0, lift + 0.036)),
                  "look": ((0.054, 0, lift + 0.046), (0.074, -0.040, lift + 0.038)),
                  "lie": ((0.056, 0, lift + 0.036), (0.098, -0.010, lift + 0.026))}[pose]
    mid = [(a + b) / 2 for a, b in zip(neck, nose)]
    part.put(tube([neck, mid, nose], [0.021, 0.020, 0.012], 6, face, ends=face) if body > 1 else tube([neck, nose], [0.022, 0.013], 4, face, ends=face))
    if body > 1:
        part.put(ball(0.024, 0.023, 0.019, wool, detail=1, rough=0.15, seed=seed + 4), neck[0] - 0.006, neck[1], neck[2] + 0.014)
        d = (nose[0] - neck[0], nose[1] - neck[1])
        q = math.hypot(*d) or 1
        side = (-d[1] / q, d[0] / q)
        for s in (-1, 1):  # ears
            bx, by, bz = neck[0] + 0.004 + side[0] * s * 0.014, neck[1] + side[1] * s * 0.014, neck[2] + 0.010
            tip = (bx + side[0] * s * 0.026, by + side[1] * s * 0.026, bz - 0.006)
            part.add([(bx - 0.007, by - 0.004, bz), (bx + 0.007, by + 0.004, bz), (bx, by, bz + 0.009), tip], [(0, 1, 3), (1, 2, 3), (2, 0, 3)] if s < 0 else [(1, 0, 3), (2, 1, 3), (0, 2, 3)], face)
        part.put(ball(0.012, 0.010, 0.014, wool, detail=1, seed=seed), -0.064, 0, lift + 0.020)
    return part


@kept
def wall(path, height=0.075, seed=0, stone=0.052, courses=2, cap=True):
    """A drystone wall along a list of points: two courses and stones on edge on top."""
    rng, part = random.Random(seed), Part()
    if LEVEL["low"]:
        stone, courses, cap, height = 0.10, 1, False, height * 1.3
    runs = []
    for (x0, y0), (x1, y1) in zip(path, path[1:]):
        runs.append((x0, y0, x1, y1, math.hypot(x1 - x0, y1 - y0)))
    total = sum(r[4] for r in runs)

    def at(d):
        for x0, y0, x1, y1, q in runs:
            if d <= q or (x1, y1) == path[-1]:
                t = d / q
                return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, math.atan2(y1 - y0, x1 - x0)
            d -= q
    h = height / courses
    for k in range(courses):
        d = -rng.uniform(0, stone / 2) if k % 2 else 0.0
        while d < total - stone * 0.3:
            w = stone * rng.uniform(0.75, 1.3)
            x, y, a = at(min(max(d + w / 2, 0), total))
            part.put(box(w * 0.97, 0.046 - 0.006 * k, h * 1.05, rng.choice(("stone", "stone", "stone2")), jitter=0.0045, seed=rng.random(), taper=0.93),
                     x, y, k * h, turn=a + rng.uniform(-0.08, 0.08))
            d += w
    if cap:
        d = 0.012
        while d < total - 0.01:
            x, y, a = at(d)
            part.put(box(0.017, 0.044, 0.026 * rng.uniform(0.8, 1.25), rng.choice(("stone", "stone2")), jitter=0.003, seed=rng.random(), taper=0.8),
                     x, y, height, turn=a + rng.uniform(-0.12, 0.12), tilt=(0, rng.uniform(-0.05, 0.30)))
            d += rng.uniform(0.021, 0.029)
    return part


@kept
def wattle(path, height=0.085, seed=0, posts=0.050, rods=4):
    """Stakes with rods woven in and out."""
    rng, part = random.Random(seed), Part()
    if LEVEL["low"]:
        posts, rods = 0.13, 2
    (x0, y0), (x1, y1) = path
    q, a = math.hypot(x1 - x0, y1 - y0), math.atan2(y1 - y0, x1 - x0)
    n = max(2, round(q / posts) + 1)
    piece = Part()
    for i in range(n):
        x = q * i / (n - 1)
        piece.put(lathe([(0.0075, 0), (0.0068, height), (0, height + 0.014)], 3 if LEVEL["low"] else 4, ["wood", "cut"], turn=0.4 * i), x, 0, 0)
    for k in range(rods):
        z = height * (0.18 + 0.68 * k / max(rods - 1, 1))
        pts = []
        for i in range(n):
            pts.append((q * i / (n - 1), 0.0095 * (1 if (i + k) % 2 else -1), z + rng.uniform(-0.003, 0.003)))
        piece.put(tube(pts, height * (0.14 if LEVEL["low"] else 0.095), 3 if LEVEL["low"] else 4, "withy", ends="cut", turn=math.pi / 4))
    return part.put(piece, x0, y0, 0, turn=a)


@kept
def hut(seed=0):
    """The shepherd's hut: walls of field stone, a deep roof of thatch, and the door in the gable, towards the player."""
    part, low = Part(), LEVEL["low"]
    w, d, h = 0.165, 0.200, 0.105  # wide, deep, high
    part.put(box(w, d, h, "stones", taper=0.97))
    for s in (-1, 1):
        y = s * d * 0.485
        part.add([(-w * 0.485, y, h), (w * 0.485, y, h), (0, y, h + 0.105)], [(0, 1, 2) if s < 0 else (1, 0, 2)], "wood")
    # the roof sags a little between its ends and is thick at the eaves
    ys, sag = ([-d * 0.60, -d * 0.2, d * 0.2, d * 0.60], [0.004, -0.008, -0.010, 0.0]) if not low else ([-d * 0.6, d * 0.6], [0, 0])
    section = [(-w * 0.72, h - 0.030), (-w * 0.78, h - 0.012), (-w * 0.42, h + 0.066), (0, h + 0.135), (w * 0.42, h + 0.066), (w * 0.78, h - 0.012), (w * 0.72, h - 0.030), (0, h + 0.103)]
    ring, verts, faces = len(section), [], []
    for y, s in zip(ys, sag):
        verts += [(x, y, z + s) for x, z in section]
    for i in range(len(ys) - 1):
        for j in range(ring):
            j2 = (j + 1) % ring
            faces.append((i * ring + j, i * ring + j2, (i + 1) * ring + j2, (i + 1) * ring + j))
    e = (len(ys) - 1) * ring
    for f in ((0, 1, 2, 3, 7), (3, 4, 5, 6, 7)):
        faces += [f[::-1], tuple(e + i for i in f)]
    part.add(verts, faces, "thatch", co=[(y, z, x * 1.3) for x, y, z in verts])
    part.put(box(0.056, 0.012, 0.086, "wood"), 0.0, -d * 0.5, 0)
    if low:
        return part
    part.put(tube([(0, -d * 0.61, h + 0.140), (0, 0, h + 0.128), (0, d * 0.61, h + 0.136)], 0.013, 5, "withy", ends="cut"))
    part.put(box(0.074, 0.018, 0.012, "cut", bottom=True), 0.0, -d * 0.505, 0.085)
    for s in (-1, 1):
        part.put(box(0.011, 0.016, 0.086, "cut"), s * 0.032, -d * 0.505, 0)
    part.put(tube([(0.062, -d * 0.66, 0), (0.056, -d * 0.52, 0.125), (0.046, -d * 0.52, 0.142), (0.040, -d * 0.52, 0.128)], 0.0055, 4, "handle"))  # the crook
    return part


@kept
def flowers(paint, seed=0, count=5, spread=0.035):
    rng, part = random.Random(seed), Part()
    for i in range(count):
        a, r = rng.uniform(0, TAU), spread * math.sqrt(rng.random())
        x, y, h, s = r * math.cos(a), r * math.sin(a), rng.uniform(0.014, 0.028), rng.uniform(0.008, 0.0115)
        ring = [(x + s * math.cos(b), y + s * math.sin(b), h + 0.002) for b in (0.3, 0.3 + TAU / 4, 0.3 + TAU / 2, 0.3 + 3 * TAU / 4)]
        part.add([(x, y, 0), *ring], [(0, 2, 1), (0, 3, 2), (0, 4, 3), (0, 1, 4), (1, 2, 3, 4)], ["grass"] * 4 + [paint], (0.2, 1, 1, 1, 1))
    return part


@kept
def rock(size=0.03, seed=0, detail=1, paint="stone"):
    return ball(size, size * 0.8, size * 0.6, paint, detail=detail, rough=0.28, seed=seed, z=size * 0.25)

