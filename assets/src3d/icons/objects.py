"""The game's own icons: small painted things. Each function builds one, about -1..1 in x and y."""

import math
import random

from kit import *  # noqa: F403

ICONS = {}


def icon(name, **view):
    def keep(f):
        ICONS[name] = (f, view)
        return f

    return keep


# ---- parts that several things share ----
def card(x, y, z, rz, face=VELLUM, mark=None, w=0.86, h=1.24):
    with at(x, y, z, rz=rz):
        slab(rounded(w, h, 0.10), 0.05, paint(VELLUM, "matte", uneven=0.3), 0.012)
        with at(0, 0, 0.03):
            slab(rounded(w - 0.15, h - 0.15, 0.06), 0.03, paint(face, "matte"), 0.008)
        if mark:
            with at(0, 0, 0.055):
                mark()


def rounded(w, h, r, n=6):
    out = []
    for cx, cy, a in ((w / 2 - r, h / 2 - r, 0), (r - w / 2, h / 2 - r, 90), (r - w / 2, r - h / 2, 180), (w / 2 - r, r - h / 2, 270)):
        out += [(cx + r * math.cos(math.radians(a + 90 * i / n)), cy + r * math.sin(math.radians(a + 90 * i / n))) for i in range(n + 1)]
    return out


def star(r, r2, n=5, a=90):
    return [((r if i % 2 == 0 else r2) * math.cos(math.radians(a + 180 * i / n)), (r if i % 2 == 0 else r2) * math.sin(math.radians(a + 180 * i / n))) for i in range(2 * n)]


def gold(**o):
    return paint(GOLD, "metal", metallic=0.6, rough=0.32, **o)


def iron():
    return paint(IRON, "metal", metallic=0.55, rough=0.42)


def steel():
    return paint(STEEL, "metal", metallic=0.6, rough=0.28)


def oak(c=OAK, axis="y"):
    return paint(c, "wood", axis=axis)


def sword(length=1.9):
    """Point up, the guard at y = 0."""
    b = length * 0.74
    slab([(0.105, 0), (0.085, b - 0.22), (0, b), (-0.085, b - 0.22), (-0.105, 0)], 0.10, steel(), 0.045, segments=1)
    tube([(-0.36, 0.05), (0, -0.02), (0.36, 0.05)], [0.075, 0.06, 0.075], gold())
    rod((0, -0.02, 0), (0, -0.40, 0), 0.062, paint(RED, "cloth"))
    ball(0.11, gold(), 0, -0.48, 0)


def helm(z=0.0):
    """A great helm with a cross of brass."""
    lathe([(0.50, -0.62), (0.53, -0.10), (0.50, 0.32), (0.34, 0.56), (0.02, 0.64)], steel(), bevel=0.02)
    lathe([(0.545, -0.64), (0.56, -0.60), (0.56, -0.50), (0.545, -0.46)], gold(), smooth=30)
    with at(0, 0, 0):
        tube([(0, 0.60, 0.20), (0, 0.32, 0.51), (0, -0.05, 0.545), (0, -0.55, 0.525)], 0.075, gold(), flat=0.5)
    for s in (1, -1):
        tube([(s * 0.08, 0.10, 0.525), (s * 0.26, 0.10, 0.46), (s * 0.44, 0.09, 0.30)], 0.060, paint("#0d0709", uneven=0), flat=0.7)
        for i in range(3):
            ball(0.032, paint("#0d0709", uneven=0), s * (0.16 + 0.10 * (i % 2)), -0.16 - 0.12 * i, 0.50 - 0.05 * (i % 2))
    tube([(0.53 * math.sin(a), 0.21, 0.53 * math.cos(a)) for a in [x * math.pi / 8 for x in range(16)]], 0.045, gold(), closed=True, flat=0.6)


def flame(x, y, z, s=1.0):
    with at(x, y, z, s=s):
        c = Clay()
        c.limb([(0, 0, 0), (0.02, 0.16, 0), (-0.02, 0.40, 0)], [0.13, 0.11, 0.01], "#ffb52e", 0.05)
        c.make(paint("#fff0a8", "glow", power=1.3), 0.02)


# ---- play ----
@icon("dice", tilt=28)
def dice():
    pips = {1: [(0, 0)], 2: [(-1, 1), (1, -1)], 3: [(-1, 1), (0, 0), (1, -1)], 5: [(-1, 1), (1, 1), (0, 0), (-1, -1), (1, -1)], 6: [(-1, 1), (1, 1), (-1, 0), (1, 0), (-1, -1), (1, -1)]}

    def die(size, colour, dots, faces):
        box(size, size, size, paint(colour, "gloss", rough=0.32, uneven=0.45), 0.13 * size)
        h, g = size / 2, size * 0.27
        for (rx, ry), k in faces:
            for a, b in pips[k]:
                with at(rx=rx, ry=ry):
                    ball(size * 0.105, paint(dots, uneven=0, edge=0, wash=0), a * g, b * g, h - size * 0.004, s=(1, 1, 0.25), n=10)

    f = [((0, 0), 5), ((-90, 0), 3), ((0, 90), 6)]
    with at(-0.36, -0.22, 0.25, ry=-28, rz=2):
        die(1.0, BONE, INK, f)
    with at(0.50, 0.40, -0.5, rx=6, ry=-52, rz=14):
        die(0.92, RED, CREAM, [((0, 0), 2), ((-90, 0), 6), ((0, 90), 1)])


@icon("end-turn")
def end_turn():
    """A hand bell: the turn is over."""
    with at(-0.02, -0.08, 0, rz=-24):
        prof = [(0.66, -0.72), (0.69, -0.66), (0.55, -0.46), (0.44, -0.10), (0.38, 0.16), (0.22, 0.32), (0.02, 0.36)]
        lathe(prof, gold(), bevel=0.0)
        lathe([(0.60, -0.50), (0.615, -0.46), (0.58, -0.42)], paint(BRASS, "metal", metallic=0.6), smooth=60)
        ball(0.17, iron(), 0.05, -0.80, 0)
        lathe([(0.11, 0.32), (0.15, 0.38), (0.09, 0.46), (0.13, 0.66), (0.14, 0.86), (0.09, 1.0), (0.02, 1.03)], oak("#7a3f1e"))


