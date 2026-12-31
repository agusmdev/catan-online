"""The companies: `banner_1` to `banner_3`, ready and resting, wholly in the colour of their player.

A company of rank n has n staves, so that its rank can be counted, and an outline of its own, so that
nobody has to count: a pennant to the right, a wide cloth on two legs, a fir of three cloths. At rest the
cloth is furled and the staves lean or cross. On a phone the camera looks down steeply, so everything
leans back (LEAN) and shows its face to the player.
"""

import math

from kit import TAU, Model, around, at, ball, lathe, limb, sheet, solid, stones
from mathutils import Matrix, Vector
from models import JOINT, PAINTED, PLAIN, WALLS

LEAN = 24
THICK = 0.013
CLOTH = "#ffffff"
Y0 = -0.085  # where the staves stand


def stave(x, roll=0.0, y=Y0):
    """The place of a stave: x, y on the ground, rolled to the right and leant back. Its cloth lies in its XZ plane."""
    lean = Matrix.Rotation(math.radians(-LEAN), 4, "X")
    return Matrix.Translation((x, y, 0.02)) @ lean @ Matrix.Rotation(math.radians(roll), 4, "Y")


def leant(m, place, outline, thick=0.03, bands=3):
    """Blocks for the outline around a convex shape in the plane of a stave: level slices, each a little further back."""
    points = [place @ Vector((x, 0, z)) for x, z in outline]
    low, high = min(p.z for p in points), max(p.z for p in points)
    back = lambda z: place.translation.y + (z - place.translation.z) * math.tan(math.radians(LEAN))
    for k in range(bands):
        a, b = low + (high - low) * k / bands, low + (high - low) * (k + 1) / bands
        ring = [(p.x, p.z) for p in points]
        for level, side in ((a, 1), (b, -1)):
            out = []
            for (px, pz), (qx, qz) in zip(ring, ring[1:] + ring[:1]):
                p_in, q_in = (pz - level) * side >= -1e-9, (qz - level) * side >= -1e-9
                if p_in:
                    out.append((px, pz))
                if p_in != q_in:
                    t = (level - pz) / (qz - pz)
                    out.append((px + (qx - px) * t, level))
            ring = out
        clean = [p for i, p in enumerate(ring) if math.dist(p, ring[i - 1]) > 1e-4]
        if len(clean) > 2:
            m.solid(clean, back(a) - thick / 2, back(b) + thick / 2)


def pole(m, place, long, r=0.0155, bands=3):
    m.add("m", limb([((0, 0, 0), r), ((0, 0, long), r)], 4), place, CLOTH, rough=PAINTED, player=True, mark=PLAIN)
    m.add("l", limb([((0, 0, 0), r), ((0, 0, long), r)], 3), place, CLOTH, rough=PAINTED, player=True, mark=PLAIN)
    m.add("h", limb([((0, 0, 0), r), ((0, 0, long), r)], 14), place, "#d8d8d8", rough=PAINTED, player=True)
    leaf = [(r, 0), (0.030, 0.022), (0, 0.072)]
    for level, n in (("h", 12), ("m", 4), ("l", 4)):
        m.add(level, lathe(leaf, n, squash=0.7), place @ at(0, 0, long - 0.004), CLOTH, rough=PAINTED, player=True, mark=PLAIN)
    leant(m, place, [(-r, 0), (r, 0), (r, long), (-r, long)], 0.05, bands)


def cloth(m, place, left, right, top, bottom, wave, fine=(6, 2), coarse=(3, 1), centre=(0.0, 0.0)):
    """A flag in the plane of its stave. top(u) and bottom(u) are heights along it, wave(u, v) lifts it to the player."""

    def spot(u, v, out=0.0):
        z = bottom(u) + (top(u) - bottom(u)) * v
        return (left + (right - left) * u, -wave(u, v) - out, z)

    def flag(nu, nv, hem):
        def front(u, v):
            edge = min(u * abs(right - left), (1 - u) * abs(right - left), v * (top(u) - bottom(u)), (1 - v) * (top(u) - bottom(u)))
            return spot(u, v, THICK / 2 + (0.003 if hem and edge < 0.017 else 0.0))

        verts, faces = sheet(front, nu, nv)
        n, cols = len(verts), nu + 1
        verts += [spot(i / nu, j / nv, -THICK / 2) for j in range(nv + 1) for i in range(cols)]
        rim = [(i, i + 1) for i in range(nu)] + [(j * cols + nu, (j + 1) * cols + nu) for j in range(nv)]
        rim += [(nv * cols + i + 1, nv * cols + i) for i in range(nu)] + [((j + 1) * cols, j * cols) for j in range(nv)]
        return verts, faces + [tuple(i + n for i in reversed(f)) for f in faces] + [(b, a, a + n, b + n) for a, b in rim]

    mark = lambda p: (p.x - centre[0], p.z - centre[1])
    m.add("h", flag(60, 24, True), place, CLOTH, rough=PAINTED, player=True)
    m.add("m", flag(*fine, False), place, CLOTH, rough=PAINTED, player=True, mark=mark)
    m.add("l", flag(*coarse, False), place, CLOTH, rough=PAINTED, player=True, mark=mark)


