"""The three landmarks: `landmark_works`, `landmark_fair`, `landmark_watch`. Painted stone, cloth and gold, nobody's colour.

Each is a small building on a narrow foot, with its origin in the middle of that foot. It stands on the keep
of a city, between its teeth, or on the broken floor of a ruin. README.md has both places. Nothing wider than
the foot comes lower than CLEAR, so it cuts neither the teeth of the city nor the walls of the ruin.
"""

import math

from kit import TAU, Model, at, box, hewn, lathe, limb, solid, spar, stones, wall as face

CLEAR = 0.064  # the teeth of the keep are 0.056 high
FOOT = (0.200, 0.092)
PALE, PALES, SHADE = "#cdbf9f", ("#cdbf9f", "#bdae8d", "#d9cdb0", "#b2a382"), "#66594a"
GOLD, OAK, OAKS = "#f4bb5e", "#6b4a28", "#4a3524"
SLATE, SLATES = "#4c4a4e", ("#4c4a4e", "#5a5759", "#403e43")
CREAM, INK, LAMP, FIRE = "#fbf3dc", "#221a18", "#f0a83c", "#e8621c"


def gold(m, levels, shape, where=None):
    m.add(levels, shape, where, GOLD, metal=1.0, rough=0.3)


def foot(m):
    x, y = FOOT
    m.add("hml", box(x, y, CLEAR), None, SHADE, rough=0.9)
    c = [(-x / 2, -y / 2), (x / 2, -y / 2), (x / 2, y / 2), (-x / 2, y / 2)]
    for i in range(4):
        stones(m, face(*c[i], *c[(i + 1) % 4], 0, CLEAR), 0.032, 0.05, PALES, 0.003)


def block(m, wide, deep, z0, z1, y=0.0, colours=PALES, top=1.0):
    """A wall of stones at every level."""
    m.add("ml", box(wide, deep, z1 - z0, top, bottom=True), at(0, y, z0), colours[0], rough=0.9)
    m.add("h", box(wide * 0.98, deep * 0.98, z1 - z0, top, bottom=True), at(0, y, z0), SHADE, rough=0.9)
    a, b = wide / 2, deep / 2
    c = [(-a, y - b), (a, y - b), (a, y + b), (-a, y + b)]
    for i in range(4):
        stones(m, face(*c[i], *c[(i + 1) % 4], z0, z1), 0.030, 0.044, colours, 0.0035)


def works():
    """The clock tower: slender, its great dial leant to the sky, and the crane of the builders still on it."""
    m = Model("landmark_works", 311)
    foot(m)
    block(m, 0.128, 0.118, CLEAR, 0.150)
    m.add("h", solid([(-0.020, 0), (0.020, 0), (0.020, 0.030), (0, 0.048), (-0.020, 0.030)], 0.02), at(0, -0.066, 0.078), INK, rough=0.7)
    gold(m, "hml", box(0.158, 0.146, 0.016, bottom=True), at(0, 0, 0.146))
    # The head of the tower: its front is the dial, sloped like a desk.
    low, high = (0.172, 0.142, 0.160), (0.112, 0.050, 0.286)
    shift = 0.034
    a, b, c, d = low[0] / 2, low[1] / 2, high[0] / 2, high[1] / 2
    verts = [(-a, -b, low[2]), (a, -b, low[2]), (a, b, low[2]), (-a, b, low[2]), (-c, shift - d, high[2]), (c, shift - d, high[2]), (c, shift + d, high[2]), (-c, shift + d, high[2])]
    faces = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
    m.add("hml", (verts, faces), None, SLATE, rough=0.8)
    rise, back = high[2] - low[2], shift - d + b
    tilt = math.degrees(math.atan2(back, rise))
    dial = at(0, -b + back * 0.47, low[2] + rise * 0.47, rx=90 - tilt)
    for level, n in (("m", 14), ("l", 8)):
        m.add(level, lathe([(0.076, -0.010), (0.076, 0.012), (0.064, 0.012)], n), dial, CREAM)
    gold(m, "h", lathe([(0.076, -0.010), (0.0765, 0.010), (0.072, 0.014), (0.065, 0.013), (0.063, 0.009)], 56, cap=False), dial)
    m.add("h", lathe([(0.064, 0.009), (0, 0.010)], 48), dial, CREAM, rough=0.5)
    for k in range(12):
        long = 0.014 if k % 3 == 0 else 0.007
        m.add("h", box(0.0075, long, 0.004), dial @ at(rz=30 * k) @ at(0, 0.053, 0.009), INK, rough=0.6)
    for turn, long, wide in ((58, 0.037, 0.016), (-58, 0.050, 0.012)):  # ten past ten
        m.add("h", box(wide, long, 0.005, 0.7), dial @ at(rz=turn) @ at(0, long / 2 - 0.004, 0.010), INK, rough=0.6)
    gold(m, "h", lathe([(0.009, 0.010), (0.009, 0.0165), (0, 0.018)], 16), dial)
    spire = [(0.060, 0.280), (0.034, 0.300), (0.014, 0.330), (0, 0.356)]
    for level, n in (("h", 32), ("m", 6), ("l", 4)):
        gold(m, level, lathe(spire, n, turn=TAU / 8), at(0, shift))
    # The crane: a post, an arm to the right and a block of stone on its rope.
    m.add("hml", spar((0.050, 0.030, 0.160), (0.066, 0.034, 0.276), 0.015, 0.015), None, OAK, rough=0.8)
    m.add("hml", spar((0.036, 0.034, 0.262), (0.156, 0.006, 0.292), 0.015, 0.017), None, OAK, rough=0.8)
    m.add("hml", limb([((0.150, 0.008, 0.290), 0.0045), ((0.150, 0.008, 0.222), 0.0045)], 3), None, OAKS, rough=0.8)
    m.add("hml", box(0.040, 0.034, 0.034, bottom=True), at(0.150, 0.008, 0.192, rz=16), CREAM, rough=0.9)
    return m


