"""What stands on the tiles: the homes and crafts of the four peoples, the den, the garden and the infirmary.

Every part has its foot at Z = 0 and its front towards -Y. The peoples are invented. Each has one building, one
tool and one colour that nobody else has:

    Nerevi   round teal roofs on posts over the channels, and poles whose streamers show the current
    Oskani   long halls with woven roofs, a loom as high as a house, stores in perfect order
    Veluma   round houses with gardens on their roofs, between terraces
    Tirrun   slender towers of pale stone with a saffron hat and a lamp
"""
import math
import random

import kit
from mesh import LEVEL, Part, ball, box, crown, kept, lathe, slab, tube
from mesh import tuft as plain_tuft
from pieces import flower as plain_flower
from shapes import TAU, arc, beam, extrude, gable, hull, sheet, shell

low = lambda: LEVEL["low"]


# ---------------------------------------------------------------- Nerevi

@kept
def pilot_house(w=0.20, d=0.17, h=0.085, lift=0.045):
    """White walls on posts over the water, under a round roof like a hull turned over."""
    part = Part()
    for x in (-w * 0.40, w * 0.40):
        for y in (-d * 0.42, d * 0.42):
            part.put(tube([(x, y, 0), (x, y, lift + 0.01)], 0.011, 3 if low() else 5, "beam"))
    part.put(box(w * 1.16, d * 1.30, 0.014, "boards_pale", z=lift), 0, -0.016)
    front = [(-w * 0.44, lift + 0.01)] + [(w * 0.44, lift + 0.01)] + arc(w * 0.44, lift + h, w * 0.40, 8)[::-1]
    part.put(extrude(front, -d / 2, d / 2, "white_wall"))
    part.put(shell(arc(w * 0.56, lift + h - 0.022, w * 0.52, 9), -d / 2 - 0.030, d / 2 + 0.018, 0.016, "roof_teal", "boards_pale"))
    part.put(box(w * 0.24, 0.010, h * 0.92, "indigo", z=lift + 0.012), 0, -d / 2 - 0.002)
    if low():
        return part
    part.put(tube([(0, -d / 2 - 0.004, lift + h + 0.030), (0, -d / 2 + 0.01, lift + h + 0.030)], w * 0.10, 9, "brass", ends="brass"))
    for x in (-w * 0.31, w * 0.31):
        part.put(box(w * 0.13, 0.008, h * 0.40, "indigo", z=lift + 0.046), x, -d / 2 - 0.001)
    part.put(tube([(0, -d / 2 - 0.040, lift + h + w * 0.52), (0, d / 2 + 0.028, lift + h + w * 0.52)], 0.010, 4, "boards_pale", ends="boards_pale"))
    return part


@kept
def current_pole(height=0.26, colour="coral", long=0.13):
    """A pole in the channel. Its streamer hangs with the wind, the rings on it say how deep it is."""
    part = tube([(0, 0, 0), (0, 0, height)], [0.0105, 0.0075], 4 if low() else 6, "white_wall", ends="white_wall")
    if not low():
        for z in (0.05, 0.10):
            part.put(lathe([(0.0125, z), (0.0125, z + 0.022)], 6, colour))
        part.put(ball(0.015, 0.015, 0.015, "brass", detail=1), 0, 0, height + 0.008)
    n = 2 if low() else 4
    wave = lambda u: 0.014 * math.sin(u * 5.4)
    sheet(lambda u, v: (0.004 + u * long, wave(u), height - 0.020 - 0.022 * u + (v - 1) * 0.052 * (1 - 0.62 * u)), n, 1, colour, 0.004, colour, part=part)
    return part


@kept
def skiff(colour="coral", sail=False):
    part, _ = hull(0.165, 0.064, 0.034, (colour, colour, "boards_pale", "boards_pale"), n=6, deck=0.45, blunt=2.0, rise=0.75, thick=0.006)
    if not low():
        part.put(box(0.012, 0.052, 0.007, "boards_pale", z=0.026), 0.012, 0)
        part.put(tube([(-0.05, -0.018, 0.036), (0.045, 0.030, 0.040)], 0.0036, 3, "boards_pale"))
    return part


@kept
def tide_wheel(r=0.115):
    """A ring on a stand in the channel, with floats of three colours: it turns with the current."""
    part, n = Part(), 6 if low() else 12
    part.put(beam((-0.012, 0.045, 0), (0, 0.020, r + 0.03), 0.018, "boards"))
    part.put(beam((0.012, -0.045, 0), (0, -0.020, r + 0.03), 0.018, "boards"))
    ring = [(r * math.cos(TAU * i / n), 0, r + 0.022 + r * math.sin(TAU * i / n)) for i in range(n + 1)]
    part.put(tube(ring, 0.0135, 3 if low() else 5, "white_wall"))
    for i in range(3 if low() else 6):
        a = TAU * i / (3 if low() else 6) + 0.2
        c, s = math.cos(a), math.sin(a)
        part.put(tube([(0, 0, r + 0.022), (r * c, 0, r + 0.022 + r * s)], 0.0065, 3, "boards_pale"))
        if not low():
            part.put(box(0.044, 0.052, 0.032, ("coral", "ochre", "indigo")[i % 3], bottom=True), r * 1.0 * c, 0, r + 0.010 + r * s)
    return part


