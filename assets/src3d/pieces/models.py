"""The four pieces: road, settlement, city and robber. Measures: docs/ART3D.md."""
import math

from mathutils import Matrix, Vector

from kit import TAU, Model, at, ball, box, chip, hewn, lathe, limb, shingles, sheet, slab, solid, stones, wall

WHITES = ("#ffffff", "#ededed", "#e2e2e2", "#f7f7f7", "#d4d4d4")  # the player's paint, more and less worn
PLAIN = lambda p: (0.0, 1.0)  # far from every mark: only the colour
IRON, LAMP, INK = "#2b2a2e", "#f0a83c", "#1d1512"
CLOAK, CLOAK_LIT, SCARF, SACK, HOLLOW = "#2b2433", "#3d3348", "#7d211b", "#826238", "#0d0a10"


# --- road, settlement and city: wholly in the colour of their player ---
#
# White in the file, so all their life is relief and shade: planks, shingles, courses of stone, a dark
# door. They are signs first: large, simple, and each with an outline of its own. `m.solid` adds one of
# the blocks that the outline goes around (kit.py), so the outline always fits the model.

WALLS = ("#e6e6e6", "#ececec", "#dedede", "#f0f0f0", "#dadada")  # a little darker than what the light falls on
JOINT, DOOR, FRAME = "#a2a2a2", "#3c3c3c", "#ffffff"
PAINTED = 0.75  # rough: painted wood. Above it, painted stone: see carve.py


def coursed(m, face, course, long, skip=None):
    """A wall of painted stones, carved only."""
    stones(m, face, course, long, WALLS, 0.0035, vary=0.06, skip=skip, player=True)


def block(m, x, y, z, where, top=1.0):
    """A plain block at all levels, in the colour of the player and without a mark."""
    m.add("hml", box(x, y, z, top), where, WALLS[0], rough=0.9, player=True, mark=PLAIN)


HALF, WIDE, HIGH = 0.415, 0.150, 0.088  # it ends under the houses, and short of the other roads of its corner


