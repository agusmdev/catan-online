"""The river, its corners and its mouth, and the lake.

A river is made of pieces that share one corner of the board exactly. Around a corner each edge owns 120
degrees. A stretch ends in its own share of a small round pool, `river_joint` is the shore of a share
without river, and `river_mouth` the two shares that look to the sea. So nothing overlaps and nothing gapes.
"""
import math

import numpy as np
from common import ground
from kit import TAU, Model, at, ball, box, chip, hewn, lathe, limb, sheet, solid
from mathutils import noise as clouds
from paints import BANK, DARK, EARTH, GREYS, IRON, LEAF, OAK, OAKS, REED, ROCKS, WATER
from shapes import moved, placed

LEVEL, CREST = 0.010, 0.024  # of the water and of its shore. The ground is 0, and at most 0.013 in the free places
HALF = (0.078, 0.099, 0.123)  # water, crest and foot of the shore, from the middle of the river
POOL = (0.104, 0.126, 0.150)  # the same around a corner
HEIGHT = (LEVEL, CREST, -0.004)
TAN = math.tan(math.radians(60))


def wave(x, seed):
    return clouds.noise((x * 5.0, seed * 7.7, 0))


def line(k, side, t):
    """The k-th line of the shore (water, crest, foot) from the left corner to the right one, t from 0 to 1."""
    end = 0.5 - POOL[k] / 2
    x = -end + 2 * end * t
    calm = min(1.0, (0.5 - abs(x) - 0.12) / 0.12)
    y = HALF[k] + (0.0 if calm <= 0 else calm * (0.007 * wave(x, side) - 0.004 * (k == 0)))
    d = 0.5 - abs(x)
    y = max(y, math.sqrt(max(0.0, POOL[k] ** 2 - d * d)))
    return x, side * y


def runs(x):
    """How much the water shows that it runs: nothing at a corner."""
    return max(0.0, min(1.0, (0.5 - abs(x) - 0.13) / 0.12))


def painted(m, levels, shape, co, colour, where=None):
    """A part whose paint follows co(x, y) and not its place: see stream() and bank() in paints.py."""
    m.add(levels, shape, where, colour=colour)
    for level in levels:
        mesh = m.levels[level]
        mesh.co[-len(shape[0]):] = [co(*v) for v in shape[0]]


def pebbles(m, spots, seed_colours=(*ROCKS, "#c2b395", "#aa9b7e")):
    for x, y, z, size in spots:
        turn = at(x, y, z, rz=m.rng.uniform(0, 180), rx=m.rng.uniform(-12, 12))
        m.add("h", ball(size, size * m.rng.uniform(0.6, 0.9), size * 0.55, 10, 6), turn, m.one_of(seed_colours))


def rock(m, x, y, z, size, levels="m"):
    """A stone that stands out of the shore, also on the game mesh."""
    where = at(x, y, z - 0.004, rz=m.rng.uniform(0, 360))
    m.add(levels, box(size * 1.5, size, size * 0.8, 0.62), where, ROCKS[0])
    m.add("h", hewn(m.rng, size * 1.35, size * 0.9, size * 0.8, size * 0.22, size * 0.06), where @ at(0, 0, size * 0.4), m.one_of(ROCKS))


def reeds(m, x, y, z, high=0.065, count=3, levels="m"):
    """Blades of a rush, each a thin tent of three sides."""
    for k in range(count):
        a = TAU * k / count + m.rng.uniform(-0.4, 0.4)
        lean, tall = m.rng.uniform(0.12, 0.30), high * m.rng.uniform(0.75, 1.1)
        foot = (x + 0.010 * math.cos(a), y + 0.010 * math.sin(a))
        tip = (foot[0] + lean * tall * math.cos(a), foot[1] + lean * tall * math.sin(a), z + tall)
        verts = [(foot[0] + 0.0065 * math.cos(b), foot[1] + 0.0065 * math.sin(b), z - 0.004) for b in (a, a + TAU / 3, a + 2 * TAU / 3)] + [tip]
        m.add("h" + levels, (verts, [(0, 1, 3), (1, 2, 3), (2, 0, 3)]), colour=REED if k % 3 else LEAF)


