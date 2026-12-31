"""The painted objects of the expansion Mareas. They have a sheet of their own, which only its games load."""

import math

from kit import *  # noqa: F403
from kit import _mesh
from objects import gold, oak

ICONS = {}
SEA, FOAM, SAND, GRASS = "#2f6f9e", "#e4f3ee", "#dcb36a", "#6f9a45"


def icon(name, **view):
    def keep(f):
        ICONS[name] = (f, view)
        return f

    return keep


# ---- parts that several things share ----
def hull(colour, trim, k=0.98, y=-0.46):
    """A crescent of planks with raised ends, open above."""
    c = Clay()
    c.limb([(-k, y + 0.42, 0), (-k * 0.74, y + 0.02, 0), (0, y - 0.16, 0), (k * 0.74, y + 0.02, 0), (k, y + 0.42, 0)], [0.05, 0.20, 0.33, 0.20, 0.05], colour, 0.05)
    c.cut_egg(0, y + 0.26, 0, (k * 0.80, 0.24, 0.22), "#3a1f12", 0.03)
    c.make(paint(None, "wood", axis="x", grain=3), 0.022)
    rail = [(-k * 0.98, y + 0.40, 0.06), (-k * 0.66, y + 0.13, 0.25), (0, y + 0.03, 0.34), (k * 0.66, y + 0.13, 0.25), (k * 0.98, y + 0.40, 0.06)]
    tube(rail, 0.045, trim)
    tube([(x, yy - 0.19, z * 1.04) for x, yy, z in rail[1:4]], 0.030, trim)


def swell(x, y):
    """How far the wind pushes a sail out."""
    return 0.26 * max(0.0, 1 - (x / 0.75) ** 2) * max(0.0, 1 - ((y - 0.32) / 0.75) ** 2)


def reef(w=0.80, y=-0.80):
    """Rocks in a ring of foam."""
    c = Clay()
    c.egg(0, y - 0.08, 0, (w, 0.10, w * 0.62), FOAM, 0.05)
    for x, z, r in ((-w * 0.52, 0.12, 0.22), (w * 0.50, 0.16, 0.24), (-w * 0.12, 0.34, 0.19), (w * 0.14, -0.10, 0.36), (-w * 0.30, -0.12, 0.28)):
        c.egg(x, y + 0.02, z, (r, r * 0.72, r), "#7f7480", 0.05)
    c.make(paint(None, "stone"), 0.022)


# ---- the icons ----
@icon("ship", tilt=10, turn=-14)
def ship():
    """A trader under full sail."""
    hull("#a0622f", gold())
    rod((0, -0.55, 0), (0, 1.02, 0), 0.050, oak("#7a4a24"))
    rod((-0.62, 0.86, 0.06), (0.62, 0.86, 0.06), 0.042, oak("#7a4a24", "x"))
    cloth = curved([(-0.56, 0.84), (0, 0.86), (0.56, 0.84), (0.68, 0.30), (0.60, -0.20), (0, -0.10), (-0.60, -0.20), (-0.68, 0.30)])
    slab(cloth, 0.05, paint(CREAM, "cloth", uneven=0.35), 0.01, dome=lambda x, y: 0.06 + swell(x, y))
    for x in (-0.36, 0.0, 0.36):
        slab([(x - 0.085, 0.82), (x + 0.085, 0.82), (x + 0.10, 0.30), (x + 0.092, -0.115), (x - 0.092, -0.115), (x - 0.10, 0.30)], 0.05, paint(BLUE, "cloth"), 0.01, dome=lambda x, y: 0.082 + swell(x, y))
    slab([(0.03, 1.04), (0.42, 0.98), (0.03, 0.90)], 0.05, paint(RED, "cloth"), 0.01)


@icon("corsair", tilt=10, turn=-14)
def corsair():
    """The black galley: two torn sails, oars, and an eye on its bow."""
    hull("#4b3d5c", paint(RED, "gloss", rough=0.4))
    for x, s in ((-0.40, 0.86), (0.30, 1.06)):
        with at(x, -0.18, 0, s=s):
            rod((0, -0.30, 0), (0, 1.08, 0), 0.045, oak("#5b3517"))
            dome = lambda x, y: 0.07 + 0.16 * max(0.0, 1 - (x / 0.5) ** 2) * max(0.0, 1 - ((y - 0.4) / 0.6) ** 2)  # noqa: E731
            slab([(-0.34, 0.0), (-0.18, 0.08), (-0.02, -0.02), (0.14, 0.08), (0.36, 0.0), (0.33, 0.46), (0.02, 1.08), (-0.18, 0.54)], 0.05, paint("#6a5880", "cloth"), 0.01, dome=dome)
            slab([(-0.255, 0.30), (0.340, 0.27), (0.322, 0.47), (-0.195, 0.49)], 0.05, paint(RED, "cloth"), 0.01, dome=lambda x, y: dome(x, y) + 0.022)
    for x in (-0.46, -0.12, 0.22):
        rod((x, -0.50, 0.30), (x - 0.20, -0.98, 0.62), 0.040, oak(OAK_PALE))
    ball(0.10, paint("#ffc94a", "glow", power=1.6), 0.62, -0.36, 0.27, s=(1.3, 0.8, 0.5))


