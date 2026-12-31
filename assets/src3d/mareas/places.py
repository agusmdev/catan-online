"""What stands on rocks in the sea: the lighthouse and its flame, the lair and its ruin. And the flag."""

import kit
import ships
from common import *
from kit import PITCH, PLUM
from mathutils import Matrix, Vector

FIRE = 0.560  # the middle of the flame of the lighthouse


@once
def boulder(kind):
    """Four kinds of sea rock that every reef of the family is built from."""
    r, h, seed, sides = [(0.10, 0.10, 5, 7), (0.075, 0.13, 9, 6), (0.06, 0.055, 14, 6), (0.085, 0.21, 21, 7)][kind]
    return kit.rock(r, h, seed, kit.crag(), sides, 2 if kind == 2 else 3)


@once
def pebble():
    """The same for the low level: a crag of a few faces."""
    return kit.rock(0.09, 0.12, 3, kit.crag(), 5, 1)


def reef(places, low=False):
    """places: (kind, x, y, scale, tone)."""
    for i, (kind, x, y, scale, tone) in enumerate(places):
        if low:
            k = scale * (0.10, 0.075, 0.06, 0.085)[kind] / 0.09
            o = move(pebble(), x, y, 0, turn=i * 67, scale=(k, k, scale * (0.10, 0.13, 0.055, 0.21)[kind] / 0.12))
        else:
            o = move(boulder(kind), x, y, 0, turn=i * 67, scale=scale)
        tint(o, tone, tone * 0.98, tone * 0.95)


# ---- the lighthouse ----


def lighthouse(low=False):
    """A squat beacon of pale stone, with an open fire basket on top: dark until somebody lights it."""
    n = 7 if low else 12
    kit.surf(0.245, 0.225, 0.050, 16 if low else 36, 12, 2)
    reef([(0, 0.02, 0.0, 1.55, 1.0), (0, -0.13, -0.07, 0.95, 0.9), (0, 0.13, -0.09, 0.85, 1.05), (1, 0.15, 0.08, 0.95, 0.85), (1, -0.14, 0.09, 1.0, 0.95),
          (2, 0.02, -0.17, 1.0, 1.1), (2, -0.05, 0.17, 1.1, 0.9)][: 4 if low else 7], low)
    pale, dressed = stone("#cfc6b2", "#8c8578"), stone("#b3a994", "#6f6a62")
    # three courses that step inwards, with a wide band between them in the colour of who lit it
    lathe([(0.128, 0.095), (0.122, 0.150), (0.112, 0.155), (0.102, 0.255)], pale, n, 30)
    band = lathe([(0.102, 0.250), (0.110, 0.258), (0.104, 0.352), (0.096, 0.360)], player(), n, 30)
    kit.pattern(band)
    lathe([(0.093, 0.355), (0.084, 0.430), (0.106, 0.455), (0.110, 0.482), (0.0, 0.482)], pale, n, 30)
    # the basket: an iron ring on legs, with logs that wait
    bars = 4 if low else 7
    for i in range(bars):
        a = 2 * math.pi * i / bars + 0.3
        kit.bar((0.048 * math.cos(a), 0.048 * math.sin(a), 0.478), (0.082 * math.cos(a), 0.082 * math.sin(a), 0.560), 0.0075, iron(), 4 if not low else 3)
    lathe([(0.074, 0.532), (0.086, 0.532), (0.088, 0.550), (0.076, 0.550), (0.074, 0.532)], iron(), n, 30)
    lathe([(0.052, 0.480), (0.070, 0.530), (0.0, 0.545)], soil("#3a2d2a"), 6 if low else 9)
    if low:
        return
    for i, (turn, z) in enumerate(((20, 0.545), (140, 0.552), (255, 0.548))):  # logs
        a = math.radians(turn)
        kit.bar((-0.052 * math.cos(a), -0.052 * math.sin(a), z), (0.052 * math.cos(a), 0.052 * math.sin(a), z + 0.018), 0.014, bark(), 5)
    for i in range(10):  # corbels under the gallery
        a = 2 * math.pi * i / 10
        move(box(0.024, 0.026, 0.030, dressed), 0.096 * math.cos(a), 0.096 * math.sin(a), 0.426, turn=math.degrees(a))
    # a door, a slit, and steps that climb the rock
    move(box(0.050, 0.026, 0.080, wood("oak_dark")), 0.0, -0.118, 0.140, tilt=(-8, 0))
    move(box(0.070, 0.022, 0.014, dressed), 0.0, -0.120, 0.216)
    move(box(0.018, 0.016, 0.042, painted("#2a2430")), 0.0, -0.088, 0.374, tilt=(-7, 0))
    for i in range(4):
        move(box(0.066 - 0.002 * i, 0.030, 0.034, dressed), 0.012 * (4 - i), -0.150 - 0.024 * (3 - i), 0.100 - 0.028 * (3 - i))