def drum(m, r, high, up=0.0, squash=0.86):
    """The base: a turned block in courses, broad enough to be the foot of the sign from above."""
    m.place = at(0, 0, up)
    side = [(r, 0), (r * 0.97, high * 0.72), (r * 0.88, high)]
    m.add("m", lathe(side, 8, squash=squash, turn=TAU / 16), colour=WALLS[0], rough=0.9, player=True, mark=PLAIN)
    m.add("l", lathe(side, 7, squash=squash, turn=-TAU / 4), colour=WALLS[0], rough=0.9, player=True, mark=PLAIN)
    m.add("h", lathe([(a * 0.985, b * 0.97) for a, b in side], 40, squash=squash), colour=JOINT, rough=0.9, player=True)
    f = around(r, 0, high * 0.72, r * 0.97)
    stones(m, lambda u, v: (f(u, v)[0], f(u, v)[1] * squash, f(u, v)[2]), high * 0.72, 0.05, WALLS, 0.0035, vary=0.06, player=True)
    m.add("h", lathe([(r * 0.965, high * 0.72), (r * 0.88, high * 1.0), (0, high)], 40, squash=squash), colour="#f4f4f4", rough=PAINTED, player=True)
    m.place = Matrix.Identity(4)
    front = [(-r * 0.92, 0), (r * 0.92, 0), (r * 0.86, high * 0.8), (r * 0.70, high), (-r * 0.70, high), (-r * 0.86, high * 0.8)]
    m.solid([(x, z + up) for x, z in front], -squash * r * 0.75, squash * r * 0.75)


def shields(m, count, r, squash=0.86):
    """One pointed shield for each stave leans on the foot, in front."""
    outline = lambda k: [(0, -0.050 * k), (0.026 * k, -0.026 * k), (0.037 * k, 0.004 * k), (0.037 * k, 0.044 * k), (-0.037 * k, 0.044 * k), (-0.037 * k, 0.004 * k), (-0.026 * k, -0.026 * k)]
    for i in range(count):
        a = math.radians(-90 + (i - (count - 1) / 2) * 46)
        place = at(r * 1.00 * math.cos(a), r * 1.00 * squash * math.sin(a), 0.043, rz=math.degrees(a) + 90) @ at(rx=-38)
        plain = [(0, -0.050), (0.037, -0.010), (0.037, 0.044), (-0.037, 0.044), (-0.037, -0.010)]
        m.add("ml", solid(plain, 0.014), place, "#ffffff", rough=PAINTED, player=True, mark=PLAIN)
        m.add("h", solid(outline(1), 0.014), place, "#ffffff", rough=PAINTED, player=True)
        m.add("h", solid(outline(0.74), 0.004), place @ at(0, -0.002, 0), "#b4b4b4", rough=PAINTED, player=True)
        m.add("h", ball(0.010, 0.006, 0.010, 14, 8), place @ at(0, -0.002, 0.004), "#ffffff", rough=PAINTED, player=True)


def crossbar(m, place, half, z):
    for level, n in (("h", 12), ("m", 4), ("l", 3)):
        m.add(level, limb([((-half, 0, z), 0.012), ((half, 0, z), 0.012)], n), place, CLOTH, rough=PAINTED, player=True, mark=PLAIN)


def pennant(m, place, z0, z1, long, way=1, bands=3):
    """A three-cornered flag that flies from its stave."""
    middle = (z0 + z1) / 2
    half = (z1 - z0) / 2
    # u goes from left to right on both sides, so that the front stays the front.
    share = (lambda u: 1 - u) if way > 0 else (lambda u: u)
    a, b = (0.0, long) if way > 0 else (-long, 0.0)
    top = lambda u: middle + 0.008 + (half - 0.008) * share(u)
    low = lambda u: middle - 0.008 - (half - 0.008) * share(u)
    wave = lambda u, v: 0.006 + 0.016 * math.sin(math.pi * 1.9 * (1 - share(u))) * (1 - share(u)) ** 0.4
    cloth(m, place, a, b, top, low, wave, (6 if long > 0.2 else 4, 1), (3, 1), centre=(way * long * 0.30, middle))
    leant(m, place, [(0, z0), (way * long, middle), (0, z1)][:: way], 0.04, bands)


def first(m):
    drum(m, 0.110, 0.034)
    shields(m, 1, 0.110)
    place = stave(-0.092)
    pole(m, place, 0.545)
    pennant(m, place, 0.255, 0.535, 0.285)


def second(m):
    """A wide cloth between two staves."""
    drum(m, 0.138, 0.034)
    shields(m, 2, 0.138)
    left, middle = -0.150, stave(0)
    for x in (-0.150, 0.150):
        pole(m, stave(x), 0.470)
    teeth = lambda u: 0.232 + 0.034 * abs(((u * 3) % 1) * 2 - 1)
    wave = lambda u, v: 0.008 + 0.020 * math.sin(math.pi * u) * (1.15 - v) - 0.004 * math.sin(TAU * u * 2)
    cloth(m, middle, left, -left, lambda u: 0.452 - 0.012 * math.sin(math.pi * u), teeth, wave, (6, 2), (6, 1), centre=(0, 0.345))
    leant(m, middle, [(left, 0.240), (-left, 0.240), (-left, 0.452), (left, 0.452)], 0.05, 3)


