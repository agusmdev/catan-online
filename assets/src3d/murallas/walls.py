"""What happens to a city: `wall` goes around the city of the family `pieces`, `ruin` stands in its place."""

import math

from kit import TAU, Model, at, box, hewn, lathe, solid, spar, stones, wall as face
from models import JOINT, PAINTED, PLAIN, WALLS

STONE = ("#b9ae98", "#a89d88", "#c6bca6", "#988d7a")
MORTAR, CAP, DARK = "#5c5247", "#d2c8b1", "#1c1614"

# The ring stays inside the free circle of a corner as far as it can: most land rises only from 0.28 on.
OUT, THICK, HIGH = 0.284, 0.027, 0.128
FLATS = 12  # one flat for each of the six ways a road can come, and one for each tower between them


def spoke(degrees, r):
    return r * math.cos(math.radians(degrees)), r * math.sin(math.radians(degrees))


def wall():
    """Twelve flats: six gates, where roads come in, and six towers between them."""
    m = Model("wall", 211)
    half = 180 / FLATS
    corners = lambda r: [spoke(half + 2 * half * k, r / math.cos(math.radians(half))) for k in range(FLATS)]
    outer, inner = corners(OUT - 0.012), corners(OUT - 0.012 - THICK)
    for levels in ("m", "l"):
        for k in range(FLATS):
            j = (k + 1) % FLATS
            (ax, ay), (bx, by), (cx, cy), (dx, dy) = outer[k], outer[j], inner[j], inner[k]
            top = HIGH if levels == "m" else HIGH + 0.012
            verts = [(ax, ay, 0), (bx, by, 0), (cx, cy, 0), (dx, dy, 0), (ax, ay, top), (bx, by, top), (cx, cy, top), (dx, dy, top)]
            m.add(levels, (verts, [(0, 1, 5, 4), (2, 3, 7, 6), (4, 5, 6, 7)]), colour=STONE[0], rough=0.9)
    for k in range(FLATS):
        j = (k + 1) % FLATS
        (ax, ay), (bx, by), (cx, cy), (dx, dy) = outer[k], outer[j], inner[j], inner[k]
        verts = [(ax, ay, 0), (bx, by, 0), (cx, cy, 0), (dx, dy, 0), (ax, ay, HIGH), (bx, by, HIGH), (cx, cy, HIGH), (dx, dy, HIGH)]
        m.add("h", (verts, [(0, 1, 5, 4), (2, 3, 7, 6), (4, 5, 6, 7)]), colour=MORTAR, rough=0.9)
        stones(m, face(ax, ay, bx, by, 0, HIGH), 0.034, 0.048, STONE, 0.004)
        stones(m, face(cx, cy, dx, dy, 0, HIGH), 0.034, 0.048, STONE, 0.004)
        angle = 2 * half * (k + 1)
        x, y = spoke(angle, OUT - 0.012 - THICK / 2)
        for t in (-0.052, -0.018, 0.018, 0.052):  # the walk behind the teeth
            m.add("h", hewn(m.rng, 0.032, THICK * 0.96, 0.006, 0.002, 0.001), at(x, y, HIGH, rz=angle + 90) @ at(t, 0, 0.001), m.one_of(STONE), rough=0.9)
        if k % 2 == 0:  # a gate: an arch of pale stone around the dark
            x, y = spoke(angle, OUT - 0.012)
            arch = lambda r, z: [(-r, 0), (r, 0)] + [(r * math.cos(t * math.pi / 8), z + r * math.sin(t * math.pi / 8)) for t in range(9)]
            for shape, out, colour in ((arch(0.050, 0.055), 0.006, CAP), (arch(0.036, 0.053), 0.008, DARK)):
                m.add("h", solid(shape, 0.02), at(x, y, 0, rz=angle + 90) @ at(0, -out, 0), colour, rough=0.9)
            for t in (-0.038, 0.038):
                tooth = at(*spoke(angle, OUT - 0.012 - 0.008), HIGH, rz=angle + 90) @ at(t, 0, 0)
                m.add("hm", box(0.044, 0.017, 0.028), tooth, CAP, rough=0.9)
    for k in range(6):
        x, y = spoke(60 * k, OUT - 0.020)
        body = [(0.040, 0), (0.037, 0.138), (0.049, 0.150), (0.049, 0.180)]
        m.add("m", lathe([(0.041, 0), (0.040, 0.142), (0.050, 0.180)], 6, turn=0.3 + k), at(x, y), STONE[0], rough=0.9)
        m.add("l", lathe([(0.042, 0), (0.042, 0.176)], 5, turn=0.3 + k), at(x, y), STONE[0], rough=0.9)
        m.add("h", lathe([(r * 0.985, z) for r, z in body], 7, turn=0.3 + k), at(x, y), MORTAR, rough=0.9)
        m.add("h", lathe([(0.0495, 0.151), (0.0495, 0.1805), (0.036, 0.1805), (0.036, 0.170), (0, 0.170)], 7, turn=0.3 + k), at(x, y), CAP, rough=0.9)
        ring = [(x + 0.0385 * math.cos(0.3 + k + TAU * i / 7), y + 0.0385 * math.sin(0.3 + k + TAU * i / 7)) for i in range(7)]
        for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
            stones(m, face(ax, ay, bx, by, 0, 0.138), 0.034, 0.036, STONE, 0.0035)
    return m