def fair():
    """The market hall: low and broad, under a striped roof with a golden ridge."""
    m = Model("landmark_fair", 313)
    foot(m)
    wide, deep = 0.236, 0.158
    m.add("ml", box(wide, deep, 0.062, bottom=True), at(0, 0, CLEAR), OAK, rough=0.8)
    m.add("h", box(wide * 0.97, deep * 0.96, 0.062, bottom=True), at(0, 0, CLEAR), INK, rough=0.8)
    for k in range(6):  # posts, and light between them
        x = (k / 5 - 0.5) * (wide - 0.012)
        for y in (-deep / 2, deep / 2):
            m.add("h", box(0.013, 0.010, 0.060), at(x, y, CLEAR), OAK, rough=0.8)
    for k in range(5):
        m.add("h", box(0.026, 0.006, 0.030), at((k / 5 - 0.4) * (wide - 0.012), -deep / 2, CLEAR + 0.008), LAMP, rough=0.5)
    a, b, z0, r, z1 = 0.158, 0.116, 0.112, 0.088, 0.206  # eaves, and half of the ridge
    verts = [(-a, -b, z0), (a, -b, z0), (a, b, z0), (-a, b, z0), (-r, 0, z1), (r, 0, z1)]
    sides = [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4), (3, 2, 1, 0)]
    m.add("ml", (verts, sides), None, CREAM, rough=0.8)
    m.add("h", ([(x * 0.985, y * 0.985, z - 0.002) for x, y, z in verts], sides), None, CREAM, rough=0.8)
    lerp = lambda p, q, t: tuple(u + (v - u) * t for u, v in zip(p, q))
    for (p, q, s, t), n in (((0, 1, 5, 4), 7), ((1, 2, 5, 5), 5), ((2, 3, 4, 5), 7), ((3, 0, 4, 4), 5)):
        for k in range(n):  # awnings: gold ochre and cream
            u0, u1 = k / n, (k + 1) / n
            quad = [lerp(verts[p], verts[q], u0), lerp(verts[p], verts[q], u1), lerp(verts[t], verts[s], u1), lerp(verts[t], verts[s], u0)]
            nx, ny, nz = [sum(v[i] for v in (verts[p], verts[q])) for i in range(3)]
            lift = (0.0025 * (nx > 0.1) - 0.0025 * (nx < -0.1), 0.0025 * (ny > 0.1) - 0.0025 * (ny < -0.1), 0.0035)
            quad = [tuple(c + d for c, d in zip(v, lift)) for v in quad]
            m.add("h", (quad, [(0, 1, 2, 3)]), None, CREAM if k % 2 else "#6a4526", rough=0.8)
    for (p, q) in ((0, 1), (1, 2), (2, 3), (3, 0)):
        gold(m, "h", spar(lerp(verts[p], verts[q], 0.0), lerp(verts[p], verts[q], 1.0), 0.010, 0.012))
    gold(m, "hml", spar((-r - 0.012, 0, z1 + 0.002), (r + 0.012, 0, z1 + 0.002), 0.024, 0.020))
    for s in (-1, 1):
        for level, n in (("h", 24), ("m", 6), ("l", 4)):
            gold(m, level, lathe([(0.008, 0), (0.019, 0.016), (0.008, 0.034), (0, 0.050)], n), at(s * (r + 0.002), 0, z1))
    for level, n in (("h", 32), ("m", 8), ("l", 5)):  # a lantern in the middle
        m.add(level, lathe([(0.034, 0), (0.034, 0.030)], n), at(0, 0, z1 - 0.012), LAMP if level == "h" else CREAM, rough=0.5)
        gold(m, level, lathe([(0.044, 0), (0.040, 0.012), (0.018, 0.036), (0, 0.062)], n), at(0, 0, z1 + 0.017))
    return m