@icon("trade", tilt=8)
def trade():
    """Scales: bricks for wood."""
    lathe([(0.44, -0.96), (0.44, -0.88), (0.18, -0.78), (0.085, -0.66), (0.065, 0.62), (0.12, 0.70), (0.02, 0.86)], gold())
    with at(0, 0.60, 0.06, rz=-9):
        tube([(-0.80, 0.0), (-0.40, 0.09), (0, 0.04), (0.40, 0.09), (0.80, 0.0)], [0.06, 0.075, 0.10, 0.075, 0.06], gold())
        ball(0.10, gold(), 0, 0.04, 0.06)
    for s, load in ((-1, "bricks"), (1, "logs")):
        x, top = s * 0.72, 0.60 - s * 0.13
        y = top - 0.86
        for a in (-0.40, 0.40):
            rod((x, top, 0.06), (x + a, y, 0.06), 0.028, paint(BRASS, "metal"), n=8)
        with at(x, y, 0.06):
            lathe([(0.02, -0.24), (0.26, -0.19), (0.44, 0.0), (0.40, 0.01), (0.20, -0.12), (0.02, -0.14)], gold())
            if load == "bricks":
                for a, b in ((-0.15, 0.02), (0.15, 0.02), (0.0, 0.20)):
                    with at(a, b, 0.05, rz=3 * a):
                        box(0.27, 0.16, 0.30, paint("#cf4a2c", "stone"), 0.02)
            else:
                for a, b in ((-0.14, 0.02), (0.14, 0.02), (0.0, 0.25)):
                    rod((a, b, -0.18), (a, b, 0.24), 0.135, oak(axis="z"), bevel=0.01)
                    with at(a, b, 0.24, rx=90):
                        lathe([(0.108, 0), (0.108, 0.012)], paint("#f6d29a"))


@icon("build")
def build():
    """A smith's hammer."""
    with at(0.06, 0.02, 0, rz=-38):
        lathe([(0.10, -1.10), (0.12, -1.02), (0.085, -0.55), (0.075, 0.2), (0.09, 0.80)], oak(OAK_PALE))
        with at(0, 0.52, 0):
            box(0.60, 0.40, 0.42, iron(), 0.06)
            with at(-0.42, 0, 0, rz=90):
                lathe([(0.15, -0.12), (0.24, -0.02), (0.25, 0.16), (0.22, 0.20)], steel(), bevel=0.01)
            slab([(0.28, 0.20), (0.28, -0.20), (0.50, -0.10), (0.74, -0.18), (0.76, -0.10), (0.52, 0.14)], 0.38, steel(), 0.04)
            for y in (-0.21, 0.21):
                with at(0, y, 0):
                    box(0.22, 0.07, 0.46, gold(), 0.02)


@icon("buy")
def buy():
    """A full purse with coins at its foot."""
    c = Clay()
    c.egg(0, -0.30, 0, (0.68, 0.56, 0.54), "#9c4a26", 0.1)
    c.limb([(0, 0.0, 0), (0, 0.34, 0)], [0.46, 0.17], "#9c4a26", 0.2)
    for i in range(11):
        a = 2 * math.pi * i / 11
        c.limb([(0.12 * math.cos(a), 0.36, 0.12 * math.sin(a)), (0.36 * math.cos(a), 0.66 + 0.05 * math.sin(3 * a), 0.36 * math.sin(a))], [0.08, 0.10], "#b25a30", 0.05)
        c.cut_limb([(0.20 * math.cos(a), 0.30, 0.20 * math.sin(a)), (0.62 * math.cos(a), -0.05, 0.50 * math.sin(a))], [0.035, 0.012], None, 0.08)
    c.cut_egg(0, 0.74, 0, (0.24, 0.14, 0.24), "#3a1810", 0.05)
    c.make(paint(None, "cloth"), 0.022)
    tube([(0.20 * math.cos(a), 0.36, 0.20 * math.sin(a)) for a in [x * math.pi / 6 for x in range(12)]], 0.055, gold(), closed=True)
    tube([(0.10, 0.36, 0.20), (0.24, 0.22, 0.42), (0.20, 0.0, 0.55)], 0.035, gold())
    tube([(-0.06, 0.36, 0.22), (-0.10, 0.20, 0.46), (-0.18, 0.08, 0.52)], 0.035, gold())
    for x, y, z, rx, rz in ((0.62, -0.72, 0.46, 20, 0), (0.36, -0.78, 0.66, 74, -14), (-0.50, -0.80, 0.56, 66, 16), (0.70, -0.60, 0.40, 14, 8)):
        with at(x, y, z, rx=rx, rz=rz):
            lathe([(0.21, 0), (0.21, 0.07)], gold(), bevel=0.02)
            lathe([(0.13, 0.05), (0.13, 0.085)], gold(), bevel=0.012)


@icon("robber")
def robber():
    """A hood with nobody to see in it, only two eyes."""
    c = Clay()
    c.egg(0, -0.72, -0.05, (0.86, 0.52, 0.48), "#5a5478", 0.2)
    c.egg(0, 0.16, 0, (0.60, 0.66, 0.56), "#665f88", 0.2)
    c.limb([(0, 0.62, -0.02), (0.06, 0.88, -0.16), (0.20, 0.98, -0.34)], [0.26, 0.13, 0.03], "#665f88", 0.18)
    c.limb([(0.42, -0.24, 0.32), (0.48, 0.22, 0.34), (0.26, 0.60, 0.36), (0, 0.72, 0.38), (-0.26, 0.60, 0.36), (-0.48, 0.22, 0.34), (-0.42, -0.24, 0.32), (0, -0.46, 0.44), (0.42, -0.24, 0.32)], 0.10, "#857da8", 0.05)
    c.cut_egg(0, 0.12, 0.46, (0.39, 0.50, 0.42), "#0e080d", 0.05)
    for s in (1, -1):
        c.cut_limb([(s * 0.16, -0.60, 0.50), (s * 0.40, -1.1, 0.46)], 0.05, None, 0.10)
    c.make(paint(None, "cloth", wash=1.0), 0.022)
    for s in (1, -1):
        ball(0.085, paint("#ffc94a", "glow", power=2.2), s * 0.17, 0.13, 0.34, s=(1.25, 0.72, 0.5))
    with at(0, -0.44, 0.52, rx=-10):
        lathe([(0.13, -0.02), (0.13, 0.02)], gold(), bevel=0.01)
        ball(0.14, gold(), s=(1, 1, 0.45))