# ---------------------------------------------------------------- Oskani

@kept
def weavers_hall(w=0.44, d=0.185, h=0.098, rise=0.115):
    """A long hall. Its ridge runs level, so that the player sees the woven roof from end to end."""
    part = Part()
    part.put(box(w, d, h, "boards"))
    side = [(-d / 2, h), (d / 2, h), (0, h + rise)]
    slope = [(-d / 2 - 0.040, h - 0.030), (0, h + rise + 0.012), (d / 2 + 0.040, h - 0.030)]
    roof = Part().put(shell(slope, -w / 2 - 0.030, w / 2 + 0.030, 0.018, "mat_roof", "boards_pale", grain="along"))
    roof.put(extrude(side, -w / 2, w / 2, "boards_pale"))
    part.put(roof, turn=math.pi / 2)
    if low():
        part.put(box(0.10, 0.012, h * 0.8, "madder"), 0, -d / 2)
        return part
    for s in (-1, 1):  # the crossed ends of the roof
        for t in (-1, 1):
            part.put(beam((s * (w / 2 + 0.030), t * 0.020, h + rise - 0.006), (s * (w / 2 + 0.036), -t * 0.030, h + rise + 0.056), 0.013, "beam"))
    for i in range(6):
        x = -w / 2 + 0.012 + (w - 0.024) * i / 5
        part.put(box(0.016, 0.014, h, "beam"), x, -d / 2 - 0.004)
    for x, c in ((-0.128, "cloth_gold"), (0.0, "soot"), (0.128, "cloth_blue")):  # doors with curtains of their own cloth
        part.put(box(0.062, 0.010, h * 0.80, c), x, -d / 2 - 0.004)
    return part


@kept
def great_loom(w=0.20, h=0.235):
    """Two posts, two beams, and a cloth that grows from below."""
    part = Part()
    for x in (-w / 2, w / 2):
        part.put(beam((x, 0.012, 0), (x, 0, h), 0.020, "beam"))
        if not low():
            part.put(beam((x, 0.075, 0), (x, 0.004, h * 0.72), 0.014, "beam"))
    for z in (0.034, h - 0.016):
        part.put(tube([(-w / 2 - 0.022, 0, z), (w / 2 + 0.022, 0, z)], 0.0125, 4 if low() else 7, "boards_pale", ends="beam"))
    wide = w - 0.040
    cloth = [(-wide / 2, 0.036), (wide / 2, 0.036), (wide / 2, h * 0.66), (-wide / 2, h * 0.66)]
    part.put(extrude(cloth, -0.006, 0.006, "cloth_oskani", grain="across"))
    if not low():
        for i in range(7):  # the bare threads above the finished cloth
            x = -wide / 2 + 0.006 + (wide - 0.012) * i / 6
            part.put(tube([(x, 0, h * 0.64), (x, 0, h - 0.02)], 0.0030, 3, "linen"))
        part.put(box(wide + 0.03, 0.022, 0.012, "brass", z=h * 0.67))
    return part


@kept
def store(rows=3, cols=3, seed=0):
    """An open store: boxes, bales and jars, each in its place."""
    rng, part = random.Random(seed), Part()
    w, d, h = 0.070 * cols, 0.075, 0.066
    for i in range(2 if low() else cols + 1):
        x = (i / (1 if low() else cols) - 0.5) * w
        part.put(box(0.011, d, rows * h + 0.010, "beam"), x, 0)
    goods = ["cloth_blue", "box_wood", "cloth_gold", "pot", "madder", "box_wood", "ochre", "cloth_oskani", "teal"]
    for r in range(rows):
        part.put(box(w + 0.014, d + 0.004, 0.009, "boards_pale", bottom=True), 0, 0, r * h + 0.002)
        if low():
            part.put(box(w * 0.92, d * 0.8, h * 0.72, goods[r * 2], z=r * h + 0.010))
            continue
        for c in range(cols):
            x, z, what = (c + 0.5 - cols / 2) * 0.070, r * h + 0.011, goods[(r * cols + c + seed) % len(goods)]
            if what == "pot":
                part.put(lathe([(0.016, 0), (0.025, 0.022), (0.012, 0.042), (0.016, 0.049), (0, 0.049)], 7, what), x, 0, z)
            elif what.startswith("cloth"):
                for k in range(2):
                    part.put(tube([(-0.027, 0, 0), (0.027, 0, 0)], 0.0125, 6, what, ends="linen"), x, -0.014 + 0.004 * k, z + 0.013 + k * 0.024)
            else:
                part.put(box(0.050, 0.054, rng.uniform(0.036, 0.048), what), x, -0.006, z)
    part.put(box(w + 0.040, d + 0.040, 0.014, "mat_roof", bottom=True), 0, -0.004, rows * h + 0.010, tilt=(0.10, 0))
    return part


