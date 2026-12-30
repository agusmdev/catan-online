"""The avatars: animals of the comarca in the clothes of their trade, as painted busts.

The first twelve have the keys of `Avatar` in backend/app/user/profile.py. The other eight are ready
for when that list grows. The painted ground behind each is in pack.py.
"""

import math
import random

import numpy as np
from kit import *  # noqa: F403

PICTURES = {}
VIEW = {"tilt": 3, "half": 1.03, "y": 0.04}


def portrait(name, **view):
    def keep(f):
        PICTURES[name] = (f, VIEW | view)
        return f

    return keep


def gold():
    return paint(GOLD, "metal", metallic=0.6, rough=0.3)


def steel():
    return paint(STEEL, "metal", metallic=0.6, rough=0.3)


def eye(x, y, z, r, iris, out=0.0, slit=False, up=0.0, lid=None, mood=0.0, shut=24):
    """A wet eye that looks at you: a coloured ball, a pupil and the light of the window."""
    with at(x, y, z, ry=out):
        ball(r * 1.13, paint("#160a0c", "gloss", uneven=0, edge=0), 0, 0, -r * 0.22)
        ball(r, paint(iris, "gloss", uneven=0.3, edge=0, wash=0.3), 0, 0, 0)
        ball(r * 0.60, paint("#0b0506", "gloss", uneven=0, edge=0), 0, up * r, r * 0.52, s=(0.42 if slit else 1, 1.12, 0.82))
        ball(r * 0.21, paint("#ffffff", "glow", power=2.2), -r * 0.32, r * 0.40, r * 0.90)
        if lid:
            # The upper lid: a cap of a ball. shut: how far it comes down. mood: above 0 stern, below 0 kind.
            with at(rx=shut, rz=mood):
                lathe([(1.13 * r * math.sin(a), 1.13 * r * math.cos(a)) for a in [math.radians(66 - 6 * i) for i in range(11)]] + [(1e-4, 1.13 * r)], paint(lid, "matte", edge=0.8), n=28, smooth=60)


def eyes(x, y, z, r, iris, out=14, mood=0.0, **k):
    for s in (1, -1):
        eye(s * x, y, z, r, iris, s * out, mood=s * mood, **k)


def shoulders(colour, w=0.86, kind="cloth", folds=True, y=-0.92):
    c = Clay()
    c.egg(0, y - 0.12, -0.08, (w, 0.52, 0.46), colour, 0.1)
    c.limb([(0, y, -0.02), (0, y + 0.42, -0.05)], [0.44, 0.30], colour, 0.16)
    if folds:
        for i in range(7):
            a = -0.62 + 0.207 * i
            c.cut_limb([(a * 0.72, y + 0.30, 0.42), (a * 1.55, y - 0.4, 0.44)], [0.012, 0.035], None, 0.07)
    c.make(paint(None, kind), 0.024)


def collar(colour, y=-0.60, r=0.42, h=0.13, kind="cloth", tilt=16):
    with at(0, y, 0.02, rx=tilt):
        tube([(r * math.cos(a), 0, r * 0.86 * math.sin(a)) for a in [x * math.pi / 8 for x in range(16)]], h, paint(colour, kind), closed=True)


def chain(y=-0.72, r=0.52, gem=RED):
    pts = [(r * math.sin(a), y - 0.28 * math.cos(a) ** 2, 0.18 + 0.36 * math.cos(a)) for a in [math.radians(-78 + 13 * i) for i in range(13)]]
    for q in pts:
        ball(0.055, gold(), *q)
    x, yy, z = pts[6]
    with at(x, yy - 0.10, z + 0.02):
        slab([(0.12 * math.cos(a), 0.12 * math.sin(a)) for a in [math.pi / 3 * i for i in range(6)]], 0.06, gold(), 0.015)
        ball(0.07, paint(gem, "gloss"), 0, 0, 0.03, s=(1, 1, 0.6))


def fur(centre=(0, -0.08), **o):
    return paint(None, "fur", centre=centre, **({"bump": 0.55} | o))


def ears(c, x, y, z, r, colour, inner, lean=0.35, thick=0.10):
    for s in (1, -1):
        c.limb([(s * x, y, z), (s * (x + lean * r[1]), y + r[1], z - 0.02)], [r[0], 0.045], colour, 0.07)
        c.cut_limb([(s * x, y + 0.03, z + thick + 0.07), (s * (x + lean * r[1] * 0.86), y + r[1] * 0.80, z + thick)], [r[0] * 0.60, 0.02], inner, 0.03)


# ---- the twelve that players know ----
@portrait("lion")
def lion():
    """The king."""
    shoulders("#a3202c", 0.92)
    c = Clay()
    random.seed(4)
    for ring_, (n, r0, r1, z, w) in enumerate(((22, 0.40, 0.86, -0.16, 0.115), (19, 0.36, 0.72, 0.04, 0.10), (15, 0.34, 0.60, 0.16, 0.08))):
        for i in range(n):
            a = 2 * math.pi * (i + 0.5 * (ring_ % 2)) / n
            j = random.uniform(-0.12, 0.12)
            l = r1 * random.uniform(0.90, 1.08)
            x, y = math.sin(a), math.cos(a)
            col = ("#7a3512", "#a9521a", "#c9731f")[ring_] if i % 3 else ("#92421a", "#bd6420", "#dd8c2c")[ring_]
            c.limb([(r0 * x, 0.08 + r0 * y, z), ((r0 + l) / 2 * math.sin(a + j / 2), 0.08 + (r0 + l) / 2 * math.cos(a + j / 2) * 0.98, z + 0.07), (l * math.sin(a + j), 0.06 + l * math.cos(a + j) * 0.98 - 0.05, z - 0.05)], [w, w, 0.012], col, 0.02)
    c.make(fur((0, 0.05), hairs=14.0), 0.022)
    c = Clay()
    G, L = "#e0a044", "#f9e4b8"
    c.egg(0, 0.10, 0.06, (0.45, 0.50, 0.42), G, 0.1)
    c.limb([(0, 0.34, 0.40), (0, 0.02, 0.60)], [0.12, 0.13], "#eab35c", 0.09)
    c.both("egg", 0.125, -0.16, 0.50, (0.17, 0.145, 0.17), L, k=0.05)
    c.egg(0, -0.36, 0.40, (0.17, 0.13, 0.16), L, 0.06)
    c.both("limb", [(0.10, 0.30, 0.44), (0.24, 0.33, 0.40), (0.37, 0.25, 0.28)], [0.055, 0.07, 0.03], "#c67f2c", k=0.03)
    c.both("cut_egg", 0.215, 0.18, 0.47, 0.095, "#5a2a10", k=0.03)
    c.egg(0, -0.03, 0.66, (0.115, 0.075, 0.07), "#4a1f1a", 0.02)
    c.cut_limb([(0, -0.10, 0.70), (0, -0.20, 0.68)], 0.012, "#5a2a18", 0.02)
    c.both("cut_limb", [(0, -0.20, 0.67), (0.11, -0.265, 0.64), (0.23, -0.22, 0.54)], 0.014, "#5a2a18", k=0.02)
    for s in (1, -1):
        for i in range(3):
            c.tint(s * (0.11 + 0.055 * i), -0.13 - 0.04 * (i % 2), 0.64, (0.016, 0.016, 0.1), "#5a2a18", 0.01)
        c.egg(s * 0.40, 0.42, 0.02, (0.13, 0.13, 0.08), G, 0.04)
        c.cut_egg(s * 0.40, 0.42, 0.10, (0.075, 0.08, 0.06), "#8a4a24", 0.02)
    c.make(fur((0, -0.02), hairs=12.0), 0.016)
    eyes(0.215, 0.175, 0.405, 0.082, "#e8a21c", lid="#b8742a", mood=14, shut=2)
    with at(0, 0.56, 0.06, rx=-8, s=0.62):
        lathe([(0.60, 0), (0.62, 0.03), (0.62, 0.20), (0.59, 0.22)], gold(), smooth=30)
        for i in range(8):
            a = 2 * math.pi * i / 8
            with at(0.60 * math.sin(a), 0.18, 0.60 * math.cos(a), ry=math.degrees(a)):
                slab([(-0.21, 0), (0.21, 0), (0.09, 0.22), (0, 0.46), (-0.09, 0.22)], 0.06, gold(), 0.018)
                ball(0.075, paint(CREAM, "gloss"), 0, 0.48, 0)
                ball(0.075, paint((BLUE, RED)[i % 2], "gloss"), 0, -0.07, 0.04)
    c = Clay()
    for s in (1, -1):
        c.limb([(0, -0.94, 0.42), (s * 0.40, -0.72, 0.30), (s * 0.70, -0.66, 0)], [0.13, 0.15, 0.13], CREAM, 0.04)
    for x, y, z in ((0.16, -0.80, 0.50), (0.38, -0.76, 0.42), (0.57, -0.66, 0.28), (-0.16, -0.80, 0.50), (-0.38, -0.76, 0.42), (-0.57, -0.66, 0.28)):
        c.tint(x, y, z, (0.025, 0.055, 0.12), INK, 0.02)
    c.make(fur((0, -0.4), bump=0.8), 0.02)