@icon("knight")
def knight():
    with at(0, -0.22, 0, ry=-24, s=1.08):
        helm()
    c = Clay()
    for i in range(7):
        t = i / 6
        c.limb([(0.03, 0.42, 0), (0.12 + 0.30 * t, 0.86 - 0.05 * t, -0.05), (0.30 + 0.52 * t, 0.92 - 0.50 * t, -0.12)], [0.09, 0.13, 0.03], RED if i % 2 else "#d0383a", 0.03)
    c.make(paint(None, "fur", centre=(0, 0.4)), 0.02)
    ball(0.10, gold(), 0.03, 0.46, 0.02)


@icon("army")
def army():
    """Crossed swords, in front of a round shield."""
    with at(0, 0.06, -0.22):
        slab(ring(0.62), 0.10, paint("#3f7ad0", "wood"), 0.02, dome=lambda x, y: 0.20 * (1 - (x * x + y * y) / 0.38))
        tube([(*q, 0.02) for q in ring(0.63, 24)], 0.085, gold(), closed=True, steps=3)
    for s in (1, -1):
        with at(s * 0.60, -0.56, 0.24 + s * 0.06, rz=s * 45, s=(1.22, 1, 1.2)):
            sword(2.10)


@icon("discard", tilt=10)
def discard():
    """A card that a dagger pins down."""
    card(-0.12, -0.10, 0, 14, BLUE, w=1.0, h=1.42)
    with at(0.10, -0.02, 0.10, rx=-18, rz=146, s=1.0):
        with at(0, -0.22, 0.25):
            slab([(0.13, 0), (0.10, 0.50), (0, 0.80), (-0.10, 0.50), (-0.13, 0)], 0.10, steel(), 0.045, segments=1)
            tube([(-0.30, 0.02), (0, -0.03), (0.30, 0.02)], [0.085, 0.07, 0.085], gold())
            rod((0, -0.02, 0), (0, -0.42, 0), 0.085, paint(RED, "cloth"))
            ball(0.13, gold(), 0, -0.50, 0)


@icon("hand", tilt=6)
def hand():
    """A fan of three cards."""
    card(-0.42, -0.10, -0.08, 22, "#3f7a4a", w=0.88, h=1.30)
    card(0.0, 0.05, 0.02, 0, RED, w=0.88, h=1.30)

    def mark():
        slab(star(0.24, 0.10, 4), 0.05, gold(), 0.01)

    card(0.42, -0.10, 0.12, -22, BLUE, mark, w=0.88, h=1.30)


@icon("development", tilt=6)
def development():
    """The back of a development card: plum, with a golden star."""

    def mark():
        slab(star(0.38, 0.17, 8), 0.06, gold(), 0.012)
        ball(0.10, paint(RED, "gloss"), 0, 0, 0.03, s=(1, 1, 0.5))

    card(0.10, 0.02, -0.08, -10, "#8a5480", w=1.24, h=1.72)
    card(-0.05, 0, 0.04, 4, PLUM, mark, w=1.24, h=1.72)


@icon("bank", tilt=16, turn=-22)
def bank():
    """The iron-bound chest, a little open."""
    w = oak("#9a5f2e", "x")
    with at(0, -0.42, 0):
        box(1.56, 0.82, 0.98, w, 0.03)
        for x in (-0.62, 0.62):
            with at(x, 0, 0):
                box(0.17, 0.87, 1.04, iron(), 0.025)
        with at(0, 0.38, 0):
            box(1.60, 0.11, 1.03, iron(), 0.02)
    with at(0, 0.02, -0.49, rx=-24):
        n = 14
        arc = [(0.0, 0.0)] + [(0.49 + 0.49 * math.cos(math.pi * i / n), 0.50 * math.sin(math.pi * i / n)) for i in range(n + 1)]
        with at(0, 0, 0, ry=-90):
            slab(arc, 1.56, w, 0.02)
            for x in (-0.62, 0.62):
                with at(0, 0, x):
                    slab([(0.49 + 0.535 * math.cos(math.pi * i / n), 0.545 * math.sin(math.pi * i / n)) for i in range(n + 1)], 0.17, iron(), 0.02)
        with at(0, 0.0, 0.98):
            slab([(-0.15, 0.12), (0.15, 0.12), (0.15, -0.16), (0, -0.26), (-0.15, -0.16)], 0.09, gold(), 0.02)
    random.seed(3)
    for i in range(26):
        with at(random.uniform(-0.62, 0.62), 0.02 + random.uniform(0, 0.13), random.uniform(-0.3, 0.42), rx=random.uniform(-50, 50), rz=random.uniform(-40, 40)):
            lathe([(0.15, 0), (0.15, 0.045)], gold(), bevel=0.01, n=20)


def sandglass(level):
    """Two bulbs in a frame of oak. level: how much of the sand is still above."""
    for y in (-0.86, 0.86):
        with at(0, y, 0):
            lathe([(0.60, -0.09), (0.62, -0.05), (0.62, 0.05), (0.60, 0.09)], oak("#9a5f2e", "x"), smooth=30)
    # Two posts at the sides only: the waist between the bulbs must show at 20 px, or it looks like the lantern.
    for a in (0, math.pi):
        lathe_at(0.55 * math.cos(a), 0.55 * math.sin(a), [(0.05, -0.80), (0.075, -0.5), (0.045, 0), (0.075, 0.5), (0.05, 0.80)], gold())
    # The glass is painted, not seen through: sand where there is sand, a cool sheen where there is air.
    def bulb(y):
        return 0.45 * math.sin(math.pi * min(1, max(0, abs(y) / 0.86) ** 0.85 * 0.78)) + 0.04

    sand = paint("#f2a22e", "matte", uneven=0.5, wash=0.5)
    air = paint("#c4e6ea", "gloss", uneven=0.15, wash=0.35, edge=0.5)
    low, high = -0.78 + 0.62 * (1 - 0.5 * level), 0.14 + 0.44 * level
    for a, b, m in ((-0.78, low, sand), (low, -0.02, air), (-0.02, high, sand), (high, 0.78, air)):
        lathe([(bulb(a + (b - a) * i / 14), a + (b - a) * i / 14) for i in range(15)], m, smooth=70)


def lathe_at(x, z, prof, mat):
    with at(x, 0, z):
        lathe(prof, mat, n=16)


@icon("timer", tilt=8)
def timer():
    with at(rz=-8):
        sandglass(0.9)


@icon("paused", tilt=20, turn=-14)
def paused():
    """The hourglass laid on its side: no sand runs."""
    with at(0, -0.14, 0, rz=82, ry=0, s=0.98):
        sandglass(0.7)


