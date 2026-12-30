"""Harbours. Origin: 0.433 out to sea from the middle of a coast edge. Land is at -Z, open sea at +Z.

A cog lies at a jetty, loaded high with what it trades. Two gangways run to the two corners of the edge.
The sail is a node of its own (`port_sign`): the code turns it to the player and writes 2:1 or 3:1 on it.
"""
import math

from mathutils import Matrix

from shape import WHITE, Shape, lin, shade, v_of

WATER = -0.10
MAST = (0.0, 0.50, 0.15)  # where the middle of the sail goes
CORNERS = ((-0.5, -0.433), (0.5, -0.433))
KINDS = ("wood", "brick", "wool", "wheat", "ore", "any")
# paint of the upper strakes, the posts and the pennant
PAINT = {"wood": "#3f8f4a", "brick": "#d0472a", "wool": "#9cc653", "wheat": "#efb52e", "ore": "#5f7fb5", "any": "#f1e2bd"}

OAK, PINE, DARK = lin("#b98552"), lin("#e6bd84"), lin("#6e4a2e")
CREAM, GOLD, IRON = lin("#fff2d6"), lin("#f0b540"), lin("#5c5e68")


def cog(s, colour, lo):
    """A round-bellied trader, 0.76 long, bow at +X."""
    n = 6 if lo else 11
    ts = [-1 + 2 * i / n for i in range(n + 1)]
    half = lambda t: 0.128 * max(0.0, 1 - abs(t) ** 2.7) ** 0.62 + 0.012
    sheer = lambda t: 0.045 + 0.105 * abs(t) ** 2.4 + (0.02 if t > 0 else 0)
    end = lambda t, k: t * (0.375 - 0.05 * max(0.0, 1 - k) ** 1.5 * abs(t))
    # height, share of the width: keel to gunwale
    ribs = [(-0.15, 0.45), (-0.09, 0.86), (0.55, 1.03), (0.62, 1.09), (1.0, 1.05)] if not lo else [(-0.12, 0.7), (0.6, 1.05), (1.0, 1.05)]
    for side in (-1, 1):
        grid, tone = [], []
        for y, w in ribs:
            row = []
            for t in ts:
                top = sheer(t)
                h = y if y < 0 else -0.09 + (top + 0.09) * y
                k = (h + 0.15) / (top + 0.15)
                row.append((end(t, k), h, side * half(t) * w))
            grid.append(row)
        band = len(ribs) - (3 if not lo else 2)
        low, high = shade(OAK, 0.85), colour
        # hull in planks, then the painted strake
        a, b = grid[:band + 1], grid[band:]
        flip = (lambda g: g) if side > 0 else (lambda g: [list(reversed(r)) for r in g])
        s.sheet(list(reversed(flip(a))), lambda r, k: (k * 0.06, v_of("planks", (0.02, 0.5, 0.98)[min(r, 2)])), low)
        s.sheet(list(reversed(flip(b))), lambda r, k: (k * 0.06, v_of("paint", r * 0.4 + 0.1)), high)
        inner = [grid[-1], [(end(t, 0.8), sheer(t) - 0.055, side * half(t) * 0.98) for t in ts]]
        s.sheet(flip(inner)[::-1], lambda r, k: (k * 0.06, v_of("planks", 0.95 - 0.4 * r)), shade(PINE, 0.8))
        # gunwale
        rail = [(end(t, 1), sheer(t) + 0.004, side * half(t) * 1.02) for t in ts]
        s.tube(rail, 0.0125, 3 if lo else 4, "oak", lin("#f0cf98"))
    # deck
    deck = [[(end(t, 0.8), sheer(t) - 0.055, z * half(t) * 0.98) for t in ts] for z in (-1, 1)]
    s.sheet(list(deck), lambda r, k: (k * 0.06, v_of("planks", 0.02 + r * 0.9)), PINE)
    # stem and stern posts, curled as on an old seal
    s.tube([(0.355, -0.13, 0), (0.385, 0.05, 0), (0.395, 0.17, 0), (0.375, 0.235, 0), (0.338, 0.235, 0)], [0.02, 0.02, 0.018, 0.017, 0.02], 3 if lo else 5, "oak", DARK, True)
    s.tube([(-0.355, -0.13, 0), (-0.385, 0.05, 0), (-0.39, 0.20, 0)], [0.02, 0.02, 0.022], 3 if lo else 5, "oak", DARK, True)
    if not lo:
        s.blob(0.024, (0.337, 0.235, 0), 0, strip="paint", tint=GOLD, soft=True)
        s.box((0.05, 0.17, 0.012), (-0.385, -0.03, 0.04), "planks", DARK)  # rudder