@icon("fair", tilt=12)
def fair():
    """A round tent in red and cream, with a golden pennant."""
    n, r = 12, 0.84
    p = lambda i, rad, y: (rad * math.sin(2 * math.pi * (i + 0.5) / n), y, rad * math.cos(2 * math.pi * (i + 0.5) / n))  # noqa: E731
    lathe([(0.70, -0.86), (0.72, 0.06)], paint("#f0dfb8", "cloth"), smooth=30)
    for i in range(n):
        m = paint(RED if i % 2 else CREAM, "cloth", uneven=0.4)
        a, b = p(i, r, 0.0), p(i + 1, r, 0.0)
        c, d = p(i, 0.36, 0.34), p(i + 1, 0.36, 0.34)
        _mesh([a, b, c, d, (0, 0.84, 0), (0, 0.0, 0)], [(0, 1, 3, 2), (2, 3, 4), (0, 2, 4, 5), (1, 5, 4, 3), (0, 5, 1)], m, bevel=0.012)
        x, _, z = [(u + v) / 2 for u, v in zip(a, b)]
        with at(x, -0.02, z, ry=360 * (i + 1) / n):
            slab(ring(0.215, 13, 180, 360), 0.05, m, 0.012)
        if i % 2:
            with at(x * 0.875, -0.48, z * 0.875, ry=360 * (i + 1) / n):
                box(0.20, 0.78, 0.03, m, 0.005)
    slab([(-0.25, -0.88), (0.25, -0.88), (0.10, -0.36), (0, -0.20), (-0.10, -0.36)], 0.10, paint("#2a1518", uneven=0, edge=0), 0.01).location.y -= 0.76
    rod((0, 0.80, 0), (0, 1.14, 0), 0.035, oak("#7a4a24"))
    slab([(0.02, 1.16), (0.44, 1.04), (0.02, 0.90)], 0.05, gold(), 0.01)


@icon("fog", tilt=8)
def fog():
    """A bank of cloud with curls. Two hills are just coming out of it."""
    c = Clay()
    c.limb([(0.34, -0.4, -0.35), (0.40, 0.30, -0.35), (0.46, 0.72, -0.35)], [0.66, 0.38, 0.15], "#5f8a4a", 0.10)
    c.limb([(-0.30, -0.3, -0.45), (-0.16, 0.46, -0.45)], [0.50, 0.16], "#7f9a5a", 0.12)
    c.make(paint(None, "stone"), 0.024)
    c = Clay()
    for x, y, z, r in ((-0.58, -0.30, 0.0, 0.40), (-0.20, 0.10, 0.02, 0.44), (0.26, -0.10, 0.10, 0.42), (0.64, -0.34, 0.0, 0.36), (0.0, -0.44, 0.14, 0.46), (-0.34, -0.52, 0.10, 0.34), (0.38, -0.54, 0.12, 0.34)):
        c.egg(x, y, z, (r, r * 0.92, r * 0.72), "#cfd9ec" if y > -0.35 else "#f0f3f8", 0.05)
    c.make(paint(None, "matte", wash=0.8, uneven=0.25), 0.022)
    for x, y, z, s, f in ((-0.22, 0.10, 0.36, 0.27, 1), (0.36, -0.14, 0.42, 0.24, -1), (-0.34, -0.48, 0.44, 0.22, 1)):
        tube([(x + f * s * (1 - 0.105 * k) * math.cos(0.95 * k), y + s * (1 - 0.105 * k) * math.sin(0.95 * k), z) for k in range(9)], 0.045, paint("#6f80a8", uneven=0.2), steps=4)


@icon("lighthouse", tilt=8)
def lighthouse():
    """A tower on its reef, and the light is lit."""
    with at(0, 0.56, -0.20):
        slab([((0.80 if i % 2 == 0 else 0.34) * math.cos(math.pi * i / 8 + math.pi / 8), (0.62 if i % 2 == 0 else 0.30) * math.sin(math.pi * i / 8 + math.pi / 8)) for i in range(16)], 0.07, gold(), 0.012)
    reef()
    w = lambda y: 0.40 - 0.155 * (y + 0.80) / 1.06  # noqa: E731
    for i in range(5):
        a, b = -0.80 + 0.212 * i, -0.80 + 0.212 * (i + 1)
        lathe([(w(a), a), (w(b), b)], paint(CREAM if i % 2 else RED, "stone", uneven=0.3), smooth=30)
    lathe([(0.24, 0.24), (0.36, 0.28), (0.36, 0.36), (0.20, 0.36)], oak("#5b3517"), smooth=30)
    lathe([(0.20, 0.36), (0.20, 0.72)], paint("#ffd86a", "glow", power=1.7), smooth=60)
    for a in range(6):
        t = math.pi * a / 3 + 0.5
        rod((0.21 * math.sin(t), 0.34, 0.21 * math.cos(t)), (0.21 * math.sin(t), 0.74, 0.21 * math.cos(t)), 0.022, paint("#3c3a46", "metal", metallic=0.4))
    lathe([(0.32, 0.70), (0.30, 0.74), (0.02, 1.06)], gold(), smooth=30)
    slab([(-0.10, -0.80), (0.10, -0.80), *ring(0.10, 9, 0, 180, 0, -0.52)], 0.06, paint("#2a1518", uneven=0, edge=0), 0.01).location.y -= 0.40