# ---- letters and lists ----
def seal_wax(x, y, z, r=0.20):
    c = Clay()
    with at(x, y, z):
        for i in range(9):
            a = 2 * math.pi * i / 9
            c.egg(r * 0.62 * math.cos(a), r * 0.62 * math.sin(a), 0, (r * 0.48, r * 0.48, 0.06), WAX, 0.05)
        c.egg(0, 0, 0, (r * 0.95, r * 0.95, 0.08), WAX, 0.04)
        c.cut_egg(0, 0, 0.13, (r * 0.62, r * 0.62, 0.09), None, 0.02)
        c.make(paint(None, "gloss", rough=0.3), 0.014)


@icon("log", tilt=8)
def log():
    """The chronicle: a scroll, open."""
    v = paint(VELLUM, "matte", uneven=0.6)
    with at(rz=6):
        pts = [(-0.60, 0.66), (-0.58, 0.2), (-0.62, -0.2), (-0.58, -0.66), (0.58, -0.66), (0.62, -0.2), (0.58, 0.2), (0.60, 0.66)]
        slab(pts, 0.05, v, 0.01)
        for y, s in ((0.72, 1), (-0.72, -1)):
            with at(0, y, 0.06, rz=90):
                lathe([(0.16, -0.72), (0.17, -0.70), (0.17, 0.70), (0.16, 0.72)], v)
                for e in (-1, 1):
                    lathe([(0.02, e * 0.70), (0.09, e * 0.72), (0.09, e * 0.80), (0.13, e * 0.86), (0.08, e * 0.96), (0.01, e * 0.98)], oak("#7a3f1e"))
        ink = paint("#3a2020", uneven=0, edge=0)
        for i, w in enumerate((0.42, 0.36, 0.44, 0.24)):
            y = 0.36 - 0.24 * i
            with at(0.05 - 0.44 + w + (0.10 if i == 0 else 0), y, 0.035):
                box(2 * w - (0.18 if i == 0 else 0), 0.075, 0.02, ink, 0.005)
        with at(-0.40, 0.34, 0.04):
            box(0.17, 0.20, 0.03, paint(RED), 0.01)


@icon("invite", tilt=10)
def invite():
    """A sealed letter."""
    v = paint(VELLUM, "matte", uneven=0.5)
    with at(rz=-7):
        box(1.70, 1.14, 0.10, v, 0.03)
        slab([(-0.83, 0.55), (0.83, 0.55), (0.08, -0.14), (-0.08, -0.14)], 0.05, paint("#fbeecb", uneven=0.3), 0.012, dome=lambda x, y: 0.09)
        for s in (1, -1):
            slab([(s * 0.83, -0.54), (s * 0.83, 0.46), (s * 0.12, -0.12)], 0.03, paint("#e6cf9a", uneven=0.4), 0.008, dome=lambda x, y: 0.055)
        seal_wax(0, -0.10, 0.16, 0.30)


@icon("chat", tilt=10)
def chat():
    """A quill in its ink pot."""
    lathe([(0.42, -0.94), (0.50, -0.84), (0.50, -0.58), (0.38, -0.38), (0.20, -0.30), (0.20, -0.18), (0.28, -0.14), (0.27, -0.08), (0.16, -0.08), (0.14, -0.20)], paint(BLUE, "gloss", rough=0.25))
    lathe([(0.505, -0.76), (0.525, -0.72), (0.525, -0.66), (0.505, -0.62)], gold(), smooth=30)
    with at(-0.02, -0.22, 0, rz=-22):
        tube([(0, 0), (0.02, 0.5), (0.0, 1.16)], [0.035, 0.03, 0.012], paint(BONE))
        c = Clay()
        for i in range(12):
            t = i / 11
            y = 0.30 + 0.86 * t
            w = 0.27 * math.sin(math.pi * (0.16 + 0.80 * t)) + 0.03
            for s in (1, -1):
                c.limb([(0, y, 0), (s * w * 0.7, y + 0.10, 0.02), (s * w, y + 0.24 - 0.06 * t, 0)], [0.045, 0.055, 0.012], CREAM if s < 0 else "#e8d7b4", 0.02)
        c.make(paint(None, "matte", wash=0.7), 0.016)


@icon("rules", tilt=14, turn=-16)
def rules():
    """A book with clasps."""
    with at(rz=-6):
        box(1.30, 1.70, 0.40, paint(RED, "cloth"), 0.05)
        with at(0.05, 0, 0):
            box(1.28, 1.60, 0.30, paint("#f6e7c0", "wood", axis="y", uneven=0.2), 0.01)
        for x in (-0.50, 0.50):
            for y in (-0.70, 0.70):
                with at(x, y, 0.205):
                    slab(star(0.16, 0.11, 4, 45), 0.05, gold(), 0.012)
        with at(0, 0, 0.21):
            slab([(0, 0.40), (0.28, 0), (0, -0.40), (-0.28, 0)], 0.06, gold(), 0.02)
            ball(0.12, paint(BLUE, "gloss"), 0, 0, 0.03, s=(1, 1, 0.6))
        for y in (-0.36, 0.36):
            with at(0.62, y, 0):
                box(0.16, 0.13, 0.46, gold(), 0.02)


# ---- people ----
@icon("bot")
def bot():
    """A wooden automaton with a key on its head."""
    w = oak("#c98a4a")
    lathe([(0.46, -0.62), (0.56, -0.50), (0.58, 0.20), (0.50, 0.46), (0.30, 0.60), (0.02, 0.64)], w)
    for y in (-0.52, 0.30):
        lathe([(0.575, y - 0.055), (0.60, y - 0.04), (0.60, y + 0.04), (0.575, y + 0.055)], gold(), smooth=30)
    for s in (1, -1):
        with at(s * 0.23, 0.02, 0.50, rx=90):
            lathe([(0.17, 0), (0.17, 0.09), (0.13, 0.10)], gold(), smooth=30)
        ball(0.12, paint("#3a1c12", "gloss", uneven=0), s * 0.23, 0.02, 0.57, s=(1, 1, 0.5))
        ball(0.035, paint("#fff6dc", "glow", power=1.6), s * 0.23 - 0.04, 0.07, 0.63)
        with at(s * 0.60, -0.04, 0, rz=90):
            lathe([(0.15, -0.09), (0.15, 0.09)], iron(), bevel=0.02)
    with at(0, -0.32, 0.55):
        box(0.42, 0.11, 0.10, paint("#3a1c12", uneven=0), 0.02)
        for x in (-0.12, 0, 0.12):
            with at(x, 0, 0.05):
                box(0.05, 0.10, 0.03, paint(BONE), 0.005)
    rod((0, 0.60, 0), (0, 0.78, 0), 0.05, iron())
    for s in (1, -1):
        tube([(*q, 0) for q in ring(0.135, 12, x=s * 0.16, y=0.86)], 0.05, gold(), closed=True, steps=4)
    lathe([(0.24, -0.86), (0.24, -0.62)], iron())
    lathe([(0.62, -1.0), (0.58, -0.88), (0.34, -0.80), (0.02, -0.78)], oak("#7a3f1e"))