def road():
    """A stout deck of planks. The marks of the player lie along its middle."""
    m = Model("road", 11)
    a, b, slope = HALF, WIDE / 2, 0.012
    verts = [(sx * a, sy * b, 0) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    verts += [(sx * (a - slope), sy * (b - slope), HIGH) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    sides = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    m.add("ml", (verts, sides), colour=WALLS[0], player=True, mark=PLAIN)
    m.add("ml", (verts, [(4, 5, 6, 7)]), colour="#ffffff", player=True, mark=lambda p: (p.x, p.y))
    m.add("h", ([(x * 0.99, y * 0.95, z * 0.94) for x, y, z in verts], [*sides, (4, 5, 6, 7)]), colour=JOINT, player=True)
    x = -a + slope
    while x < a - slope - 0.01:
        size = m.rng.uniform(0.052, 0.074)
        if a - slope - x - size < 0.045:
            size = a - slope - x
        where = at(x + size / 2, 0, HIGH - 0.004, ry=m.rng.uniform(-0.8, 0.8), rx=m.rng.uniform(-0.6, 0.6))
        m.add("h", hewn(m.rng, size * 0.93, 2 * (b - slope) + 0.004, 0.012, 0.003, 0.001), where, m.one_of(WHITES), 0.03, PAINTED, player=True)
        for side in (-1, 1):
            m.add("h", ball(0.005, 0.005, 0.003, 8, 4), where @ at(0, side * (b - 0.026), 0.006), JOINT, player=True)
        x += size
    for side in (-1, 1):  # the beam that carries them
        m.add("h", hewn(m.rng, 2 * a - 0.01, 0.012, HIGH * 0.62, 0.003, 0.001), at(0, side * (b - 0.006), HIGH * 0.36), WALLS[1], 0.05, PAINTED, player=True)
    m.solid([(-a, 0), (a, 0), (a - slope, HIGH), (-a + slope, HIGH)], -b, b)
    return m


def pitched(m, half, eave, ridge, y0, y1, rows, thick):
    """A steep roof whose ridge runs away from the player, with the marks on both slopes."""
    long, tall = y1 - y0, math.hypot(half, ridge - eave)
    for side in (-1, 1):
        def f(u, v, side=side):
            along = u if side > 0 else 1 - u
            return (side * half * (1 - v), y0 + long * along, eave + (ridge - eave) * v)
        puv = lambda u, v: ((u - 0.5) * long, (v - 0.46) * tall)
        table = {tuple(round(c, 5) for c in f(i, j)): puv(i, j) for i in (0, 1) for j in (0, 1)}
        look = lambda p, dz: table.get((round(p.x, 5), round(p.y, 5), round(p.z + dz, 5)))
        pick = lambda p, look=look: look(p, 0) or look(p, thick) or (0.0, 1.0)
        m.add("ml", slab(f, 1, 1, thick, under=False), colour="#ffffff", player=True, mark=pick)
        m.add("h", slab(f, 6, 6, thick), colour=JOINT, player=True)
        shingles(m, f, rows, 0.046, puv, colours=WHITES, vary=0.04)
    m.add("h", chip(0.030, long * 1.01, 0.018, 0.005), at(0, (y0 + y1) / 2, ridge - 0.002), FRAME, rough=PAINTED, player=True)


def settlement():
    """A house as a child draws it: its gable looks at the player."""
    m = Model("settlement", 23)
    a, b, wall_top, gable = 0.158, 0.145, 0.205, 0.372
    front = [(-a, 0), (a, 0), (a, wall_top), (0, gable), (-a, wall_top)]
    m.add("ml", moved_y(solid(front, 2 * b), -b), colour=WALLS[0], rough=0.9, player=True, mark=PLAIN)
    m.add("h", moved_y(solid([(x * 0.985, z) for x, z in front], 2 * b * 0.985), -b * 0.985), colour=JOINT, rough=0.9, player=True)
    hole = lambda u, v: abs(u - 0.5) < 0.17 and v < 0.62
    coursed(m, wall(-a, -b, a, -b, 0, wall_top), 0.041, 0.062, skip=hole)
    coursed(m, wall(a, -b, a, b, 0, wall_top), 0.041, 0.062)
    coursed(m, wall(-a, b, -a, -b, 0, wall_top), 0.041, 0.062)
    for x0, x1, z in ((-0.115, 0.115, 0.222), (-0.080, 0.080, 0.262), (-0.040, 0.040, 0.302)):  # boards of the gable
        m.add("h", hewn(m.rng, x1 - x0, 0.010, 0.036, 0.003, 0.001), at((x0 + x1) / 2, -b, z), m.one_of(WALLS), 0.04, PAINTED, player=True)
    # The door in its frame, and a window on each side of it.
    m.add("h", box(0.104, 0.012, 0.140), at(0, -b), FRAME, rough=PAINTED, player=True)
    m.add("h", box(0.076, 0.016, 0.124), at(0, -b), DOOR, rough=PAINTED, player=True)
    m.add("h", box(0.034, 0.012, 0.040), at(0, -b, 0.238), DOOR, rough=PAINTED, player=True)
    pitched(m, 0.192, 0.172, 0.402, -0.168, 0.160, 5, 0.030)
    m.solid(front, -b, b)
    m.solid([(-0.192, 0.142), (0.192, 0.142), (0.192, 0.172), (0, 0.402), (-0.192, 0.172)], -0.168, 0.160)
    return m


def moved_y(shape, dy):
    verts, faces = shape
    return [(x, y + dy, z) for x, y, z in verts], faces


def battlement(m, x, y, wide, deep, high, teeth, tooth, rise):
    """A square tower: a wall, a wider crown, and teeth that show against everything behind them."""
    crown, out = 0.052, 0.010
    block(m, wide, deep, high, at(x, y))
    m.solid([(x - wide / 2, 0), (x + wide / 2, 0), (x + wide / 2, high), (x - wide / 2, high)], y - deep / 2, y + deep / 2)
    w, d = wide + 2 * out, deep + 2 * out
    m.add("hml", box(w, d, crown, 1.0, bottom=True), at(x, y, high - crown), "#ffffff", rough=PAINTED, player=True, mark=PLAIN)
    m.solid([(x - w / 2, high - crown), (x + w / 2, high - crown), (x + w / 2, high), (x - w / 2, high)], y - d / 2, y + d / 2)
    c = [(x - wide / 2, y - deep / 2), (x + wide / 2, y - deep / 2), (x + wide / 2, y + deep / 2), (x - wide / 2, y + deep / 2)]
    for i in (0, 1, 3):
        coursed(m, wall(*c[i], *c[(i + 1) % 4], 0, high - crown), 0.046, 0.064)
    for j in (-1, 1):
        for k in range(teeth):
            tx, ty = x + (k / (teeth - 1) - 0.5) * (w - tooth), y + j * (d - 0.046) / 2
            m.add("hml", box(tooth, 0.046, rise), at(tx, ty, high), "#ffffff", rough=PAINTED, player=True, mark=PLAIN)
            m.solid([(tx - tooth / 2, high), (tx + tooth / 2, high), (tx + tooth / 2, high + rise), (tx - tooth / 2, high + rise)], ty - 0.023, ty + 0.023)


def city():
    """A castle: a keep with its gate, and a lower tower on each side. No roof, so it is never a house.
    The high part stands in front: behind it, seen from the chair, lies the number of the next land."""
    m = Model("city", 37)
    keep = (0.0, -0.055, 0.212, 0.170, 0.470)
    for side in (-1, 1):
        battlement(m, side * 0.172, -0.010, 0.136, 0.176, 0.325, 2, 0.056, 0.050)
    battlement(m, *keep, 3, 0.052, 0.056)
    x, y, wide, deep, high = keep
    front = y - deep / 2
    arch = lambda r, z: [(-r, 0), (r, 0)] + [(r * math.cos(t * math.pi / 8), z + r * math.sin(t * math.pi / 8)) for t in range(0, 9)]
    m.add("h", solid(arch(0.066, 0.110), 0.02), at(0, front - 0.007), FRAME, rough=PAINTED, player=True)
    m.add("h", solid(arch(0.048, 0.108), 0.02), at(0, front - 0.009), DOOR, rough=PAINTED, player=True)
    # The shield over the gate has the mark of the player.
    plate = [(-0.062, -0.052), (0.062, -0.052), (0.062, 0.052), (-0.062, 0.052)]
    m.add("ml", moved_y(solid(plate, 0.008), -0.008), at(0, front, 0.300), "#ffffff", rough=PAINTED, player=True, mark=lambda p: (p.x, p.z))
    m.add("h", box(0.124, 0.008, 0.104), at(0, front - 0.004, 0.248), "#ffffff", rough=PAINTED, player=True)
    for side in (-1, 1):
        m.add("h", box(0.026, 0.012, 0.070), at(side * 0.172, -0.010 - 0.088, 0.130), DOOR, rough=PAINTED, player=True)
    return m


# --- robber ---

def robber():
    """Bent under a sack, a lantern held out. No face: two glints in the dark of the hood."""
    m = Model("robber", 53)
    m.place = at(0, -0.002, 0, rz=10) @ Matrix.Diagonal((0.95, 0.95, 1, 1))
    lean = lambda z: 0.006 - 0.040 * (z / 0.40) ** 1.6  # bent to the front

    def pleat(angle, z):
        """Heavy folds: round ridges, sharp valleys, turning a little as they fall."""
        a = 4.0 * angle + 2.6 * z + 0.5 * math.sin(2 * angle)
        b = 2.5 * angle - 3 * z + 1.1
        return 0.66 * (abs(math.cos(a)) - 0.62) + 0.34 * (abs(math.cos(b * 2)) - 0.6)

    def cloak(u, v):
        angle = TAU * u - math.pi / 2
        z = 0.370 * v
        r = 0.066 + 0.060 * (1 - v) ** 1.5
        r *= 1 + (1 - v) ** 0.7 * 0.30 * pleat(angle, z)
        spill = 0.010 * max(0.0, 1 - v / 0.05)  # the hem lies on the ground
        return ((r + spill) * math.cos(angle), (r + spill) * math.sin(angle) + lean(z), z)

    m.add("m", sheet(cloak, 32, 6, closed=True), colour=CLOAK, rough=0.95)
    m.add("l", sheet(cloak, 16, 3, closed=True), colour=CLOAK, rough=0.95)
    m.add("h", sheet(cloak, 256, 70, closed=True), colour=CLOAK, rough=0.95)
    push = lambda f, d: lambda u, v: tuple(Vector(f(u, v)) + d * Vector((math.cos(TAU * u - math.pi / 2), math.sin(TAU * u - math.pi / 2), 0)))
    m.add("h", sheet(push(lambda u, v: cloak(u, 0.03 + 0.030 * v), 0.0018), 256, 3, closed=True), colour="#6a5638", rough=0.9)  # a worn braid
    # The mantle over the shoulders, torn at its hem.
    def mantle(u, v):
        angle = TAU * u - math.pi / 2
        tear = 0.5 + 0.3 * math.sin(7 * angle + 1) + 0.2 * math.sin(13 * angle)
        z = 0.250 + 0.125 * v - (1 - v) ** 2 * 0.040 * tear
        r = 0.104 * (1 - v) ** 0.75 + 0.052 * v**0.6
        r *= 1 + 0.16 * (1 - v) * pleat(angle + 0.4, 0.3)
        return (r * math.cos(angle) * 1.04, r * math.sin(angle) * 0.94 + lean(z), z)
    m.add("m", sheet(mantle, 20, 3, closed=True), colour=CLOAK_LIT, rough=0.95)
    m.add("l", sheet(mantle, 9, 2, closed=True), colour=CLOAK_LIT, rough=0.95)
    m.add("h", sheet(mantle, 200, 36, closed=True), colour=CLOAK_LIT, rough=0.95)
    neck = at(0, lean(0.37) - 0.004, 0)
    m.add("ml", lathe([(0.066, 0.352), (0.070, 0.370), (0.056, 0.388)], 9, cap=False), neck, SCARF)
    m.add("h", lathe([(0.062, 0.348), (0.071, 0.357), (0.066, 0.366), (0.072, 0.374), (0.066, 0.385), (0.055, 0.391)], 48, cap=False), neck, SCARF, rough=0.95)

    m.add("hml", lathe([(0.066, 0.366), (0.060, 0.400), (0, 0.404)], 9), neck, HOLLOW, rough=1)

    head = at(0, -0.034, 0.457, rx=-9)
    brow = 0.60
    def hood(u, v):
        """u from the left edge of the opening round the back to the right edge, v from the neck to the tip."""
        open_ = 0.80 * math.sqrt(1 - (v / brow) ** 2.2) if v < brow else 0.0
        angle = -math.pi / 2 + open_ + (TAU - 2 * open_) * u
        t = max(0.0, (v - 0.34) / 0.66)
        r = 0.080 * (1 - t**2.1) * (0.92 + 0.08 * min(1, v / 0.3))
        r *= 1 + 0.045 * math.sin(3 * angle + 5 * v) * (1 - t) + 0.02 * math.sin(7 * angle) * (1 - v)
        front = max(0.0, -math.sin(angle)) ** 2 * 0.030 * math.exp(-(((v - brow) / 0.24) ** 2))  # a deep brim
        z = -0.072 + 0.236 * v - 0.012 * t**3
        return (r * math.cos(angle) + 0.018 * t**3, (r + front) * math.sin(angle) * 1.06 + 0.052 * t**2.4, z)
    m.add("m", sheet(hood, 16, 8), head, CLOAK, rough=0.95)
    m.add("l", sheet(hood, 8, 5), head, CLOAK, rough=0.95)
    m.add("h", sheet(hood, 140, 80), head, CLOAK, rough=0.95)
    inner = lambda u, v: tuple(Vector((0, 0.002, -0.004)) + Vector(hood(1 - u, v * 0.86)) * 0.93)
    m.add("m", sheet(inner, 8, 4), head, HOLLOW, rough=1)
    m.add("l", sheet(inner, 8, 5), head, HOLLOW, rough=1)
    m.add("h", sheet(inner, 60, 30), head, HOLLOW, rough=1)
    lip = lambda u, v: tuple(Vector(hood(u, v)) + Vector((0, -0.002, 0)))
    rim = [(0, k / 14 * brow) for k in range(15)] + [(1, k / 14 * brow) for k in range(13, -1, -1)]
    m.add("h", limb([(lip(u, v), 0.0048) for u, v in rim], 10), head, CLOAK_LIT, rough=0.95)
    m.add("m", limb([(lip(u, v), 0.0056) for u, v in ((0, 0), (0, 0.3), (0, 0.52), (0, 0.6), (1, 0.52), (1, 0.3), (1, 0))], 4), head, CLOAK_LIT)
    # What is inside: the shape of a face, too dark to read, and two glints.
    m.add("ml", ball(0.066, 0.050, 0.078, 8, 4), head @ at(0, 0.012, -0.010), HOLLOW, rough=1)
    m.add("h", ball(0.066, 0.050, 0.078, 40, 24), head @ at(0, 0.012, -0.010), HOLLOW, rough=1)
    for sx in (-1, 1):
        glint = head @ at(sx * 0.0195, -0.0400, -0.012, ry=sx * 16)
        m.add("ml", ball(0.0085, 0.004, 0.0042, 5, 2), glint, "#e8b04a")
        m.add("h", ball(0.0080, 0.004, 0.0040, 16, 8), glint, "#f0b850", rough=0.3)

    # The arm comes out of the cloak and holds the lantern away from the body.
    arm = [((-0.062, -0.012, 0.318), 0.030), ((-0.098, -0.046, 0.292), 0.027), ((-0.088, -0.086, 0.306), 0.031)]
    m.add("m", limb(arm, 7), colour=CLOAK_LIT)
    m.add("l", limb(arm, 4), colour=CLOAK_LIT)
    m.add("h", limb([arm[0], ((-0.086, -0.028, 0.300), 0.029), arm[1], ((-0.096, -0.068, 0.297), 0.027), arm[2]], 28), colour=CLOAK_LIT, rough=0.95)
    m.add("m", ball(0.0135, 0.015, 0.014, 6, 4), at(-0.086, -0.096, 0.302), "#4a3524")
    m.add("h", ball(0.0135, 0.015, 0.014, 20, 12), at(-0.086, -0.096, 0.302), "#4a3524")  # a leather glove
    lamp = at(-0.085, -0.098, 0.172)
    glass = LAMP
    m.add("ml", lathe([(0.026, 0), (0.024, 0.011), (0.022, 0.012), (0.022, 0.066), (0.029, 0.070), (0.007, 0.094)], 6), lamp, glass)
    m.add("h", lathe([(0.026, 0), (0.026, 0.010), (0.019, 0.011)], 6), lamp, IRON, metal=0.6, rough=0.5)
    m.add("h", lathe([(0.0205, 0.010), (0.0205, 0.068)], 6), lamp, glass, rough=0.3)
    m.add("h", lathe([(0.029, 0.066), (0.029, 0.071), (0.007, 0.093), (0, 0.096)], 6), lamp, IRON, metal=0.6, rough=0.5)
    for k in range(6):
        m.add("h", chip(0.0045, 0.0045, 0.058, 0.001), lamp @ at(0.0215 * math.cos(TAU * k / 6), 0.0215 * math.sin(TAU * k / 6), 0.039), IRON, metal=0.6, rough=0.5)
    m.add("hm", limb([((0, 0, 0.090), 0.003), ((0, 0.002, 0.124), 0.003)], 4), lamp, IRON)

    # The sack on the back, tied with a rope.
    sack = at(0.074, 0.040, 0.298, ry=12, rx=-6, s=0.88)
    def bag(n, k, bumps=0.0):
        verts, faces = ball(0.064, 0.056, 0.084, n, k)
        out = []
        for x, y, z in verts:
            tie = 1.12 - 2.4 * max(0, z) + 5.5 * max(0, z - 0.066)
            lump = 1 + bumps * (math.sin(x * 95 + z * 40) * math.sin(y * 80 + 1) + 0.6 * math.sin(6 * math.atan2(y, x)) * max(0, z) / 0.08)
            out.append((x * tie * lump, y * tie * lump, z))
        return out, faces
    m.add("m", bag(10, 6), sack, SACK)
    m.add("l", bag(6, 4), sack, SACK)
    m.add("h", bag(64, 40, 0.07), sack, SACK, rough=1)
    m.add("h", chip(0.030, 0.008, 0.030, 0.002), sack @ at(0.036, -0.046, -0.012, rz=36, ry=12), "#6b4a28", 0.1)
    # The joke, only for who looks closely: a mouse has found the hole beside the patch.
    mouse = sack @ at(0.046, -0.034, 0.026, rz=50)
    m.add("m", ball(0.0085, 0.013, 0.0085, 5, 3), mouse, "#8a7a6c")
    m.add("h", ball(0.0085, 0.013, 0.0085, 18, 12), mouse, "#8a7a6c")
    for sx in (-1, 1):
        m.add("h", ball(0.0048, 0.002, 0.0048, 12, 8), mouse @ at(sx * 0.0065, -0.002, 0.0075), "#a88f80")
        m.add("h", ball(0.0014, 0.0014, 0.0014, 8, 6), mouse @ at(sx * 0.004, -0.0095, 0.003), INK)
    m.add("h", ball(0.0018, 0.0018, 0.0018, 8, 6), mouse @ at(0, -0.013, 0), "#c98a80")
    return m


PIECES = {"road": road, "settlement": settlement, "city": city, "robber": robber}