# --- the ruin

SOOT, CHAR, ASH = "#6b6b6b", "#262626", "#9a9a9a"


def broken(m, place, points, deep, dark=True):
    """An upright wall with a broken top: points (x, z) of the break from left to right. Its face looks to the front."""
    (x0, _), (x1, _) = points[0], points[-1]
    front = [(x0, 0), (x1, 0), *points[::-1]]
    m.add("ml", solid(front, deep), place, WALLS[0], rough=0.9, player=True, mark=PLAIN)
    m.add("h", solid([(x, z * 0.985) for x, z in front], deep), place, JOINT, rough=0.9, player=True)

    def height(x):
        for (ax, az), (bx, bz) in zip(points, points[1:]):
            if ax <= x <= bx:
                return az + (bz - az) * (x - ax) / max(1e-6, bx - ax)
        return 0.0

    rows = int(max(z for _, z in points) / 0.040) + 1
    for y, turn in ((0.0, 0), (deep, 180)):
        for row in range(rows):
            x = x0 - (0.03 if row % 2 else 0)
            while x < x1:
                wide = m.rng.uniform(0.044, 0.066)
                a, b, z = max(x, x0), min(x + wide, x1), 0.040 * row
                high = min(0.040, min(height(a), height(b), height((a + b) / 2)) - z)
                if b - a > 0.012 and high > 0.008:
                    burnt = z + 0.055 > height((a + b) / 2)
                    m.add("h", hewn(m.rng, (b - a) * 0.93, 0.008, high * 0.92, 0.0028, 0.0017), place @ at((a + b) / 2, y, z + high / 2, rz=turn), SOOT if burnt and dark else m.one_of(WALLS), 0.06, 0.9, player=True)
                x += wide
    for (ax, az), (bx, bz) in zip(points, points[1:]):  # the torn top, black with soot
        m.add("h", hewn(m.rng, math.hypot(bx - ax, bz - az) * 0.96, deep * 0.94, 0.010, 0.003, 0.002), place @ at((ax + bx) / 2, deep / 2, (az + bz) / 2 - 0.002, ry=-math.degrees(math.atan2(bz - az, bx - ax))), CHAR, rough=0.9, player=True)


def outline(m, points, near, far):
    """The blocks of a broken wall that looks to the front: one for each piece of its top."""
    for (ax, az), (bx, bz) in zip(points, points[1:]):
        m.solid([(ax, 0), (bx, 0), (bx, bz), (ax, az)], near, far)


SEAT = 0.150  # the floor in the middle where a landmark may stand