@icon("guest")
def guest():
    """What a traveller carries: a bundle on a stick."""
    rod((-0.88, -0.86, -0.02), (0.72, 0.74, -0.02), 0.065, oak("#8a5528"), 0.055)
    c = Clay()
    with at(0.34, 0.02, 0.06, rz=-6):
        c.egg(0, -0.34, 0, (0.60, 0.54, 0.46), "#c0322f", 0.1)
        c.limb([(0, 0.0, 0), (0, 0.24, 0)], [0.34, 0.13], "#c0322f", 0.18)
        for a, l in ((-52, 0.52), (48, 0.50), (8, 0.36)):
            x, y = math.sin(math.radians(a)), math.cos(math.radians(a))
            c.limb([(0, 0.26, 0.04), (0.6 * l * x, 0.26 + 0.6 * l * y, 0.10), (l * x, 0.22 + l * y, 0.04)], [0.09, 0.13, 0.025], "#d2453c", 0.03)
        for i in range(7):
            a = math.radians(-66 + 22 * i)
            c.cut_limb([(0.12 * math.sin(a), 0.16, 0.16), (0.62 * math.sin(a), -0.30, 0.52)], [0.03, 0.01], None, 0.07)
        for x, y in ((0, -0.22), (-0.28, -0.36), (0.28, -0.36), (0.0, -0.56), (-0.36, -0.10), (0.36, -0.10), (-0.24, -0.66), (0.24, -0.66)):
            c.tint(x, y, 0.40, (0.075, 0.075, 0.3), CREAM, 0.02)
    c.make(paint(None, "cloth"), 0.02)


@icon("friend", tilt=10)
def friend():
    """Two mugs that meet."""
    for s in (1, -1):
        with at(s * 0.44, -0.14, 0.12 * s, rz=s * 15):
            lathe([(0.36, -0.62), (0.38, -0.58), (0.33, 0.0), (0.36, 0.50), (0.33, 0.52)], oak("#a86a34"))
            for y in (-0.42, 0.28):
                lathe([(0.355, y - 0.06), (0.385, y - 0.05), (0.385, y + 0.05), (0.355, y + 0.06)], iron(), smooth=30)
            tube([(s * 0.34, 0.26), (s * 0.62, 0.22), (s * 0.64, -0.24), (s * 0.35, -0.36)], 0.07, oak("#a86a34"))
            c = Clay()
            random.seed(5 + s)
            for i in range(13):
                a = 2.4 * i
                r = 0.27 * math.sqrt(i / 12)
                c.egg(r * math.cos(a), 0.54 + random.uniform(0, 0.10), r * math.sin(a), random.uniform(0.11, 0.15), CREAM, 0.03)
            c.make(paint(None, "matte", wash=0.6), 0.02)
    for x, y, r in ((0.0, 0.84, 0.07), (-0.16, 0.95, 0.05), (0.18, 0.92, 0.045)):
        ball(r, paint(CREAM), x, y, 0.1)


@icon("spectator", tilt=4)
def spectator():
    """A painted eye, as on the bow of a ship: somebody who only looks."""

    def dome(x, y):
        return 0.20 * math.exp(-2.2 * (x * x + y * y))

    top = [(0.98 * math.cos(a), 0.60 * math.sin(a) ** 1.25) for a in [math.pi * i / 16 for i in range(17)]]
    almond = top + [(x, -y * 0.92) for x, y in reversed(top[1:-1])]
    slab(almond, 0.12, paint("#fbf2dc", "gloss", rough=0.25, uneven=0.25), 0.01, dome=dome)
    tube([(x, y, dome(x, y) + 0.03) for x, y in almond], 0.095, gold(), closed=True, steps=2)
    slab(ring(0.39), 0.10, paint("#2f7fb8", "gloss", rough=0.15, uneven=0.8), 0.02, dome=lambda x, y: dome(x, y) + 0.05)
    for i in range(18):
        a = 2 * math.pi * i / 18
        rod((0.21 * math.cos(a), 0.21 * math.sin(a), 0.29), (0.35 * math.cos(a), 0.35 * math.sin(a), 0.265), 0.014, paint("#9bd8ea", uneven=0), n=6)
    ball(0.20, paint("#0d0709", "gloss", uneven=0, edge=0), 0, 0, 0.24, s=(1, 1, 0.5))
    ball(0.075, paint("#ffffff", "glow", power=1.8), -0.12, 0.14, 0.33, s=(1, 1, 0.5))


@icon("host")
def host():
    """The crown of who opened the room."""
    lathe([(0.66, -0.56), (0.69, -0.52), (0.70, -0.24), (0.67, -0.20), (0.60, -0.22), (0.58, -0.54)], gold(), smooth=30)
    n = 8
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        with at(0.65 * math.sin(a), -0.24, 0.65 * math.cos(a), ry=math.degrees(a)):
            with at(rx=8):
                slab([(-0.24, 0), (0.24, 0), (0.12, 0.34), (0, 0.72), (-0.12, 0.34)], 0.07, gold(), 0.02)
                ball(0.085, paint(CREAM, "gloss"), 0, 0.76, 0)
                ball(0.085, paint((RED, BLUE)[i % 2], "gloss"), 0, 0.20, 0.045, s=(1, 1.3, 0.5))
    lathe([(0.56, -0.40), (0.56, -0.05), (0.42, 0.22), (0.02, 0.32)], paint("#8c1f2a", "cloth"))
    for i in range(12):
        a = 2 * math.pi * i / 12
        ball(0.06, paint(CREAM, "gloss"), 0.70 * math.sin(a), -0.38, 0.70 * math.cos(a))


# ---- honours ----
@icon("points")
def points():
    """A gilded star: a victory point."""

    def dome(x, y):
        return 0.0

    outline = star(0.98, 0.47)
    v = [(x, y, 0.0) for x, y in outline] + [(0, 0, 0.34), (0, 0, -0.2)]
    f = [(i, (i + 1) % 10, 10) for i in range(10)] + [((i + 1) % 10, i, 11) for i in range(10)]
    from kit import _mesh

    with at(rz=-6):
        _mesh(v, f, gold(uneven=0.3), smooth=10, bevel=0.03)