def raptor(head, light, beak, iris, plume=None, tall=0.0):
    """The head of a bird of prey, turned a little."""
    c = Clay()
    c.egg(0, 0.18, 0, (0.42, 0.46, 0.44), head, 0.1)
    c.limb([(0, 0.0, -0.05), (0, -0.55, -0.02)], [0.36, 0.44], head, 0.14)
    random.seed(9)
    for row in range(5):
        for i in range(13):
            a = math.radians(-96 + 16 * i + 8 * (row % 2))
            y = 0.02 - 0.145 * row
            r = 0.40 + 0.035 * row
            col = light if (i + row) % 3 else head
            c.limb([(r * math.sin(a), y, r * math.cos(a) - 0.05), ((r + 0.05) * math.sin(a), y - 0.19, (r + 0.05) * math.cos(a) - 0.03)], [0.075, 0.018], col, 0.014)
    for s in (1, -1):
        c.limb([(s * 0.07, 0.34, 0.40), (s * 0.22, 0.38, 0.34), (s * 0.40, 0.34, 0.16)], [0.05, 0.085, 0.03], light if plume is None else plume, 0.03)
        c.cut_egg(s * 0.225, 0.235, 0.40, 0.092, "#3a1c10", 0.03)
    c.make(fur((0, 0.10), hairs=11.0), 0.016)
    eyes(0.225, 0.235, 0.315, 0.09, iris, out=26, lid=light if plume is None else plume, mood=22, shut=2)
    c = Clay()
    c.limb([(0, 0.20, 0.36), (0, 0.17, 0.58), (0, 0.06, 0.74), (0, -0.10, 0.765), (0, -0.19, 0.735)], [0.155, 0.13, 0.095, 0.05, 0.012], beak, 0.05)
    c.limb([(0, 0.03, 0.36), (0, -0.02, 0.56), (0, -0.04, 0.63)], [0.12, 0.07, 0.03], "#b9701c", 0.02)
    c.both("cut_limb", [(0.13, 0.07, 0.40), (0.10, 0.045, 0.60), (0.05, 0.0, 0.74)], 0.012, "#5a2a10", k=0.015)
    c.both("tint", 0.07, 0.19, 0.58, (0.03, 0.022, 0.08), "#3a1810", 0.015)
    c.make(paint(None, "gloss", rough=0.28), 0.014)


@portrait("eagle")
def eagle():
    """The captain of the wall, in mail and blue."""
    shoulders(BLUE, 0.88)
    with at(0, -0.02, 0, ry=-20):
        raptor("#e6dcc8", "#fffaf0", "#f4b01e", "#f2c33a")
    c = Clay()
    for row in range(3):
        for i in range(17):
            a = 2 * math.pi * (i + 0.5 * (row % 2)) / 17
            r = 0.47 + 0.06 * row
            c.egg(r * math.cos(a), -0.58 - 0.09 * row, r * 0.84 * math.sin(a), (0.075, 0.075, 0.06), "#aab4c0", 0.012)
    c.make(paint(None, "metal", metallic=0.55), 0.018)
    chain(-0.74, 0.62)


def canine(main, light, dark, nose_y=0.0, length=0.40, wide=0.115, ear=(0.13, 0.42), iris="#e8a21c", cheeks=True, lean=0.30, kind=False):
    """Wolf, fox and badger: a long muzzle, high ears, a ruff on the cheeks."""
    c = Clay()
    c.egg(0, 0.14, 0.02, (0.43, 0.42, 0.40), main, 0.1)
    ears(c, 0.27, 0.40, -0.02, ear, main, "#5a2f2a", lean)
    if cheeks:
        for s in (1, -1):
            for i, (dx, dy, l) in enumerate(((0.36, 0.06, 0.24), (0.36, -0.06, 0.28), (0.30, -0.17, 0.28), (0.20, -0.26, 0.24))):
                c.limb([(s * dx * 0.7, dy + 0.02, 0.14), (s * (dx + 0.10), dy - 0.06, 0.12), (s * (dx + l * 0.75), dy - l * 0.72, 0.02)], [0.13, 0.10, 0.012], light if i > 1 else main, 0.04)
    z = 0.36 + length
    c.limb([(0, 0.20, 0.30), (0, 0.06 + nose_y, z - 0.06)], [0.19, wide], main, 0.10)
    c.both("egg", wide * 0.62, -0.035 + nose_y, z - 0.10, (wide * 0.90, 0.085, 0.16), light, k=0.05)
    c.limb([(0, -0.10 + nose_y, 0.34), (0, -0.115 + nose_y, z - 0.14)], [0.12, 0.06], light, 0.05)
    c.both("tint", 0.27, 0.02, 0.30, (0.17, 0.14, 0.3), light, 0.10)
    c.both("tint", 0.15, 0.40, 0.34, (0.085, 0.055, 0.2), light, 0.06)
    c.tint_limb([(0, 0.62, 0.2), (0, 0.34, 0.42), (0, 0.14, 0.62)], [0.10, 0.055, 0.03], dark, 0.08)
    c.both("limb", [(0.07, 0.345 if kind else 0.265, 0.36), (0.20, 0.36 if kind else 0.33, 0.34), (0.34, 0.29 if kind else 0.31, 0.22)], [0.045, 0.06, 0.02], main, k=0.03)
    c.both("cut_egg", 0.19, 0.215, 0.42, (0.095, 0.075, 0.1), "#241014", k=0.03)
    c.both("cut_limb", [(0.0, -0.085 + nose_y, z + 0.02), (wide * 0.95, -0.09 + nose_y, z - 0.14), (wide * 1.35, (0.02 if kind else -0.045) + nose_y, 0.42)], 0.013, "#3a1816", k=0.02)
    c.egg(0, 0.045 + nose_y, z, (0.095, 0.072, 0.065), "#1c1014", 0.02)
    c.make(fur((0, 0.02), hairs=12.0), 0.015)
    eyes(0.185, 0.21, 0.325, 0.088 if kind else 0.078, iris, out=16, lid=main, mood=-14 if kind else 16, shut=-26 if kind else 0)


def hood_down(colour, inner):
    """A cowl that lies in folds on the shoulders."""
    c = Clay()
    for r, y, w, tilt in ((0.60, -0.70, 0.15, 14), (0.47, -0.54, 0.13, 18)):
        with at(0, y, 0.0, rx=tilt):
            n = 16
            c.limb([(r * math.sin(2 * math.pi * i / n), 0.02 * math.cos(5 * i), r * 0.82 * math.cos(2 * math.pi * i / n)) for i in range(n + 1)], [w * (1 + 0.14 * math.sin(2.3 * i)) for i in range(n + 1)], colour, 0.05)
    for i in range(6):
        a = math.radians(-62 + 25 * i)
        c.cut_limb([(0.40 * math.sin(a), -0.50, 0.44 * math.cos(a)), (0.80 * math.sin(a + 0.1), -0.92, 0.72 * math.cos(a))], [0.012, 0.03], inner, 0.06)
    c.make(paint(None, "cloth"), 0.02)


@portrait("wolf")
def wolf():
    """The huntsman, in a red hood."""
    shoulders("#7d1d28")
    with at(0, 0.02, 0, rx=4, ry=15):
        canine("#7f8794", "#ece6da", "#474c5a", ear=(0.12, 0.44), iris="#f0b429")
    hood_down("#a3202c", "#5f121c")
    with at(0.02, -0.76, 0.66):
        slab(ring(0.11), 0.05, gold(), 0.015)


@portrait("fox")
def fox():
    """The merchant: a green hat with a feather."""
    shoulders("#2f6a5a")
    with at(0, -0.06, 0, rx=4, ry=-17):
        canine("#d9661f", "#fff1da", "#c2521a", ear=(0.12, 0.36), iris="#8fbf3a", wide=0.095, length=0.42, lean=0.55, kind=True)
        c = Clay()
        c.egg(0, 0.54, -0.04, (0.62, 0.075, 0.52), "#2f7a4a", 0.05)
        c.egg(0.02, 0.66, -0.06, (0.36, 0.22, 0.34), "#368a55", 0.06)
        c.limb([(-0.62, 0.56, 0.05), (0, 0.50, 0.46), (0.55, 0.62, 0.05)], [0.05, 0.07, 0.05], "#2a6c42", 0.06)
        c.make(paint(None, "cloth"), 0.018)
        tube([(0.37 * math.cos(a), 0.585, 0.35 * math.sin(a) - 0.05) for a in [x * math.pi / 8 for x in range(16)]], 0.04, gold(), closed=True)
        c = Clay()
        c.limb([(0.30, 0.60, 0.16), (0.62, 0.82, 0.02), (0.98, 0.74, -0.14)], [0.04, 0.085, 0.015], "#fff3dc", 0.02)
        c.make(fur((0.3, 0.6)), 0.016)
    collar("#e8d3a0", -0.62, 0.44, 0.10)
    chain(-0.78, 0.55, GREEN)