def mast(s, colour, lo):
    x, y, z = 0, MAST[1], MAST[2]
    s.at(x, 0, z).lathe([(0.02, -0.06), (0.016, 0.4), (0.012, 0.52)], 4 if lo else 7, "oak", OAK, across=True, cap=True)
    if lo:
        s.at()
        return
    s.at()
    for sx in (-1, 1):  # stays
        s.tube([(sx * 0.012, 0.36, z), (sx * 0.31, 0.14, z)], 0.0045, 3, "rope", CREAM)


def boards(s, a, b, width, n, tint, y):
    """Planks laid across from a to b, a little uneven, on two beams."""
    (ax, az), (bx, bz) = a, b
    turn = math.degrees(math.atan2(-(bz - az), bx - ax))
    long = math.hypot(bx - ax, bz - az)
    s.at((ax + bx) / 2, 0, (az + bz) / 2, turn=turn)
    for sz in (-1, 1):
        s.box((long, 0.022, 0.018), (0, y - 0.027, sz * width * 0.36), "oak", DARK)
    base = s.m.copy()
    for i in range(n):
        x = -long / 2 + long * (i + 0.5) / n
        s.m = base @ Matrix.Translation((x, y - 0.008 + s.rng.uniform(-1, 1) * 0.003, s.rng.uniform(-1, 1) * 0.006)) @ Matrix.Rotation(s.rng.uniform(-1, 1) * 0.05, 4, "Y")
        s.box((long / n * 0.86, 0.018, width), strip="oak", tint=shade(tint, s.rng.uniform(0.82, 1.08)), bevel=0 if width < 0.05 else 0.004)
    s.at()


def marker(s, x, z, colour, side, lo):
    """A post 0.30 high. The lantern is large on purpose: it must be seen at 360 px."""
    s.at(x, 0, z)
    n = 4 if lo else 6
    s.lathe([(0.016, -0.14, DARK), (0.013, 0.17, OAK)], n, "bark")
    s.lathe([(0.022, 0.165, DARK), (0.034, 0.175, lin("#ffb93a")), (0.034, 0.215, lin("#fff0a8")), (0.040, 0.217, shade(colour, 0.7)), (0.0, 0.262, colour)], n, "paint", soft=False)
    flag = [(0, 0.345, 0), (side * 0.088, 0.318, 0.012), (0, 0.285, 0)]
    s.lathe([(0.007, 0.25, OAK), (0.005, 0.352, OAK)], 3, "bark")
    uv = [(0.0, v_of("canvas", 0.2)), (0.02, v_of("canvas", 0.5)), (0.0, v_of("canvas", 0.8))]
    s.add(flag * 2, [[0, 1, 2], [5, 4, 3]], [uv, uv[::-1]], [colour, colour], False)


