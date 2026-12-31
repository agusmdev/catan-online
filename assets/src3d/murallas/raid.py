"""The Company of the Raven: its marker `raid`, the road it comes by `raid_track`, and the pennant `raid_pennant` that names a city."""

import math

from glyphs import RAVEN, SIGNS, moved
from kit import TAU, Model, at, ball, hewn, lathe, limb, sheet, solid, spar
from mathutils import Matrix, Vector

BLACK, NIGHT, BONE = "#2f2736", "#33283a", "#f3e7c8"
OAK, OAKS, GOLD, LAMP = "#6b4a28", "#4a3524", "#f4bb5e", "#f0a83c"
ASH, ASHES = "#b09c78", ("#b09c78", "#9a8867", "#c4b18c", "#857558")


def gold(m, levels, shape, where=None):
    m.add(levels, shape, where, GOLD, metal=1.0, rough=0.3)


# --- the marker


def raid():
    """A host under a black cloth: spears behind it, torches beside it, and a raven with spread wings on top."""
    m = Model("raid", 401)
    rough = lambda a: 1 + 0.07 * math.sin(3 * a + 1) + 0.05 * math.sin(5 * a)
    for level, n in (("h", 60), ("m", 12), ("l", 8)):
        verts, faces = lathe([(0.172, 0), (0.160, 0.034), (0.110, 0.056), (0, 0.062)], n)
        m.add(level, ([(x * rough(math.atan2(y, x)), y * rough(math.atan2(y, x)) * 0.92, z) for x, y, z in verts], faces), None, ASH, rough=0.88)
    for k in range(34):
        a, r = 2.4 * k, 0.150 * math.sqrt((k + 0.5) / 34)
        z = 0.060 - 0.024 * (r / 0.15) ** 3
        m.add("h", hewn(m.rng, 0.034, 0.026, 0.010, 0.003, 0.002), at(r * math.cos(a), r * math.sin(a) * 0.92, z, rz=m.rng.uniform(0, 180)), m.one_of(ASHES), rough=0.88)
    lean = lambda x, y, roll=0: Matrix.Translation((x, y, 0.040)) @ Matrix.Rotation(math.radians(-22), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Y")
    for x, roll, long in ((-0.075, -17, 0.40), (0.075, 17, 0.40), (-0.035, -7, 0.36), (0.035, 7, 0.36)):  # spears
        place = lean(x, 0.045, roll)
        for level, n in (("h", 8), ("m", 3), ("l", 3)):
            m.add(level, limb([((0, 0, 0), 0.0085), ((0, 0, long), 0.0085)], n), place, OAK, rough=0.8)
            m.add(level, lathe([(0.008, 0), (0.019, 0.018), (0, 0.066)], max(4, n), squash=0.5), place @ at(0, 0, long), "#b9c2cc", metal=0.6, rough=0.4)
    main = lean(0, -0.040)
    for level, n in (("h", 14), ("m", 5), ("l", 4)):
        m.add(level, limb([((0, 0, 0), 0.015), ((0, 0, 0.440), 0.013)], n), main, OAKS, rough=0.8)
        m.add(level, limb([((-0.135, 0, 0.392), 0.011), ((0.135, 0, 0.392), 0.011)], n), main, OAK, rough=0.8)
    # The cloth, torn below.
    tear = (0.00, 0.050, 0.012, 0.074, 0.020, 0.044, 0.0)
    low = lambda u: 0.118 + tear[min(5, int(u * 6))] * (1 - (u * 6) % 1) + tear[min(6, int(u * 6) + 1)] * ((u * 6) % 1) if u < 1 else 0.118
    wave = lambda u, v: 0.022 + 0.012 * math.sin(math.pi * u) * (1.2 - v)
    spot = lambda u, v, o=0.0: (-0.122 + 0.244 * u, -wave(u, v) - o, low(u) + (0.392 - low(u)) * v)
    for level, nu, nv in (("h", 72, 30), ("m", 6, 2), ("l", 6, 1)):
        verts, faces = sheet(lambda u, v: spot(u, v, 0.005), nu, nv)
        n = len(verts)
        back, _ = sheet(lambda u, v: spot(u, v, -0.005), nu, nv)
        cols = nu + 1
        rim = [(i, i + 1) for i in range(nu)] + [(j * cols + nu, (j + 1) * cols + nu) for j in range(nv)] + [((j + 1) * cols, j * cols) for j in range(nv)]
        m.add(level, (verts + back, faces + [tuple(i + n for i in reversed(f)) for f in faces] + [(b, a, a + n, b + n) for a, b in rim]), main, NIGHT, rough=0.96)
    # Its sign, sewn on: strips that follow the wave.
    verts, faces = solid(moved(RAVEN, 0, 0.282, 0.100), 0.010)
    m.add("h", ([(x, y - wave((x + 0.122) / 0.244, (z - low((x + 0.122) / 0.244)) / (0.392 - low((x + 0.122) / 0.244))) - 0.0115, z) for x, y, z in verts], faces), main, BONE, rough=0.7)
    # The raven itself, carved, its wings against the sky.
    bird = main @ at(0, -0.004, 0.516)
    for level, thick in (("h", 0.026), ("ml", 0.026)):
        m.add(level, solid(moved(RAVEN, 0, 0, 0.165), thick), bird @ at(0, -thick / 2, 0), BLACK, rough=0.7)
    for s in (-1, 1):  # quills
        for k, (dx, dz) in enumerate(((0.92, 0.42), (0.86, 0.26), (0.72, 0.10), (0.54, 0.02))):
            a, b = Vector((s * 0.030, -0.014, 0.040)), Vector((s * dx * 0.150, -0.014, dz * 0.165))
            m.add("h", spar(a, b, 0.004, 0.004), bird, "#9a8ea6", rough=0.7)
    m.add("h", ball(0.007, 0.004, 0.007, 10, 6), bird @ at(-0.012, -0.013, 0.092), "#ffcf4d", rough=0.5)  # not LAMP: an eye does not burn
    for x in (-0.128, 0.128):  # torches
        place = at(x, -0.066, 0.030, ry=10 if x > 0 else -10)
        m.add("hml", limb([((0, 0, 0), 0.010), ((0, 0, 0.075), 0.013)], 4), place, OAKS, rough=0.8)
        fire = [(0.014, 0.070), (0.024, 0.092), (0.013, 0.120), (0, 0.146)]
        for level, n in (("h", 20), ("m", 5), ("l", 4)):
            m.add(level, lathe(fire, n), place, LAMP, rough=0.5)
    return m


# --- the track

DAYS, STEP = 6, 0.72
TURN = -120  # how the code lays it: README.md. The signs at both ends are turned back, to stand upright
PATH = ("#e6d8b4", "#e6d8b4", "#e2c88f", "#deb36a", "#d18f48", "#b85a30", "#8e2418")


def raid_track():
    """A beam over the rim of the sea: the camp, five days, and the gate. A day has as many studs as have passed."""
    m = Model("raid_track", 409)
    half, deep, high = STEP * DAYS / 2 + 0.31, 0.360, 0.050
    cut = 0.09
    plan = [(-half + cut, -deep / 2), (half - cut, -deep / 2), (half, -deep / 2 + cut), (half, deep / 2 - cut), (half - cut, deep / 2), (-half + cut, deep / 2), (-half, deep / 2 - cut), (-half, -deep / 2 + cut)]
    n = len(plan)
    verts = [(x, y, 0) for x, y in plan] + [(x, y, high - 0.010) for x, y in plan] + [(x - math.copysign(0.012, x), y - math.copysign(0.012, y), high) for x, y in plan]
    faces = [(i + k * n, (i + 1) % n + k * n, (i + 1) % n + (k + 1) * n, i + (k + 1) * n) for k in (0, 1) for i in range(n)] + [tuple(range(2 * n, 3 * n))]
    m.add("hml", (verts, faces), None, OAKS, rough=0.8)
    # A paved way between the days, and a gilded line along both edges.
    x = -half + 0.20
    while x < half - 0.20:
        size = m.rng.uniform(0.040, 0.060)
        for y in (-0.036, 0.0, 0.036):
            m.add("h", hewn(m.rng, size * 0.90, 0.032, 0.010, 0.003, 0.002), at(x + size / 2, y + m.rng.uniform(-0.002, 0.002), high), m.one_of(ASHES), rough=0.9)
        x += size
    for y in (-0.148, 0.148):
        gold(m, "h", spar((-half + 0.10, y, high), (half - 0.10, y, high), 0.012, 0.010))
    for day in range(DAYS + 1):
        place = at((day - DAYS / 2) * STEP, 0, high - 0.004)
        r = 0.176 if day == DAYS else 0.158
        for level, k in (("m", 16), ("l", 9)):
            m.add(level, lathe([(r, 0), (r * 0.93, 0.024)], k), place, PATH[day], rough=0.8)
        gold(m, "h", lathe([(r, 0), (r * 0.955, 0.016), (r * 0.93, 0.0245), (r * 0.86, 0.0245), (r * 0.84, 0.020)], 56, cap=False), place)
        m.add("h", lathe([(r * 0.85, 0.020), (0, 0.021)], 48), place, PATH[day], rough=0.7)
        up = place @ at(0, 0, 0.0195, rz=-TURN) @ at(rx=-90)  # flat, its top away from the player
        if day in (0, DAYS):
            for part in SIGNS["tent" if day == 0 else "tower"]:
                m.add("h", solid(moved(part, 0, 0, r * 0.52), 0.006), up @ at(0, -0.0045, 0), "#3a2418" if day == 0 else GOLD, metal=0.0 if day == 0 else 1.0, rough=0.6)
            continue
        for k in range(day):
            a = TAU * k / day + math.radians(90)
            q = 0.0 if day == 1 else 0.066
            gold(m, "h", lathe([(0.026, 0), (0.024, 0.006), (0.014, 0.009), (0, 0.010)], 20), up @ at(q * math.cos(a), 0, q * math.sin(a)) @ at(rx=90))
            m.add("h", lathe([(0.033, 0), (0.033, 0.0035), (0, 0.0035)], 24), up @ at(q * math.cos(a), 0, q * math.sin(a)) @ at(rx=90), "#2c1a12", rough=0.7)
    return m


# --- the city that it has named


def raid_pennant():
    """A black swallowtail on a pole, with the raven in bone and a red hem: it is planted before the city."""
    m = Model("raid_pennant", 419)
    for level, n in (("h", 40), ("m", 8), ("l", 6)):
        m.add(level, lathe([(0.092, 0), (0.084, 0.022), (0.040, 0.046), (0, 0.050)], n), None, ASH, rough=0.88)
    for k in range(18):
        a, r = 2.4 * k, 0.078 * math.sqrt((k + 0.5) / 18)
        m.add("h", hewn(m.rng, 0.030, 0.024, 0.010, 0.003, 0.002), at(r * math.cos(a), r * math.sin(a), 0.048 - 0.026 * (r / 0.078) ** 2, rz=m.rng.uniform(0, 180)), m.one_of(ASHES), rough=0.88)
    pole = Matrix.Translation((-0.10, 0.0, 0.030)) @ Matrix.Rotation(math.radians(-24), 4, "X")
    for level, n in (("h", 14), ("m", 5), ("l", 4)):
        m.add(level, limb([((0, 0, 0), 0.016), ((0, 0, 0.500), 0.013)], n), pole, OAK, rough=0.8)
        gold(m, level, lathe([(0.012, 0), (0.026, 0.020), (0, 0.062)], max(4, n)), pole @ at(0, 0, 0.494))
    wave = lambda x: 0.012 * math.sin(math.pi * x / 0.17)
    z0, z1, long, notch = 0.235, 0.480, 0.300, 0.205
    middle, half = (z0 + z1) / 2, (z1 - z0) / 2
    shape = [(0, z0), (notch, z0), (long, z0), (notch, middle), (long, z1), (notch, z1), (0, z1)]
    verts, faces = solid(shape, 0.012)
    m.add("ml", ([(x, y - wave(x) - 0.006, z) for x, y, z in verts], faces), pole, NIGHT, rough=0.96)
    for colour, hem, out in (("#b3271b", 0.0, 0.0), (NIGHT, 0.022, 0.003)):  # each tail is a sheet of its own
        end = long - hem * 1.8
        for way in (-1, 1):
            for side in (-1, 1):  # both faces of the cloth

                def spot(u, v):
                    x = end * u
                    cleft = max(0.0, (x - notch + hem) / (long - notch)) * half
                    z = middle + way * (min(cleft, half - hem) + (half - hem - min(cleft, half - hem)) * (v if way > 0 else 1 - v))
                    return (x, -wave(x) + side * (0.006 + out), z)

                verts, faces = sheet(spot, 30, 2)
                m.add("h", (verts, faces if side < 0 else [f[::-1] for f in faces]), pole, colour, rough=0.96 if colour == NIGHT else 0.8)
    verts, faces = solid(moved(RAVEN, 0.112, (z0 + z1) / 2, 0.086), 0.020)
    m.add("h", ([(x, y - wave(x) - 0.012, z) for x, y, z in verts], faces), pole, BONE, rough=0.7)
    return m


THINGS = {"raid": raid, "raid_track": raid_track, "raid_pennant": raid_pennant}