@portrait("badger")
def badger():
    """The herbalist, in a moss hood."""
    shoulders("#5a6b34")
    with at(0, 0.0, 0, rx=4, ry=10):
        canine("#efe8dc", "#f7f1e4", "#efe8dc", ear=(0.11, 0.10), iris="#6b3a1c", wide=0.11, length=0.36, cheeks=True)
        c = Clay()
        for s in (1, -1):
            c.limb([(s * 0.095, 0.00, 0.62), (s * 0.19, 0.20, 0.375), (s * 0.27, 0.48, 0.10), (s * 0.28, 0.40, -0.25)], [0.045, 0.115, 0.17, 0.15], "#2b2630", 0.015)
            c.cut_egg(s * 0.19, 0.215, 0.44, (0.09, 0.075, 0.1), "#141014", 0.02)
        c.make(fur((0, 0.02)), 0.015)
        eyes(0.185, 0.21, 0.355, 0.072, "#c8862c", out=16, lid="#1c181f", mood=5, shut=-12)
    hood_down("#6f8240", "#3a4520")
    c = Clay()
    for i in range(5):
        a = math.radians(-50 + 25 * i)
        c.limb([(-0.42, -0.74, 0.60), (-0.42 + 0.26 * math.sin(a), -0.74 + 0.28 * math.cos(a), 0.64)], [0.03, 0.055], "#7fb04a", 0.01)
    c.egg(-0.42, -0.72, 0.64, 0.07, "#f2c200", 0.01)
    c.make(paint(None, "matte"), 0.014)


@portrait("stag", y=0.14, half=1.10)
def stag():
    """The forester, with his horn on a strap."""
    shoulders("#2f6a3c", 0.84)
    c = Clay()
    M, L = "#a8632e", "#f0d9ae"
    c.limb([(0, -0.55, -0.05), (0, 0.10, 0.0)], [0.30, 0.24], M, 0.1)
    c.tint_limb([(0, -0.7, 0.3), (0, -0.25, 0.25)], [0.18, 0.10], L, 0.08)
    c.egg(0, 0.26, 0.05, (0.33, 0.36, 0.33), M, 0.1)
    c.limb([(0, 0.20, 0.24), (0, -0.06, 0.56)], [0.22, 0.135], "#b87038", 0.09)
    c.egg(0, -0.115, 0.58, (0.145, 0.105, 0.13), L, 0.05)
    c.egg(0, -0.05, 0.685, (0.095, 0.062, 0.05), "#23131a", 0.02)
    c.both("cut_limb", [(0, -0.145, 0.71), (0.13, -0.155, 0.62)], 0.012, "#4a2014", k=0.015)
    for s in (1, -1):
        c.limb([(s * 0.27, 0.36, -0.02), (s * 0.48, 0.42, -0.02), (s * 0.70, 0.36, 0.0)], [0.07, 0.125, 0.02], M, 0.04)
        c.cut_limb([(s * 0.36, 0.40, 0.09), (s * 0.60, 0.385, 0.085)], [0.055, 0.02], "#e2b48c", 0.03)
        c.tint(s * 0.215, 0.25, 0.30, (0.13, 0.115, 0.2), L, 0.06)
        c.cut_egg(s * 0.225, 0.25, 0.34, 0.09, "#2a1410", 0.03)
        c.limb([(s * 0.10, 0.355, 0.32), (s * 0.24, 0.375, 0.27), (s * 0.33, 0.32, 0.16)], [0.03, 0.045, 0.02], "#8f5024", 0.03)
    c.limb([(0, 0.58, 0.16), (0, 0.40, 0.33), (0, 0.16, 0.46)], [0.05, 0.05, 0.02], "#7c421c", 0.06)
    c.make(fur((0, 0.05), hairs=11.0), 0.016)
    eyes(0.235, 0.25, 0.265, 0.082, "#5f3210", out=30, lid="#7c421c", mood=-11, shut=-14)
    bone = Clay()
    for s in (1, -1):
        bone.limb([(s * 0.13, 0.50, 0.0), (s * 0.24, 0.74, -0.05), (s * 0.50, 0.92, -0.06), (s * 0.56, 1.16, -0.02)], [0.065, 0.055, 0.045, 0.012], "#dcbf8a", 0.03)
        for a, b, c_ in (((0.20, 0.66), (0.24, 0.80), (0.16, 0.98)), ((0.36, 0.84), (0.36, 1.0), (0.30, 1.18)), ((0.45, 0.89), (0.66, 0.92), (0.80, 1.06)), ((0.24, 0.72), (0.42, 0.66), (0.54, 0.74))):
            bone.limb([(s * a[0], a[1], -0.05), (s * b[0], b[1], 0.0), (s * c_[0], c_[1], 0.05)], [0.045, 0.036, 0.010], "#e8d09c", 0.02)
    bone.make(paint(None, "wood", axis="y", bump=0.3), 0.015)
    collar("#c79a4a", -0.56, 0.36, 0.09)
    tube([(-0.58, -0.56, 0.22), (-0.10, -0.72, 0.46), (0.40, -1.02, 0.44)], 0.05, paint(LEATHER, "cloth"), flat=0.5)
    c = Clay()
    for i in range(5):
        a = math.radians(-60 + 30 * i)
        c.limb([(0.18, -0.80, 0.50), (0.18 + 0.20 * math.sin(a), -0.80 + 0.22 * math.cos(a), 0.52)], [0.03, 0.055], "#e8a92f", 0.02)
    c.make(paint(None, "metal", metallic=0.5), 0.014)


@portrait("boar")
def boar():
    """The guard, in a kettle hat."""
    shoulders("#6b4a2a", 0.98, "cloth")
    c = Clay()
    M, L = "#5d3a2a", "#8a5c42"
    c.egg(0, 0.02, 0, (0.52, 0.50, 0.44), M, 0.1)
    c.limb([(0, 0.05, 0.30), (0, -0.10, 0.66)], [0.27, 0.185], L, 0.1)
    c.egg(0, -0.09, 0.70, (0.20, 0.155, 0.07), "#c98474", 0.03)
    c.both("cut_egg", 0.075, -0.09, 0.765, (0.034, 0.055, 0.05), "#3a1614", k=0.015)
    c.egg(0, -0.30, 0.42, (0.24, 0.13, 0.22), L, 0.05)
    c.both("cut_limb", [(0, -0.235, 0.70), (0.20, -0.23, 0.56), (0.32, -0.15, 0.40)], 0.018, "#2a100e", k=0.02)
    ears(c, 0.42, 0.24, 0.02, (0.12, 0.26), M, "#a8695a", 0.9)
    c.both("limb", [(0.07, 0.20, 0.42), (0.22, 0.20, 0.42), (0.38, 0.26, 0.28)], [0.06, 0.075, 0.03], "#432820", k=0.03)
    c.both("cut_egg", 0.23, 0.10, 0.44, 0.08, "#1c0c0a", k=0.03)
    random.seed(2)
    for s in (1, -1):
        for i in range(9):
            y = 0.10 - 0.075 * i
            c.limb([(s * 0.42, y, 0.10), (s * (0.56 + 0.05 * (i % 2)), y - 0.08, 0.06), (s * (0.68 + 0.05 * (i % 2)), y - 0.20, 0.0)], [0.09, 0.06, 0.008], "#6e4632" if i % 2 else "#4a2c22", 0.02)
    c.make(fur((0, -0.05), hairs=13.0), 0.017)
    eyes(0.23, 0.10, 0.375, 0.068, "#e0902c", out=16, lid="#432820", mood=19, shut=4)
    for s in (1, -1):
        tube([(s * 0.17, -0.26, 0.58), (s * 0.31, -0.24, 0.64), (s * 0.35, -0.02, 0.66)], [0.055, 0.05, 0.010], paint(BONE, "gloss", rough=0.3))
    with at(0, 0.36, 0, rx=6):
        lathe([(0.78, -0.10), (0.80, -0.075), (0.50, 0.05), (0.46, 0.26), (0.30, 0.44), (0.02, 0.50)], steel())
        lathe([(0.475, 0.06), (0.51, 0.08), (0.505, 0.15), (0.465, 0.17)], gold(), smooth=30)
        for i in range(12):
            a = 2 * math.pi * i / 12
            ball(0.035, gold(), 0.66 * math.sin(a), -0.015, 0.66 * math.cos(a))
        tube([(0, 0.10, 0.47), (0, 0.32, 0.41), (0, 0.51, 0)], 0.04, steel())
    collar(LEATHER, -0.62, 0.48, 0.12)
    for i in range(7):
        a = math.radians(-60 + 20 * i)
        ball(0.045, steel(), 0.60 * math.sin(a), -0.66 - 0.06 * math.cos(a), 0.52 * math.cos(a) + 0.02)