def watch():
    """The citadel: a round tower with a wide crown of teeth, and the beacon that wakes the guard."""
    m = Model("landmark_watch", 317)
    foot(m)
    dark = ("#8c8577", "#7c7568", "#9a9384", "#6f695e")
    turn = TAU / 16
    body = [(0.092, CLEAR), (0.086, 0.118), (0.118, 0.142), (0.122, 0.190)]
    for level, n in (("m", 12), ("l", 8)):
        m.add(level, lathe([(0, CLEAR), *body, (0.094, 0.190), (0.094, 0.172), (0, 0.172)], n, turn=turn), None, dark[0], rough=0.9)
    m.add("h", lathe([(0, CLEAR), *[(r * 0.985, z) for r, z in body], (0.095, 0.189), (0.095, 0.172), (0, 0.172)], 48, turn=turn), None, SHADE, rough=0.9)
    side = lambda r0, z0, r1, z1: lambda u, v: ((r0 + (r1 - r0) * v) * math.cos(TAU * u), (r0 + (r1 - r0) * v) * math.sin(TAU * u), z0 + (z1 - z0) * v)
    stones(m, side(0.092, CLEAR, 0.086, 0.118), 0.028, 0.044, dark, 0.0035)
    stones(m, side(0.119, 0.146, 0.1215, 0.188), 0.040, 0.050, dark, 0.0035)
    for k in range(16):  # corbels under the crown
        a = TAU * k / 16
        m.add("h", hewn(m.rng, 0.014, 0.020, 0.030, 0.003, 0.001), at(0.101 * math.cos(a), 0.101 * math.sin(a), 0.128, rz=math.degrees(a) + 90, rx=0), PALE, rough=0.9)
    gold(m, "h", lathe([(0.1205, 0.140), (0.1235, 0.143), (0.1205, 0.148)], 48, cap=False))
    for k in range(8):
        a = TAU * (k + 0.5) / 8
        m.add("hml", box(0.050, 0.028, 0.036), at(0.107 * math.cos(a), 0.107 * math.sin(a), 0.190, rz=math.degrees(a) + 90), dark[2], rough=0.9)
    for k in range(20):
        a, r = TAU * k / 20 * 3.1, 0.085 * math.sqrt((k + 0.5) / 20)
        m.add("h", hewn(m.rng, 0.032, 0.026, 0.006, 0.002, 0.001), at(r * math.cos(a), r * math.sin(a), 0.172, rz=math.degrees(a)), m.one_of(dark), rough=0.9)
    bowl = [(0.016, 0.172), (0.016, 0.196), (0.050, 0.222), (0.052, 0.236)]
    for level, n in (("h", 32), ("m", 8), ("l", 6)):
        gold(m, level, lathe(bowl, n))
    tongue = lambda r, high: [(r * 0.9, 0), (r, high * 0.18), (r * 0.62, high * 0.55), (0, high)]
    for x, y, r, high, roll, colour in ((0.0, 0.010, 0.034, 0.110, 0, FIRE), (-0.026, -0.010, 0.024, 0.076, -16, LAMP), (0.026, -0.008, 0.022, 0.062, 18, LAMP), (0.002, -0.026, 0.020, 0.052, 0, LAMP)):
        for level, n in (("h", 20), ("m", 5), ("l", 4)):
            m.add(level, lathe(tongue(r, high), n), at(x, y, 0.228, ry=roll), colour, rough=0.5)
    return m


LANDMARKS = {"landmark_works": works, "landmark_fair": fair, "landmark_watch": watch}