@kept
def cloth_rack(cloth="cloth_blue", w=0.17, h=0.090):
    """A length of new cloth over a trestle."""
    part = Part()
    part.put(tube([(-w / 2 - 0.018, 0, h), (w / 2 + 0.018, 0, h)], 0.0085, 4, "boards_pale", ends="beam"))
    if not low():
        for x in (-w / 2 - 0.004, w / 2 + 0.004):
            for s in (-1, 1):
                part.put(beam((x, s * 0.036, 0), (x, 0, h), 0.010, "beam"))
    drape = [(0.046, 0.030), (0.030, h * 0.62), (0.010, h + 0.008), (-0.010, h + 0.008), (-0.028, h * 0.62), (-0.050, 0.014)]
    body = extrude(drape, -w / 2, w / 2, cloth, grain="along")
    return part.put(body, turn=math.pi / 2)


@kept
def crates(seed=0, layers=2):
    """Boxes stacked like steps, edge to edge."""
    part, s = Part(), 0.062
    if low():
        return part.put(box(s * 2, s * 1.6, s, "box_wood")).put(box(s, s, s, "boards"), -s / 2, 0, s)
    for z in range(layers):
        for x in range(layers + 1 - z):
            px, pz = (x - layers / 2 + z * 0.0) * (s + 0.003), z * (s + 0.001)
            part.put(box(s, s, s, ("box_wood", "boards")[(x + z + seed) % 2]), px, 0, pz)
            part.put(box(s + 0.006, 0.011, s + 0.004, "rope"), px, 0, pz)
    return part


# ---------------------------------------------------------------- Veluma

@kept
def garden_house(r=0.105, h=0.118):
    """Round and thick, with a garden for a roof."""
    n = 8 if low() else 14
    part = lathe([(r * 1.06, 0), (r, h * 0.9), (r * 0.94, h)], n, ["pale_stone", "wash"] if not low() else "wash")
    part.put(lathe([(r * 1.18, h - 0.012), (r * 1.20, h + 0.008), (r * 0.92, h + r * 0.26), (r * 0.50, h + r * 0.42), (0, h + r * 0.47)], n, ["boards", "turf", "turf", "turf"], jitter=0.035, seed=3))
    if low():
        return part
    door = [(-r * 0.24, 0), (r * 0.24, 0), (r * 0.24, h * 0.58), (r * 0.13, h * 0.80), (-r * 0.13, h * 0.80), (-r * 0.24, h * 0.58)]
    part.put(extrude([(x * 1.42, z * 1.14) for x, z in door], -r * 1.085, -r * 0.7, "boards_pale", back=False))
    part.put(extrude(door, -r * 1.115, -r * 0.7, "rust", back=False))
    part.put(lathe([(0.017, h + r * 0.30), (0.015, h + r * 0.92), (0.021, h + r * 0.94), (0.0, h + r * 0.96)], 6, ["wash", "clay", "soot"]), r * 0.34, r * 0.24)
    rng = random.Random(5)
    for i in range(9):
        a = TAU * i / 9 + 0.2
        q = r * rng.uniform(0.40, 0.92)
        z = h + r * 0.47 - (q / r) ** 2 * r * 0.24
        part.put(ball(0.016, 0.016, 0.014, ("squash", "petal", "poppy")[i % 3], detail=1), q * math.cos(a), q * math.sin(a), z)
    return part


def step_of_garden(outline, z0, z1, seed=0):
    """A terrace: a wall of field stones and dark earth on top."""
    return slab(outline, z0, z1, "pale_stone", "bed", lean=0.012, jitter=0.0045, seed=seed)


@kept
def row(kind, count=4, gap=0.052, size=0.024):
    """Vegetables in a line along X."""
    part = Part()
    paints = {"cabbage": "cabbage", "squash": "squash", "herb": "herb", "bean": "orchard", "lavender": "lavender"}
    if low():
        return part.put(ball(count * gap * 0.5, size * 0.95, size * 1.1, paints[kind], detail=1, rough=0.15, z=size * 0.4))
    rng = random.Random(count)
    for i in range(count):
        x, k = (i - (count - 1) / 2) * gap, rng.uniform(0.86, 1.12)
        if kind == "bean":  # climbs its poles
            part.put(tube([(-0.016, 0, 0), (0.004, 0, size * 4.6)], 0.004, 3, "boards_pale"), x)
            part.put(ball(size * 0.62, size * 0.62, size * 1.75 * k, "orchard", detail=1, rough=0.35, seed=i), x, 0, size * 1.9)
        else:
            part.put(ball(size * k, size * k, size * 0.80 * k, paints[kind], detail=1, rough=0.10 if kind == "squash" else 0.28, seed=i, z=size * 0.5), x, rng.uniform(-0.004, 0.004))
    return part