@portrait("bear")
def bear():
    """The smith, in a leather cap and apron."""
    shoulders("#e3d2ab", 1.02)
    c = Clay()
    M, L = "#74452a", "#d3a26c"
    c.egg(0, 0.06, 0, (0.55, 0.52, 0.46), M, 0.1)
    for s in (1, -1):
        c.egg(s * 0.44, 0.44, -0.04, (0.18, 0.18, 0.11), M, 0.05)
        c.cut_egg(s * 0.44, 0.44, 0.09, (0.10, 0.10, 0.08), "#b5754a", 0.03)
        for i in range(6):
            a = -0.10 - 0.09 * i
            c.limb([(s * 0.40, a + 0.12, 0.12), (s * (0.54 - 0.02 * i), a, 0.10), (s * (0.64 - 0.045 * i), a - 0.14, 0.04)], [0.12, 0.08, 0.01], "#85522f" if i % 2 else M, 0.03)
    c.egg(0, -0.09, 0.40, (0.27, 0.215, 0.24), L, 0.07)
    c.limb([(0, 0.18, 0.40), (0, 0.02, 0.60)], [0.13, 0.09], "#c08d58", 0.07)
    c.egg(0, 0.02, 0.655, (0.105, 0.075, 0.06), "#1c0f12", 0.02)
    c.cut_limb([(0, -0.03, 0.68), (0, -0.15, 0.66)], 0.013, "#3a1a10", 0.02)
    c.both("cut_limb", [(0, -0.15, 0.655), (0.11, -0.205, 0.61), (0.23, -0.10, 0.52)], 0.020, "#3a1a10", k=0.02)
    c.both("limb", [(0.10, 0.335, 0.40), (0.23, 0.345, 0.37), (0.35, 0.275, 0.28)], [0.04, 0.055, 0.02], "#573018", k=0.03)
    c.both("cut_egg", 0.215, 0.19, 0.44, 0.082, "#1c0c0a", k=0.03)
    c.make(fur((0, 0.0), hairs=13.0), 0.017)
    eyes(0.215, 0.195, 0.385, 0.084, "#a8602a", out=14, lid="#573018", mood=-18, shut=-26)
    c = Clay()
    c.egg(0, 0.44, -0.04, (0.46, 0.26, 0.42), "#94562a", 0.05)
    c.limb([(0.43 * math.cos(a), 0.385 + 0.02 * math.sin(a), 0.40 * math.sin(a) - 0.02) for a in [x * math.pi / 8 for x in range(17)]], 0.055, "#a8683a", 0.03)
    c.make(paint(None, "cloth"), 0.018)
    c = Clay()
    c.egg(0, -1.02, 0.18, (0.52, 0.40, 0.34), "#7d4623", 0.05)
    c.make(paint(None, "cloth"), 0.022)
    for s in (1, -1):
        tube([(s * 0.36, -0.74, 0.42), (s * 0.46, -0.56, 0.24), (s * 0.44, -0.46, -0.05)], 0.065, paint("#7d4623", "cloth"), flat=0.5)
        ball(0.06, gold(), s * 0.35, -0.76, 0.48)
    with at(0.04, -0.76, 0.58, rz=-32, s=0.34):
        box(0.72, 0.42, 0.30, paint(IRON, "metal", metallic=0.5), 0.06)
        rod((0, -0.2, 0), (0, -1.0, 0), 0.10, paint(OAK_PALE, "wood"))


@portrait("griffin")
def griffin():
    """The noble of the hills, plum and gold."""
    shoulders(PLUM, 0.90)
    c = Clay()
    for s in (1, -1):
        # Folded wings: long feathers that open like a fan behind the shoulders, short ones over their roots.
        for i in range(8):
            a, l = math.radians(4 + 10.5 * i), 1.42 - 0.085 * i
            x, y = s * 0.42, -0.66
            c.limb([(x, y, -0.34), (x + s * 0.55 * l * math.sin(a), y + 0.55 * l * math.cos(a), -0.30 + 0.012 * i), (x + s * l * math.sin(a + 0.10), y + l * math.cos(a + 0.10), -0.36 + 0.012 * i)], [0.06, 0.105, 0.02], ("#4e2b1c", "#7d4722")[i % 2], 0.01)
        for i in range(6):
            a, l = math.radians(8 + 14 * i), 0.80
            c.limb([(s * 0.42, -0.62, -0.20), (s * 0.42 + s * l * math.sin(a), -0.62 + l * math.cos(a), -0.20)], [0.09, 0.05], ("#a8672a", "#8f5424")[i % 2], 0.01)
    c.make(fur((0, -0.7), hairs=14), 0.022)
    with at(0, 0, 0, ry=20):
        c = Clay()
        ears(c, 0.24, 0.48, -0.05, (0.10, 0.42), "#c07a2c", "#6e3517", 0.35)
        c.limb([(0, 0.56, 0.18), (0, 0.80, 0.0), (0, 0.72, -0.24)], [0.05, 0.09, 0.02], "#e8b45a", 0.03)
        c.make(fur((0, 0.3)), 0.017)
        raptor("#b87028", "#e8b45a", "#d98a1e", "#e4572a", plume="#8a4a1a")
    collar(GOLD, -0.63, 0.46, 0.07, "metal")
    chain(-0.72, 0.58, BLUE)


@portrait("dragon")
def dragon():
    """The alchemist from under the mountain."""
    shoulders("#54305e", 0.86)
    G, D, L = "#3f8f58", "#256241", "#e3d48c"
    with at(0, 0.02, 0, ry=-30):
        c = Clay()
        c.limb([(0, -0.62, -0.12), (0, -0.2, -0.10), (0, 0.12, 0.0)], [0.34, 0.28, 0.30], G, 0.1)
        for i in range(6):
            c.limb([(-0.13, -0.60 + 0.10 * i, 0.16), (0, -0.62 + 0.10 * i, 0.20), (0.13, -0.60 + 0.10 * i, 0.16)], 0.075, L, 0.012)
        c.egg(0, 0.22, 0.02, (0.36, 0.33, 0.38), G, 0.1)
        c.limb([(0, 0.20, 0.26), (0, 0.10, 0.56), (0, 0.08, 0.74)], [0.24, 0.17, 0.135], "#4aa066", 0.08)
        c.limb([(0, -0.02, 0.20), (0, -0.09, 0.50), (0, -0.09, 0.68)], [0.19, 0.12, 0.085], L, 0.03)
        for s in (1, -1):
            c.egg(s * 0.085, 0.175, 0.80, (0.06, 0.055, 0.06), "#4aa066", 0.03)
            c.cut_egg(s * 0.095, 0.185, 0.85, 0.028, "#0e1c14", 0.015)
            c.cut_limb([(s * 0.05, 0.02, 0.88), (s * 0.17, 0.005, 0.60), (s * 0.27, 0.03, 0.26)], 0.020, "#3a0f14", 0.02)
            c.limb([(s * 0.09, 0.35, 0.40), (s * 0.23, 0.40, 0.30), (s * 0.34, 0.42, 0.08)], [0.05, 0.075, 0.03], D, 0.03)
            c.cut_egg(s * 0.235, 0.275, 0.38, 0.09, "#101a12", 0.03)
            for i in range(4):
                c.limb([(s * 0.28, 0.20 - 0.11 * i, -0.02), (s * (0.44 - 0.02 * i), 0.18 - 0.13 * i, -0.08), (s * (0.60 - 0.03 * i), 0.20 - 0.14 * i, -0.18)], [0.08, 0.06, 0.008], "#d9742c" if i % 2 else "#e8963a", 0.02)
        for i in range(6):
            t = i / 5
            c.limb([(0, 0.52 - 0.10 * t, 0.12 - 0.36 * t), (0, 0.70 - 0.16 * t, 0.02 - 0.42 * t)], [0.07, 0.008], "#e8963a", 0.02)
        random.seed(6)
        for i in range(44):
            # On the skull only, half sunk in it.
            a, b = random.choice((-1, 1)) * random.uniform(0.75, 2.2), random.uniform(-0.9, 1.1)
            c.egg(0.345 * math.sin(a) * math.cos(b), 0.22 + 0.315 * math.sin(b), 0.02 + 0.365 * math.cos(a) * math.cos(b), (0.046, 0.042, 0.042), D if i % 2 else "#57b072", 0.015)
        c.make(paint(None, "gloss", rough=0.4, uneven=0.6), 0.015)
        eyes(0.235, 0.275, 0.295, 0.088, "#ffcf2e", out=28, slit=True, lid="#256241", mood=19, shut=0)
        for s in (1, -1):
            tube([(s * 0.18, 0.46, -0.02), (s * 0.30, 0.72, -0.16), (s * 0.24, 0.96, -0.12)], [0.085, 0.065, 0.010], paint("#ecd9a6", "wood", axis="x", bump=0.8))
            for i, z in enumerate((0.52, 0.64, 0.76)):
                rod((s * (0.185 - 0.03 * i), 0.03, z), (s * (0.19 - 0.03 * i), -0.055, z), 0.026, paint(CREAM), 0.002, n=8)
        tube([(*q, 0.0) for q in ring(0.075, 10, x=0.46, y=-0.02)], 0.022, gold(), closed=True, steps=3)
    collar("#7a4888", -0.60, 0.44, 0.13)
    chain(-0.76, 0.56, "#3aa66a")