@icon("trophy")
def trophy():
    lathe([(0.40, -0.96), (0.42, -0.88), (0.22, -0.76), (0.09, -0.60), (0.08, -0.46), (0.17, -0.38), (0.08, -0.30), (0.14, -0.20), (0.46, 0.02), (0.58, 0.36), (0.60, 0.80), (0.54, 0.82), (0.50, 0.40), (0.02, 0.10)], gold())
    lathe([(0.605, 0.52), (0.63, 0.55), (0.63, 0.63), (0.605, 0.66)], paint(BRASS, "metal"), smooth=30)
    for i in range(8):
        a = 2 * math.pi * (i + 0.5) / 8
        ball(0.085, paint((RED, BLUE)[i % 2], "gloss"), 0.555 * math.sin(a), 0.30, 0.555 * math.cos(a), s=(1, 1.2, 1))
    for s in (1, -1):
        tube([(s * 0.56, 0.60), (s * 0.90, 0.56), (s * 0.84, 0.14), (s * 0.42, 0.0)], 0.062, gold())
    lathe([(0.52, 0.70), (0.02, 0.70)], paint("#6d1420", "gloss"))


@icon("ranking")
def ranking():
    """A laurel wreath, tied with red."""
    c = Clay()
    for s in (1, -1):
        for i in range(9):
            a = math.radians(-78 + 18.5 * i)
            x, y = s * 0.68 * math.cos(a), 0.70 * math.sin(a)
            for k, out in ((0, 1), (1, -1)):
                d = a + math.pi / 2 - out * 0.65
                q = (x + s * 0.34 * math.cos(d), y + 0.34 * math.sin(d), 0.05 * (1 - 2 * k))
                m = ((x + q[0]) / 2 + s * 0.04 * out * math.cos(a), (y + q[1]) / 2 + 0.04 * out * math.sin(a), 0.07)
                c.limb([(x, y, 0), m, q], [0.03, 0.088, 0.012], "#5e9a4c" if k else "#79b35a", 0.012)
        c.limb([(s * 0.68 * math.cos(math.radians(b)), 0.70 * math.sin(math.radians(b)), 0) for b in range(-86, 76, 16)], 0.03, "#7a5a2a", 0.02)
    c.make(paint(None, "matte", wash=1.0), 0.018)
    red = paint(RED, "cloth")
    ball(0.13, red, 0, -0.72, 0.10)
    for s in (1, -1):
        tube([(0, -0.72, 0.1), (s * 0.16, -0.86, 0.1), (s * 0.30, -1.0, 0.05)], [0.05, 0.09, 0.11], red, flat=0.35)


@icon("road-length", tilt=8)
def road_length():
    """A signpost at a crossing."""
    w = oak("#7a4a24")
    lathe([(0.10, -0.98), (0.095, 0.86), (0.02, 0.98)], w, n=10)
    for y, s, c, tilt_ in ((0.52, 1, "#d8a25c", 5), (0.02, -1, "#c98a4a", -4)):
        with at(0, y, 0.13, rz=s * tilt_):
            slab([(-s * 0.50, 0.20), (s * 0.58, 0.20), (s * 0.90, 0), (s * 0.58, -0.20), (-s * 0.50, -0.20)][:: s or 1], 0.10, oak(c, "x"), 0.02)
            for x in (-0.06, 0.06):
                ball(0.035, iron(), x, 0, 0.055)
            with at(s * 0.30, 0, 0.055):
                box(0.36, 0.06, 0.02, paint("#4a2412", uneven=0, edge=0), 0.005)
    c = Clay()
    c.egg(0, -0.96, 0, (0.52, 0.12, 0.34), "#5f8a3e", 0.1)
    for x, z, r in ((-0.26, 0.20, 0.13), (0.22, 0.24, 0.16), (0.02, 0.30, 0.10)):
        c.egg(x, -0.86, z, r, STONE, 0.03)
    c.make(paint(None, "stone"), 0.02)


# ---- pieces ----
@icon("road", tilt=38, turn=0)
def road():
    """A paved road that winds over the grass."""
    c = Clay()
    c.egg(0, -0.16, 0, (1.0, 0.20, 0.92), "#6f9a45", 0.1)
    for x, z, r in ((-0.62, 0.42, 0.13), (0.66, -0.36, 0.14), (0.74, 0.32, 0.10), (-0.66, -0.36, 0.12)):
        c.egg(x, 0.03, z, r, "#4f7d36", 0.06)
    path = smooth_path([(-0.42, 0.0, 0.92), (-0.10, 0.045, 0.52), (0.34, 0.06, 0.18), (0.10, 0.06, -0.22), (-0.16, 0.05, -0.50), (0.12, 0.0, -0.90)], 5)
    c.tint_limb(path, 0.30, "#7a5a36", 0.05)
    c.make(paint(None, "stone"), 0.022)
    random.seed(4)
    c = Clay()
    for i, q in enumerate(path):
        a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
        n = Vector((-(b - a)[2], 0, (b - a)[0])).normalized()
        for k in (-1, 0, 1):
            o = 0.175 * k + 0.05 * (i % 2)
            c.egg(q[0] + n.x * o, q[1] + 0.035, q[2] + n.z * o, (0.098, 0.05, 0.088), random.choice(("#efe2c0", "#d8c79f", "#c7b48c", "#f6ecd2")), 0.006)
    c.make(paint(None, "stone", wash=1.0), 0.016)


def house(w, h, d, roof, wall="#f0dfb8"):
    box(w, h, d, paint(wall, "stone", uneven=0.4), 0.02)
    beam = oak("#6b3d1c")
    for x in (-w / 2, w / 2):
        with at(x * 0.95, 0, d / 2):
            box(0.09, h, 0.07, beam, 0.01)
    with at(0, h / 2 + 0.34 * w, 0):
        g = 0.36 * w
        with at(0, -g * 0.98, 0):
            slab([(-w / 2, 0), (w / 2, 0), (0, 2 * g)], d * 0.96, paint(wall, "stone", uneven=0.4), 0.01)
        for s in (1, -1):
            for row in range(4):
                t = (row + 0.5) / 4
                a = math.degrees(math.atan2(2 * g, w / 2))
                with at(s * (0.02 + t * (w / 2 + 0.09)), g - 0.03 - t * (2 * g + 0.36 * g), 0, rz=-s * (a - 5)):
                    box(0.27 * w, 0.075, d + 0.22, paint(roof, "wood", axis="z", grain=5), 0.02)