@kept
def fruit_tree(height=0.22, spread=0.095, seed=0):
    rng, part = random.Random(seed), Part()
    part.put(lathe([(0.020, 0), (0.013, height * 0.5)], 4 if low() else 5, "bark"))
    balls = [(0, 0, height - spread * 0.70, spread * 0.72)] + [(math.cos(a) * spread * 0.45, math.sin(a) * spread * 0.45, height * 0.60, spread * 0.55) for a in (0.4, 2.5, 4.5)]
    part.put(crown(balls, "orchard", 34 if low() else 90, voxel=spread * 0.12, lump=spread * 0.08, seed=seed))
    for i in range(0 if low() else 8):
        a, up = TAU * i / 8 + rng.uniform(-0.3, 0.3), rng.uniform(-0.2, 0.75)
        q = spread * 0.90 * math.cos(up)
        part.put(ball(0.0135, 0.0135, 0.0135, "squash", detail=1), q * math.cos(a), q * math.sin(a), height * 0.68 + spread * 0.62 * math.sin(up))
    return part


@kept
def skep():
    """A beehive of straw on a stone."""
    part = Part().put(box(0.052, 0.048, 0.022, "stone"))
    part.put(lathe([(0.027, 0.020), (0.029, 0.036), (0.022, 0.058), (0.009, 0.070), (0, 0.072)], 6 if low() else 9, "straw_hive"))
    if not low():
        part.put(box(0.014, 0.006, 0.010, "soot", z=0.024), 0, -0.028)
    return part


# ---------------------------------------------------------------- Tirrun

@kept
def watchtower(height=0.50, r=0.052, seed=0):
    """A shaft of pale stone, a room of wood that looks to all sides, a wide hat and a lamp in it."""
    part, n = Part(), 6 if low() else 9
    room = height - 0.150
    shaft = [(r * 1.42, 0), (r * 1.10, 0.050), (r * 0.80, room * 0.62), (r * 0.76, room)] if not low() else [(r * 1.35, 0), (r * 0.78, room)]
    part.put(lathe(shaft, n, "pale_stone", jitter=0.02, seed=seed))
    part.put(lathe([(r * 0.78, room - 0.030), (r * 1.30, room), (r * 1.30, room + 0.014), (0, room + 0.014)], n, ["beam", "boards_pale", "boards_pale"]))
    part.put(lathe([(r * 0.66, room + 0.012), (r * 0.66, room + 0.066)], n, "lamp"))
    part.put(lathe([(r * 1.30, room + 0.050), (r * 1.30, room + 0.058), (0, room + 0.150)], 6, ["boards", "roof_saffron"]))
    if low():
        return part
    for i in range(6):
        a = TAU * i / 6 + 0.3
        part.put(tube([(r * 1.16 * math.cos(a), r * 1.16 * math.sin(a), room + 0.010), (r * 1.10 * math.cos(a), r * 1.10 * math.sin(a), room + 0.070)], 0.0060, 4, "beam"))
    rail = [(r * 1.22 * math.cos(TAU * i / 9), r * 1.22 * math.sin(TAU * i / 9), room + 0.034) for i in range(10)]
    part.put(tube(rail, 0.0050, 3, "beam"))
    for i, z in enumerate((room * 0.34, room * 0.62)):  # slits, and the door below
        part.put(box(0.013, 0.010, 0.036, "soot", z=z), 0.0, -r * (0.96 - 0.10 * i))
    part.put(box(0.034, 0.012, 0.060, "beam"), 0, -r * 1.24, 0.0, tilt=(-0.10, 0))
    return part


@kept
def stone_house(w=0.125, d=0.115):
    """Low, with a roof of slate that lies close against the wind."""
    part = gable(w, d, 0.062, 0.062, "pale_stone", "roof_slate", 0.016, 0.014, door=not low())
    if not low():
        part.put(box(0.026, 0.026, 0.062, "pale_stone"), w * 0.24, d * 0.2, 0.085)
        part.put(box(0.022, 0.010, 0.022, "lamp", z=0.030), w * 0.32, -d / 2 - 0.001)
    return part


@kept
def heath(seed=0):
    """Heather: a flat cushion, wider than high."""
    part = Part()
    for x, y, k in ((0, 0, 1.0), (0.052, 0.020, 0.66), (-0.034, 0.040, 0.72)) if not low() else ((0, 0, 1.3),):
        part.put(kit.bush(0.040, 26, seed, "heather"), x, y, -0.006, size=(k * 1.25, k * 1.1, k * 0.72))
    return part