@portrait("horse")
def horse():
    """The herald, in his tabard."""
    shoulders("#e2b02c", 0.88)
    collar(BLUE, -0.52, 0.40, 0.13)
    chain(-0.78, 0.58, RED)
    M, L, H = "#e9e2d6", "#fbf6ea", "#3c2a2a"
    with at(-0.04, 0.02, 0, ry=34):
        c = Clay()
        c.limb([(0, -0.80, -0.30), (0, -0.25, -0.20), (0, 0.22, -0.05)], [0.36, 0.29, 0.25], M, 0.1)
        c.egg(0, 0.30, 0.06, (0.28, 0.30, 0.32), M, 0.1)
        c.limb([(0, 0.26, 0.20), (0, 0.02, 0.50), (0, -0.16, 0.68)], [0.245, 0.17, 0.150], L, 0.08)
        c.egg(0, -0.19, 0.72, (0.155, 0.135, 0.13), "#b9a5a0", 0.06)
        c.both("cut_egg", 0.085, -0.13, 0.83, (0.035, 0.045, 0.05), "#2a1614", k=0.02)
        c.both("cut_limb", [(0, -0.245, 0.86), (0.13, -0.235, 0.72)], 0.013, "#4a2a26", k=0.015)
        ears(c, 0.15, 0.52, -0.02, (0.075, 0.27), M, "#b98a80", 0.12, 0.05)
        c.both("limb", [(0.10, 0.37, 0.34), (0.21, 0.40, 0.27), (0.27, 0.34, 0.14)], [0.03, 0.045, 0.02], M, k=0.03)
        c.both("cut_egg", 0.215, 0.275, 0.29, 0.085, "#20100e", k=0.03)
        c.make(fur((0, 0.0), hairs=9.0, bump=0.3), 0.016)
        eyes(0.215, 0.275, 0.225, 0.08, "#5a2f14", out=40, lid="#c9bfb0", mood=-11, shut=0)
        c = Clay()
        random.seed(8)
        for i in range(11):
            y = 0.62 - 0.12 * i
            z = -0.16 - 0.035 * i
            for s in (1, -1):
                c.limb([(0, y, z), (s * 0.19, y - 0.04, z - 0.03), (s * (0.34 + 0.04 * (i % 2)), y - 0.26, z + 0.02)], [0.10, 0.075, 0.010], H if i % 2 else "#54393a", 0.02)
        for x in (-0.09, 0.0, 0.09):
            c.limb([(x * 0.4, 0.62, 0.04), (x, 0.56, 0.26), (x * 1.3, 0.36, 0.40)], [0.07, 0.06, 0.010], H if x else "#54393a", 0.02)
        c.make(fur((0, 0.6), hairs=14.0), 0.017)
        red = paint(RED, "cloth")
        tube([(0.185, -0.03, 0.49), (0, 0.17, 0.60), (-0.185, -0.03, 0.49), (-0.12, -0.17, 0.44), (0.12, -0.17, 0.44)], 0.032, red, closed=True)
        for s in (1, -1):
            tube([(s * 0.185, -0.03, 0.49), (s * 0.27, 0.12, 0.24), (s * 0.25, 0.42, 0.02)], 0.030, red)
            ball(0.055, gold(), s * 0.195, -0.03, 0.50)
        tube([(0.24, 0.42, 0.12), (0, 0.48, 0.36), (-0.24, 0.42, 0.12)], 0.034, red)
        ball(0.06, gold(), 0, 0.485, 0.38)


@portrait("tower", tilt=6, half=1.12, y=0.12)
def tower():
    """The old watchtower: windows that look at you and a gate that grumbles."""
    c = Clay()
    c.egg(0, -1.16, 0, (1.5, 0.40, 0.9), "#6f9a45", 0.1)
    for x, z in ((-0.66, 0.30), (0.72, 0.24), (0.52, 0.44), (-0.44, 0.50)):
        c.egg(x, -0.78, z, (0.17, 0.15, 0.15), "#4f7d36", 0.05)
    c.make(paint(None, "stone"), 0.03)
    s = paint("#d6c7a4", "stone", uneven=0.5)
    lathe([(0.62, -0.95), (0.54, -0.72), (0.50, 0.30), (0.66, 0.44), (0.66, 0.60), (0.02, 0.60)], s, smooth=30)
    random.seed(12)
    for row in range(8):
        y = -0.70 + 0.135 * row
        for i in range(13):
            if random.random() < 0.52:
                a = 2 * math.pi * (i + 0.5 * (row % 2)) / 13
                r = 0.525 - 0.003 * row
                with at(r * math.sin(a), y, r * math.cos(a), ry=math.degrees(a)):
                    box(0.21, 0.105, 0.06, paint(random.choice(("#c9b78f", "#e3d6b4", "#b9aa8c")), "stone"), 0.02)
    for i in range(10):
        a = 2 * math.pi * (i + 0.5) / 10
        with at(0.58 * math.sin(a), 0.69, 0.58 * math.cos(a), ry=math.degrees(a)):
            box(0.23, 0.20, 0.16, s, 0.025)
    lathe([(0.46, 0.58), (0.44, 0.66), (0.02, 1.02)], paint("#b8432a", "wood", grain=5))
    dark = paint("#2a1712", uneven=0, edge=0)
    for x in (-0.21, 0.21):
        with at(x, 0.10, 0.46, ry=x * 95):
            slab([(-0.12, -0.13), (0.12, -0.13), *ring(0.12, 9, 0, 180, 0, 0.05)], 0.10, dark, 0.01)
            ball(0.085, paint("#ffc34a", "glow", power=1.5), 0, 0.0, 0.03, s=(1, 1.25, 0.4))
            ball(0.045, dark, 0.0, -0.01, 0.07, s=(1, 1.3, 0.5))
            with at(0, 0.20, 0.05, rz=-x * 75):
                box(0.32, 0.075, 0.13, paint("#8c7c60", "stone"), 0.02)
    with at(0, -0.22, 0.52):
        box(0.15, 0.24, 0.14, paint("#b9a57c", "stone"), 0.05)
    slab([(-0.24, -0.86), (0.24, -0.86), *ring(0.24, 13, 0, 180, 0, -0.60)], 0.14, dark, 0.01, dome=lambda x, y: 0.50)
    tube([(-0.26, -0.86, 0.57), (-0.26, -0.60, 0.57), (0, -0.34, 0.59), (0.26, -0.60, 0.57), (0.26, -0.86, 0.57)], 0.05, paint("#8c7c60", "stone"))
    for x in (-0.13, 0, 0.13):
        rod((x, -0.40 - abs(x) * 0.5, 0.585), (x, -0.64, 0.585), 0.026, paint(IRON, "metal"), n=8)
    rod((0, 0.98, 0), (0, 1.2, 0), 0.02, paint(OAK, "wood"))