def jetty(s, colour, lo):
    y = 0.012
    light = lin("#f2d3a0")
    n = 1 if lo else 5
    boards(s, (-0.15, -0.075), (0.15, -0.075), 0.17, 1 if lo else 6, light, y)
    for sx, (cx, cz) in zip((-1, 1), CORNERS):
        ax, az = sx * 0.12, -0.10
        dx, dz = cx - ax, cz - az
        k = 1 - 0.252 / math.hypot(dx, dz)  # to the edge of the circle of 0.42
        boards(s, (ax, az), (ax + dx * k, az + dz * k), 0.092, n if not lo else 1, light, y + 0.004)
        # at the end of each arm, by the corner it serves: a tall lantern with a flag, and a mooring stone
        L = math.hypot(dx, dz)
        m = 1 - 0.300 / L
        px, pz = ax + dx * m, az + dz * m
        marker(s, px + dz / L * sx * 0.058, pz - dx / L * sx * 0.058, colour, sx, lo)
        s.at(px - dz / L * sx * 0.060, 0, pz + dx / L * sx * 0.060)
        s.lathe([(0.026, -0.14, shade(DARK, 0.8)), (0.024, 0.045, lin("#f3ead8")), (0.0, 0.062, WHITE)], 4 if lo else 7, "rock")
        if not lo:
            for t in (0.12, 0.42):
                s.at(ax + dx * t - sx * 0.03, 0, az + dz * t).lathe([(0.012, -0.17), (0.012, -0.01)], 5, "bark", DARK)
    s.at()
    if not lo:
        for sx in (-1, 1):
            s.at(sx * 0.155, 0, -0.005).lathe([(0.016, -0.17), (0.016, 0.05), (0.0, 0.058)], 6, "bark", OAK)
        s.at()
        s.tube([(0.155, 0.035, -0.005), (0.22, 0.01, 0.04), (0.27, 0.085, 0.09)], 0.005, 3, "rope", CREAM)
        s.tube([(-0.155, 0.035, -0.005), (-0.22, 0.01, 0.04), (-0.30, 0.085, 0.10)], 0.005, 3, "rope", CREAM)


# ---- cargo: each stands on y = 0 around the pen

def logs(s, rows, length, r, lo, along=0.0):
    sides = 5 if lo else 7
    base = s.m.copy()
    for level, count in enumerate(rows):
        for i in range(count):
            z = (i - (count - 1) / 2) * r * 2.02
            y = r + level * r * 1.76
            jig = s.rng.uniform(-1, 1) * length * 0.05
            s.m = base @ Matrix.Translation((jig - length / 2, y, z)) @ Matrix.Rotation(-math.pi / 2, 4, "Z")
            k = s.rng.uniform(0.92, 1.06)
            a = s.rng.random()
            bark = shade(lin("#c08a58"), s.rng.uniform(0.85, 1.15))
            s.lathe([(r * k, 0), (r * k, length)], sides, "bark", bark, start=a)
            # pale sawn ends with a dark heart
            for y0, f in ((length, 1), (0, -1)):
                old = s.m.copy()
                s.m = old @ Matrix.Translation((0, y0, 0)) @ Matrix.Rotation(0 if f > 0 else math.pi, 4, "X")
                if lo:
                    s.disc(r * k, 0, sides, "paint", lin("#ffd38c"), a if f > 0 else math.pi - a - 0)
                else:
                    s.lathe([(r * k, 0, lin("#a8713f")), (r * k * 0.84, 0.004, lin("#ffe6ae")), (0, 0.004, lin("#e0a35c"))], sides, "paint", start=a if f > 0 else -a, soft=False)
                s.m = old
    s.m = base


def bricks(s, nx, nz, layers, lo, size=(0.088, 0.044, 0.05)):
    bx, by, bz = size
    for level in range(layers):
        shift = bx / 2 if level % 2 else 0
        for i in range(nx - (level % 2)):
            for k in range(nz):
                c = shade(lin("#e2512c"), s.rng.uniform(0.72, 1.12))
                s.box((bx * 0.93, by * 0.9, bz * 0.92),
                      ((i - (nx - 1) / 2) * bx + shift + s.rng.uniform(-1, 1) * 0.003, by * (level + 0.5), (k - (nz - 1) / 2) * bz + s.rng.uniform(-1, 1) * 0.002),
                      "paint", c, bevel=0 if lo else 0.006)