def flame(low=False):
    """The fire, with rays of gold as on an old sun: from far away they say that it burns."""
    n = 5 if low else 8
    hot, red = painted("#ffd35a", 0.5), painted("#f47a1c", 0.5)
    for x, y, r, h, lean, mat in ((0.0, 0.004, 0.052, 0.165, 0.012, red), (0.0, -0.022, 0.036, 0.115, -0.010, hot), (-0.036, 0.0, 0.026, 0.085, -0.016, red), (0.038, 0.002, 0.024, 0.075, 0.014, red))[: 2 if low else 4]:
        o = lathe([(r * 0.55, 0), (r, h * 0.26), (r * 0.62, h * 0.60), (0, h)], mat, n)
        for v in o.data.vertices:
            v.co.x += lean * math.sin(v.co.z / h * 5.0)
        move(o, x, y, FIRE - 0.018)
    # the rays stand in a ring that looks up to the player
    rays = 8 if low else 12
    tilt = Matrix.Rotation(math.radians(-38), 3, "X")
    for i in range(rays):
        a = 2 * math.pi * (i + 0.5) / rays
        far, wide = (0.186 if i % 2 else 0.140), 0.019
        d, s = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
        middle = Vector((0, 0.020, FIRE + 0.020))
        points = [d * 0.080, d * 0.104 - s * wide, d * far, d * 0.104 + s * wide]
        rows = [[middle + tilt @ p for p in (points[0], points[1])], [middle + tilt @ p for p in (points[3], points[2])]]
        kit.sheet(rows, gold(), 60, thick=0 if low else 0.008)


# ---- the lair ----


def rib(x, y, foot, top, lean, mat, sides=5, broken=1.0):
    """A bone of a whale, set up as one half of a gate."""
    points = []
    for i in range(6):
        t = i / 5 * broken
        points.append((x + lean * (math.sin(t * 2.5) * 0.45 - t * 1.15), y - 0.02 * t, foot + (top - foot) * math.sin(t * 1.45)))
    return tube(points, 0.024, mat, sides, 0.012 if broken == 1 else 0.019)


CLIFF = [(3, 0.03, 0.262, 1.35, 0.95), (3, -0.180, 0.225, 1.15, 1.1), (3, 0.235, 0.165, 1.60, 1.0), (1, -0.300, 0.045, 1.30, 1.0), (1, 0.298, 0.030, 1.25, 0.95),
         (0, -0.285, -0.120, 1.0, 1.05), (0, 0.285, -0.125, 0.95, 0.9), (0, 0.02, 0.10, 1.60, 0.85), (2, -0.17, -0.27, 1.05, 1.1), (2, 0.18, -0.275, 1.0, 1.0), (2, -0.322, 0.165, 0.80, 0.9), (2, 0.318, 0.145, 0.80, 1.0)]


def cove(low=False):
    kit.surf(0.366, 0.350, 0.052, 18 if low else 42, 14, 6)