@icon("settlement", tilt=16, turn=-28)
def settlement():
    with at(0, -0.44, 0):
        house(1.12, 0.74, 0.98, "#c0482c")
        with at(0.0, -0.10, 0.50):
            slab([(-0.15, -0.27), (0.15, -0.27), *ring(0.15, 9, 0, 180, 0, 0.12)], 0.06, oak("#5b3517"), 0.01)
        with at(-0.57, 0.02, 0.0, ry=-90):
            box(0.34, 0.30, 0.06, oak("#6b3d1c"), 0.015)
            with at(0, 0, 0.03):
                box(0.24, 0.20, 0.03, paint("#ffc65a", "glow", power=1.1), 0.005)
    with at(0.30, 0.46, -0.20):
        box(0.24, 0.70, 0.24, paint(STONE, "stone"), 0.03)


@icon("city", tilt=14, turn=-24)
def city():
    with at(0.42, -0.52, 0.08, s=0.82):
        house(1.06, 0.70, 0.96, "#c0482c")
        with at(0.0, -0.10, 0.50):
            slab([(-0.15, -0.25), (0.15, -0.25), *ring(0.15, 9, 0, 180, 0, 0.12)], 0.06, oak("#5b3517"), 0.01)
    s = paint("#cfc4ac", "stone", uneven=0.4)
    with at(-0.44, 0, 0):
        lathe([(0.42, -0.82), (0.36, -0.68), (0.34, 0.26), (0.43, 0.34), (0.43, 0.48), (0.02, 0.48)], s, smooth=30)
        for i in range(8):
            a = 2 * math.pi * i / 8
            with at(0.37 * math.sin(a), 0.54, 0.37 * math.cos(a), ry=math.degrees(a)):
                box(0.16, 0.18, 0.11, s, 0.02)
        lathe([(0.32, 0.46), (0.30, 0.50), (0.02, 1.02)], paint("#3a5c9c", "wood", grain=5))
        ball(0.055, gold(), 0, 1.03, 0)
        for y in (-0.08, -0.46):
            with at(0.08, y, 0.36):
                box(0.10, 0.22, 0.05, paint("#1a0f10", uneven=0), 0.01)


# ---- the line to the server, doors ----
def lantern(lit):
    lathe([(0.46, -0.94), (0.48, -0.86), (0.40, -0.76), (0.02, -0.76)], iron(), smooth=30)
    lathe([(0.02, 0.30), (0.46, 0.30), (0.48, 0.36), (0.26, 0.60), (0.12, 0.66), (0.12, 0.74), (0.02, 0.78)], iron(), smooth=30)
    lathe([(0.34, -0.76), (0.36, -0.2), (0.34, 0.30)], paint("#ff9a2a", "glow", power=1.15) if lit else paint("#6b8796", "gloss", uneven=0.6), smooth=60)
    if lit:
        with at(0, -0.50, 0.34):
            flame(0, 0.04, 0.0, 1.15)
    for i in range(6):
        a = 2 * math.pi * (i + 0.5) / 6
        rod((0.38 * math.sin(a), -0.80, 0.38 * math.cos(a)), (0.38 * math.sin(a), 0.32, 0.38 * math.cos(a)), 0.042, iron(), n=8)
    tube([(*q, 0) for q in ring(0.20, 16, x=0, y=0.88)], 0.045, gold(), closed=True, steps=3)


@icon("connection", tilt=10)
def connection():
    lantern(True)


@icon("connection-lost", tilt=10)
def connection_lost():
    """The same lantern, out and fallen, with a last thread of smoke."""
    with at(-0.10, -0.30, 0, rz=68, s=0.90):
        lantern(False)
    smoke = paint("#cfc6c6", "matte", wash=0.4)
    tube([(0.28, 0.12, 0.1), (0.46, 0.34, 0.1), (0.24, 0.58, 0.1), (0.46, 0.80, 0.1), (0.40, 0.98, 0.1)], [0.10, 0.085, 0.075, 0.055, 0.015], smoke)


def door(opened):
    s = paint(STONE, "stone")
    n = 9
    for i in range(n):
        a = math.radians(180 * (i + 0.5) / n)
        with at(0.68 * math.cos(a), 0.18 + 0.68 * math.sin(a), 0, rz=math.degrees(a) - 90):
            box(0.235, 0.26, 0.36, s, 0.035)
    for x in (-0.68, 0.68):
        for i in range(4):
            with at(x, 0.04 - 0.29 * i, 0):
                box(0.27, 0.275, 0.36, s, 0.035)
    leaf = [(-0.55, -0.96), (0.55, -0.96), *ring(0.55, 14, 0, 180, 0, 0.18)]
    if opened:
        with at(0, 0, -0.12):
            slab(leaf, 0.04, paint("#ffcf70", "glow", power=1.1), 0.0)
    with at(-0.55, 0, 0.10, ry=-66 if opened else 0):
        with at(0.55, 0, 0):
            slab(leaf, 0.10, oak("#9a5f2e"), 0.02)
            for x in (-0.18, 0.18):
                with at(x, -0.15, 0.05):
                    box(0.025, 1.56, 0.03, paint("#2a140a", uneven=0, edge=0), 0.002)
            for y in (-0.62, 0.12):
                with at(-0.06, y, 0.06):
                    box(0.90, 0.12, 0.05, iron(), 0.02)
            tube([(*q, 0.10) for q in ring(0.10, 12, x=0.36, y=-0.26)], 0.032, gold(), closed=True, steps=3)


@icon("door-closed", tilt=6)
def door_closed():
    door(False)


@icon("door-open", tilt=6)
def door_open():
    door(True)


@icon("start", tilt=8)
def start():
    """The banner that opens the game."""
    rod((-0.62, -0.98, 0), (-0.62, 0.92, 0), 0.055, oak("#7a4a24"))
    ball(0.10, gold(), -0.62, 0.96, 0)

    def wave(x, y):
        return 0.10 * math.sin(3.6 * x + 1.2)

    slab([(-0.60, 0.80), (0.96, 0.80), (0.58, 0.32), (0.96, -0.16), (-0.60, -0.16)], 0.06, paint("#2f7a4a", "cloth"), 0.01, dome=wave)
    slab([(-0.06 + x, 0.32 + y) for x, y in star(0.34, 0.15)], 0.09, gold(), 0.008, dome=wave)