def shore(m, levels, side, k, n):
    """From line k to line k + 1. The side of the front turns the other way round."""
    def f(u, v):
        t = u if side > 0 else 1 - u
        (x0, y0), (x1, y1) = line(k, side, t), line(k + 1, side, t)
        z = HEIGHT[k] + (HEIGHT[k + 1] - HEIGHT[k]) * v
        if n > 30:
            z += 0.004 * math.sin(math.pi * v) * runs(x0)
        return (x0 + (x1 - x0) * v, y0 + (y1 - y0) * v, z)
    painted(m, levels, sheet(f, n, 4 if n > 30 else 1), lambda x, y, z: (x, y, runs(x)), BANK)


def across(x, y):
    """From 0 in the middle to 1 at the shore, the same on both sides of the cut at a corner."""
    d = 0.5 - abs(x)
    if d < POOL[0] / 2:
        return min(1.0, abs(y) * 2 / (math.sqrt(3) * POOL[0]))
    return min(1.0, abs(y) / max(HALF[0], math.sqrt(max(0.0, POOL[0] ** 2 - d * d))))


def river():
    m = Model("river", 71)
    co = lambda x, y, z: (x, across(x, y), runs(x))
    for levels, n in (("m", 10), ("l", 5), ("h", 90)):
        def water(u, v):
            (x, a), (_, b) = line(0, -1, u), line(0, 1, u)
            return (x, a + (b - a) * v, LEVEL)
        painted(m, levels, sheet(water, n, 12 if levels == "h" else 1), co, WATER)
        end = 0.5 - POOL[0] / 2
        for s in (-1, 1):  # to the very corner
            tip = lambda u, v, s=s: (s * (end + (0.5 - end) * v), s * (2 * u - 1) * -TAN * (0.5 - end) * (1 - v), LEVEL)
            if levels == "h":
                painted(m, levels, sheet(tip, 12, 8), co, WATER)
            else:
                painted(m, levels, ([tip(0, 0), tip(1, 0), tip(0.5, 1)], [(0, 1, 2)]), co, WATER)
        for side in (-1, 1):
            for k in (0, 1):
                shore(m, levels, side, k, n)
    rng = m.rng
    spots = []
    for _ in range(170):
        t, side = rng.uniform(0.02, 0.98), rng.choice((-1, 1))
        (x, y0), (_, y1) = line(0, side, t), line(2, side, t)
        v = rng.uniform(0.05, 0.75)
        z = LEVEL + (CREST - LEVEL) * min(1, v / 0.45) - 0.010 * max(0, v - 0.45)
        spots.append((x, y0 + (y1 - y0) * v, z - 0.001, rng.uniform(0.004, 0.0095)))
    pebbles(m, spots)
    for x, side, size in ((-0.27, 1, 0.024), (0.10, -1, 0.026), (0.29, 1, 0.020)):
        rock(m, x, line(0, side, 0.5 + x)[1] * 1.05, LEVEL, size)
    for x, side in ((-0.18, -1), (0.19, 1)):
        reeds(m, x, line(1, side, 0.5 + x)[1], CREST)
    return m


def share(m, levels, k0, k1, z0, z1, n, colour, a0=-60, a1=60, radii=POOL):
    """A ring of a corner's pool, from angle a0 to a1."""
    def f(u, v):
        a = math.radians(a1 + (a0 - a1) * u)
        r = (0.0 if k0 is None else radii[k0]) * (1 - v) + radii[k1] * v
        return (r * math.cos(a), r * math.sin(a), z0 + (z1 - z0) * v)
    co = lambda x, y, z: (0.0, min(1.0, math.hypot(x, y) / POOL[0]), 0.0)
    if k0 is None and levels != "h":
        rim = [f(1 - i / n, 1) for i in range(n + 1)]
        painted(m, levels, ([(0, 0, z0), *rim], [(0, i + 1, i + 2) for i in range(n)]), co, colour)
        return
    painted(m, levels, sheet(f, n, 8 if levels == "h" else 1), co, colour)