def bale(s, r, lo):
    """A sack so full of fleece that it swells out on top."""
    sack = lin("#c99a5e")
    s.lathe([(r * 0.70, 0, shade(sack, 0.7)), (r * 0.98, r * 0.45, sack), (r * 0.86, r * 1.0, shade(sack, 1.15))], 6 if lo else 8, "canvas", sack)
    low = lin("#f3ead8")
    if lo:
        s.blob((r * 1.0, r * 0.72, r * 1.0), (0, r * 1.28, 0), 1, 0.05, "wool", low, True, WHITE)
        return
    for i, (h, q) in enumerate(((1.22, 0.78), (1.30, 0.76), (1.62, 0.62))[: 3 if r > 0.078 else 2]):
        a = i * math.pi + 0.5
        d = 0.36 * r if i < 2 else 0
        s.blob((r * q, r * q * 0.9, r * q), (d * math.cos(a), r * h, d * math.sin(a)), 1, 0.06, "wool", low, True, WHITE)


def sheep(s, lo):
    s.blob((0.062, 0.050, 0.046), (0, 0.078, 0), 1, 0.08, "wool", lin("#f3ead8"), True, WHITE)
    dark = lin("#3a2f2c")
    s.blob((0.026, 0.021, 0.018), (0.068, 0.098, 0), 0, 0, "paint", dark, True)
    if not lo:
        for q in (-1, 1):
            s.box((0.012, 0.008, 0.026), (0.056, 0.110, q * 0.024), "paint", dark)
        s.blob((0.02, 0.012, 0.018), (0.052, 0.120, 0), 0, 0, "wool", WHITE, True)
    for a in (-0.032, 0.032):
        for b in (-0.02, 0.02):
            s.box((0.013, 0.045, 0.013), (a, 0.0225, b), "paint", dark)


def sheaf(s, h, lo, x=0, z=0, lean=0.0):
    """Stalks spread at the foot, tied in the middle, heavy ears on top."""
    old = s.m.copy()
    s.m = old @ Matrix.Translation((x, 0, z)) @ Matrix.Rotation(lean, 4, "Z") @ Matrix.Rotation(s.rng.random() * 3, 4, "Y")
    stalk, ear = lin("#eab248"), lin("#ffd65a")
    n = 6 if lo else 8
    s.lathe([(h * 0.27, 0, shade(stalk, 0.55)), (h * 0.11, h * 0.40, stalk), (h * 0.19, h * 0.64, ear), (h * 0.23, h * 0.74, ear), (0, h * 0.78, shade(ear, 0.6))], n, "straw", stalk)
    m, inner = (5, 1) if lo else (9, 4)
    for i in range(m + inner):  # the ears fan out, each a slim spindle
        core = i >= m  # the ones in the middle stand upright
        a = 2 * math.pi * i / (inner if core else m) + s.rng.uniform(-0.15, 0.15)
        dx, dz = math.sin(a), math.cos(a)
        y0, y1 = h * 0.60, h * s.rng.uniform(0.98, 1.12)
        r0, r1 = (h * 0.05, h * 0.10) if core else (h * 0.15, h * s.rng.uniform(0.27, 0.34))
        mid = [(dx * (r0 + r1) / 2 + ox, (y0 + y1) / 2 + oy, dz * (r0 + r1) / 2 + oz) for ox, oy, oz in
               ((-dz * h * 0.042, 0, dx * h * 0.042), (dx * h * 0.05, -h * 0.03, dz * h * 0.05), (dz * h * 0.042, 0, -dx * h * 0.042), (-dx * h * 0.04, h * 0.04, -dz * h * 0.04))]
        p = [(dx * r0, y0, dz * r0), *mid, (dx * r1, y1, dz * r1)]
        f = [q for k in range(4) for q in ([0, 1 + (k + 1) % 4, 1 + k], [5, 1 + k, 1 + (k + 1) % 4])]
        uv = [[(0.1 * i, v_of("straw", 0.2)), (0.1 * i + 0.015, v_of("straw", 0.6)), (0.1 * i, v_of("straw", 0.6))]] * 8
        s.add(p, f, uv, [shade(ear, 0.75 if k < 2 else 1.1) for k in range(8)], True)
    s.lathe([(h * 0.13, h * 0.34), (h * 0.15, h * 0.40), (h * 0.14, h * 0.47)], n, "paint", lin("#b03a24"))
    s.m = old