@icon("harbour")
def harbour():
    """An anchor: the ports."""
    m = iron()
    rod((0, -0.78, 0), (0, 0.56, 0), 0.085, m)
    tube([(-0.72, -0.24), (-0.52, -0.68), (0, -0.88), (0.52, -0.68), (0.72, -0.24)], [0.05, 0.10, 0.12, 0.10, 0.05], m)
    for s in (1, -1):
        slab([(s * 0.76, -0.02), (s * 0.50, -0.34), (s * 0.90, -0.40)], 0.12, m, 0.03)
    rod((-0.46, 0.36, 0), (0.46, 0.36, 0), 0.075, oak("#a86a34", "x"))
    for s in (1, -1):
        ball(0.10, gold(), s * 0.48, 0.36, 0)
    tube([(*q, 0) for q in ring(0.17, 16, x=0, y=0.74)], 0.06, gold(), closed=True, steps=3)
    tube([(0.12, 0.72, 0.12), (0.30, 0.42, 0.18), (-0.02, 0.10, 0.16), (-0.22, -0.18, 0.12), (0.10, -0.44, 0.17), (0.34, -0.62, 0.20)], 0.05, paint("#d9b678", "cloth"))


# ---- faces that players send ----
def mask(brow, mouth, colour="#e9b878", tears=False, shut=False):
    """A carved mask in a jester's hood. brow: how much the inner end rises. mouth: a function."""
    c = Clay()
    c.egg(0, -0.04, 0, (0.76, 0.80, 0.42), colour, 0.05)
    c.egg(0, -0.08, 0.40, (0.115, 0.15, 0.13), colour, 0.10)
    c.both("tint", 0.46, -0.20, 0.32, (0.20, 0.17, 0.3), "#d8683e", 0.16)
    for s in (1, -1):
        c.limb([(s * 0.12, 0.27 + brow, 0.40), (s * 0.32, 0.36, 0.36), (s * 0.50, 0.30 - brow * 0.6, 0.27)], [0.055, 0.070, 0.04], "#5b2c14", 0.02)
    mouth(c)
    c.make(paint(None, "matte", uneven=0.35), 0.018)
    dark = paint("#22100c", "gloss", uneven=0, edge=0)
    for s in (1, -1):
        if shut:
            tube([(s * 0.13, 0.05, 0.42), (s * 0.27, 0.19, 0.42), (s * 0.43, 0.05, 0.35)], [0.045, 0.06, 0.045], dark)
        else:
            ball(0.125, dark, s * 0.27, 0.09, 0.355, s=(0.95, 1.2, 0.5))
            ball(0.042, paint("#fff6dc", "glow", power=1.6), s * 0.27 - 0.04, 0.15, 0.425)
    if tears:
        c = Clay()
        c.limb([(0.40, -0.12, 0.38), (0.42, -0.34, 0.36)], [0.03, 0.10], "#7cc4e8", 0.03)
        c.make(paint(None, "gloss"), 0.014)


def grin(c, half, y, bend, r):
    """A mouth cut into the face, where the face is. bend: how much the corners rise."""
    pts = []
    for i in range(9):
        x = half * (i / 4 - 1)
        yy = y + bend * (x / half) ** 2
        pts.append((x, yy, 0.42 * math.sqrt(1 - (x / 0.76) ** 2 - ((yy + 0.04) / 0.80) ** 2) + 0.02))
    c.cut_limb(pts, [r * (0.45 + 0.55 * math.sin(math.pi * i / 8)) for i in range(9)], "#5a1512", 0.02)


@icon("happy", tilt=2)
def happy():
    def m(c):
        grin(c, 0.40, -0.46, 0.25, 0.10)

    mask(0.13, m, "#f0c068")


@icon("sad", tilt=2)
def sad():
    def m(c):
        grin(c, 0.32, -0.36, -0.17, 0.075)

    mask(0.22, m, "#a9bcd0", tears=True)


@icon("angry", tilt=2)
def angry():
    def m(c):
        c.cut_limb([(-0.29, -0.46, 0.38), (0, -0.38, 0.46), (0.29, -0.46, 0.38)], 0.095, "#4a100e", 0.02)
        for x in (-0.20, -0.07, 0.07, 0.20):
            c.egg(x, -0.36 - 0.25 * x * x, 0.36, (0.055, 0.06, 0.05), CREAM, 0.01)

    mask(-0.20, m, "#d9603c")


@icon("surprised", tilt=2)
def surprised():
    def m(c):
        c.cut_egg(0, -0.42, 0.44, (0.15, 0.20, 0.2), "#4a100e", 0.02)

    mask(0.18, m, "#f3d7a2")


@icon("laughing", tilt=2)
def laughing():
    def m(c):
        c.cut_egg(0, -0.30, 0.42, (0.38, 0.28, 0.2), "#4a100e", 0.02)
        c.egg(0, -0.08, 0.40, (0.40, 0.13, 0.13), "#f0b04a", 0.03)
        c.limb([(-0.27, -0.21, 0.33), (0, -0.23, 0.42), (0.27, -0.21, 0.33)], 0.05, CREAM, 0.01)
        c.egg(0, -0.47, 0.26, (0.18, 0.10, 0.10), "#d8523e", 0.02)

    mask(0.14, m, "#f0b04a", shut=True)


@icon("applause")
def applause():
    """Two gloves that clap."""
    for s, col in ((-1, "#b5713a"), (1, "#d3934f")):
        with at(s * 0.17, -0.10, s * 0.16, rz=-22 - s * 9, s=1.02):
            c = Clay()
            c.egg(0, 0, 0, (0.34, 0.38, 0.15), col, 0.1)
            for i, (x, l) in enumerate(((-0.24, 0.52), (-0.08, 0.64), (0.09, 0.62), (0.24, 0.48))):
                c.limb([(x * 0.9, 0.18, 0), (x * 1.25, 0.24 + l, 0.02)], [0.095, 0.08], col, 0.02)
            c.limb([(s * -0.22, -0.10, 0.06), (s * -0.46, 0.12, 0.10), (s * -0.50, 0.30, 0.10)], [0.12, 0.10, 0.08], col, 0.05)
            c.limb([(0, -0.30, 0), (0, -0.62, 0)], [0.23, 0.33], RED if s > 0 else BLUE, 0.04)
            c.make(paint(None, "matte"), 0.018)
    for a in (62, 88, 114):
        x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
        rod((0.30 + 0.80 * x * 0.95, 0.04 + 0.80 * y, 0), (0.30 + 0.98 * x, 0.04 + 0.98 * y, 0), 0.045, gold(), 0.03)