def third(m):
    """A great cloth over two pennants."""
    drum(m, 0.150, 0.032)
    drum(m, 0.112, 0.030, up=0.030)
    shields(m, 3, 0.150)
    middle = stave(0, y=Y0 + 0.012)
    pole(m, middle, 0.560)
    crossbar(m, middle, 0.105, 0.530)
    tails = lambda u: 0.292 + 0.050 * (1 - abs(u * 2 - 1))
    wave = lambda u, v: 0.020 + 0.012 * math.sin(math.pi * u) * (1.2 - v)
    cloth(m, middle, -0.098, 0.098, lambda u: 0.528, tails, wave, (4, 2), (2, 1), centre=(0, 0.425))
    leant(m, middle, [(-0.098, 0.296), (0.098, 0.296), (0.098, 0.532), (-0.098, 0.532)], 0.06, 3)
    for way in (-1, 1):
        side = stave(way * 0.078)
        pole(m, side, 0.330)
        pennant(m, side, 0.130, 0.318, 0.122, way, 2)


def furled(m, place, long, z0, z1, fat=0.036):
    """The cloth rolled around its stave and tied."""
    pole(m, place, long, bands=2)
    spindle = [((0, 0, z0), 0.017), ((0, 0, z0 + (z1 - z0) * 0.22), fat), ((0, 0, z0 + (z1 - z0) * 0.70), fat * 0.92), ((0, 0, z1), 0.018)]
    m.add("m", limb(spindle, 7), place, CLOTH, rough=PAINTED, player=True, mark=lambda p: (p.z - (z0 + z1) / 2, p.x))
    m.add("l", limb(spindle, 4), place, CLOTH, rough=PAINTED, player=True, mark=lambda p: (p.z - (z0 + z1) / 2, p.x))

    def roll(u, v):
        z = z0 + (z1 - z0) * v
        k = next(i for i in range(3) if v <= (0.22, 0.70, 1.0)[i])
        a, b = (0, 0.22, 0.70)[k], (0.22, 0.70, 1.0)[k]
        r = spindle[k][1] + (spindle[k + 1][1] - spindle[k][1]) * (v - a) / (b - a)
        angle = TAU * u
        r += 0.004 * math.sin(angle * 3 + v * 11) - (0.007 if min(abs(v - 0.30), abs(v - 0.62)) < 0.03 else 0)
        return (r * math.cos(angle), r * math.sin(angle), z)

    m.add("h", sheet(roll, 48, 60, closed=True), place, CLOTH, rough=PAINTED, player=True)
    for v in (0.30, 0.62):
        z = z0 + (z1 - z0) * v
        m.add("h", lathe([(fat - 0.004, z - 0.006), (fat + 0.001, z), (fat - 0.004, z + 0.006)], 24, cap=False), place, "#8f8f8f", rough=PAINTED, player=True)
    leant(m, place, [(-0.020, z0), (0.020, z0), (fat, z0 + (z1 - z0) * 0.22), (fat, z0 + (z1 - z0) * 0.70), (0.020, z1), (-0.020, z1), (-fat, z0 + (z1 - z0) * 0.70), (-fat, z0 + (z1 - z0) * 0.22)], 0.07, 2)


def first_rest(m):
    drum(m, 0.110, 0.034)
    shields(m, 1, 0.110)
    furled(m, stave(-0.115, 42), 0.330, 0.085, 0.300, 0.044)


def second_rest(m):
    drum(m, 0.138, 0.034)
    shields(m, 2, 0.138)
    furled(m, stave(-0.130, 41), 0.350, 0.100, 0.310, 0.038)
    furled(m, stave(0.130, -41, Y0 - 0.034), 0.350, 0.100, 0.310, 0.038)


def third_rest(m):
    drum(m, 0.150, 0.032)
    drum(m, 0.112, 0.030, up=0.030)
    shields(m, 3, 0.150)
    furled(m, stave(0, 0, Y0 + 0.045), 0.400, 0.150, 0.370, 0.040)
    furled(m, stave(-0.150, 44, Y0 + 0.005), 0.330, 0.080, 0.290, 0.036)
    furled(m, stave(0.150, -44, Y0 - 0.032), 0.330, 0.080, 0.290, 0.036)


def one(name, seed, make):
    def build():
        m = Model(name, seed)
        make(m)
        return m

    return build


BANNERS = {
    "banner_1": one("banner_1", 101, first),
    "banner_2": one("banner_2", 102, second),
    "banner_3": one("banner_3", 103, third),
    "banner_1_resting": one("banner_1_resting", 104, first_rest),
    "banner_2_resting": one("banner_2_resting", 105, second_rest),
    "banner_3_resting": one("banner_3_resting", 106, third_rest),
}