@kept
def spyglass():
    """A long brass glass on three legs, for eyes that look far."""
    part, top = Part(), 0.112
    for a in (0.5, 2.6, 4.7):
        part.put(tube([(0.046 * math.cos(a), 0.046 * math.sin(a), 0), (0, 0, top)], 0.0060, 3 if low() else 4, "beam"))
    n = 5 if low() else 8
    a, b = (-0.078, 0.020, top - 0.014), (0.086, -0.026, top + 0.040)
    mix = lambda t: tuple(p + (q - p) * t for p, q in zip(a, b))
    part.put(tube([a, mix(0.42)], 0.0125, n, "brass", ends="soot"))
    part.put(tube([mix(0.38), mix(1.0)], [0.0175, 0.0200], n, "brass", ends="teal"))
    return part


@kept
def signal_line(long, colours=("coral", "ochre", "indigo", "white_wall")):
    """Plain cloths of one colour on a rope from tower to tower, along X."""
    n = 3 if low() else max(4, round(long / 0.055))
    dip = lambda u: -0.050 * math.sin(math.pi * u)
    part = tube([(long * i / n, 0, dip(i / n)) for i in range(n + 1)], 0.0036, 3, "rope")
    for i in range(1, n):
        u, s = i / n, 0.017
        z = dip(u)
        part.put(extrude([(long * u - s, z - 0.044), (long * u + s, z - 0.044), (long * u + s, z), (long * u - s, z)], -0.0025, 0.0025, colours[i % len(colours)]))
    return part


# ---------------------------------------------------------------- the den

@kept
def crag(w=0.16, h=0.22, seed=0, paint="crag"):
    """A tooth of dark rock, cut in facets, that leans."""
    rng, n = random.Random(seed), 5 if low() else 7
    rings = [(1.0, 0), (0.80, 0.42), (0.46, 0.80)] if not low() else [(1.0, 0), (0.66, 0.55)]
    lean = (rng.uniform(-0.25, 0.25), rng.uniform(0.0, 0.25))
    verts = []
    for k, t in rings:
        for j in range(n):
            a = TAU * j / n + rng.uniform(-0.16, 0.16)
            q = w / 2 * k * rng.uniform(0.80, 1.16)
            verts.append((q * math.cos(a) + lean[0] * w * t, q * math.sin(a) * 0.82 + lean[1] * w * t, h * t * rng.uniform(0.92, 1.08) if t else 0))
    verts.append((lean[0] * w * 1.1, lean[1] * w * 1.1, h))
    faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(rings) - 1) for j in range(n)]
    last = (len(rings) - 1) * n
    faces += [(last + j, last + (j + 1) % n, len(verts) - 1) for j in range(n)]
    return Part().add(verts, faces, paint)


@kept
def hull_hut(long=0.27, wide=0.150, high=0.115):
    """Half a wreck, turned over on a wall of drift wood: a house for who does not plan to stay."""
    part = Part()
    for x in (-long * 0.30, 0, long * 0.30) if not low() else ():
        for s in (-1, 1):
            part.put(beam((x, s * wide * 0.40, 0), (x, s * wide * 0.42, 0.06), 0.014, "beam"))
    part.put(box(long * 0.70, wide * 0.70, 0.055, "tar"))
    shape, _ = hull(long, wide, high, ("tar", "rag2", "beam", "tar"), n=7, deck=0.3, blunt=2.4, rise=0.10)
    part.put(shape, 0, 0, high + 0.044, tilt=(math.pi, 0))
    part.put(box(0.046, 0.016, 0.062, "ember"), long * 0.06, -wide * 0.36)
    if not low():
        part.put(tube([(-long * 0.42, 0, high + 0.050), (long * 0.42, 0, high + 0.050)], 0.009, 4, "beam", ends="beam"))
        part.put(tube([(-0.05, 0.02, high), (-0.052, 0.02, high + 0.085)], 0.0095, 5, "iron", ends="soot"))
    return part