def ore(s, r, count, lo, spread):
    """Broken rock, blue-grey, with veins that shine."""
    for i in range(count):
        a = i * 2.4
        d = spread * math.sqrt(i / max(1, count))
        q = r * s.rng.uniform(0.75, 1.1) * (1 if i else 1.15)
        c = (d * math.cos(a), q * 0.62 + (0.0 if i else r * 0.6), d * math.sin(a) * 0.72)
        s.blob((q, q * 0.85, q * 0.9), c, 0 if lo or i > 2 else 1, 0.2, "rock", lin("#4d5a78"), False, lin("#aebcd8"))
        if not lo and i < 4:
            s.blob((q * 0.42, q * 0.4, q * 0.42), (c[0] + q * 0.45, c[1] + q * 0.52, c[2] + q * 0.4 * (-1) ** i), 0, 0.25, "gilt", WHITE, False)


def crate(s, w, h, lo, tint=None):
    tint = tint or lin("#d59a5a")
    s.box((w, h, w), (0, h / 2, 0), "planks", tint, bevel=0)
    if not lo:
        for y in (0.012, h - 0.008):
            for sx, sz, lx, lz in ((0, 1, 1, 0), (0, -1, 1, 0), (1, 0, 0, 1), (-1, 0, 0, 1)):
                s.box((w * 1.08 if lx else 0.01, 0.018, w * 1.08 if lz else 0.01), (sx * w / 2, y, sz * w / 2), "oak", lin("#f0cf98"))


def barrel(s, r, h, lo):
    w = lin("#c98344")
    s.lathe([(r * 0.8, 0), (r * 0.98, h * 0.3), (r * 0.98, h * 0.7), (r * 0.8, h)], 6 if lo else 9, "planks", w, across=True, cap=True)
    if not lo:
        for y in (0.2, 0.75):
            s.lathe([(r * 0.97, h * y), (r * 1.04, h * (y + 0.04)), (r * 0.99, h * (y + 0.12))], 9, "paint", IRON)


def cargo(s, kind, lo):
    """On the ship, fore and aft of the mast, and on the jetty."""
    z, y = MAST[2], 0.0
    jy, jz = 0.021, -0.085
    if kind == "wood":  # across the ship, so that the pale ends show to land and to sea
        for x in (0.145, -0.145):
            logs(s.at(x, y + 0.018, z, turn=90 + 60 * (x - 0.1) * 0.2), (2, 1), 0.29, 0.054, lo)
        logs(s.at(0, jy, jz, turn=4), (2, 1), 0.25, 0.046, lo)
    elif kind == "brick":
        big = (0.115, 0.058, 0.080)
        bricks(s.at(0.15, y, z), 2, 2, 3, lo, big)
        bricks(s.at(-0.15, y, z), 2, 2, 3, lo, big)
        bricks(s.at(0, jy, jz, turn=-3), 2, 1, 3, lo, big)
    elif kind == "wool":
        for x, dz, r in ((0.135, 0.0, 0.112), (-0.135, 0.0, 0.112)):
            bale(s.at(x, y, z + dz, turn=300 * x), r, lo)
        bale(s.at(-0.085, jy, jz), 0.072, lo)
        sheep(s.at(0.05, jy, jz + 0.01, turn=-25), lo)
    elif kind == "wheat":
        for x, dz, h in ((0.20, 0.0, 0.25), (0.09, 0.03, 0.27), (-0.09, 0.03, 0.27), (-0.20, 0.0, 0.25))[:: 2 if lo else 1]:
            sheaf(s.at(x, y, z + dz), h * (1.2 if lo else 1), lo, lean=s.rng.uniform(-0.12, 0.12))
        for x, h in ((-0.07, 0.25), (0.07, 0.24)):
            sheaf(s.at(x, jy, jz), h, lo)
    elif kind == "ore":
        ore(s.at(0.155, y, z), 0.092, 4 if not lo else 3, lo, 0.095)
        ore(s.at(-0.155, y, z), 0.096, 4 if not lo else 3, lo, 0.095)
        ore(s.at(0, jy, jz), 0.080, 4 if not lo else 3, lo, 0.11)
    else:
        barrel(s.at(0.20, y, z + 0.01), 0.062, 0.15, lo)
        crate(s.at(0.09, y, z - 0.01, turn=8), 0.11, 0.12, lo)
        sheaf(s.at(-0.085, y, z + 0.01), 0.26, lo)
        bale(s.at(-0.19, y, z), 0.079, lo)
        logs(s.at(-0.02, jy, jz - 0.045, turn=2), (2,) if lo else (2, 1), 0.23, 0.027, lo)
        bricks(s.at(0.075, jy, jz + 0.035), 1, 1, 2, lo, (0.115, 0.058, 0.080))
        if not lo:
            ore(s.at(-0.07, jy, jz + 0.04), 0.036, 3, lo, 0.045)
    s.at()