@icon("lair", tilt=10)
def lair():
    """A den in a rock of the sea: two eyes in the dark, stakes before it, a red rag above."""
    c = Clay()
    c.egg(0, -0.90, 0.1, (1.06, 0.12, 0.66), FOAM, 0.05)
    for pts, rs in (
        ([(-0.62, -0.80, 0), (-0.58, -0.05, 0), (-0.44, 0.34, 0)], [0.42, 0.30, 0.10]),
        ([(0.60, -0.80, 0), (0.56, 0.05, 0), (0.30, 0.86, -0.05)], [0.42, 0.36, 0.09]),
        ([(-0.40, 0.0, 0), (0.05, 0.22, 0), (0.45, 0.10, 0)], [0.30, 0.34, 0.30]),
    ):
        c.limb(pts, rs, "#8b7c90", 0.07)
    c.cut_egg(0, -0.56, 0.30, (0.46, 0.62, 0.52), "#0e080d", 0.04)
    c.make(paint(None, "stone", wash=1.0), 0.022)
    ball(0.5, paint("#0e080d", uneven=0, edge=0), 0, -0.46, -0.24, s=(1.1, 0.96, 0.4))  # the dark at the back
    for s in (1, -1):
        ball(0.090, paint("#ffc94a", "glow", power=2.2), s * 0.17, -0.38, 0.12, s=(1.3, 0.75, 0.5))
    for x, h in ((-0.36, 0.34), (-0.13, 0.24), (0.13, 0.26), (0.36, 0.36)):
        stake(x, h)
    rod((-0.16, 0.36, 0), (-0.16, 1.02, 0), 0.038, oak("#5b3517"))
    slab([(-0.14, 1.02), (-0.72, 0.94), (-0.56, 0.80), (-0.74, 0.62), (-0.14, 0.66)], 0.05, paint(RED, "cloth"), 0.01, dome=lambda x, y: 0.05 * math.sin(9 * x))


def stake(x, h):
    with at(x, -0.90, 0.56, rz=-6 * x):
        lathe([(0.075, 0), (0.070, h), (0.005, h + 0.17)], oak(OAK_PALE), n=10)


@icon("flag", tilt=12)
def flag():
    """The first pennant on a new shore."""
    c = Clay()
    c.egg(0, -0.90, 0, (1.00, 0.12, 0.70), SEA, 0.04)
    c.egg(0, -0.80, 0, (0.84, 0.16, 0.58), SAND, 0.05)
    c.egg(-0.06, -0.66, -0.02, (0.60, 0.24, 0.42), GRASS, 0.05)
    c.make(paint(None, "stone"), 0.022)
    with at(-0.36, 0, 0.05):
        lathe([(0.060, -0.62), (0.050, 0.98)], oak(OAK_PALE), n=14)
        ball(0.10, gold(), 0, 1.02, 0)
        cloth = [(0.04, 0.90), (0.50, 0.92), (1.22, 0.84), (0.92, 0.55), (1.22, 0.24), (0.50, 0.20), (0.04, 0.18)]
        slab(cloth, 0.06, paint(OCHRE, "cloth"), 0.012, dome=lambda x, y: 0.09 * math.sin(5.2 * x))
        slab([(0.30, 0.86), (0.52, 0.86), (0.52, 0.25), (0.30, 0.25)], 0.06, paint(RED, "cloth"), 0.012, dome=lambda x, y: 0.022 + 0.09 * math.sin(5.2 * x))


@icon("island", tilt=32)
def island():
    """An island seen from a ship: beach, hill and two trees."""
    c = Clay()
    c.egg(0, -0.42, 0, (1.08, 0.12, 0.94), SEA, 0.04)
    c.egg(0, -0.36, 0, (0.92, 0.13, 0.78), FOAM, 0.03)
    c.egg(0, -0.30, 0, (0.82, 0.15, 0.68), SAND, 0.03)
    c.egg(0.08, -0.14, -0.10, (0.60, 0.30, 0.46), GRASS, 0.05)
    c.make(paint(None, "stone"), 0.022)
    for x, y, z, h, col in ((-0.18, 0.05, 0.02, 0.92, "#3f7a4a"), (0.34, 0.03, 0.06, 0.66, "#5e9a4c")):
        rod((x, y, z), (x, y + 0.3 * h, z), 0.055, oak("#7a4a24"))
        c = Clay()
        c.limb([(x, y + 0.42 * h, z), (x, y + 0.66 * h, z), (x, y + 1.08 * h, z)], [0.27 * h, 0.23 * h, 0.03], col, 0.04)
        c.make(paint(None, "matte", wash=1.0), 0.020)