def ruin():
    """The city after the sack. Of its left tower a hollow fang still stands, the keep is a low floor with
    half a gate, and the right tower is a heap with the fallen shield of the player on it."""
    m = Model("ruin", 223)
    # The left tower: four thin walls around the dark.
    x0, x1, y0, y1, t = -0.250, -0.106, -0.098, 0.088, 0.030
    front = [(x0, 0.245), (-0.222, 0.315), (-0.200, 0.262), (-0.172, 0.248), (-0.158, 0.186), (-0.128, 0.176), (x1, 0.150)]
    back = [(x0, 0.300), (-0.212, 0.352), (-0.186, 0.272), (-0.150, 0.232), (x1, 0.168)]
    broken(m, at(0, y0), front, t)
    broken(m, at(0, y1 - t), back, t)
    side = [(-y1 + 0.004, 0.300), (-0.030, 0.352), (0.010, 0.276), (0.050, 0.292), (-y0 - 0.004, 0.248)]
    broken(m, at(x0 + 0.002, 0, 0, rz=-90), side, t - 0.004)
    m.add("hml", box(x1 - x0 - 0.01, y1 - y0 - 0.01, 0.060), at((x0 + x1) / 2, (y0 + y1) / 2), CHAR, rough=0.9, player=True, mark=PLAIN)
    outline(m, front, y0, y0 + t)
    outline(m, back, y1 - t, y1)
    m.solid([(x0, 0), (x0 + t, 0), (x0 + t, 0.285), (x0, 0.285)], y0 + 0.01, y1 - 0.01)
    # The keep, broken off level.
    wide, deep, y = 0.212, 0.170, -0.055
    m.add("ml", box(wide, deep, SEAT), at(0, y), WALLS[0], rough=0.9, player=True, mark=PLAIN)
    m.add("h", box(wide * 0.985, deep * 0.985, SEAT * 0.985), at(0, y), JOINT, rough=0.9, player=True)
    c = [(-wide / 2, y - deep / 2), (wide / 2, y - deep / 2), (wide / 2, y + deep / 2), (-wide / 2, y + deep / 2)]
    for i in range(4):
        stones(m, face(*c[i], *c[(i + 1) % 4], 0, SEAT), 0.044, 0.064, WALLS, 0.0035, vary=0.06, player=True)
    for i in range(5):  # the floor: large slabs with soot in the joints
        for j in range(4):
            m.add("h", hewn(m.rng, 0.040, 0.040, 0.008, 0.002, 0.0015), at(-0.085 + 0.0425 * i, y - 0.064 + 0.0425 * j, SEAT - 0.001), m.one_of((*WALLS, ASH, SOOT)), rough=0.9, player=True)
    arch = [(-0.056, 0), (0.044, 0), (0.044, 0.085), (0.024, 0.118), (0.002, 0.104), (-0.018, 0.136), (-0.056, 0.110)]
    m.add("h", solid(arch, 0.02), at(0, y - deep / 2 - 0.006), CHAR, rough=PAINTED, player=True)
    m.solid([(-wide / 2, 0), (wide / 2, 0), (wide / 2, SEAT), (-wide / 2, SEAT)], y - deep / 2, y + deep / 2)
    # The heap of the right tower: a slope that falls to the front and to the right.
    hx, hy = 0.174, -0.008
    heap = [(-0.072, -0.120, 0), (0.076, -0.120, 0), (0.076, 0.096, 0), (-0.072, 0.096, 0), (-0.066, -0.070, 0.060), (0.050, -0.076, 0.034), (0.052, 0.074, 0.094), (-0.066, 0.082, 0.146)]
    faces = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
    m.add("ml", (heap, faces), at(hx, hy), WALLS[0], rough=0.9, player=True, mark=PLAIN)
    m.add("h", ([(px * 0.98, py * 0.98, pz * 0.96) for px, py, pz in heap], faces), at(hx, hy), SOOT, rough=0.9, player=True)
    slope = lambda u, v: tuple(sum(w * q[k] for w, q in zip(((1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v), (heap[4], heap[5], heap[6], heap[7]))) for k in range(3))
    for _ in range(46):
        px, py, pz = slope(m.rng.random(), m.rng.random())
        s = m.rng.uniform(0.018, 0.034)
        m.add("h", hewn(m.rng, s * 1.3, s, 0.014, 0.003, 0.002), at(hx + px, hy + py, pz - 0.002, rz=m.rng.uniform(0, 180), rx=22, ry=-14), m.one_of((*WALLS, ASH)), rough=0.9, player=True)
    for a, b in (((-0.072, -0.120), (0.076, -0.120)), ((0.076, -0.120), (0.076, 0.096))):
        for k in range(4):
            q = (k + 0.5) / 4
            m.add("h", hewn(m.rng, 0.034, 0.024, 0.020, 0.003, 0.002), at(hx + a[0] + (b[0] - a[0]) * q, hy + a[1] + (b[1] - a[1]) * q, 0.008, rz=m.rng.uniform(-20, 20)), m.one_of((*WALLS, ASH)), rough=0.9, player=True)
    m.solid([(hx - 0.070, 0), (hx + 0.076, 0), (hx + 0.052, 0.060), (hx - 0.066, 0.104)], hy - 0.110, hy + 0.020)
    m.solid([(hx - 0.070, 0), (hx + 0.076, 0), (hx + 0.052, 0.092), (hx - 0.066, 0.144)], hy + 0.010, hy + 0.092)
    # The shield fell from the gate and lies on the heap, its mark to the sky.
    lies = at(hx - 0.004, hy - 0.028, 0.084, rx=-58, rz=0) @ at(ry=9)
    plate = [(-0.066, -0.052), (0.066, -0.052), (0.066, 0.052), (-0.066, 0.052)]
    m.add("ml", solid(plate, 0.012), lies, "#ffffff", rough=PAINTED, player=True, mark=lambda p: (p.x, p.z))
    m.add("h", box(0.130, 0.012, 0.102), lies @ at(0, 0.006, -0.051), "#ffffff", rough=PAINTED, player=True)
    # Loose stones and two burnt beams.
    for px, py, s, turn in ((-0.150, -0.140, 0.042, 20), (0.060, -0.150, 0.030, 50), (-0.050, -0.152, 0.028, 10), (0.226, -0.140, 0.034, 35), (0.030, 0.076, 0.044, 15)):
        m.add("ml", box(s * 1.2, s, s * 0.75, 0.86), at(px, py, 0, rz=turn), WALLS[0], rough=0.9, player=True, mark=PLAIN)
        m.add("h", box(s * 1.2, s, s * 0.75, 0.86), at(px, py, 0, rz=turn), m.one_of(WALLS), rough=0.9, player=True)
    for a, b in (((-0.176, 0.070, 0.225), (-0.110, -0.075, 0.150)), ((-0.200, -0.060, 0.190), (-0.150, 0.066, 0.120))):
        m.add("hml", spar(a, b, 0.020, 0.020), None, CHAR, rough=PAINTED, player=True, mark=PLAIN)
    return m


WALLED = {"wall": wall, "ruin": ruin}