def port(kind, lo=False):
    s = Shape(seed=KINDS.index(kind) + 11)
    colour = lin(PAINT[kind])
    s.m = Matrix.Translation((0, 0, MAST[2])) @ Matrix.Diagonal((0.90, 1, 0.94, 1))
    cog(s, colour, lo)
    s.at()
    mast(s, colour, lo)
    jetty(s, colour, lo)
    cargo(s, kind, lo)
    s.drop_below(WATER - 0.012)
    s.occlude(floor=WATER)
    s.fit_uv()
    return s


def sign(lo=False):
    """The sail. Front is +Z, origin is its middle: a belly of cream canvas on a yard, 0.58 x 0.36."""
    s = Shape(seed=5)
    n, m = (4, 2) if lo else (10, 5)
    w, h = 0.56, 0.32

    def at(k, r, back=0.0):
        u, v = k / n * 2 - 1, r / m
        belly = 0.022 * (1 - u * u) * math.sin(math.pi * min(1, 0.12 + v * 0.9))
        wide = 1 - 0.07 * math.sin(math.pi * v)
        return (u * w / 2 * wide, h / 2 - v * h - 0.018 * (1 - u * u) * (v > 0.99) * -1, belly + back + 0.03)

    grid = [[at(k, r) for k in range(n + 1)] for r in range(m + 1)]
    edge = lambda r, k: shade(CREAM, 0.80) if r in (0, m) or k in (0, n) else CREAM
    s.sheet(grid, lambda r, k: (k / n * 0.2, v_of("canvas", 0.03 + 0.94 * r / m)), edge)
    back = [[at(n - k, r, -0.014) for k in range(n + 1)] for r in range(m + 1)]
    s.sheet(back, lambda r, k: (k / n * 0.2, v_of("canvas", 0.03 + 0.94 * r / m)), shade(CREAM, 0.7))
    s.tube([(-w / 2 - 0.025, h / 2 + 0.008, 0.025), (0, h / 2 + 0.014, 0.025), (w / 2 + 0.025, h / 2 + 0.008, 0.025)], [0.010, 0.016, 0.010], 4 if lo else 6, "oak", OAK, True)
    if not lo:
        for k in range(6):  # lashings
            x = -w / 2 + w * (k + 0.5) / 6
            s.box((0.012, 0.04, 0.036), (x, h / 2 + 0.006, 0.025), "rope", CREAM)
        s.blob(0.018, (0, h / 2 + 0.036, 0.012), 1, 0, "gilt", WHITE, True)
    s.occlude(reach=0.1, depth=0.35)
    s.fit_uv()
    return s