@kept
def stakes(count=6, gap=0.034, height=0.115, seed=0):
    """Sharpened trunks in a row along X, each its own way."""
    rng, part = random.Random(seed), Part()
    if low():
        count, gap = max(2, count // 2), gap * 2
    for i in range(count):
        h = height * rng.uniform(0.78, 1.12)
        part.put(lathe([(0.0145, 0), (0.0125, h * 0.80), (0, h)], 4 if low() else 5, ["tar", "boards_pale"]), (i - (count - 1) / 2) * gap, 0, 0, tilt=(rng.uniform(0.05, 0.30), rng.uniform(-0.12, 0.12)))
    if not low():
        wide = count * gap * 0.5
        part.put(tube([(-wide, -0.006, height * 0.42), (wide, 0.002, height * 0.50)], 0.0075, 4, "rope"))
    return part


@kept
def watchfire(size=1.0):
    """Logs in a ring of stones, and the fire that is seen from the sea."""
    part, n = Part(), 4 if low() else 6
    for i in range(0 if low() else 7):
        part.put(kit.rock(0.016, i % 2, paint="crag2"), 0.050 * math.cos(TAU * i / 7), 0.050 * math.sin(TAU * i / 7))
    for i in range(3 if low() else 5):
        a = TAU * i / (3 if low() else 5)
        part.put(tube([(0.038 * math.cos(a), 0.038 * math.sin(a), 0.004), (0, 0, 0.056)], 0.0085, 4, "tar"))
    part.put(lathe([(0.018, 0.008), (0.026, 0.030), (0.014, 0.064), (0, 0.106)], n, ["coral", "squash", "lamp"], jitter=0.12, seed=2))
    if not low():
        for a, h in ((0.6, 0.066), (2.8, 0.078), (4.6, 0.060)):
            part.put(lathe([(0.012, 0), (0.015, 0.020), (0, h)], 4, ["coral", "lamp"]), 0.020 * math.cos(a), 0.020 * math.sin(a), 0.012, tilt=(-0.2 * math.sin(a), 0.2 * math.cos(a)))
    return Part().put(part, size=size)


@kept
def lookout(height=0.44):
    """A mast from a wreck, held by ropes, with a basket and a rag on it."""
    part = tube([(0, 0, 0), (0.020, 0, height)], [0.0150, 0.0085], 4 if low() else 6, "tar", ends="tar")
    part.put(lathe([(0.020, height * 0.68), (0.036, height * 0.70), (0.040, height * 0.80)], 5 if low() else 8, "beam"), 0.014, 0)
    part.put(lathe([(0.0385, height * 0.795), (0.018, height * 0.72), (0, height * 0.72)], 5 if low() else 8, "soot"), 0.014, 0)
    if not low():
        for a in (0.9, 3.0, 5.0):
            part.put(tube([(0.10 * math.cos(a), 0.10 * math.sin(a), 0), (0.014, 0, height * 0.66)], 0.0042, 3, "rope"))
    cut = [1.0, 0.72, 0.92, 0.50, 0.74]
    sheet(lambda u, v: (0.022 + u * 0.125, 0.012 * math.sin(u * 5), height - 0.010 - u * 0.018 + (v - 1) * 0.070 * cut[round(u * 4)]), 4, 1, "rag2", 0.004, "rag2", part=part)
    return part


@kept
def loot():
    """A chest, a cask and a sack that were somebody else's."""
    part = Part().put(box(0.074, 0.048, 0.034, "boards"))
    part.put(extrude([(-0.024, 0.034), (0.024, 0.034), (0.017, 0.050), (-0.017, 0.050)], -0.037, 0.037, "boards"), turn=math.pi / 2)
    part.put(box(0.012, 0.052, 0.050, "brass"))
    if low():
        return part
    part.put(lathe([(0.020, 0), (0.026, 0.022), (0.026, 0.040), (0.020, 0.062), (0, 0.062)], 8, ["boards", "iron", "boards", "boards_pale"]), 0.075, 0.012)
    part.put(ball(0.027, 0.022, 0.026, "straw_hive", detail=1, rough=0.2, z=0.018), -0.066, 0.006)
    return part


# ---------------------------------------------------------------- the garden of the moon

@kept
def moonbloom(r=0.075, tall=0.075, petals=7):
    """Two sizes too large, as a legend is. It opens to the player."""
    part = Part()
    if low():
        verts = [(0, 0, tall - r * 0.05)]
        for i in range(10):
            a, q = TAU * i / 10, (r, r * 0.50)[i % 2]
            verts.append((q * math.cos(a), q * math.sin(a), tall + r * (0.30, 0.10)[i % 2]))
        part.add(verts, [(0, 1 + i, 1 + (i + 1) % 10) for i in range(10)], "petal", [0.2] + [1.0, 0.7] * 5)
        part.put(tube([(0.006, 0.014, 0), (0, 0.004, tall)], 0.0065, 3, "herb"))
        return part.put(lathe([(r * 0.24, tall), (0, tall + r * 0.28)], 4, "heart"))
    part.put(plain_flower(r, "herb", petals), 0, 0, tall)
    part.put(tube([(0.006, 0.014, 0), (0, 0.004, tall)], 0.0065, 4, "herb"))
    for a in (0.4, 2.2, 3.9, 5.4):
        c, s = math.cos(a), math.sin(a)
        out, up = r * 0.92, tall * 0.34
        part.add([(0, 0, 0.006), (c * out * 0.5 - s * 0.018, s * out * 0.5 + c * 0.018, up), (c * out, s * out, up * 0.5), (c * out * 0.5 + s * 0.018, s * out * 0.5 - c * 0.018, up)], [(0, 3, 2, 1)], "willow", (0, 0.6, 1, 0.6))
    return part


@kept
def carpet(seed=0, count=9, spread=0.060):
    """Small white flowers near the ground."""
    rng, part = random.Random(seed), Part()
    for i in range(count if not low() else 3):
        a, q = rng.uniform(0, TAU), spread * math.sqrt(rng.random())
        s = rng.uniform(0.010, 0.016) * (1.6 if low() else 1)
        ring = [(q * math.cos(a) + s * math.cos(b), q * math.sin(a) + s * math.sin(b), 0.014 + 0.006 * (k % 2)) for k, b in enumerate((0, TAU / 5, 2 * TAU / 5, 3 * TAU / 5, 4 * TAU / 5))]
        part.add([*ring, (q * math.cos(a), q * math.sin(a), 0.010)], [(5, k, (k + 1) % 5) for k in range(5)], "petal", [1, 1, 1, 1, 1, 0])
    return part


@kept
def night_tuft(seed=0, paint="night_grass"):
    return plain_tuft(6, 0.055, 0.032, paint, seed)


@kept
def willow(height=0.40, spread=0.135, seed=0):
    """Silver leaves that hang to the ground around a pale trunk."""
    rng, part = random.Random(seed), Part()
    part.put(tube([(0, 0, 0), (0.016, 0, height * 0.35), (-0.004, 0, height * 0.72)], [0.024, 0.017, 0.012], 4 if low() else 6, "pale_bark"))
    n = 7 if low() else 11
    for layer, (r, z1, z0) in enumerate(((spread, height * 0.80, height * 0.24), (spread * 0.70, height * 0.97, height * 0.52))):
        verts, mask = [(0, 0, z1 + 0.02)], [0.9]
        for j in range(2 * n):
            a, tip = TAU * (j + layer * 0.5) / (2 * n), j % 2 == 0
            q = r * (rng.uniform(0.92, 1.08) if tip else 0.76)
            verts.append((q * 0.80 * math.cos(a), q * 0.80 * math.sin(a), z1 - (z1 - z0) * 0.18))
            mask.append(0.95)
        for j in range(2 * n):
            a, tip = TAU * (j + layer * 0.5) / (2 * n), j % 2 == 0
            q = r * (rng.uniform(0.95, 1.10) if tip else 0.74)
            verts.append((q * math.cos(a), q * math.sin(a), (z0 if tip else z0 + (z1 - z0) * 0.42) + rng.uniform(-0.012, 0.012)))
            mask.append(0.55 if tip else 0.05)
        m = 2 * n
        faces = [(0, 1 + j, 1 + (j + 1) % m) for j in range(m)] + [(1 + j, 1 + m + j, 1 + m + (j + 1) % m, 1 + (j + 1) % m) for j in range(m)]
        part.add(verts, faces, "willow", mask)
    return part


@kept
def moon_gate(r=0.105):
    """A ring of pale stone to walk through, open like a new moon."""
    part, n = Part(), 7 if low() else 13
    pts = [(r * math.cos(a), 0, r * 0.92 + r * math.sin(a)) for a in (math.radians(-62 + 304 * i / n) for i in range(n + 1))]
    part.put(tube(pts, [0.013 + 0.012 * math.sin(math.pi * i / n) for i in range(n + 1)], 4 if low() else 6, "cream_stone", ends="cream_stone"))
    part.put(box(0.150, 0.060, 0.020, "cream_stone", jitter=0.003))
    return part


# ---------------------------------------------------------------- the infirmary

@kept
def healing_house(w=0.36, d=0.165, h=0.098):
    """Long and white, with a porch in the shade and a light room above. A moonbloom hangs over the door."""
    part = Part()
    part.put(box(w + 0.050, d + 0.110, 0.018, "cream_stone"), 0, -0.030)
    part.put(box(w, d, h, "white_wall", z=0.016))
    roof = Part().put(shell([(-d / 2 - 0.075, 0.016 + h - 0.026), (0, h + 0.088), (d / 2 + 0.022, 0.016 + h - 0.010)], -w / 2 - 0.022, w / 2 + 0.022, 0.016, "roof_blue", "linen"))
    roof.put(extrude([(-d / 2, h + 0.01), (d / 2, h + 0.01), (0, h + 0.084)], -w / 2, w / 2, "white_wall"))
    part.put(roof, turn=math.pi / 2)
    part.put(gable(0.120, 0.150, h + 0.044, 0.062, "white_wall", "roof_blue", 0.016, 0.014, "linen", door=False), 0, -0.036, 0.016)
    y = -d / 2 - 0.032
    part.put(extrude([(-0.024, 0), (0.024, 0), (0.024, 0.052), (0.013, 0.068), (-0.013, 0.068), (-0.024, 0.052)], y - 0.0, y + 0.03, "teal", back=False), 0, 0.0, 0.017)
    bloom = Part().put(moonbloom_sign())
    part.put(bloom, 0, -0.116, 0.016 + h + 0.026)
    if low():
        return part
    for i in range(6):  # posts of the porch
        x = (i - 2.5) * (w + 0.010) / 5
        if abs(x) > 0.07:
            part.put(tube([(x, -d / 2 - 0.056, 0.016), (x, -d / 2 - 0.056, h - 0.006)], 0.0085, 5, "linen"))
    for x in (-0.140, -0.095, 0.095, 0.140):
        part.put(box(0.024, 0.008, 0.046, "teal", z=0.038), x, -d / 2 - 0.001)
    return part


@kept
def moonbloom_sign(r=0.036):
    """The flower again, flat on a wall: the sign of the house."""
    part = Part()
    n = 5 if low() else 7
    verts = [(0, -0.008, 0)]
    for i in range(2 * n):
        a, q = TAU * i / (2 * n) + math.pi / 2, (r, r * 0.52)[i % 2]
        verts.append((q * math.cos(a), -0.004, q * math.sin(a)))
    part.add(verts, [(0, 1 + i, 1 + (i + 1) % (2 * n)) for i in range(2 * n)], "petal", [0.4] + [1.0, 0.6] * n)
    if not low():
        part.put(tube([(0, -0.012, 0), (0, -0.002, 0)], r * 0.26, 6, "heart", ends="heart"))
    return part


@kept
def linen_line(long=0.24, height=0.115, sheets=3):
    """Clean sheets that dry in the wind of the sea."""
    part = Part()
    for x in (-long / 2, long / 2):
        part.put(tube([(x, 0, 0), (x, 0, height + 0.012)], 0.0065, 4, "boards_pale"))
    if not low():
        part.put(tube([(-long / 2, 0, height), (0, 0, height - 0.006), (long / 2, 0, height)], 0.0034, 3, "rope"))
    w = long / sheets
    for i in range(sheets):
        x0 = -long / 2 + w * (i + 0.12)
        sheet(lambda u, v, x0=x0, i=i: (x0 + u * w * 0.78, -0.022 * (1 - v) * math.sin(2.2 * u + i), height - 0.002 + (v - 1) * (0.096 - 0.012 * (i % 2))), 1 if low() else 3, 1 if low() else 2, "linen", 0.004, "linen", part=part)
    return part


@kept
def herb_bed(kind="lavender", w=0.135, d=0.062):
    """A box of stones with one herb in it."""
    part = Part().put(box(w, d, 0.020, "cream_stone", jitter=0.002)).put(box(w - 0.022, d - 0.020, 0.004, "bed", z=0.019))
    part.put(row(kind, 4, w * 0.21, 0.0165), 0, 0, 0.020)
    return part


@kept
def spring(r=0.066):
    """A round basin with clear water."""
    n = 8 if low() else 14
    part = lathe([(r, 0), (r * 1.04, 0.030), (r * 0.84, 0.032), (r * 0.80, 0.022), (0, 0.022)], n, ["cream_stone", "cream_stone", "cream_stone", "sea_water"])
    return part.put(lathe([(0.012, 0.02), (0.010, 0.056), (0.022, 0.062), (0.0, 0.072)], 5 if low() else 8, "cream_stone"))


@kept
def landing(long=0.17, wide=0.062):
    """A few planks into the water, along -Y."""
    part = box(wide, long, 0.012, "boards_pale", z=0.012)
    for i in range(0 if low() else 6):
        part.put(box(wide + 0.008, long / 6 * 0.80, 0.006, "boards", z=0.023), 0, (i - 2.5) * long / 6)
    return Part().put(part, 0, -long / 2)


# ---------------------------------------------------------------- what nobody has seen

@kept
def mist_bank(long=0.44, high=0.030, paint="mist", seed=0):
    """Mist as a map maker cuts it out of paper: a row of round tops, with a soft rim. Its tops look to +Y."""
    rng, lobes = random.Random(seed), 3
    step, steps = long / (lobes + 0.30), 3 if low() else 5
    outline = [(-long * 0.50, -0.020), (-long * 0.30, -0.044), (-long * 0.05, -0.036), (long * 0.20, -0.050), (long * 0.50, -0.020)]
    for k in reversed(range(lobes)):
        u = (k + 0.5) / lobes * 2 - 1
        r = step * 0.70 * (1.50 - 0.62 * u * u) * rng.uniform(0.90, 1.08)
        for i in range(steps + (k == 0)):
            a = math.radians(44 + 92 * i / steps)
            outline.append((u * (long / 2 - step * 0.42) + r * math.cos(a), r * math.sin(a) - r * 0.22))
    n, c = len(outline), (0.0, 0.020)
    inner = [(c[0] + (x - c[0]) * 0.92, c[1] + (y - c[1]) * 0.78) for x, y in outline]
    verts = [(x, y, 0.0) for x, y in outline] + [(x, y, high) for x, y in inner]
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n))]
    return Part().add(verts, faces, paint, [0.0] * n + [1.0] * n)
