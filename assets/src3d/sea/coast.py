"""The island's shore, the water, the carved rim and the small stories. The origin is the middle of the board."""
import json
import math
from pathlib import Path

import numpy as np

from harbour import WATER, sheep  # noqa: F401
from paint import DEEP
from shape import U, WHITE, Shape, lin, shade

BOARD = json.loads((Path(__file__).parents[3] / "contracts/board.json").read_text())
H = math.sqrt(3) / 2


def shoreline(board, middle):
    """The corners of the coast, clockwise, around the middle of the island."""
    at = [((c["x"] - middle[0]) * H, (c["y"] - middle[1]) * 0.5) for c in board["corners"]]
    return [at[i] for i in board["coast_corners"]]


COAST = shoreline(BOARD, (5, 8))
RIM = 4.66  # from the middle to the inner face of the rim, square to a side; harbours reach 4.55
SEARCH = 3.2, 5.4  # how far from the middle rays() looks for the shore
FIXED = {0: "any", 3: "wool", 7: "any", 10: "any", 13: "brick", 17: "wood", 20: "any", 23: "wheat", 27: "ore"}  # R-FIX-3 by position


def edge(i):
    """Middle of coast edge i, and the way out to sea."""
    (ax, az), (bx, bz) = COAST[i], COAST[(i + 1) % len(COAST)]
    nx, nz = (bz - az), -(bx - ax)
    return ((ax + bx) / 2, (az + bz) / 2), (nx, nz)


def port_place(i):
    (x, z), (nx, nz) = edge(i)
    return x + nx * 0.433, z + nz * 0.433, math.atan2(nx, nz)


POSSIBLE = [i for i in range(30) if i % 5 in (0, 2, 3)]  # R-VAR-2: no harbour ever lies on the others
QUIET = [i for i in range(30) if i % 5 in (1, 4)]