def river_joint():
    m = Model("river_joint", 72)
    for levels, n in (("m", 6), ("l", 3), ("h", 40)):
        share(m, levels, None, 0, LEVEL, LEVEL, n, WATER)
        share(m, levels, 0, 1, LEVEL, CREST, n, BANK)
        share(m, levels, 1, 2, CREST, HEIGHT[2], n, BANK)
    rng = m.rng
    spots = []
    for _ in range(40):
        a, r = math.radians(rng.uniform(-58, 58)), rng.uniform(0.108, 0.143)
        spots.append((r * math.cos(a), r * math.sin(a), 0.020 if r < 0.13 else 0.012, rng.uniform(0.004, 0.0095)))
    pebbles(m, spots)
    rock(m, 0.090, 0.055, LEVEL, 0.024)
    rock(m, 0.100, -0.042, LEVEL, 0.018)
    reeds(m, 0.112, 0.004, CREST)
    return m


def fall(x):
    """Height of the water on its way down the beach, which lies 0.02 under the tiles."""
    way = ((0.0, LEVEL), (0.10, LEVEL), (0.16, 0.000), (0.21, -0.030), (0.26, -0.064), (0.32, -0.086), (0.40, -0.125))
    for (x0, z0), (x1, z1) in zip(way, way[1:]):
        if x <= x1:
            return z0 + (z1 - z0) * max(0.0, x - x0) / (x1 - x0)
    return way[-1][1]


def mouth_line(k, side, t):
    """From the cut at 120 degrees around the pool, and then out to the sea."""
    turn, leave = 0.42, math.radians(50)
    if t < turn:
        a = math.radians(120) + (leave - math.radians(120)) * t / turn
        return POOL[k] * math.cos(a), side * POOL[k] * math.sin(a)
    s = (t - turn) / (1 - turn)
    x0, y0 = POOL[k] * math.cos(leave), POOL[k] * math.sin(leave)
    return x0 + (0.40 - x0) * s, side * (y0 + (0.135 - 0.080 + 0.02 * k) * s**1.5)


def river_mouth():
    m = Model("river_mouth", 73)
    quiet = lambda x: max(0.0, min(1.0, (x - 0.09) / 0.10))
    def co(x, y, z):
        """The paint of the pool at the cut, that of the channel from 0.12 on, and between them no line."""
        pool = min(1.0, math.hypot(x, y) / POOL[0])
        channel = min(1.0, 0.75 * abs(y) / 0.09 + 0.6 * max(0.0, x - 0.24) / 0.16)
        t = max(0.0, min(1.0, x / 0.12))
        return x, pool + (channel - pool) * t * t * (3 - 2 * t), quiet(x)
    top = lambda x, k: fall(x) + (0, CREST - LEVEL, -0.022)[k]
    # The column that crosses the corner itself: there the notch ends.
    middle = 0.42 * 30 / 70
    for levels, n in (("m", 9), ("l", 4), ("h", 70)):
        for side in (-1, 1):
            first = [mouth_line(0, side, middle * i / 8) for i in range(9)] if levels == "h" else [mouth_line(0, side, middle * i / 2) for i in range(3)]
            fan = [(0, 0, LEVEL), *((x, y, LEVEL) for x, y in first)]
            count = len(first)
            painted(m, levels, (fan, [(0, i + 1, i + 2) if side < 0 else (0, i + 2, i + 1) for i in range(count - 1)]), co, WATER)
            for k in (0, 1):
                def f(u, v, side=side, k=k):
                    t = u if side < 0 else 1 - u
                    (x0, y0), (x1, y1) = mouth_line(k, side, t), mouth_line(k + 1, side, t)
                    z0, z1 = top(x0, k), top(x1, k + 1)
                    return (x0 + (x1 - x0) * v, y0 + (y1 - y0) * v, z0 + (z1 - z0) * v)
                painted(m, levels, sheet(lambda u, v, f=f: f(1 - u, v), n + 2, 4 if levels == "h" else 1), co, BANK)
        def water(u, v):
            t = middle + (1 - middle) * u
            (x, a), (_, b) = mouth_line(0, -1, t), mouth_line(0, 1, t)
            return (x, a + (b - a) * v, fall(x))
        painted(m, levels, sheet(water, n, 14 if levels == "h" else 1), co, WATER)
    rng = m.rng
    spots = []
    for _ in range(110):
        t, side, v = rng.uniform(0.03, 0.9), rng.choice((-1, 1)), rng.uniform(0, 0.8)
        (x0, y0), (x1, y1) = mouth_line(0, side, t), mouth_line(2, side, t)
        x = x0 + (x1 - x0) * v
        spots.append((x, y0 + (y1 - y0) * v, fall(x) + (0.012 if v < 0.55 else 0.002), rng.uniform(0.004, 0.0095)))
    pebbles(m, spots)
    for t, side, size in ((0.55, 1, 0.030), (0.72, -1, 0.034), (0.36, -1, 0.022)):
        x, y = mouth_line(0, side, t)
        rock(m, x, y * 1.05, fall(x) + 0.002, size)
    reeds(m, *mouth_line(1, 1, 0.30), CREST)
    return m