def lair(low=False):
    """A crooked keep on a black reef. Two bones of a whale make its gate, and its sign hangs over the cove."""
    cove(low)
    reef(CLIFF[: 8 if low else None], low)
    n = 6 if low else 9
    dark, old = wood(PITCH), wood("oak_dark")
    # the keep: stone below, black boards that lean out above, a roof like a torn hat
    move(lathe([(0.118, 0.090), (0.094, 0.330), (0.0, 0.335)], stone("#8a8592", "#45424f"), n, 25), 0.02, 0.110)
    move(lathe([(0.098, 0.320), (0.120, 0.345), (0.114, 0.450), (0.0, 0.452)], dark, n, 25), 0.02, 0.110)
    roof = move(lathe([(0.140, 0.430), (0.074, 0.520), (0.030, 0.610), (0.0, 0.695)], slate("#47425a"), n, 25), 0.02, 0.110)
    for v in roof.data.vertices:
        v.co.x += 0.050 * max(0, (v.co.z - 0.50) / 0.19) ** 1.5
    # a side tower on a crag of its own
    move(lathe([(0.066, 0.0), (0.054, 0.185), (0.074, 0.200), (0.070, 0.265), (0.0, 0.265)], stone("#8a8592", "#45424f"), n - 1, 25), -0.205, 0.090, 0.150)
    move(cylinder(0.084, 0.150, slate("#47425a"), top=0, sides=n - 1), -0.205, 0.090, 0.405)
    for s in (-1, 1):
        rib(s * 0.235, -0.215, 0.02, 0.330, s * 0.20, bone(), 4 if low else 6)
    # the sign: a banner over the cove
    def on(x, z):
        """The cloth leans back from its foot, so that it is seen from above."""
        return x, -0.205 + (z - 0.140) * 0.62, z

    wide = 0.232
    rows = [[on(-wide / 2, 0.175), on(-wide / 4, 0.140), on(0, 0.170), on(wide / 4, 0.135), on(wide / 2, 0.172)], [on(wide * (i / 4 - 0.5), 0.375) for i in range(5)]]
    kit.sheet(rows, kit.cloth(PLUM, 0.9), 60, thick=0.010)

    def sign(x, z):
        x, y, z = on(x, 0.272 + z * 0.92)
        return x, y - 0.007, z + 0.004

    ships.horned_eye(sign, 0.86, low)
    if low:
        return
    kit.bar((-0.135, -0.056, 0.378), (0.135, -0.056, 0.378), 0.011, old, 5)
    for x in (-0.122, 0.122):
        kit.bar((x, -0.120, 0.040), (x, -0.050, 0.385), 0.012, old, 5, 0.009)
    for a in (-90, -32, -148):  # windows with a light behind
        q = math.radians(a)
        move(box(0.034, 0.014, 0.046, painted("#ffb648")), 0.02 + 0.115 * math.cos(q), 0.110 + 0.115 * math.sin(q), 0.380, turn=a + 90)
    move(box(0.026, 0.012, 0.040, painted("#ffb648")), -0.205, 0.022, 0.360)
    for i in range(9):  # sharpened stakes between the rocks
        a = math.radians(198 + 18 * i)
        if abs(math.cos(a)) < 0.42:
            continue
        kit.bar((0.330 * math.cos(a), 0.300 * math.sin(a), 0.03), (0.375 * math.cos(a), 0.345 * math.sin(a), 0.185 + 0.02 * (i % 2)), 0.014, old, 5, 0.002)
    kit.plank((-0.03, -0.330, 0.030), (-0.02, -0.130, 0.105), 0.075, 0.012, wood("oak"))
    for y, z in ((-0.300, 0.0), (-0.210, 0.0)):
        kit.bar((-0.060, y, z), (-0.060, y, 0.090), 0.009, old, 5)


@once
def tuft():
    """Sea grass that comes back."""
    rng = random.Random(3)
    blades = []
    for i in range(5):
        a, h = rng.uniform(0, 6.3), rng.uniform(0.045, 0.075)
        dx, dy = 0.010 * math.cos(a + 1.57), 0.010 * math.sin(a + 1.57)
        lean = 0.030
        row = [[(-dx, -dy, 0), (dx, dy, 0)], [(lean * math.cos(a) - dx * 0.2, lean * math.sin(a) - dy * 0.2, h), (lean * math.cos(a) + dx * 0.2, lean * math.sin(a) + dy * 0.2, h)]]
        blades.append(kit.sheet(row, leaves("grass_dark", "grass"), thick=0.004))
    return join(*blades)


