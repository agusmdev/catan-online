"""What sails: the ship of a player, and the corsair."""

import bpy
import kit
from common import *
from mathutils import Matrix
from kit import BONE, PITCH, PLUM

HEAD = (0.300, 0.120)  # where the yard is tied down, before the mast
PEAK = (-0.170, 0.325)
CLEW = (-0.315, 0.130)
LEAN = 0.110  # the sail lies over to one side by this much: players look down, and must see its colour


def lateen(n, m, belly=0.022):
    """A slanted sail that swells towards the player's side. It has two faces and a thick rim, as carved."""
    rows = []
    for j in range(m + 1):
        v = j / m
        row = []
        for i in range(n + 1):
            u = i / n
            # the foot runs from the clew to the head, and every row above it is shorter: up to the peak
            ax, az = CLEW[0] + (PEAK[0] - CLEW[0]) * v, CLEW[1] + (PEAK[1] - CLEW[1]) * v
            bx, bz = HEAD[0] + (PEAK[0] - HEAD[0]) * v * 0.96, HEAD[1] + (PEAK[1] - HEAD[1]) * v * 0.96
            swell = belly * math.sin(math.pi * min(1, u * 0.96 + 0.02)) ** 0.8 * math.sin(math.pi * min(1, 0.16 + v * 0.80)) ** 0.8
            row.append((ax + (bx - ax) * u, 0.048 - LEAN * (1 - v) - swell, az + (bz - az) * u - 0.014 * math.sin(math.pi * u) * (1 - v)))
        rows.append(row)
    sail = kit.sheet(rows, player(), 60, thick=0.014)
    return kit.pattern(sail, (-0.055, 0.190), lambda n: abs(n.z) > 0.2)


def ship(low=False):
    """A small single-masted boat that lies along an edge: 0.74 long, bow at +X, afloat at Z = 0."""
    ribs = ((0.0, 0.70), (0.42, 1.0), (1.0, 0.96))
    paints = [wood("oak"), player()]
    if low:
        ribs, paints = ((0.0, 0.80), (1.0, 1.0)), [player()]
    before = set(bpy.context.collection.objects)
    kit.hull(0.70, 0.070, 0.085, 0.155, paints, 5 if low else 9, ribs, bow=1.0, stern=0.85, inside=wood("pine"), lip=player(), rail=0.74)
    for o in set(bpy.context.collection.objects) - before:
        if o.data.materials[0] == player():
            kit.pattern(o)
    lateen(3 if low else 7, 2 if low else 4)
    sides = 4 if low else 6
    kit.bar((0.02, 0.030, 0.03), (0.02, 0.052, 0.262), 0.013, wood("oak_dark"), sides, 0.010)
    kit.bar((HEAD[0] + 0.016, -0.050, HEAD[1] + 0.004), (PEAK[0] - 0.008, 0.052, PEAK[1] + 0.008), 0.011, wood("pine"), sides, 0.008)
    if low:
        return
    # the stem rises in a curl, and the stern post holds the rudder
    tube([(0.325, 0, 0.02), (0.350, 0, 0.10), (0.356, 0, 0.165), (0.336, 0, 0.196), (0.314, 0, 0.184)], 0.013, wood("oak_dark"), 5, 0.010)
    tube([(-0.330, 0, 0.01), (-0.350, 0, 0.10), (-0.352, 0, 0.170)], 0.013, wood("oak_dark"), 5, 0.012)
    move(blob(0.017, gold(), detail=1, rough=0), 0.313, 0, 0.182)
    for x, r, k in ((0.170, 0.030, 1), (-0.215, 0.030, 3)):  # bales
        move(blob(r, kit.cloth("#d8c092"), detail=1, rough=0.2, seed=k, squash=0.85), x, 0.026, 0.066)


# ---- the corsair ----


def horned_eye(at, size=1.0, low=False):
    """The corsair's own sign: two horns that rise around a narrow eye. at(x, z) puts it on the sail."""
    n = 6 if low else 12
    outer, inner = [], []
    for i in range(n + 1):
        a = math.radians(-205 + 230 * i / n)  # open above
        t = abs(i / n * 2 - 1)
        wide = 0.036 * (1 - t ** 1.7) + 0.003
        for row, r in ((outer, 0.088 + wide * 0.45), (inner, 0.088 - wide * 0.75)):
            row.append(at(r * 1.12 * math.cos(a) * size, (r * math.sin(a) + 0.030 * t * t) * size))
    kit.sheet([outer, inner], painted(BONE), 60)
    eye = [(-0.046, 0.012), (0, -0.010), (0.046, 0.012), (0, 0.034)]
    low_row = [at(eye[0][0] * size, eye[0][1] * size), at(eye[1][0] * size, eye[1][1] * size), at(eye[2][0] * size, eye[2][1] * size)]
    top_row = [low_row[0], at(eye[3][0] * size, eye[3][1] * size), low_row[2]]
    kit.sheet([low_row, top_row], painted(BONE), 60)