# ---- the lake ----

SHORE = [(0, 0.60), (20, 0.65), (38, 0.61), (58, 0.465), (78, 0.62), (95, 0.66), (115, 0.60), (135, 0.62), (143, 0.50), (150, 0.28), (165, 0.215),
         (180, 0.205), (196, 0.215), (208, 0.27), (216, 0.47), (226, 0.60), (245, 0.66), (268, 0.60), (290, 0.665), (315, 0.59), (338, 0.65), (360, 0.60)]
LAKE = -0.020  # the water lies a little under the land, which is 0
SIDE = 0.97


def lake_shore(a):
    """Distance from the middle of the tile to the water's edge, at an angle in degrees."""
    a %= 360
    for (a0, r0), (a1, r1) in zip(SHORE, SHORE[1:]):
        if a <= a1:
            t = (a - a0) / (a1 - a0)
            return r0 + (r1 - r0) * t * t * (3 - 2 * t)


def border(a):
    """Distance from the middle to the side of the tile."""
    off = min(a % 60, 60 - a % 60)
    return SIDE * math.sqrt(3) / 2 / math.cos(math.radians(off))


def land(a, v):
    """The ground from the bed of the lake (v = 0) over its lip to the side of the tile (v = 1)."""
    s, e = lake_shore(a), border(a)
    knots = ((0.0, s - 0.075, LAKE - 0.028), (0.25, s, LAKE + 0.001), (0.45, s + 0.030, 0.0065), (0.62, s + 0.085, 0.003), (1.0, e, 0.0))
    for (v0, r0, z0), (v1, r1, z1) in zip(knots, knots[1:]):
        if v <= v1 + 1e-9:
            t = (v - v0) / (v1 - v0)
            return r0 + (r1 - r0) * t, z0 + (z1 - z0) * t


def lake_angles(n):
    """More of them where the shore turns around the place of the robber."""
    few = [360 * i / n for i in range(n)]
    return sorted({round(a, 2) for a in few} | {30.0, 90.0, 150.0, 210.0, 270.0, 330.0} | ({139.0, 143.0, 146.5, 157.0, 203.0, 212.0, 216.5, 221.0} if n > 20 else {143.0, 217.0}))