def ruin(low=False):
    """The same reef when the lair has fallen: a stump of the keep, burnt beams, one bone still up, and grass."""
    cove(low)
    lower = [(k, x, y, s * (0.72 if k == 3 else 0.92), t * 1.12) for k, x, y, s, t in CLIFF]
    reef(lower[: 8 if low else None], low)
    n = 6 if low else 10
    walls = lathe([(0.130, 0.095), (0.112, 0.230), (0.084, 0.230), (0.080, 0.150), (0.0, 0.145)], stone("#85818a", "#45424e"), n, 25)
    rng = random.Random(12)
    bite = [rng.uniform(-0.075, 0.075) for _ in range(n)]
    for v in walls.data.vertices:  # broken off, lowest towards the player
        if v.co.z > 0.2:
            i = round(math.atan2(v.co.y, v.co.x) / (2 * math.pi) * n) % n
            v.co.z += bite[i] + 0.055 * (v.co.y / 0.11)
    burnt, old = wood("#2a2224", 1.4), wood("oak_dark")
    kit.plank((-0.10, -0.06, 0.150), (0.135, 0.050, 0.330), 0.026, 0.024, burnt)
    kit.plank((0.09, -0.11, 0.115), (-0.030, 0.080, 0.285), 0.024, 0.022, burnt)
    rib(-0.200, -0.190, 0.02, 0.300, -0.20, bone(), 4 if low else 6)
    rib(0.200, -0.190, 0.02, 0.300, 0.20, bone(), 4 if low else 6, 0.42)
    # its torn sign lies over the rocks
    rows = [[(0.02 + 0.055 * i, -0.215 + 0.012 * (i % 2), 0.040 + 0.012 * i) for i in range(4)], [(0.0 + 0.055 * i, -0.120 - 0.010 * (i % 2), 0.108 + 0.010 * (i % 2)) for i in range(4)]]
    kit.sheet(rows, kit.cloth(PLUM, 0.9), 60, thick=0.008)
    if low:
        return
    kit.plank((-0.150, -0.235, 0.040), (0.010, -0.180, 0.105), 0.024, 0.018, old)
    kit.plank((-0.250, 0.100, 0.200), (-0.080, 0.170, 0.235), 0.022, 0.020, burnt)
    for x, y, z, turn, k in ((-0.225, 0.120, 0.180, 0, 1.4), (0.225, 0.115, 0.175, 140, 1.4), (0.040, 0.000, 0.150, 260, 1.7), (-0.290, -0.120, 0.090, 30, 1.3)):
        move(tuft(), x, y, z, turn, scale=k)
    for i in range(6):  # stones that fell from the wall
        a = math.radians(210 + 24 * i)
        move(jitter(box(0.040, 0.032, 0.028, stone("#85818a", "#45424e")), 0.004, i), 0.165 * math.cos(a), 0.165 * math.sin(a), 0.075 + 0.012 * (i % 3), turn=i * 40, tilt=(10 * (i % 3), 0))


# ---- the flag ----


def flag(low=False):
    """A swallow-tailed pennant for a first house on a new island. The pole stands at the origin, the cloth flies to +X."""
    kit.bar((0, 0, 0), (0, 0, 0.312), 0.0125, wood("pine"), 4 if low else 6, 0.0095)
    n = 2 if low else 5
    rows = []
    for j, v in enumerate((0.0, 0.5, 1.0)):
        row = []
        for i in range(n + 1):
            u = i / n
            long = 0.198 if v != 0.5 else 0.142  # the notch of the tail
            z = 0.165 + 0.125 * v + (0.5 - v) * 0.030 * u
            row.append((0.006 + long * u, -0.016 * math.sin(u * 5.2) * (0.3 + 0.7 * u), z))
        rows.append(row)
    kit.pattern(kit.sheet(rows, player(), 60, thick=0.010), (0.075, 0.2275), lambda n: abs(n.y) > 0.5)
    if low:
        return
    move(blob(0.020, gold(), detail=1, rough=0), 0, 0, 0.322)