def ragged(wide, low_z, high_z, n, m, belly, seed, y=0.0):
    """A square sail with a torn hem. Returns the surface, so that a sign can lie on it."""
    rng = random.Random(seed)
    torn = [rng.uniform(0.0, 0.055) * (1 if i % 2 else 0.25) for i in range(n + 1)]

    def swell(x, z):
        u, v = x / wide * 2, (z - low_z) / (high_z - low_z)
        return y - belly * max(0.0, 1 - u * u) ** 0.7 * math.sin(math.pi * min(1, max(0, 0.22 + v * 0.74)))

    rows = []
    for j in range(m + 1):
        v = j / m
        row = []
        for i in range(n + 1):
            x = (i / n - 0.5) * wide * (1 - 0.10 * math.sin(math.pi * v))
            z = low_z + (high_z - low_z) * v + (torn[i] if j == 0 else 0)
            row.append((x, swell(x, z), z))
        rows.append(row)
    kit.sheet(rows, kit.cloth(PLUM, 0.9), 60, thick=0.012)
    return swell


def corsair(low=False):
    """A black galley under one torn sail, its sign to the player. It breaks the water: pale foam all around."""
    start = set(bpy.context.collection.objects)
    kit.surf(0.262, 0.125, 0.036, 16 if low else 36, 12, 4, inner=0.03)
    ribs = ((0.0, 0.66), (0.45, 1.0), (0.78, 1.04), (1.0, 0.96)) if not low else ((0.0, 0.75), (1.0, 1.0))
    dark, trim = wood(PITCH), painted("#8d2f3c")
    kit.hull(0.50, 0.092, 0.105, 0.215, [dark, trim, dark] if not low else [dark], 6 if low else 11, ribs, bow=1.05, stern=1.0, inside=wood("oak_dark"))
    sides = 4 if low else 7
    # a horned beast looks over the bow
    tube([(0.225, 0, 0.12), (0.252, 0, 0.215), (0.236, 0, 0.285), (0.262, 0, 0.300)], 0.022, dark, sides - 2 if not low else 4, 0.014)
    for s in (-1, 1):
        tube([(0.238, s * 0.010, 0.290), (0.215, s * 0.034, 0.322), (0.232, s * 0.044, 0.362)], 0.010, bone(), 4 if not low else 3, 0.002)
    if not low:
        tube([(-0.222, 0, 0.12), (-0.250, 0, 0.225), (-0.226, 0, 0.275)], 0.018, dark, 5, 0.008)
        for i in range(7):  # teeth of bone along the strake
            x = -0.165 + 0.055 * i
            for s in (-1, 1):
                wide = 0.092 * max(0.0, 1 - abs(x / 0.25) ** 2.4) ** 0.62
                move(cylinder(0.011, 0.040, bone(), top=0, sides=4), x, s * (wide + 0.004), 0.066, tilt=(-s * 38, 0))
        for s in (-1, 1):  # oars, drawn up
            for x in (-0.10, 0.0, 0.10):
                kit.plank((x, s * 0.080, 0.105), (x - 0.045, s * 0.150, 0.016), 0.016, 0.008, wood("oak"))
    for o in set(bpy.context.collection.objects) - start:  # she comes in from the right, bow to the player
        o.rotation_euler.z += math.radians(-32)
        o.location = Matrix.Rotation(math.radians(-32), 3, "Z") @ o.location
    kit.bar((0, 0.012, 0.05), (0, 0.012, 0.600), 0.017, wood("oak_dark"), sides, 0.010)
    kit.bar((-0.205, 0.004, 0.535), (0.205, 0.004, 0.548), 0.013, wood("oak"), sides, 0.012)
    swell = ragged(0.385, 0.225, 0.535, 4 if low else 9, 2 if low else 5, 0.075, 8)
    horned_eye(lambda x, z: (x, swell(x, 0.385 + z) - 0.006, 0.385 + z), 1.28, low)
    pennant = [[(0, 0.012, 0.560), (0.075, -0.004, 0.556), (0.150, 0.016, 0.566)], [(0, 0.012, 0.600), (0.075, -0.004, 0.588), (0.150, 0.016, 0.574)]]
    kit.sheet(pennant, kit.cloth("#a8324a", 0.4), 60, thick=0.008)
    if not low:
        move(cylinder(0.022, 0.044, painted("#ffb648"), top=0.018, sides=6), -0.185, 0.118, 0.200)
        move(cylinder(0.028, 0.024, iron(), top=0.004, sides=6), -0.185, 0.118, 0.243)