def ground_picture():
    """Meadow and sand round the lake, and the water itself: deep in the middle, green at the shore."""
    grid = np.linspace(-1, 1, ground.SIZE, dtype=np.float32)
    x, y = np.meshgrid(grid, grid)
    a = np.degrees(np.arctan2(y, x)) % 360
    table = np.array([lake_shore(d / 4) for d in range(1441)], np.float32)
    off = np.hypot(x, y) - np.interp(a, np.arange(1441) / 4, table)  # from the water's edge, outwards
    robber = np.hypot(x + 0.42, y)

    def extra(c, h, p):
        wet = off + p["wave"] * 0.25
        sand = 1 - ground.step(wet, 0.045, 0.115)
        c = ground.mix(c, ground.mix(ground.rgb("#a98d5f"), ground.rgb("#dcc795"), p["grain"]), np.maximum(sand, (1 - ground.step(robber + p["wave"], 0.17, 0.23)) * 0.9))
        c = ground.mix(c, ground.rgb("#7d6a48"), (1 - ground.step(np.abs(off - 0.012), 0.0, 0.022)) * 0.7)
        return c, h + sand * p["grain"] * 0.004
    return ground.picture(431, tones=("#46652f", "#66863a", "#8ea64e"), earth=("#9a8455", "#d2bd8a"), verge="#b0ad68", worn=0.5, way=((-0.9, 0.0), (-0.42, 0.0)), rut=0.3, extra=extra), off, x, y


def lake_pictures():
    """The two paints of the lake: the ground and the water."""
    (colour, height), off, x, y = ground_picture()
    deep = ground.step(-off + (ground.fbm(x + 2, y + 2, 4, 77, 3) - 0.5) * 0.12, 0.02, 0.36)
    c = ground.mix(ground.rgb("#93c4ad"), ground.rgb("#3f93a0"), ground.step(-off, 0.0, 0.10))
    c = ground.mix(c, ground.rgb("#1b5f7c"), deep)
    # Quiet water: short level dabs of light, more of them where the wind comes in from the right.
    rings = ground.noise(x / 0.16 + 40 + 0.6 * ground.fbm(x, y, 3, 12, 2), y / 0.028 + 40, 91) * 0.6 + ground.noise(x / 0.07 + 80, y / 0.016 + 80, 92) * 0.4
    breeze = 0.10 + 0.25 * ground.step(ground.fbm(x + 6, y + 6, 1.7, 93, 2), 0.42, 0.66)
    c = ground.mix(c, ground.rgb("#a9d6cd"), ground.step(rings, 0.60, 0.76) * breeze * ground.step(-off, 0.03, 0.12))
    foam = np.exp(-(((off + 0.014 + (ground.fbm(x, y, 14, 5, 2) - 0.5) * 0.02) / 0.007) ** 2))
    c = ground.mix(c, ground.rgb("#e6f3e8"), foam * 0.7)
    return (colour, height), (c.astype(np.float32), rings.astype(np.float32) * 0.010)


GROUND, POND = "#66863b", "#2b7a90"  # names of the two pictures: build.py gives them their paint


