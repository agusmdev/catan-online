"""What a city opens at its foot: `works` a kiln, `fair` a stall, `watch` a guard tower. Nobody's colour.

On a phone each is six pixels wide and seen from above, so each has one shape and one colour of its own: a
round red dome, a wide striped awning, a dark roof that stands on its corner. There can be 72 of them on
the table: a triangle more is paid 72 times.
"""

import math

from kit import TAU, Model, at, box, hewn, lathe, solid, spar, stones, wall as face

EARTH, EARTHS, SHADE = "#a99a7e", ("#a99a7e", "#978869", "#b8aa8e"), "#4f4436"
BRICK, BRICKS, SOOT = "#b4472a", ("#b4472a", "#9c3a22", "#c65a36", "#a8502f"), "#241a18"
COBALT, CREAM = "#2c62ad", "#fbf3dc"
OAK, OAKS, GOLD, LAMP = "#6b4a28", "#4a3524", "#f4bb5e", "#f0a83c"
OCHRE = "#e0902a"
SLATE, SLATES = "#46505e", ("#46505e", "#3a434f", "#566272")
PALE = ("#cdbf9f", "#bdae8d", "#d9cdb0")


DEEP = 0.10  # the ground under it may slope, and on the coast it is the water


def yard(m, wide, deep, high=0.022):
    """The paved ground of a building on a block of stone that goes into the land, or stands in the sea."""
    m.add("hml", box(wide, deep, DEEP + high, 0.96), at(0, 0, -DEEP), EARTH, rough=0.9)
    for i in range(4):
        for j in range(4):
            x, y = ((i + 0.5) / 4 - 0.5) * wide * 0.94, ((j + 0.5) / 4 - 0.5) * deep * 0.94
            m.add("h", hewn(m.rng, wide * 0.215, deep * 0.215, 0.008, 0.002, 0.0015), at(x, y, high), m.one_of(EARTHS), rough=0.9)


def works():
    """A kiln of brick with its fire, and the tiles that came out of it."""
    m = Model("quarter_works", 431)
    yard(m, 0.196, 0.180)
    x, y = -0.016, 0.006
    body = [(0.078, 0.018), (0.080, 0.070), (0.062, 0.112), (0.030, 0.138), (0.028, 0.186)]
    m.add("m", lathe(body, 8, turn=TAU / 16), at(x, y), BRICK, rough=0.85)
    m.add("l", lathe([body[0], body[1], body[3], body[4]], 6, turn=TAU / 16), at(x, y), BRICK, rough=0.85)
    m.add("h", lathe([(r * 0.985, z) for r, z in body], 40), at(x, y), SHADE, rough=0.9)
    ring = lambda r0, z0, r1, z1: lambda u, v: (x + (r0 + (r1 - r0) * v) * math.cos(TAU * u), y + (r0 + (r1 - r0) * v) * math.sin(TAU * u), z0 + (z1 - z0) * v)
    for (r0, z0), (r1, z1) in zip(body, body[1:]):
        stones(m, ring(r0, z0, r1, z1), 0.018, 0.034, BRICKS, 0.003)
    m.add("h", lathe([(0.030, 0.1865), (0.018, 0.187), (0, 0.1868)], 24), at(x, y), SOOT, rough=0.9)
    arch = lambda r, z: [(-r, 0), (r, 0)] + [(r * math.cos(t * math.pi / 8), z + r * math.sin(t * math.pi / 8)) for t in range(9)]
    for shape, out, colour in ((arch(0.036, 0.030), 0.004, PALE[1]), (arch(0.025, 0.028), 0.007, LAMP)):  # the mouth
        m.add("h", solid(shape, 0.02), at(x, y - 0.074 - out, 0.020), colour, rough=0.6)
    for k, (dx, dy, high, turn) in enumerate(((0.074, -0.056, 0.044, 8), (0.076, 0.030, 0.062, -6))):
        m.add("hml", box(0.042, 0.050, high), at(dx, dy, 0.018, rz=turn), COBALT, rough=0.4)
        for row in range(1, round(high / 0.011)):  # the edges of the pile
            m.add("h", box(0.0445, 0.0525, 0.003), at(dx, dy, 0.018 + row * 0.011, rz=turn), CREAM, rough=0.4)
    return m