@portrait("ship", tilt=10, turn=-24)
def ship():
    """The cog of the sea traders: a sun on its sail and a carved prow."""
    c = Clay()
    c.egg(0, -1.18, 0, (2.2, 0.42, 1.6), "#1f5f86", 0.1)
    random.seed(1)
    for i in range(9):
        z = -0.6 + 0.2 * i
        c.limb([(-1.4, -0.80 - 0.02 * i, z), (-0.6, -0.72 - 0.02 * i, z + 0.05), (0.2, -0.82 - 0.02 * i, z), (0.9, -0.73 - 0.02 * i, z + 0.05), (1.5, -0.80 - 0.02 * i, z)], 0.07, ("#2d7ca3", "#9fd3d8", "#3a8fb0")[i % 3], 0.05)
    c.make(paint(None, "gloss", rough=0.25), 0.03)
    c = Clay()
    for i in range(5):
        y, w = -0.76 + 0.105 * i, 0.52 + 0.075 * i
        col = ("#7a431f", "#a8622c")[i % 2]
        for s in (1, -1):
            c.limb([(-w - 0.04, y + 0.12 * (i / 4), 0), (-w * 0.6, y, s * (0.14 + 0.035 * i)), (w * 0.5, y, s * (0.15 + 0.035 * i)), (w + 0.06, y + 0.16 * (i / 4), 0)], 0.066, col, 0.01)
    c.limb([(-0.62, -0.62, 0), (0.62, -0.62, 0)], 0.17, "#7a431f", 0.05)
    c.limb([(0.76, -0.24, 0), (0.92, 0.02, 0), (0.90, 0.20, 0), (1.04, 0.22, 0)], [0.09, 0.075, 0.075, 0.03], "#e8a92f", 0.03)
    c.limb([(-0.76, -0.24, 0), (-0.92, 0.04, 0), (-0.80, 0.18, 0)], [0.09, 0.06, 0.04], "#a8622c", 0.03)
    c.make(paint(None, "wood", axis="x"), 0.018)
    for i in range(4):
        with at(-0.42 + 0.28 * i, -0.36, 0.33):
            slab(ring(0.115, 24), 0.05, paint((RED, CREAM)[i % 2], "matte"), 0.015)
            ball(0.04, gold(), 0, 0, 0.04)
    rod((0, -0.60, 0), (0, 0.92, 0), 0.045, paint(OAK, "wood"))
    rod((-0.66, 0.76, 0.06), (0.66, 0.76, 0.06), 0.040, paint(OAK, "wood", axis="x"))

    def belly(x, y):
        return 0.10 + 0.30 * math.cos(1.5 * x) * math.cos(1.9 * (y - 0.24))

    for i in range(5):
        a, b = -0.60 + 0.24 * i, -0.60 + 0.24 * (i + 1)
        slab([(a, 0.74), (b, 0.74), (b * 1.06, -0.20), (a * 1.06, -0.20)], 0.035, paint((CREAM, "#c8402f")[i % 2], "cloth"), 0.004, dome=belly)
    with at(0, 0.28, 0.42):
        for i in range(12):
            with at(rz=30 * i):
                slab([(-0.05, 0.19), (0.05, 0.19), (0, 0.34)], 0.03, gold(), 0.006)
        ball(0.20, gold(), s=(1, 1, 0.35))
        for s in (1, -1):
            ball(0.028, paint(INK, uneven=0), s * 0.07, 0.04, 0.07)
        tube([(-0.08, -0.05, 0.065), (0, -0.09, 0.075), (0.08, -0.05, 0.065)], 0.014, paint(INK, uneven=0))
    slab([(0, 0.96), (0.34, 0.90), (0, 0.80)], 0.03, paint(RED, "cloth"), 0.004)


@portrait("oak")
def oak():
    """The green man of the old wood: a face of bark in a mane of leaves."""
    random.seed(21)
    c = Clay()

    def leaf(x, y, z, a, size, col):
        dx, dy = math.sin(a), math.cos(a)
        px, py = dy, -dx
        c.limb([(x, y, z), (x + dx * size, y + dy * size, z + 0.05)], [0.05, 0.03], col, 0.015)
        for t, w in ((0.30, 0.62), (0.62, 0.55)):
            for s in (1, -1):
                bx, by = x + dx * size * t, y + dy * size * t
                c.limb([(bx, by, z + 0.02), (bx + (s * px * w + dx * 0.35) * size * 0.5, by + (s * py * w + dy * 0.35) * size * 0.5, z + 0.03)], [0.06, 0.05], col, 0.015)

    for n, r, z, size, cols in ((17, 0.52, -0.22, 0.40, ("#2f6335", "#3c7a3c")), (15, 0.44, -0.04, 0.36, ("#4c8f3f", "#3f8040")), (12, 0.36, 0.14, 0.30, ("#7db24a", "#93bf4f"))):
        for i in range(n):
            a = 2 * math.pi * (i + random.uniform(-0.2, 0.2)) / n
            leaf(r * math.sin(a), 0.10 + r * math.cos(a), z, a + random.uniform(-0.25, 0.25), size, cols[i % 2] if i % 5 else "#c98f2e")
    c.make(paint(None, "matte", wash=1.0, uneven=0.7), 0.021)
    c = Clay()
    B, D, L = "#94602f", "#5a3416", "#b98146"
    c.egg(0, 0.06, 0.10, (0.42, 0.50, 0.38), B, 0.1)
    c.limb([(0, -0.40, 0), (0, -1.1, 0)], [0.32, 0.46], B, 0.14)
    c.limb([(0, 0.28, 0.44), (0, -0.02, 0.60)], [0.075, 0.115], L, 0.05)
    c.both("egg", 0.24, -0.06, 0.38, (0.15, 0.11, 0.12), L, k=0.05)
    c.both("limb", [(0.07, 0.26, 0.48), (0.22, 0.34, 0.44), (0.38, 0.30, 0.28)], [0.05, 0.075, 0.03], D, k=0.02)
    c.both("cut_egg", 0.20, 0.165, 0.50, 0.095, "#2a160a", k=0.03)
    c.both("limb", [(0.02, -0.14, 0.54), (0.17, -0.18, 0.50), (0.34, -0.12, 0.36)], [0.055, 0.065, 0.015], "#4c8f3f", k=0.02)
    c.cut_limb([(-0.14, -0.265, 0.50), (0, -0.29, 0.54), (0.14, -0.265, 0.50)], 0.028, "#2a120a", 0.02)
    for i in range(7):
        x = -0.27 + 0.09 * i
        c.limb([(x, -0.32, 0.38), (x * 1.15, -0.56, 0.36), (x * 0.9 + 0.03, -0.80, 0.34)], [0.065, 0.055, 0.012], (D, B, L)[i % 3], 0.02)
    for i in range(12):
        a = 2 * math.pi * i / 12
        c.cut_limb([(0.30 * math.sin(a), 0.08 + 0.36 * math.cos(a), 0.44), (0.44 * math.sin(a), 0.06 + 0.52 * math.cos(a), 0.30)], 0.014, D, 0.03)
    c.make(paint(None, "wood", bump=0.9), 0.016)
    eyes(0.20, 0.165, 0.42, 0.080, "#9ccf4a", out=14, lid="#5a3416", mood=11, shut=-12)
    for x, y in ((-0.52, 0.52), (0.60, 0.36), (0.44, -0.42), (-0.60, -0.26)):
        ball(0.095, paint("#d79a45", "gloss"), x, y - 0.07, 0.26, s=(0.85, 1.2, 0.85))
        ball(0.105, paint("#6b4320", "stone"), x, y + 0.02, 0.26, s=(1, 0.62, 1))


# ---- eight more ----
@portrait("owl")
def owl():
    """The scholar."""
    shoulders("#3a3f6b", 0.90)
    c = Clay()
    M, L = "#8a5f3c", "#f1e0bd"
    c.egg(0, 0.08, 0, (0.56, 0.50, 0.42), M, 0.1)
    c.limb([(0, -0.1, 0), (0, -0.55, 0)], [0.44, 0.44], M, 0.1)
    for s in (1, -1):
        c.limb([(s * 0.30, 0.40, 0.08), (s * 0.50, 0.68, 0.02)], [0.14, 0.012], "#6b4528", 0.05)
        for n, r, w, col in ((20, 0.255, 0.055, "#d9b988"), (15, 0.17, 0.05, L)):
            for i in range(n):
                a = 2 * math.pi * i / n
                c.limb([(s * 0.235, 0.12, 0.40), (s * 0.235 + r * math.sin(a), 0.12 + r * math.cos(a), 0.34)], [0.03, w], col, 0.008)
    for row in range(4):
        for i in range(9):
            x = -0.44 + 0.11 * i + 0.055 * (row % 2)
            y = -0.24 - 0.12 * row
            c.limb([(x, y, 0.42 - 0.9 * x * x), (x, y - 0.13, 0.45 - 0.9 * x * x)], [0.065, 0.02], (L, "#c99f68")[(i + row) % 2], 0.012)
    c.make(fur((0, 0.1), hairs=11), 0.017)
    eyes(0.235, 0.12, 0.42, 0.125, "#f4a51e", out=6, lid="#6b4528", mood=-8, shut=-12)
    c = Clay()
    c.limb([(0, 0.10, 0.44), (0, -0.02, 0.58), (0, -0.16, 0.54)], [0.075, 0.065, 0.010], "#e8a13a", 0.02)
    c.make(paint(None, "gloss"), 0.014)
    for s in (1, -1):
        tube([(s * 0.235 + q[0], 0.12 + q[1], 0.52) for q in ring(0.225, 20)], 0.028, gold(), closed=True, steps=3)
    tube([(-0.03, 0.18, 0.55), (0, 0.23, 0.58), (0.03, 0.18, 0.55)], 0.026, gold())
    with at(0.02, 0.58, -0.02, rx=10, rz=-7):
        lathe([(0.40, -0.12), (0.40, 0.08)], paint("#9b2230", "cloth"))
        with at(0, 0.12, 0, ry=12):
            box(1.06, 0.08, 0.94, paint("#b02a36", "cloth"), 0.03)
        tube([(0, 0.18, 0), (0.34, 0.20, 0.44), (0.42, 0.0, 0.56), (0.42, -0.22, 0.56)], 0.026, gold())
        with at(0.42, -0.24, 0.56):
            lathe([(0.065, -0.18), (0.045, -0.02), (0.02, 0.02)], gold(), n=12)
    collar("#e8dcc0", -0.60, 0.48, 0.09)