def lake():
    m = Model("lake", 79)
    for levels, n in (("m", 42), ("l", 18), ("h", 240)):
        angles = lake_angles(n)
        rows = [0, 0.25, 0.45, 0.62, 1] if levels != "l" else [0.12, 0.45, 1]
        if levels == "h":
            rows = [i / 40 for i in range(41)]
        verts, faces, count = [], [], len(angles)
        for v in rows:
            for a in angles:
                r, z = land(a, v)
                r, z = (border(a), 0.0) if v == 1 else (r, z)
                verts.append((r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z))
        for j in range(len(rows) - 1):
            for i in range(count):
                k = (i + 1) % count
                faces.append((j * count + i, (j + 1) * count + i, (j + 1) * count + k, j * count + k))
        m.add(levels, (verts, faces), colour=GROUND)
        edge = [((lake_shore(a) + (0.012 if levels != "l" else 0.03)) * math.cos(math.radians(a)), (lake_shore(a) + (0.012 if levels != "l" else 0.03)) * math.sin(math.radians(a)), LAKE) for a in angles]
        m.add(levels, ([*edge, (0, 0, LAKE)], [(count, i, (i + 1) % count) for i in range(count)]), colour=POND)
    corner = [(SIDE * math.cos(math.radians(a)), SIDE * math.sin(math.radians(a))) for a in range(30, 390, 60)]
    ring = lambda k, z: [(x * k, y * k, z) for x, y in corner]
    body = ring(1, 0) + ring(1, -0.125) + ring(0.985, -0.14)
    m.add("hml", (body, [(j * 6 + 6 + i, j * 6 + 6 + (i + 1) % 6, j * 6 + (i + 1) % 6, j * 6 + i) for j in (0, 1) for i in range(6)] + [tuple(range(17, 11, -1))]), colour=EARTH)
    rng = m.rng
    polar = lambda a, r: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
    for _ in range(230):  # stones along the water's edge
        a = rng.uniform(0, 360)
        x, y = polar(a, lake_shore(a) + rng.uniform(-0.004, 0.040))
        pebbles(m, [(x, y, 0.0, rng.uniform(0.005, 0.012))])

    # Rushes in clumps on the quiet shore, with their brown heads.
    for a, off, high in ((12, -0.02, 0.13), (17, 0.02, 0.10), (6, 0.015, 0.11), (100, -0.01, 0.17), (106, 0.02, 0.14), (94, 0.015, 0.15), (112, -0.03, 0.13), (262, -0.01, 0.10), (268, 0.02, 0.09), (300, -0.02, 0.10), (80, 0.0, 0.15)):
        x, y = polar(a, lake_shore(a) + off)
        reeds(m, x, y, LAKE, high, 5, "ml" if a in (12, 100, 106, 300, 80) else "m")
        if high > 0.12:
            m.add("hm", moved(ball(0.0075, 0.0075, 0.020, 5, 3), x, y, LAKE + high * 0.95), colour="#5f3c22")
    # Water lilies, clear of the middle.
    for a, r, s in ((26, 0.46, 0.036), (34, 0.43, 0.028), (24, 0.38, 0.030), (285, 0.46, 0.034), (278, 0.41, 0.026)):
        x, y = polar(a, r)
        notch = [(s * math.cos(TAU * k / 10 + 0.35), s * math.sin(TAU * k / 10 + 0.35), LAKE + 0.004) for k in range(10)]
        m.add("hm", ([(x + p, y + q, z) for p, q, z in notch] + [(x, y, LAKE + 0.004)], [(10, k, k + 1) for k in range(9)]), colour=LEAF)
        if s > 0.03:
            m.add("hm", moved(lathe([(0.004, 0), (0.013, 0.010), (0, 0.007)], 6), x, y, LAKE + 0.004), colour="#f2d9e2")
    jetty(m)
    boat(m, at(0.40, -0.245, LAKE - 0.004, rz=62))
    willow(m, *polar(58, 0.570))
    for a, s in ((130, 0.050), (124, 0.034), (325, 0.036), (238, 0.040)):
        x, y = polar(a, lake_shore(a) + 0.045)
        stone(m, x, y, s)
    heron(m, *polar(255, 0.555))
    return m


def stone(m, x, y, s):
    where = at(x, y, 0.0, rz=m.rng.uniform(0, 360))
    m.add("ml", box(s * 1.5, s * 1.1, s * 0.75, 0.6), where, ROCKS[0])
    m.add("h", hewn(m.rng, s * 1.35, s, s * 0.76, s * 0.25, s * 0.05), where @ at(0, 0, s * 0.36), m.one_of(ROCKS))


def jetty(m):
    """A landing stage on the right, from the shore to the boat."""
    with placed(m, at(0.545, -0.235, 0, rz=-157)):
        m.add("ml", moved(box(0.20, 0.070, 0.012, bottom=True), 0.05, 0, 0.018), colour=OAK)
        for k in range(9):
            m.add("h", hewn(m.rng, 0.0195, 0.074, 0.010, 0.002, 0.001), at(-0.039 + 0.0225 * k, 0, 0.026, rz=m.rng.uniform(-2, 2)), m.one_of(GREYS))
        for x in (0.03, 0.135):
            for y in (-0.036, 0.036):
                m.add("hm", box(0.012, 0.012, 0.085), at(x, y, -0.040), DARK)