def fair():
    """A stall under a wide awning, with its goods before it."""
    m = Model("quarter_fair", 433)
    yard(m, 0.184, 0.170)
    m.add("ml", box(0.150, 0.088, 0.066), at(0, 0.016, 0.016), OAK, rough=0.8)
    m.add("h", box(0.146, 0.084, 0.066), at(0, 0.016, 0.016), OAKS, rough=0.8)
    for k in range(7):
        m.add("h", hewn(m.rng, 0.020, 0.006, 0.062, 0.002, 0.001), at(-0.064 + 0.0213 * k, -0.028, 0.050), OAK, rough=0.8)
    for k in range(5):  # what lies on the counter
        m.add("h", box(0.022, 0.006, 0.020), at(-0.052 + 0.026 * k, -0.031, 0.058), (LAMP, OCHRE, COBALT, LAMP, BRICK)[k], rough=0.5)
    # Two slopes: the wide one towards the player.
    a, front, back, eaves, ridge, top = 0.100, -0.092, 0.080, 0.092, 0.022, 0.152
    verts = [(-a, front, eaves), (a, front, eaves), (a, ridge, top), (-a, ridge, top), (a, back, eaves), (-a, back, eaves)]
    faces = [(0, 1, 2, 3), (3, 2, 4, 5), (1, 4, 2), (5, 0, 3)]
    m.add("ml", (verts, faces), None, CREAM, rough=0.8)
    m.add("h", ([(x * 0.99, y * 0.99, z - 0.002) for x, y, z in verts], faces), None, CREAM, rough=0.8)
    stripes = 7
    for k in range(stripes):
        x0, x1 = -a + 2 * a * k / stripes, -a + 2 * a * (k + 1) / stripes
        colour = CREAM if k % 2 else OCHRE
        for (y0, z0), (y1, z1) in (((front, eaves), (ridge, top)), ((ridge, top), (back, eaves))):
            m.add("h", ([(x0, y0, z0 + 0.003), (x1, y0, z0 + 0.003), (x1, y1, z1 + 0.003), (x0, y1, z1 + 0.003)], [(0, 1, 2, 3)]), None, colour, rough=0.8)
    m.add("ml", ([(-a, front, eaves - 0.020), (a, front, eaves - 0.020), (a, front, eaves), (-a, front, eaves)], [(0, 1, 2, 3)]), None, OCHRE, rough=0.8)
    for k in range(stripes):  # the hem
        x = -a + 2 * a * (k + 0.5) / stripes
        m.add("h", solid([(-0.013, -0.012), (0, -0.020), (0.013, -0.012), (0.013, 0), (-0.013, 0)], 0.005), at(x, front - 0.001, eaves), CREAM if k % 2 else OCHRE, rough=0.8)
    m.add("hml", spar((-a - 0.004, ridge, top + 0.002), (a + 0.004, ridge, top + 0.002), 0.012, 0.012), None, GOLD, metal=1.0, rough=0.3)
    for level, n in (("h", 20), ("m", 5)):
        m.add(level, lathe([(0.004, 0), (0.017, 0.016), (0, 0.040)], n), at(0, ridge, top), GOLD, metal=1.0, rough=0.3)
    return m


def watch():
    """A slim tower with a lit room under a steep roof, which stands on its corner."""
    m = Model("quarter_watch", 439)
    yard(m, 0.150, 0.150)
    low, high = 0.090, 0.122
    m.add("ml", box(low, low, high, 0.90), at(0, 0, 0.018), PALE[0], rough=0.9)
    m.add("h", box(low * 0.98, low * 0.98, high, 0.90), at(0, 0, 0.018), SHADE, rough=0.9)
    a, b = low / 2, low * 0.45
    c, d = [(-a, -a), (a, -a), (a, a), (-a, a)], [(-b, -b), (b, -b), (b, b), (-b, b)]
    for i in range(4):
        j = (i + 1) % 4
        side = lambda u, v, i=i, j=j: tuple((c[i][k] + (c[j][k] - c[i][k]) * u) * (1 - v) + (d[i][k] + (d[j][k] - d[i][k]) * u) * v for k in (0, 1)) + (0.018 + high * v,)
        stones(m, side, 0.022, 0.034, PALE, 0.003)
    door = [(-0.013, 0), (0.013, 0), (0.013, 0.026), (0, 0.040), (-0.013, 0.026)]
    m.add("h", solid(door, 0.02), at(0, -0.050, 0.020), SOOT, rough=0.7)
    m.add("ml", box(0.112, 0.112, 0.042, bottom=True), at(0, 0, 0.138), OAK, rough=0.8)
    m.add("h", box(0.108, 0.108, 0.042, bottom=True), at(0, 0, 0.138), OAKS, rough=0.8)
    for turn in range(4):  # the room of the guard, light between its posts
        place = at(rz=90 * turn)
        for x in (-0.050, 0, 0.050):
            m.add("h", box(0.013, 0.010, 0.042), place @ at(x, -0.0545, 0.138), OAK, rough=0.8)
        for x in (-0.025, 0.025):
            m.add("h", box(0.032, 0.006, 0.024), place @ at(x, -0.0545, 0.150), LAMP, rough=0.5)
    roof = [(0.108, 0.176), (0.012, 0.258)]
    m.add("ml", lathe([(0.108, 0.174), (0, 0.268)], 4), None, SLATE, rough=0.8)
    m.add("h", lathe([(0.106, 0.174), (0, 0.266)], 4), None, SHADE, rough=0.8)
    for i in range(4):
        p, q = [(math.cos(TAU * k / 4), math.sin(TAU * k / 4)) for k in (i, i + 1)]
        side = lambda u, v, p=p, q=q: tuple((p[k] + (q[k] - p[k]) * u) * (roof[0][0] + (roof[1][0] - roof[0][0]) * v) for k in (0, 1)) + (roof[0][1] + (roof[1][1] - roof[0][1]) * v,)
        stones(m, side, 0.017, 0.022, SLATES, 0.003)
    m.add("h", lathe([(0.007, 0), (0.009, 0.008), (0, 0.020)], 12), at(0, 0, 0.254), GOLD, metal=1.0, rough=0.3)
    return m


QUARTERS = {"quarter_works": works, "quarter_fair": fair, "quarter_watch": watch}