@portrait("hare", y=0.12, half=1.08)
def hare():
    """The archer, with a feather and a quiver."""
    shoulders("#a5642a", 0.80)
    for i, x in enumerate((0.44, 0.58, 0.70)):
        rod((x - 0.22, -0.8, -0.35), (x, 0.22 - 0.06 * i, -0.36), 0.024, paint(OAK_PALE, "wood"))
        with at(x - 0.01, 0.16 - 0.06 * i, -0.36, rz=-12):
            slab([(0, -0.12), (0.075, -0.04), (0.075, 0.14), (0, 0.08), (-0.075, 0.14), (-0.075, -0.04)], 0.03, paint((RED, CREAM, RED)[i]), 0.006)
    c = Clay()
    M, L = "#b98d62", "#f8ecd4"
    c.egg(0, 0.10, 0, (0.39, 0.42, 0.38), M, 0.1)
    c.limb([(0, -0.2, -0.05), (0, -0.55, 0)], [0.26, 0.32], L, 0.1)
    for s, bend in ((1, 0.22), (-1, 0.04)):
        c.limb([(s * 0.16, 0.42, -0.02), (s * (0.24 + bend * 0.4), 0.82, -0.02), (s * (0.26 + bend * 1.6), 1.10 - bend * 0.6, 0.02)], [0.10, 0.125, 0.03], M, 0.05)
        c.cut_limb([(s * 0.18, 0.50, 0.10), (s * (0.25 + bend * 0.4), 0.82, 0.12), (s * (0.26 + bend * 1.4), 1.03 - bend * 0.5, 0.08)], [0.045, 0.065, 0.02], "#e8b09a", 0.03)
    c.both("egg", 0.11, -0.10, 0.36, (0.145, 0.12, 0.13), L, k=0.05)
    c.egg(0, -0.25, 0.26, (0.13, 0.09, 0.13), L, 0.05)
    c.limb([(0, 0.24, 0.32), (0, 0.0, 0.44)], [0.13, 0.09], "#c79c70", 0.07)
    c.egg(0, -0.02, 0.505, (0.062, 0.042, 0.04), "#d8756c", 0.015)
    c.cut_limb([(0, -0.06, 0.52), (0, -0.14, 0.50)], 0.012, "#5a2a20", 0.015)
    for s in (1, -1):
        c.tint(s * 0.235, 0.17, 0.32, (0.145, 0.135, 0.2), L, 0.05)
        c.cut_egg(s * 0.235, 0.17, 0.36, 0.10, "#2a1410", 0.03)
        c.limb([(s * 0.10, 0.325, 0.32), (s * 0.24, 0.335, 0.28), (s * 0.35, 0.255, 0.18)], [0.025, 0.04, 0.02], M, 0.03)
        for i in range(3):
            c.limb([(s * 0.30, -0.06 - 0.07 * i, 0.20), (s * 0.46, -0.14 - 0.08 * i, 0.10)], [0.09, 0.012], L if i else M, 0.03)
    c.make(fur((0, 0.0), hairs=12), 0.015)
    for x in (-0.028, 0.028):
        with at(x, -0.175, 0.485):
            box(0.05, 0.10, 0.03, paint(CREAM, uneven=0), 0.01)
    eyes(0.235, 0.175, 0.290, 0.100, "#a05a1e", out=26, lid="#8f6a45", mood=-16, shut=-30)
    hood_down("#3f7a4a", "#234a2c")
    with at(0, -0.76, 0.66):
        slab(ring(0.09), 0.05, gold(), 0.015)


@portrait("cat")
def cat():
    """The lady of the manor: a tall hat with a veil."""
    shoulders("#2c7f86", 0.80)
    c = Clay()
    M, L, D = "#4d4a58", "#f6efe4", "#2c2934"
    with at(0, -0.10, 0):
        c.egg(0, 0.10, 0, (0.45, 0.40, 0.38), M, 0.1)
        ears(c, 0.31, 0.32, 0.02, (0.13, 0.30), M, "#d99a94", 0.35)
        c.both("egg", 0.095, -0.075, 0.355, (0.13, 0.105, 0.12), L, k=0.04)
        c.egg(0, -0.18, 0.28, (0.13, 0.08, 0.12), L, 0.04)
        c.tint_limb([(0, 0.40, 0.3), (0, 0.10, 0.44), (0, -0.05, 0.5)], [0.02, 0.06, 0.11], L, 0.05)
        c.egg(0, 0.02, 0.455, (0.055, 0.038, 0.04), "#d8756c", 0.015)
        c.cut_limb([(0, -0.01, 0.48), (0, -0.07, 0.475)], 0.010, "#5a2a28", 0.01)
        c.both("cut_limb", [(0, -0.07, 0.475), (0.08, -0.11, 0.45), (0.17, -0.07, 0.40)], 0.012, "#5a2a28", k=0.015)
        for s in (1, -1):
            c.cut_egg(s * 0.205, 0.14, 0.36, (0.115, 0.10, 0.1), "#141016", 0.03)
            c.limb([(s * 0.08, 0.235, 0.36), (s * 0.21, 0.275, 0.32), (s * 0.35, 0.235, 0.20)], [0.02, 0.035, 0.02], D, 0.03)
            for i in range(3):
                c.limb([(s * 0.34, 0.02 - 0.09 * i, 0.16), (s * 0.54, -0.06 - 0.10 * i, 0.06)], [0.10, 0.012], M if i < 2 else L, 0.03)
        c.limb([(0, -0.25, -0.02), (0, -0.55, 0)], [0.24, 0.30], L, 0.08)
        c.make(fur((0, 0.0), hairs=12), 0.015)
        eyes(0.205, 0.14, 0.295, 0.096, "#8fd14a", out=16, slit=True, lid="#2c2934", mood=8, shut=0)
        for s in (1, -1):
            for i in range(3):
                tube([(s * 0.16, -0.05 - 0.03 * i, 0.44), (s * 0.40, 0.0 - 0.07 * i, 0.40), (s * 0.60, -0.03 - 0.11 * i, 0.30)], [0.008, 0.007, 0.003], paint(CREAM, uneven=0), n=6)
    with at(0, 0.34, -0.06, rx=-14):
        lathe([(0.27, 0), (0.29, 0.03), (0.055, 0.68), (0.02, 0.70)], paint("#c23a6a", "cloth"))
        lathe([(0.285, 0.0), (0.31, 0.02), (0.29, 0.10), (0.26, 0.10)], gold(), smooth=30)
        for k in (0.30, 0.50):
            r = 0.29 - 0.35 * k
            lathe([(r + 0.0, k), (r + 0.015, k + 0.02), (r - 0.005, k + 0.05)], gold(), smooth=30)
        tube([(0, 0.70, 0), (0.30, 0.52, -0.12), (0.52, 0.10, -0.16), (0.62, -0.45, -0.16)], [0.03, 0.11, 0.16, 0.20], paint("#f6e6ea", "cloth", wash=0.6), flat=0.3)
    collar("#e9d7a4", -0.60, 0.36, 0.07)
    chain(-0.70, 0.46, "#c23a6a")


@portrait("frog", tilt=4)
def frog():
    """The jester."""
    c = Clay()
    for i, col in ((1, "#8a2f7a"), (-1, "#e2ac2a")):
        c.egg(i * 0.36, -1.02, -0.05, (0.52, 0.50, 0.46), col, 0.03)
    for i in range(7):
        a = math.radians(-75 + 25 * i)
        c.limb([(0.26 * math.sin(a), -0.52, 0.26 * math.cos(a)), (0.62 * math.sin(a), -0.76, 0.58 * math.cos(a))], [0.15, 0.03], ("#e2ac2a", "#8a2f7a")[i % 2], 0.02)
    c.make(paint(None, "cloth"), 0.02)
    for i in range(7):
        a = math.radians(-75 + 25 * i)
        ball(0.055, gold(), 0.64 * math.sin(a), -0.80, 0.60 * math.cos(a))
    c = Clay()
    G, L, D = "#76ab3a", "#eee7a4", "#4b7d2a"
    c.egg(0, -0.02, 0.02, (0.58, 0.38, 0.42), G, 0.1)
    c.egg(0, -0.22, 0.12, (0.52, 0.24, 0.36), L, 0.06)
    for s in (1, -1):
        c.egg(s * 0.29, 0.28, 0.14, (0.19, 0.19, 0.18), G, 0.05)
        c.cut_egg(s * 0.29, 0.29, 0.32, 0.13, "#1a2410", 0.02)
        c.tint(s * 0.40, 0.04, 0.32, (0.09, 0.06, 0.2), D, 0.04)
        c.tint(s * 0.16, 0.14, 0.42, (0.05, 0.035, 0.2), D, 0.03)
        c.cut_egg(s * 0.05, 0.06, 0.455, 0.016, "#1a2410", 0.01)
    c.cut_limb([(-0.53, 0.09, 0.18), (-0.34, -0.10, 0.39), (0, -0.18, 0.46), (0.34, -0.10, 0.39), (0.53, 0.09, 0.18)], 0.024, "#4a1f1c", 0.02)
    c.make(paint(None, "gloss", rough=0.32, uneven=0.7), 0.016)
    eyes(0.29, 0.285, 0.225, 0.115, "#e8b81e", out=8, lid="#4b7d2a", mood=-14, shut=-28)
    c = Clay()
    c.limb([(-0.50, 0.24, -0.08), (-0.30, 0.46, -0.10), (0, 0.50, -0.04)], [0.10, 0.17, 0.18], "#e2ac2a", 0.03)
    c.limb([(0.50, 0.24, -0.08), (0.30, 0.46, -0.10), (0, 0.50, -0.04)], [0.10, 0.17, 0.18], "#8a2f7a", 0.03)
    for pts, col in ((((-0.30, 0.50, -0.08), (-0.62, 0.74, -0.06), (-0.84, 0.40, 0.0)), "#e2ac2a"), (((0.30, 0.50, -0.08), (0.62, 0.74, -0.06), (0.84, 0.40, 0.0)), "#8a2f7a"), (((0, 0.52, -0.08), (0.05, 0.80, -0.02), (-0.06, 0.90, 0.20)), "#c03038")):
        c.limb(smooth_path(pts, 6), list(np.linspace(0.20, 0.04, 13)), col, 0.03)
    c.make(paint(None, "cloth"), 0.018)
    for q in ((-0.86, 0.33, 0.02), (0.86, 0.33, 0.02), (-0.08, 0.88, 0.28)):
        ball(0.085, gold(), *q)


