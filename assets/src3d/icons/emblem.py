"""The app icon and the picture that is on screen while the table loads: one small island, seen from close by."""

import math
import random

import objects
from kit import *  # noqa: F403

PICTURES = {}
HEX = [(math.cos(math.radians(90 + 60 * i)), math.sin(math.radians(90 + 60 * i))) for i in range(6)]


def flat(outline, y, depth, mat, bevel=0.03):
    """A slab that lies on the table, its top at y."""
    with at(0, y - depth / 2, 0, rx=-90):
        return slab(outline, depth, mat, bevel)


def tree(x, z, h, colour):
    with at(x, 0, z):
        rod((0, 0, 0), (0, h * 0.4, 0), 0.035, paint(OAK_DARK, "wood"))
        c = Clay()
        for i in range(4):
            y, r = h * (0.30 + 0.20 * i), h * (0.30 - 0.062 * i)
            c.limb([(0, y - 0.05 * h, 0), (0, y + 0.24 * h, 0)], [r, 0.02], colour, 0.015)
        c.make(paint(None, "matte", wash=1.0, uneven=0.8), 0.014)


def sheep(x, z, turn):
    with at(x, 0.0, z, ry=turn, s=0.62):
        c = Clay()
        random.seed(3)
        for i in range(22):
            a, b = 2.4 * i, -0.8 + 1.6 * i / 21
            r = math.sqrt(1 - b * b)
            c.egg(0.17 * b, 0.21 + 0.11 * r * math.sin(a), 0.12 * r * math.cos(a), 0.062, "#fbf2dc", 0.02)
        c.egg(0.23, 0.26, 0, (0.085, 0.065, 0.06), "#3a2a2a", 0.01)
        for u in (-0.09, 0.10):
            for v in (-0.06, 0.06):
                c.limb([(u, 0.12, v), (u, 0.0, v)], 0.022, "#3a2a2a", 0.01)
        c.make(paint(None, "matte"), 0.012)


def island(frame):
    if frame:
        flat([(1.16 * x, 1.16 * y) for x, y in HEX], -0.02, 0.26, paint(GOLD, "metal", metallic=0.6, rough=0.3), 0.05)
    flat([(1.01 * x, 1.01 * y) for x, y in HEX], 0.02, 0.24 if frame else 0.40, paint(OAK, "wood", axis="x"), 0.03)
    # The sea in the front, the land behind it.
    c = Clay()
    random.seed(5)
    c.limb([(-0.62, -0.03, -0.42), (0.0, -0.03, -0.60), (0.62, -0.03, -0.42)], 0.24, "#7fa846", 0.1)
    c.limb([(-0.66, -0.08, 0.02), (0.0, -0.05, -0.08), (0.62, -0.08, 0.06)], 0.24, "#8fb84e", 0.14)
    c.egg(0.0, 0.0, -0.18, (0.46, 0.22, 0.36), "#7fa846", 0.12)
    c.tint_limb([(-0.80, 0.0, 0.25), (-0.2, 0.0, 0.17), (0.3, 0.0, 0.18), (0.80, 0.0, 0.29)], 0.115, "#ecd08e", 0.05)
    c.tint_limb([(0.03, 0.2, 0.14), (0.16, 0.15, 0.10), (0.36, 0.1, 0.20)], [0.05, 0.06, 0.08], "#d9b678", 0.03)
    c.make(paint(None, "stone", uneven=0.6), 0.018)
    c = Clay()
    for i in range(7):
        z = 0.12 + 0.10 * i
        w = 0.86 - max(0, z - 0.44) * 1.55
        c.limb([(-w + 2 * w * k / 6, 0.0 + 0.022 * ((i + k) % 2), z) for k in range(7)], 0.075, ("#1f6f9e", "#2f8bb5", "#7cc6cf")[i % 3], 0.04)
    c.make(paint(None, "gloss", rough=0.16), 0.016)
    with at(0.02, 0.60, -0.20, ry=0, s=0.50):
        s = paint("#dccfae", "stone", uneven=0.4)
        lathe([(0.60, -0.92), (0.47, -0.70), (0.44, 0.40), (0.60, 0.54), (0.60, 0.72), (0.02, 0.72)], s, smooth=30)
        for i in range(9):
            a = 2 * math.pi * i / 9
            with at(0.53 * math.sin(a), 0.80, 0.53 * math.cos(a), ry=math.degrees(a)):
                box(0.22, 0.20, 0.15, s, 0.02)
        lathe([(0.44, 0.70), (0.42, 0.78), (0.02, 1.50)], paint("#bf3f28", "wood", grain=5))
        ball(0.07, objects.gold(), 0, 1.52, 0)
        dark = paint("#24120f", uneven=0, edge=0)
        with at(0, -0.62, 0.42):
            slab([(-0.15, -0.26), (0.15, -0.26), *ring(0.15, 9, 0, 180, 0, 0.10)], 0.12, dark, 0.01)
        for y in (-0.06, 0.24):
            with at(0.0, y, 0.43):
                box(0.13, 0.20, 0.06, paint("#ffc65a", "glow", power=1.3), 0.02)
        rod((0, 1.5, 0), (0, 1.86, 0), 0.025, paint(OAK, "wood"))
        slab([(0, 1.88), (0.42, 1.76), (0, 1.62)], 0.04, paint(BLUE, "cloth"), 0.005)
    with at(-0.50, 0.32, -0.12, ry=26, s=0.21):
        objects.settlement()
    with at(0.50, 0.32, -0.20, ry=-14, s=0.21):
        objects.settlement()
    for x, z, h, col in ((-0.70, -0.38, 0.50, "#2f6f3f"), (-0.44, -0.55, 0.58, "#3a8048"), (0.72, -0.36, 0.48, "#2f6f3f"), (0.40, -0.58, 0.60, "#3a8048"), (-0.80, -0.12, 0.34, "#4a8f45")):
        with at(0, 0.14, 0):
            tree(x, z, h, col)
    with at(0, 0.13, 0):
        sheep(0.62, 0.06, 200)
        sheep(-0.24, 0.10, 20)
    with at(0.02, 0.17, 0.52, ry=16, s=0.24):
        c = Clay()
        for i in range(4):
            y, w = -0.46 + 0.13 * i, 0.50 + 0.10 * i
            for s in (1, -1):
                c.limb([(-w, y + 0.03 * i, 0), (0, y, s * (0.16 + 0.05 * i)), (w, y + 0.04 * i, 0)], 0.085, ("#7a431f", "#a8622c")[i % 2], 0.01)
        c.make(paint(None, "wood", axis="x"), 0.012)
        rod((0, -0.4, 0), (0, 1.15, 0), 0.05, paint(OAK, "wood"))
        for i in range(3):
            slab([(-0.54 + 0.36 * i, 1.0), (-0.18 + 0.36 * i, 1.0), (-0.18 + 0.36 * i, 0.1), (-0.54 + 0.36 * i, 0.1)], 0.05, paint((CREAM, RED, CREAM)[i], "cloth"), 0.004, dome=lambda x, y: 0.28 * math.cos(1.7 * x))


PICTURES["app-icon"] = (lambda: island(True), {"tilt": 36, "half": 1.36, "y": 0.22})
PICTURES["loading"] = (lambda: island(False), {"tilt": 30, "half": 1.32, "y": 0.26})