def distance(x, z):
    """How far points lie outside the island (numpy). Negative inside."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    best, inside = np.full(x.shape, 1e9), np.zeros(x.shape, bool)
    for i in range(len(COAST)):
        (ax, az), (bx, bz) = COAST[i], COAST[(i + 1) % len(COAST)]
        dx, dz = bx - ax, bz - az
        t = np.clip((x - ax) * dx + (z - az) * dz, 0, 1)
        best = np.minimum(best, np.hypot(x - ax - t * dx, z - az - t * dz))
        cross = (az > z) != (bz > z)
        with np.errstate(divide="ignore", invalid="ignore"):
            inside ^= cross & (x < (bx - ax) * (z - az) / ((bz - az) or 1e-12) + ax)
    return np.where(inside, -best, best)


def wobble(a, seed=0.0):
    return (0.5 * math.sin(a * 17 + seed) + 0.3 * math.sin(a * 41 + 1.3 + seed) + 0.2 * math.sin(a * 73 + 0.4 + seed))


def rays(n):
    """n directions, evenly spread along the coast, with a table to find where each reaches a distance."""
    out = []
    for i in range(n):
        s = len(COAST) * i / n
        k = int(s)
        (ax, az), (bx, bz) = COAST[k], COAST[(k + 1) % len(COAST)]
        x, z = ax + (bx - ax) * (s - k), az + (bz - az) * (s - k)
        out.append(math.atan2(z, x))
    r = np.linspace(*SEARCH, 700)
    table = []
    for a in out:
        table.append(distance(r * math.cos(a), r * math.sin(a)))

    def reach(i, d):
        t = table[i]
        k = int(np.nonzero(t <= d)[0][-1])
        k = min(k, len(r) - 2)
        f = (d - t[k]) / (t[k + 1] - t[k]) if t[k + 1] > t[k] else 0
        q = r[k] + (r[k + 1] - r[k]) * f
        return q * math.cos(out[i]), q * math.sin(out[i])

    return out, reach


convex = lambda: [COAST[i] for i in range(len(COAST)) if (lambda a, b, c: (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) > 0)(COAST[i - 1], COAST[i], COAST[(i + 1) % len(COAST)])]


CONVEX = convex()


def shore_width(x, z, a):
    """The beach is wide where a house may stand, and narrow and ragged between."""
    near = min(math.hypot(x - cx, z - cz) for cx, cz in CONVEX)
    return 0.215 + 0.085 * max(0, 1 - near / 0.45) + 0.032 * wobble(a)


def coast(lo=False):
    s = Shape(seed=3)
    n = len(COAST) * (4 if lo else 7)
    angles, reach = rays(n)
    width = [shore_width(*reach(i, 0), a) for i, a in enumerate(angles)]
    # share of the beach, height, place on the strip of sand
    steps = [(-0.45, -0.045, 0.0), (0.10, -0.018, 0.04), (0.50, -0.022, 0.26), (0.72, -0.055, 0.52), (1.0, -0.104, 0.80), (1.45, -0.17, 1.0)]
    if lo:
        steps = [steps[i] for i in (0, 1, 2, 4, 5)]
    turns = round(len(COAST) / U)
    grid = []
    for q, y, _ in steps:
        row = []
        for i, a in enumerate(angles):
            x, z = reach(i, width[i] * q)
            row.append((x, y + (0.010 * wobble(a * 2.3, q * 9) if 0.2 < q < 0.9 else 0), z))
        grid.append(row)
    last = len(steps) - 1
    s.sheet(grid[::-1], lambda r, k: (turns * k / n, sand_v(steps[last - r][2])), WHITE, closed=True)
    # earth under the grooves between the tiles
    inner = [reach(i, -0.09) for i in range(0, n, 4 if lo else 5)]
    m = len(inner)
    s.add([(0, -0.045, 0)] + [(x, -0.045, z) for x, z in inner], [[0, (i + 1) % m + 1, i + 1] for i in range(m)],
          [[(0.5, sand_v(0.6)), (0.5 + 0.1 * (i % 3), sand_v(0.7)), (0.6, sand_v(0.6))] for i in range(m)], [lin("#8a6a48")] * m, False)
    # foam: a scalloped ribbon that lies on the water, as if carved
    k = round(len(COAST) * (172 if lo else 400) / 30)
    ang, far = rays(k)
    rows = [[], [], []]
    for i, a in enumerate(ang):
        w = shore_width(*far(i, 0), a)
        scallop = abs(math.sin(i * math.pi * 2 * len(COAST) / k + 0.7 * wobble(a)))
        size = 0.105 * (0.30 + 0.85 * scallop) * (1 + 0.35 * wobble(a, 4))
        for row, d, y in zip(rows, (w * 0.97, w * 0.97 + size * 0.6, w * 0.97 + size), (-0.002, 0.009, -0.004)):
            x, z = far(i, d)
            row.append((x, WATER + y, z))
    s.sheet(rows[::-1], lambda r, i: (turns * 1.7 * i / k, foam_v(r / 2)), lambda r, _: shade(WHITE, (0.72, 1.0, 0.86)[r]), closed=True)
    rocks(s, lo)
    stories(s, lo)
    s.drop_below(WATER - 0.012)
    s.occlude(reach=0.3, floor=None if lo else WATER - 0.1, rays=20 if lo else 26)
    return s


def sand_v(t):
    from shape import v_of
    return v_of("sand", t)


def foam_v(t):
    from shape import v_of
    return v_of("foam", t)


STONE, LICHEN = lin("#8b8478"), lin("#e9dfc8")


def rocks(s, lo):
    """Boulders only on the ten edges where no harbour can lie, and never near a corner or on the road."""
    for i in QUIET:
        (x, z), (nx, nz) = edge(i)
        turn = math.degrees(math.atan2(nx, nz))
        kind = QUIET.index(i) % 4
        for k in range(3 if lo else 5):
            along = (k - 2) * 0.10 + s.rng.uniform(-0.02, 0.02) if not lo else (k - 1) * 0.13
            out = 0.20 + s.rng.random() * 0.10
            r = s.rng.uniform(0.035, 0.085) * (1.15 if k in (1, 2) else 0.9)
            s.at(x + nx * out - nz * along, WATER + 0.01, z + nz * out + nx * along, turn=s.rng.random() * 360)
            s.blob((r * 1.2, r * 1.15, r), (0, r * 0.35, 0), 0 if lo or r < 0.066 else 1, 0.2, "rock", STONE, False, LICHEN, floor=-0.05)
        s.at(x + nx * 0.17, 0, z + nz * 0.17, turn=turn)
        if lo:
            continue
        if kind == 0:  # a boat pulled up on the sand
            s.at(x + nx * 0.17 - nz * 0.02, -0.01, z + nz * 0.17 + nx * 0.02, turn=turn + 72, roll=12)
            rowing(s)
        elif kind == 2:  # driftwood
            s.tube([(-0.10, -0.01, 0), (-0.02, 0.012, 0.01), (0.10, 0.0, -0.02)], [0.012, 0.014, 0.007], 5, "bark", lin("#d8c8ae"), True)
        for _ in range(4):  # tufts of beach grass
            tuft(s, x + nx * 0.10 - nz * s.rng.uniform(-0.2, 0.2), z + nz * 0.10 + nx * s.rng.uniform(-0.2, 0.2))
    s.at()


def tuft(s, x, z):
    s.at(x, -0.02, z)
    from shape import v_of
    g = lin("#8fa548")
    for k in range(5):
        a = s.rng.random() * 6.3
        dx, dz, h = math.sin(a), math.cos(a), s.rng.uniform(0.035, 0.065)
        w = 0.007
        s.add([(-dz * w, 0, dx * w), (dz * w, 0, -dx * w), (dx * h * 0.55, h, dz * h * 0.55)] * 2, [[0, 1, 2], [4, 3, 5]],
              [[(0, v_of("paint", 0.3)), (0.01, v_of("paint", 0.3)), (0, v_of("paint", 0.7))]] * 2, [[shade(g, 0.6), shade(g, 0.6), shade(g, 1.5)]] * 2, False)


def rowing(s):
    n = 6
    ts = [-1 + 2 * i / n for i in range(n + 1)]
    wide = lambda t: 0.045 * math.sqrt(max(0, 1 - t * t * 0.96))
    rows = [[(t * 0.12, 0.045 + 0.012 * t * t, wide(t)) for t in ts], [(t * 0.10, 0.0, 0) for t in ts], [(t * 0.12, 0.045 + 0.012 * t * t, -wide(t)) for t in ts]]
    from shape import v_of
    s.sheet(rows, lambda r, k: (k * 0.05, v_of("planks", r / 2)), lin("#4f9aa8"))
    s.sheet([[(x * 0.95, y - 0.004, z * 0.9) for x, y, z in r] for r in reversed(rows)], lambda r, k: (k * 0.05, v_of("planks", r / 2)), lin("#e6bd84"))
    s.box((0.018, 0.006, 0.07), (0.01, 0.036, 0), "oak", lin("#f2d3a0"))




# ---- the water

def sea():
    """The resin from under the beach to under the rim. The strip of the water lies along the coast."""
    from shape import v_of
    s = Shape(seed=1)
    n = round(len(COAST) * 4.8)
    angles, reach = rays(n)
    grid = []
    for f in (0.0, 0.10, 0.20, 0.32, 0.46, 0.62, 0.80, 1.0):
        row = []
        for i, a in enumerate(angles):
            x, z = reach(i, 0.12)
            r0 = math.hypot(x, z)
            r1 = (RIM + 0.02) / max(abs(math.cos(a - b)) for b in (math.pi / 6, math.pi / 2, 5 * math.pi / 6))
            r = r0 + (r1 - r0) * f
            row.append((r * math.cos(a), WATER, r * math.sin(a)))
        grid.append(row)
    far = distance([[p[0] for p in row] for row in grid], [[p[2] for p in row] for row in grid])
    turns = round(len(COAST) / U)
    last = len(grid) - 1
    v = lambda r, k: v_of("water", (max(0.0, float(far[last - r][k % n]) - 0.12) / DEEP) ** 0.7)
    s.sheet(grid[::-1], lambda r, k: (turns * k / n, v(r, k)), lambda r, k: shade(WHITE, 0.62) if r == 0 else WHITE, closed=True)
    return s


# ---- the rim

def even_corner(k, d):
    """Corner k of a rim with six equal sides, d outside of its inner face."""
    a = math.radians(60 * k)
    return (RIM + d) / H * math.cos(a), (RIM + d) / H * math.sin(a)


def frame(lo=False, corner=even_corner, cuts=4, petals=32):
    """An oak rim: gilt lip, rope, carved braid, rope, and a moulding down to the table at -0.26.
    cuts: pieces of one long side. petals: points around a rose, a multiple of 16."""
    from shape import v_of
    s = Shape(seed=9)
    oak, gilt = lin("#8d6845"), WHITE
    # distance from the inner face, height, strip, place on the strip, tint: pairs, one for each long face
    at = lambda d, y: (d, y)
    if lo:
        faces = [
            (at(0, -0.16), at(0.02, 0.01), "oak", 0.1, 0.5, shade(oak, 0.5)), (at(0.02, 0.01), at(0.08, 0.04), "rope", 0.0, 1.0, oak),
            (at(0.08, 0.04), at(0.25, 0.04), "braid", 0.0, 1.0, oak), (at(0.25, 0.04), at(0.33, 0.01), "rope", 0.0, 1.0, oak), (at(0.33, 0.01), at(0.43, -0.26), "oak", 0.0, 1.0, shade(oak, 0.7)),
        ]
    else:
        faces = [
            (at(0, -0.16), at(0, -0.01), "oak", 0.1, 0.5, shade(oak, 0.5)), (at(0, -0.01), at(0.025, 0.015), "gilt", 0.1, 0.9, gilt),
            (at(0.025, 0.015), at(0.036, 0.050), "rope", 0.0, 0.33, oak), (at(0.036, 0.050), at(0.064, 0.062), "rope", 0.33, 0.66, oak), (at(0.064, 0.062), at(0.080, 0.032), "rope", 0.66, 1.0, oak),
            (at(0.080, 0.032), at(0.168, 0.052), "braid", 0.0, 0.5, oak), (at(0.168, 0.052), at(0.256, 0.032), "braid", 0.5, 1.0, oak),
            (at(0.256, 0.032), at(0.272, 0.062), "rope", 0.0, 0.33, oak), (at(0.272, 0.062), at(0.300, 0.050), "rope", 0.33, 0.66, oak), (at(0.300, 0.050), at(0.311, 0.015), "rope", 0.66, 1.0, oak),
            (at(0.311, 0.015), at(0.335, 0.0), "gilt", 0.1, 0.9, gilt),
            (at(0.335, 0.0), at(0.38, -0.09), "oak", 0.0, 0.35, shade(oak, 0.8)), (at(0.38, -0.09), at(0.37, -0.17), "oak", 0.35, 0.6, shade(oak, 0.6)), (at(0.37, -0.17), at(0.43, -0.26), "oak", 0.6, 1.0, shade(oak, 0.7)),
        ]
    fs = (0, 1) if lo else [i / cuts for i in range(cuts + 1)]
    for side in range(6):
        for (ra, ya), (rb, yb), strip, t0, t1, tint in faces:
            grid, half = [], []
            for d, y in ((rb, yb), (ra, ya)):
                p, q = corner(side, d), corner(side + 1, d)
                half.append(math.hypot(q[0] - p[0], q[1] - p[1]) / 2 / U)
                grid.append([(p[0] + (q[0] - p[0]) * f, y, p[1] + (q[1] - p[1]) * f) for f in fs])
            s.sheet(grid, lambda r, k: ((fs[k] * 2 - 1) * half[r] + side * 0.37, v_of(strip, t0 if r else t1)), tint, soft=False)
    for k in range(6):  # a carved rose with a gilt heart on each corner
        x, z = corner(k, 0.17)
        s.at(x, 0, z, turn=-60 * k)
        rose(s, 0.23, lo, oak, gilt, petals)
    s.at()
    if not lo:
        s.occlude(reach=0.12, rays=20, depth=0.5)
    return s


def rose(s, r, lo, oak, gilt, petals=32):
    """Eight petals around a gilt heart, in a turned ring."""
    from shape import v_of
    n = 8 if lo else petals
    s.lathe([(r * 1.06, -0.26), (r * 1.0, 0.03), (r, 0.078), (r * 0.93, 0.094), (r * 0.84, 0.080), (r * 0.80, 0.052)], n, "oak", oak, soft=False)
    if lo:
        s.lathe([(r * 0.80, 0.052), (0, 0.085)], n, "oak", oak)
    else:
        rings = (0.80, 0.70, 0.54, 0.38, 0.24, 0.10)
        rows, tone = [], []
        for q in rings:
            row, t = [], []
            for i in range(n):
                a = 2 * math.pi * i / n
                petal = abs(math.cos(4 * a)) ** 0.7  # 1 on the ridge, 0 between two petals
                reach = 0.42 + 0.34 * petal
                h = 0.052 + (0.045 * petal * math.sin(math.pi * min(1, max(0, (q - 0.02) / (reach + 0.12)))) if q < 0.8 else 0)
                row.append((r * q * math.sin(a), h, r * q * math.cos(a))), t.append(shade(oak, 0.55 + 1.0 * (h - 0.052) / 0.045))
            rows.append(row), tone.append(t)
        s.sheet(rows[::-1], lambda k, i: (i * 0.02, v_of("oak", rings[5 - k])), lambda k, i: tone[5 - k][i], closed=True)
    s.lathe([(r * 0.24, 0.05), (r * 0.22, 0.098), (r * 0.13, 0.122), (0, 0.130)], 6 if lo else 12, "gilt", gilt)


# ---- stories, far from every edge that can hold a harbour

def quiet_spots():
    """Points of the water that lie farthest from all possible harbours and from the coast."""
    g = np.linspace(-RIM - 0.94, RIM + 0.94, 225)
    x, z = np.meshgrid(g, g)
    d = distance(x, z)
    rim = RIM - np.max([np.abs(x * math.cos(a) + z * math.sin(a)) for a in (math.pi / 6, math.pi / 2, 5 * math.pi / 6)], axis=0)
    room = np.minimum(d - 0.32, rim)
    for i in POSSIBLE:
        px, pz, _ = port_place(i)
        room = np.minimum(room, np.hypot(x - px, z - pz) - 0.42)
    out = []
    while len(out) < 12:
        k = np.unravel_index(np.argmax(room), room.shape)
        out.append((float(x[k]), float(z[k]), float(room[k])))
        room = np.where(np.hypot(x - x[k], z - z[k]) < 1.2, -1, room)
    return out


# x, z: points of quiet_spots(), 0.24 free of any harbour in any setup
LIGHTHOUSE, WHALE, POSTS, SEAL, ISLET = (3.20, -3.30), (-3.20, 3.30), ((1.30, 4.40), (-4.45, -1.10)), (4.45, 1.10), (-3.20, -3.30)


def splash(s, rx, rz, lo, wide=0.03):
    """A carved ring of foam where something breaks the water."""
    n = 10 if lo else 20
    rows = []
    for d, y in ((wide, -0.004), (wide * 0.5, 0.008), (-0.012, 0.0)):
        row = []
        for i in range(n):
            a = 2 * math.pi * i / n
            k = d * (0.7 + 0.6 * abs(math.sin(a * 3.5 + 0.4)))
            row.append(((rx + k) * math.cos(a), y, (rz + k) * math.sin(a)))
        rows.append(row)
    s.sheet(rows, lambda r, k: (k * 0.03, foam_v(r / 2)), WHITE, closed=True)


def stories(s, lo):
    lighthouse(s, lo)
    whale(s, lo)
    if lo:
        return
    for i, (x, z) in enumerate(POSTS):
        s.at(x, WATER, z, turn=35 + 200 * i)
        base = s.m.copy()
        for px, pz, h, r in ((0, 0, 0.20, 0.026), (0.075, 0.03, 0.12, 0.022), (-0.04, 0.075, 0.08, 0.022)):
            post(s, base, px, pz, h, r)
        s.m = base
        splash(s, 0.05, 0.05, lo, 0.022)
        gull(s, base, (0, 0.20, 0), 0)
        gull(s, base, (0.075, 0.12, 0.03), 130)
    rocks_at(s, SEAL, 7, 0.10)
    s.at(SEAL[0], WATER + 0.10, SEAL[1], turn=-40)  # a seal in the sun
    fur = lin("#6b5a50")
    s.tube([(-0.10, 0.0, 0), (-0.05, 0.02, 0), (0.02, 0.035, 0), (0.06, 0.06, 0), (0.075, 0.095, 0)], [0.012, 0.03, 0.036, 0.026, 0.016], 7, "paint", fur, True)
    s.blob((0.028, 0.022, 0.022), (0.085, 0.10, 0), 1, 0, "paint", fur, True)
    rocks_at(s, ISLET, 9, 0.13)  # an islet with two pines bent by the wind
    for x, z, h in ((-0.03, 0.0, 0.34), (0.07, 0.04, 0.24)):
        s.at(ISLET[0] + x, WATER + 0.08, ISLET[1] + z, roll=-9)
        s.lathe([(0.014, 0), (0.008, h * 0.6)], 5, "bark", lin("#8a5a36"))
        for k in range(3):
            y = h * (0.28 + 0.22 * k)
            r = h * (0.30 - 0.075 * k)
            s.lathe([(r, y, lin("#24522f")), (r * 0.45, y + h * 0.18, lin("#3f7a43")), (0, y + h * 0.32, lin("#86a94a"))], 7, "rock", soft=False, start=k)
    s.at()


def post(s, base, x, z, h, r):
    from mathutils import Matrix
    s.m = base @ Matrix.Translation((x, 0, z))
    s.lathe([(r, -0.1, shade(STONE, 0.6)), (r * 0.95, h - 0.01, lin("#a07a55")), (r * 0.7, h, lin("#d9b98c"))], 6, "bark", soft=False, cap=True)
    s.m = base


def rocks_at(s, spot, n, r):
    x, z = spot
    s.at(x, WATER, z)
    splash(s, r * 1.9, r * 1.6, False, 0.035)
    for i in range(n):
        a, d = i * 2.4, r * 1.25 * math.sqrt(i / n)
        q = r * s.rng.uniform(0.6, 0.95) * (1.1 if i == 0 else 0.8)
        s.at(x + d * math.cos(a), WATER + 0.01, z + d * math.sin(a), turn=s.rng.random() * 360)
        s.blob((q, q * 0.95, q * 0.9), (0, q * 0.2, 0), 1 if i < 3 else 0, 0.2, "rock", STONE, False, LICHEN, floor=-0.05)


def gull(s, base, at, turn):
    from mathutils import Matrix
    s.m = base @ Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Y")
    white, grey = lin("#fdf8ec"), lin("#8d99a8")
    s.blob((0.048, 0.024, 0.024), (0, 0.036, 0), 1, 0, "paint", white, True)
    s.blob(0.018, (0.044, 0.064, 0), 0, 0, "paint", white, True)
    for q in (-1, 1):
        s.blob((0.046, 0.010, 0.010), (-0.014, 0.044, q * 0.020), 0, 0, "paint", grey, True)
        s.box((0.005, 0.022, 0.005), (0.004, 0.009, q * 0.009), "paint", lin("#e8932f"))
    s.box((0.022, 0.007, 0.007), (0.068, 0.062, 0), "paint", lin("#f09a2a"))
    s.m = base


def lighthouse(s, lo):
    x, z = LIGHTHOUSE
    if lo:
        s.at(x, WATER, z).blob((0.24, 0.12, 0.21), (0, 0, 0), 1, 0.15, "rock", STONE, False, LICHEN, floor=-0.02)
    else:
        rocks_at(s, LIGHTHOUSE, 9, 0.15)
    n = 7 if lo else 10
    white, red = lin("#fff4de"), lin("#c2371f")
    s.at(x, WATER + 0.08, z)
    r = lambda y: 0.092 - 0.075 * y
    for k in range(5):
        a, b = 0.095 * k, 0.095 * (k + 1)
        s.lathe([(r(a), a), (r(b), b)], n, "canvas" if k % 2 == 0 else "paint", white if k % 2 == 0 else red)
    top = 0.475
    s.lathe([(0.058, top - 0.012), (0.082, top), (0.082, top + 0.014), (0.0, top + 0.016)], n, "oak", lin("#8a5a36"), soft=False)
    s.lathe([(0.040, top + 0.014, lin("#ffb93a")), (0.043, top + 0.05, lin("#ffe9a0")), (0.040, top + 0.085, lin("#ffb93a"))], 6 if lo else 8, "paint", soft=False)
    s.lathe([(0.066, top + 0.080, shade(red, 0.7)), (0.030, top + 0.125, red), (0.0, top + 0.165, shade(red, 1.4))], n, "paint")
    if lo:
        return
    s.blob(0.012, (0, top + 0.170, 0), 0, 0, "paint", lin("#f0b540"), True)
    for k in range(8):
        a = k * math.pi / 4
        s.box((0.006, 0.035, 0.006), (0.077 * math.sin(a), top + 0.03, 0.077 * math.cos(a)), "paint", lin("#4a3a30"))
    s.tube([(0.077 * math.sin(k * math.pi / 8), top + 0.048, 0.077 * math.cos(k * math.pi / 8)) for k in range(17)], 0.004, 3, "paint", lin("#4a3a30"))
    s.box((0.046, 0.075, 0.02), (0, 0.037, 0.088), "planks", lin("#7a4a2a"))
    for y in (0.17, 0.36):
        s.box((0.024, 0.036, 0.02), (0, y, r(y) - 0.004), "paint", lin("#2c3448"))
    s.at()


def whale(s, lo):
    """Only the back and the tail are above the water."""
    x, z = WHALE
    s.at(x, WATER, z, turn=28)
    skin, light = lin("#33475f"), lin("#86a3b8")
    n = 5 if lo else 9
    path = [(-0.17, -0.05), (-0.10, 0.0), (0.0, 0.03), (0.10, 0.015), (0.19, -0.05)]
    s.tube([(a, b, 0) for a, b in path], [0.030, 0.066, 0.088, 0.080, 0.035], n, "paint", skin, True)
    s.blob((0.17, 0.05, 0.05), (0.02, 0.078, 0), 1, 0, "paint", skin, True, light)
    s.lathe([(0.016, 0.10), (0.0, 0.155)], 4, "paint", skin)
    if not lo:
        splash(s, 0.19, 0.085, lo)
        for a, h in ((-0.35, 0.15), (0.0, 0.19), (0.35, 0.15)):  # the spout, as carvers make it
            s.tube([(0.12, 0.10, 0), (0.12 + a * 0.05, 0.10 + h * 0.7, a * 0.10), (0.12 + a * 0.14, 0.10 + h, a * 0.20), (0.12 + a * 0.22, 0.09 + h * 0.8, a * 0.32)], [0.008, 0.013, 0.016, 0.008], 5, "foam", WHITE, True)
    tx = -0.30  # the tail
    s.tube([(tx + 0.05, -0.05, 0), (tx + 0.02, 0.06, 0), (tx - 0.02, 0.13, 0)], [0.040, 0.026, 0.016], n, "paint", skin)
    for q in (-1, 1):
        pts = [(tx - 0.015, 0.115, 0), (tx + 0.02, 0.165, q * 0.07), (tx - 0.01, 0.20, q * 0.13), (tx - 0.045, 0.15, q * 0.055)]
        pts += [(a - 0.014, b + 0.006, c) for a, b, c in pts]
        f = [[0, 1, 2, 3], [7, 6, 5, 4], [1, 0, 4, 5], [2, 1, 5, 6], [3, 2, 6, 7], [0, 3, 7, 4]]
        f = f if q > 0 else [list(reversed(k)) for k in f]
        from shape import v_of
        s.add(pts, f, [[(0.1, v_of("paint", 0.4)), (0.12, v_of("paint", 0.4)), (0.12, v_of("paint", 0.6)), (0.1, v_of("paint", 0.6))]] * 6, [skin, light, light, light, light, light], False)
    s.at()
    if not lo:
        s.at(x, WATER, z, turn=28)
        from mathutils import Matrix
        s.m = s.m @ Matrix.Translation((tx + 0.03, 0, 0))
        splash(s, 0.05, 0.05, lo, 0.022)
    s.at()


# ---- the frames of Mareas and Voyages

# Hexagons with six equal angles but not six equal sides. How far the inner face of the rim is from the middle of
# the board: of the near and the far side, and of the four slanted ones. Harbours stay 0.11 inside, as in the others.
MAREAS = {"small": (6.16, 6.91), "large": (6.16, 8.41)}
# The same for the boards of Voyages, rows of 6 to 9 to 6 and of 8 to 11 to 8. The rim is as far from the hexagons.
VOYAGES = {"voyages_small": (6.16, 7.66), "voyages_large": (6.16, 9.16)}


def mareas_corner(size):
    """Like even_corner(). Corner 0 is the right end, and they go on towards the player."""
    flat, slant = (MAREAS | VOYAGES)[size]

    def corner(k, d):
        f, g = flat + d, slant + d
        end, side = (g / H, 0.0), ((g - f / 2) / H, f)
        x, z = (end, side, (-side[0], f), (-end[0], 0.0), (-side[0], -f), (side[0], -f))[k % 6]
        return x, z

    return corner


def clip(polygon, corners):
    """The part of a polygon of (x, z, ...) points inside a convex outline, with everything else on them in between."""
    for i, (ax, az) in enumerate(corners):
        bx, bz = corners[(i + 1) % len(corners)]
        inside = lambda p: (bx - ax) * (p[1] - az) - (bz - az) * (p[0] - ax)
        out = []
        for p, q in zip(polygon, polygon[1:] + polygon[:1]):
            a, b = inside(p), inside(q)
            if a >= 0:
                out.append(p)
            if (a > 0) != (b > 0) and a != b:
                t = a / (a - b)
                out.append(tuple(u + (w - u) * t for u, w in zip(p, q)))
        polygon = out
        if not polygon:
            break
    return polygon


def open_sea(size):
    """Deep water from rim to rim: any hex of these boards may be land, so the shallows come with each `shore`."""
    from shape import v_of
    s = Shape(seed=1)
    corners = [mareas_corner(size)(k, 0.06) for k in range(6)]
    wide, deep = max(x for x, _ in corners), max(z for _, z in corners)
    across, long = 0.62, 0.9  # one band of swells, and one step along it
    rows, cols = math.ceil(deep / across) + 1, math.ceil(wide / long) + 1

    def at(r, c):
        """x, z, U, V, and how light the paint is. The bands lie in slow bends; every second one is mirrored."""
        x, z = c * long, r * across + 0.20 * math.sin(c * long * 0.75 + r * 0.45) + 0.09 * math.sin(c * long * 1.9 + r)
        light = 0.90 + 0.17 * math.sin(x * 0.83 + z * 0.52 + 1) * math.sin(z * 0.9 - x * 0.31) + 0.07 * math.sin(x * 2.3 + z * 1.7)
        return x, z, (x + 0.8 * math.sin(r * 2.4)) / U, v_of("water", 0.70 if r % 2 else 0.97), light

    for r in range(-rows, rows):
        for c in range(-cols, cols):
            for tri in ((at(r, c), at(r + 1, c), at(r + 1, c + 1)), (at(r, c), at(r + 1, c + 1), at(r, c + 1))):
                p = clip(list(tri), corners)
                if len(p) > 2:
                    s.add([(x, WATER, z) for x, z, *_ in p], [list(range(len(p)))], [[(q[2], q[3]) for q in p]], [[shade(WHITE, q[4]) for q in p]], True)
    return s


def use(large):
    """Build the island of 5 and 6 players from here on. Its corners and harbours reach 1.5 further out, and so does its rim."""
    global COAST, RIM, SEARCH, POSSIBLE, QUIET, CONVEX, LIGHTHOUSE, WHALE, POSTS, SEAL, ISLET
    if not large:
        return
    COAST, RIM, SEARCH = shoreline(BOARD["large"], (6, 11)), 6.16, (3.2, 7.2)
    ports = BOARD["large"]["port_edges"]
    POSSIBLE = [i for i, e in enumerate(BOARD["large"]["coast_edges"]) if e in ports]
    # Rocks keep a whole edge away from every harbour.
    QUIET = [i for i in range(len(COAST)) if not {(i + d) % len(COAST) for d in (-1, 0, 1)} & set(POSSIBLE)]
    CONVEX = convex()
    LIGHTHOUSE, WHALE, POSTS, SEAL, ISLET = LARGE_STORIES


# On the large island each has a bay of its own.
LARGE_STORIES = (4.50, -3.10), (-3.60, 4.60), ((4.50, 3.10), (-5.40, 1.60)), (6.10, -0.20), (-3.60, -4.70)