@portrait("goose")
def goose():
    """The innkeeper, in a linen cap."""
    shoulders("#b5563a", 0.90)
    with at(0.0, 0, 0, ry=30):
        c = Clay()
        M = "#f7f2e6"
        c.limb([(0, -0.75, -0.12), (0, -0.30, -0.10), (0, 0.08, 0.0)], [0.36, 0.23, 0.25], M, 0.1)
        c.egg(0, 0.22, 0.03, (0.33, 0.33, 0.36), M, 0.1)
        for row in range(4):
            for i in range(9):
                a = math.radians(-100 + 25 * i + 12 * (row % 2))
                y, r = -0.22 - 0.12 * row, 0.22 + 0.045 * row
                c.limb([(r * math.sin(a), y, r * math.cos(a) - 0.10), ((r + 0.05) * math.sin(a), y - 0.16, (r + 0.05) * math.cos(a) - 0.10)], [0.07, 0.015], M if (i + row) % 2 else "#dcd3c4", 0.015)
        c.both("tint", 0.22, -0.0, 0.2, (0.12, 0.08, 0.2), "#f0b39a", 0.08)
        c.both("cut_egg", 0.215, 0.27, 0.27, 0.075, "#e08a2a", k=0.02)
        c.make(fur((0, 0.1), hairs=9, bump=0.35), 0.016)
        eyes(0.215, 0.275, 0.215, 0.080, "#4a86d0", out=38, lid="#e8dcc8", mood=-16, shut=-28)
        c = Clay()
        c.limb([(0, 0.22, 0.30), (0, 0.14, 0.54), (0, 0.06, 0.74)], [0.155, 0.105, 0.075], "#ee8a24", 0.05)
        c.limb([(0, 0.07, 0.28), (0, 0.02, 0.52), (0, -0.02, 0.68)], [0.12, 0.075, 0.05], "#d06f18", 0.015)
        c.both("cut_egg", 0.075, 0.22, 0.52, (0.025, 0.018, 0.05), "#5a2408", k=0.01)
        c.both("cut_limb", [(0.03, 0.045, 0.80), (0.10, 0.075, 0.54), (0.15, 0.13, 0.32)], 0.012, "#6a2c0a", k=0.015)
        c.make(paint(None, "gloss", rough=0.35), 0.014)
        c = Clay()
        c.egg(0, 0.42, -0.10, (0.38, 0.28, 0.36), "#efe4cc", 0.05)
        for i in range(15):
            a = math.radians(-105 + 15 * i)
            c.egg(0.37 * math.sin(a), 0.43 - 0.03 * math.cos(a), 0.33 * math.cos(a) - 0.08, (0.075, 0.09, 0.07), ("#fff8e6", "#e6d8ba")[i % 2], 0.02)
        for s in (1, -1):
            c.limb([(s * 0.35, 0.36, -0.10), (s * 0.27, 0.05, -0.02), (s * 0.06, -0.12, 0.17)], [0.05, 0.045, 0.045], "#efe4cc", 0.02)
        c.make(paint(None, "cloth"), 0.017)
        tube([(0.36 * math.sin(a), 0.48, 0.33 * math.cos(a) - 0.10) for a in [math.radians(-105 + 21 * i) for i in range(11)]], 0.035, paint(BLUE, "cloth"))
    collar("#f3e8d0", -0.66, 0.44, 0.10)
    slab([(-0.36, -0.74), (0.36, -0.74), (0.44, -1.3), (-0.44, -1.3)], 0.05, paint("#f3e8d0", "cloth"), 0.01, dome=lambda x, y: 0.46 - 0.5 * x * x)


@portrait("ram")
def ram():
    """The minstrel, with his lute."""
    shoulders("#c98a2a", 0.88)
    c = Clay()
    random.seed(14)
    W = ("#f2e8d2", "#e2d4b8", "#fbf4e4")
    for i in range(46):
        a = 2.4 * i
        r = 0.50 * math.sqrt((i + 1) / 46)
        c.egg(r * math.sin(a), 0.24 + r * math.cos(a), -0.08 - 0.25 * r, random.uniform(0.11, 0.15), W[i % 3], 0.02)
    c.limb([(0, -0.1, -0.12), (0, -0.55, -0.06)], [0.36, 0.40], W[1], 0.05)
    c.make(paint(None, "matte", wash=1.0), 0.02)
    c = Clay()
    M = "#5b4640"
    c.egg(0, 0.20, 0.10, (0.29, 0.33, 0.28), M, 0.08)
    c.limb([(0, 0.18, 0.26), (0, -0.14, 0.42)], [0.20, 0.145], "#6d554c", 0.08)
    c.egg(0, -0.15, 0.545, (0.085, 0.05, 0.04), "#241616", 0.02)
    c.both("cut_limb", [(0, -0.21, 0.56), (0.12, -0.225, 0.47)], 0.012, "#1c0f0e", k=0.015)
    for s in (1, -1):
        c.limb([(s * 0.26, 0.12, 0.08), (s * 0.44, 0.05, 0.10), (s * 0.56, -0.08, 0.10)], [0.06, 0.085, 0.02], M, 0.03)
        c.cut_egg(s * 0.195, 0.20, 0.32, 0.082, "#150c0c", 0.03)
        c.limb([(s * 0.09, 0.30, 0.33), (s * 0.20, 0.32, 0.29), (s * 0.29, 0.25, 0.18)], [0.03, 0.045, 0.02], "#443430", 0.02)
    c.limb([(0, -0.28, 0.36), (0.02, -0.48, 0.34)], [0.09, 0.012], W[0], 0.03)
    c.make(fur((0, 0.0), hairs=10), 0.015)
    eyes(0.20, 0.20, 0.255, 0.078, "#e8b13a", out=22, lid="#443430", mood=-5, shut=6)
    for s in (1, -1):
        pts = []
        for i in range(12):
            a = math.radians(100 - 38 * i)
            r = 0.30 - 0.017 * i
            pts.append((s * (0.46 + r * math.cos(a)), 0.28 + r * math.sin(a), 0.08 + 0.026 * i))
        tube(pts, list(np.linspace(0.125, 0.02, 12)), paint("#b98f58", "wood", axis="x", bump=1.0, grain=6), steps=6)
    c = Clay()
    c.egg(0.02, 0.60, 0.08, (0.32, 0.12, 0.26), "#3a6fb0", 0.04)
    c.make(paint(None, "cloth"), 0.018)
    c = Clay()
    c.limb([(0.16, 0.62, 0.22), (0.34, 0.86, 0.12), (0.30, 1.06, 0.0)], [0.03, 0.075, 0.012], "#d8402f", 0.02)
    c.make(fur((0.1, 0.6)), 0.016)
    collar("#3a6fb0", -0.60, 0.44, 0.10)
    with at(0.02, -0.98, 0.50, rz=-58):
        c = Clay()
        c.egg(0, 0, 0, (0.30, 0.38, 0.12), "#a8622c", 0.05)
        c.limb([(0, 0.3, 0.03), (0, 0.55, 0.03)], [0.10, 0.05], "#a8622c", 0.08)
        c.cut_egg(0, 0.02, 0.13, (0.10, 0.10, 0.06), "#241010", 0.01)
        c.make(paint(None, "wood"), 0.016)
        with at(0, 0.78, 0.05):
            box(0.09, 0.62, 0.06, paint("#4a2614", "wood"), 0.015)
        for x in (-0.03, 0, 0.03):
            rod((x, -0.25, 0.135), (x * 0.8, 1.05, 0.10), 0.006, paint(CREAM, uneven=0), n=6)