def boat(m, where):
    """A rowing boat, its oars laid in."""
    def hull(u, v, wide=1.0, deep=0.0):
        a = 2 * u - 1
        w = 0.040 * (1 - abs(a) ** 2.6) ** 0.9 * wide
        return (0.098 * a * (0.90 + 0.10 * v), w * (0.62 + 0.38 * v), deep + 0.040 * v + 0.012 * a * a * v)
    with placed(m, where):
        for levels, n in (("m", 8), ("l", 4), ("h", 40)):
            k = 1 if levels != "h" else 8
            for side in (-1, 1):
                out = lambda u, v, side=side: (lambda p: (p[0], side * p[1], p[2]))(hull(u if side < 0 else 1 - u, v))
                inner = lambda u, v, side=side: (lambda p: (p[0] * 0.93, side * p[1] * 0.80, p[2] + 0.0))(hull(1 - u if side < 0 else u, v, deep=0.0))
                m.add(levels, sheet(out, n, k), colour="#74502f")
                m.add(levels, sheet(lambda u, v, inner=inner: (*inner(u, v)[:2], 0.012 + 0.030 * v), n, k), colour=OAK)
            floor = lambda u, v: ((2 * u - 1) * 0.085, (2 * v - 1) * 0.030 * (1 - abs(2 * u - 1) ** 2.6), 0.014)
            m.add(levels, sheet(floor, n, 2 if levels == "h" else 1), colour=OAK)
        for x in (-0.030, 0.034):
            m.add("hm", box(0.016, 0.066, 0.006), at(x, 0, 0.032), OAKS[1])
        m.add("hm", limb([((-0.070, -0.012, 0.046), 0.004), ((0.060, 0.016, 0.046), 0.004)], 4), colour=GREYS[2])


def willow(m, x, y):
    """A pollard: a thick trunk and a head of hanging rods, on a tongue of land at the back."""
    with placed(m, at(x, y, 0, s=0.86)):
        pollard(m)


def pollard(m):
    for levels, n in (("m", 7), ("l", 4), ("h", 24)):
        m.add(levels, lathe([(0.040, 0), (0.026, 0.05), (0.024, 0.13), (0.040, 0.18)], n), colour=DARK)
    crowns = ((0, 0, 0.232, 0.092), (0.060, -0.022, 0.195, 0.056), (-0.056, -0.020, 0.190, 0.058), (0.004, -0.058, 0.185, 0.050), (0.010, 0.050, 0.205, 0.056))
    for k, (dx, dy, z, r) in enumerate(crowns):
        def drop(n, rings, lumps, r=r, k=k):
            """Round above, and below it hangs down in strands."""
            verts, faces = ball(r, r, r * 0.80, n, rings)
            out = []
            for px, py, pz in verts:
                a = math.atan2(py, px)
                low = max(0.0, -pz / (r * 0.80))
                strand = 0.5 + 0.5 * math.sin(11 * a + k)
                wide = 1 + lumps * 0.10 * math.sin(11 * a + k) + 0.35 * low
                out.append((px * wide, py * wide, pz * (1 + 0.55 * low * (1 - lumps * 0.5 * strand))))
            return out, faces
        m.add("m", drop(9, 5, 0), at(dx, dy, z), LEAF)
        if k < 3:
            m.add("l", drop(6, 3, 0), at(dx, dy, z), LEAF)
        m.add("h", drop(88, 30, 1), at(dx, dy, z), LEAF)


def heron(m, x, y):
    """It waits in the shallows."""
    with placed(m, at(x, y, LAKE, rz=-150)):
        for s in (-1, 1):
            m.add("hm", limb([((0, 0.006 * s, 0), 0.0028), ((0.002, 0.006 * s, 0.052), 0.0032)], 3), colour="#c98a3a")
        m.add("hm", ball(0.032, 0.015, 0.016, 7, 4), at(-0.004, 0, 0.064, ry=18), "#8f9db0")
        m.add("hm", limb([((0.018, 0, 0.070), 0.0085), ((0.034, 0, 0.088), 0.006), ((0.024, 0, 0.108), 0.005), ((0.034, 0, 0.122), 0.0075)], 5), colour="#e6e6e2")
        m.add("hm", limb([((0.036, 0, 0.123), 0.005), ((0.068, 0, 0.118), 0.001)], 3), colour="#d59a35")


MODELS = {"river": river, "river_joint": river_joint, "river_mouth": river_mouth, "lake": lake}
