"""The icons of the expansion Murallas y Estandartes, in a sheet of their own: only its games load it."""

import math
import random
import sys
from pathlib import Path

from kit import *  # noqa: F403
from objects import gold, iron, oak, seal_wax, star, steel

sys.path.insert(1, str(Path(__file__).resolve().parent.parent / "murallas"))
from glyphs import RAVEN, SIGNS, moved  # noqa: E402  the same signs as on the die and the track

ICONS = {}
PALE, WARM = "#d8ccb0", "#c2b293"
NIGHT = "#3a2f40"


def icon(name, **view):
    def keep(f):
        ICONS[name] = (f, view)
        return f

    return keep


def stone(c=PALE):
    return paint(c, "stone", uneven=0.4)


def dark():
    return paint("#1a0f10", uneven=0, edge=0)


def arch(w, h):
    return [(-w, 0), (w, 0), *ring(w, 11, 0, 180, 0, h)]


# ---- the goods
@icon("tile", tilt=10)
def tile():
    """Glazed tiles, cream and cobalt."""
    glaze, blue, ochre = paint("#f6eeda", "gloss", rough=0.2, uneven=0.25), paint("#1f55a8", "gloss", rough=0.2, uneven=0.35), paint("#e09a2c", "gloss", rough=0.2)
    with at(0.20, 0.16, -0.30, rz=-20):
        box(1.42, 1.42, 0.18, paint("#3f78c0", "gloss", rough=0.25), 0.04)
    with at(-0.10, -0.08, 0.05, rz=8):
        box(1.50, 1.50, 0.20, glaze, 0.05)
        with at(0, 0, 0.105):
            slab(star(0.62, 0.34, 4, 45), 0.05, blue, 0.012)
            slab(star(0.50, 0.22, 4, 0), 0.07, blue, 0.012)
            slab(ring(0.17), 0.11, ochre, 0.015)
            for k in range(4):
                a = 45 + 90 * k
                c = (0.70 * math.copysign(1, math.cos(math.radians(a))), 0.70 * math.copysign(1, math.sin(math.radians(a))))
                slab([c, *ring(0.30, 9, a + 135, a + 225, *c)], 0.05, ochre, 0.01)


@icon("ale", tilt=10, turn=-24)
def ale():
    """A cask on its side, and a full mug before it."""
    w, h = oak("#a8652c", "z"), iron()
    with at(0.02, 0.14, -0.16, rx=90):
        prof = [(0.56, -0.74), (0.66, -0.42), (0.70, 0.0), (0.66, 0.42), (0.56, 0.74)]
        lathe(prof, w)
        lathe([(0.50, 0.735), (0.50, 0.76), (0.02, 0.76)], oak("#d39a58", "x"), smooth=30)
        for y, r in ((-0.62, 0.61), (-0.28, 0.69), (0.28, 0.69), (0.62, 0.61)):
            lathe([(r - 0.01, y - 0.075), (r + 0.035, y - 0.065), (r + 0.035, y + 0.065), (r - 0.01, y + 0.075)], h, smooth=30)
    with at(-0.30, 0.10, 0.62, rx=90):
        lathe([(0.07, 0), (0.07, 0.20)], gold())
    with at(0.48, -0.56, 0.72, s=0.92):
        lathe([(0.30, -0.42), (0.31, -0.38), (0.27, 0.0), (0.30, 0.30)], oak("#d9a05a"))
        for y in (-0.28, 0.14):
            lathe([(0.29, y - 0.05), (0.325, y - 0.04), (0.325, y + 0.04), (0.29, y + 0.05)], gold(), smooth=30)
        tube([(0.28, 0.16), (0.52, 0.12), (0.52, -0.22), (0.29, -0.28)], 0.06, oak("#d9a05a"))
        c = Clay()
        random.seed(5)
        for i in range(13):
            a, r = 2.4 * i, 0.24 * math.sqrt(i / 12)
            c.egg(r * math.cos(a), 0.34 + random.uniform(0, 0.10), r * math.sin(a), random.uniform(0.11, 0.15), CREAM, 0.03)
        c.limb([(-0.16, 0.30, 0.24), (-0.18, 0.06, 0.30)], [0.08, 0.06], CREAM, 0.04)
        c.make(paint(None, "matte", wash=0.5), 0.02)


@icon("steel", tilt=24, turn=-28)
def steel_():
    """Three bars, one on two."""
    m = paint("#aebccb", "metal", metallic=0.6, rough=0.22, uneven=0.35)

    def bar():
        a, b, c, h = 0.84, 0.36, 0.25, 0.42
        v = [(-a, 0, -b), (a, 0, -b), (a, 0, b), (-a, 0, b), (-a + 0.12, h, -c), (a - 0.12, h, -c), (a - 0.12, h, c), (-a + 0.12, h, c)]
        from kit import _mesh

        _mesh(v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, bevel=0.045)
        with at(0, h, 0, rx=-90):
            slab(star(0.17, 0.09, 4, 45), 0.04, gold(), 0.01)

    for z in (-0.40, 0.40):
        with at(0, -0.52, z):
            bar()
    with at(0.02, -0.08, 0.0, ry=9):
        bar()


# ---- the branches: the tool of each
@icon("works")
def works():
    """The trowel of the masons, on a fresh brick."""
    with at(-0.26, -0.70, -0.16, rz=5):
        box(1.20, 0.38, 0.60, paint("#c9522f", "stone"), 0.04)
    with at(0.02, 0.10, 0.22, rz=-42):
        slab([(0, -1.05), (0.50, -0.20), (0.40, 0.04), (-0.40, 0.04), (-0.50, -0.20)], 0.09, steel(), 0.03)
        tube([(0, -0.02, 0.05), (0, 0.16, 0.12), (0, 0.32, 0.12)], 0.065, steel())
        lathe([(0.10, 0.28), (0.13, 0.32), (0.11, 0.48), (0.14, 0.78), (0.13, 0.96), (0.02, 1.02)], paint(BLUE, "gloss", rough=0.3))
        lathe([(0.125, 0.28), (0.145, 0.31), (0.135, 0.38)], gold())


def awning(w, d, a, b, n=5):
    """A striped roof that falls to the viewer, with a tongue under each stripe."""
    for i in range(n):
        x = (i - (n - 1) / 2) * w / n
        m = paint(a if i % 2 == 0 else b, "cloth")
        with at(x, 0, 0, rx=-52):
            box(w / n * 0.985, d, 0.07, m, 0.012)
        y, z = -d / 2 * math.cos(math.radians(52)), d / 2 * math.sin(math.radians(52))
        with at(x, y - 0.02, z):
            slab([(-w / n / 2 * 0.98, 0.05), (w / n / 2 * 0.98, 0.05), *ring(w / n / 2 * 0.98, 9, 0, -180, 0, -0.10)], 0.07, m, 0.012)


@icon("fair", tilt=12)
def fair():
    """A stall with a striped awning."""
    w = oak("#8a5528")
    for x in (-0.76, 0.76):
        rod((x, -0.96, 0.30), (x, 0.20, 0.30), 0.06, w)
        rod((x, -0.96, -0.36), (x, 0.70, -0.36), 0.06, w)
    with at(0, -0.62, 0.06):
        box(1.70, 0.62, 0.72, oak("#a86a34", "x"), 0.03)
        with at(0, 0.34, 0):
            box(1.84, 0.10, 0.86, oak("#c98a4a", "x"), 0.02)
    random.seed(8)
    for i in range(9):
        ball(0.13, paint(("#c8302a", "#e0a02c", "#6f9a45")[i % 3], "gloss", rough=0.3), -0.66 + 0.165 * i, -0.15 + 0.05 * (i % 2), 0.16 + 0.10 * (i % 2))
    with at(0, 0.48, 0.08):
        awning(1.92, 0.98, "#e09a2c", CREAM)
    rod((-0.98, 0.80, -0.32), (0.98, 0.80, -0.32), 0.075, gold())


@icon("watch")
def watch():
    """The horn that calls the guard."""
    pts = [(-0.90, 0.46), (-0.86, 0.02), (-0.56, -0.42), (-0.04, -0.60), (0.44, -0.38), (0.66, 0.06), (0.74, 0.50)]
    rs = [0.055, 0.085, 0.13, 0.19, 0.25, 0.31, 0.38]
    tube(pts, rs, paint("#e9d6a8", "gloss", rough=0.3, uneven=0.7), n=24)

    def band(i, r):
        a, b = pts[i - 1], pts[min(i + 1, len(pts) - 1)]
        with at(*pts[i], 0, rz=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) - 90):
            lathe([(r, -0.075), (r + 0.045, -0.055), (r + 0.045, 0.055), (r, 0.075)], gold(), smooth=30)

    band(2, 0.125)
    band(4, 0.245)
    with at(0.745, 0.52, 0, rz=-10):
        lathe([(0.36, -0.08), (0.43, -0.04), (0.44, 0.06), (0.38, 0.08)], gold(), smooth=40)
        lathe([(0.35, 0.03), (0.02, 0.02)], dark())
    ball(0.085, gold(), -0.90, 0.50, 0)
    tube([(-0.56, -0.26, 0.10), (-0.36, 0.30, 0.10), (0.02, 0.52, 0.10), (0.34, 0.16, 0.16), (0.42, -0.14, 0.18)], 0.042, paint(RED, "cloth"))


# ---- on the board
def cloth_banner(a, b, sign=None, half=0.62, top=0.66, low=-0.62):
    """A cloth on a cross bar, with two tails."""

    def wave(x, y):
        return 0.09 * math.cos(3.1 * x) + 0.05 * math.sin(2.4 * y)

    slab([(-half, top), (half, top), (half, low), (0, low + 0.34), (-half, low)], 0.06, paint(a, "cloth"), 0.01, dome=wave)
    slab([(-half * 0.99, top), (-half * 0.62, top), (-half * 0.62, low + 0.10), (-half * 0.99, low)], 0.09, paint(b, "cloth"), 0.01, dome=wave)
    slab([(half * 0.62, top), (half * 0.99, top), (half * 0.99, low), (half * 0.62, low + 0.10)], 0.09, paint(b, "cloth"), 0.01, dome=wave)
    if sign:
        sign(wave)
    rod((-half - 0.16, top + 0.04, 0.04), (half + 0.16, top + 0.04, 0.04), 0.06, oak("#7a4a24", "x"))
    for s in (1, -1):
        ball(0.10, gold(), s * (half + 0.18), top + 0.04, 0.04)


def spearhead(y=0.80):
    slab([(0, y + 0.40), (0.13, y + 0.12), (0.05, y), (-0.05, y), (-0.13, y + 0.12)], 0.10, steel(), 0.04, segments=1)


@icon("banner", tilt=8)
def banner():
    rod((0, -1.0, -0.06), (0, 0.84, -0.06), 0.06, oak("#7a4a24"))
    spearhead()
    cloth_banner(PLUM, "#e8a92f", lambda wave: slab([(x, y + 0.14) for x, y in star(0.30, 0.13, 4)], 0.12, paint(CREAM, "cloth"), 0.01, dome=wave))


@icon("raid", tilt=8)
def raid():
    """The black cloth of the raven."""
    rod((0, -1.0, -0.06), (0, 0.86, -0.06), 0.06, oak("#5b3517"))
    spearhead()
    wave = lambda x, y: 0.09 * math.cos(3.1 * x) + 0.05 * math.sin(2.4 * y)
    torn = [(-0.84, 0.70), (0.84, 0.70), (0.80, -0.62), (0.56, -0.34), (0.38, -0.80), (0.12, -0.44), (-0.12, -0.92), (-0.34, -0.46), (-0.60, -0.74), (-0.80, -0.40)]
    slab(torn, 0.06, paint(NIGHT, "cloth"), 0.01, dome=wave)
    slab(moved(RAVEN, 0, 0.16, 0.66), 0.12, paint("#f3e6c6", "cloth", uneven=0.3), 0.008, dome=wave)
    rod((-0.98, 0.74, 0.04), (0.98, 0.74, 0.04), 0.065, oak("#7a4a24", "x"))
    for s in (1, -1):
        ball(0.10, paint(RED, "gloss"), s * 1.0, 0.74, 0.04)


def round_tower(r, low, high, teeth=8, m=None):
    m = m or stone()
    lathe([(r * 1.10, low), (r, low + 0.12), (r * 0.96, high - 0.16), (r * 1.18, high - 0.06), (r * 1.18, high + 0.06), (0.02, high + 0.06)], m, smooth=30)
    for i in range(teeth):
        a = 2 * math.pi * (i + 0.5) / teeth
        with at(r * 1.02 * math.sin(a), high + 0.13, r * 1.02 * math.cos(a), ry=math.degrees(a)):
            box(r * 0.44, 0.20, r * 0.32, m, 0.02)


@icon("wall", tilt=14)
def wall():
    """Two towers and the gate between them."""
    s = stone()
    with at(0, -0.26, 0):
        box(1.20, 1.00, 0.36, s, 0.03)
        for x in (-0.36, 0, 0.36):
            with at(x, 0.60, 0.08):
                box(0.21, 0.24, 0.18, s, 0.02)
        with at(0, -0.50, 0.17):
            slab(arch(0.32, 0.34), 0.07, stone("#efe5cb"), 0.02)
            slab(arch(0.23, 0.32), 0.11, dark(), 0.0)
        for x in (-0.12, 0.02, 0.16):
            rod((x - 0.02, -0.48, 0.235), (x - 0.02, 0.0, 0.235), 0.022, iron(), n=8)
    for x in (-0.70, 0.70):
        with at(x, 0, 0.10):
            round_tower(0.33, -0.86, 0.46)
            with at(0, 0.02, 0.31):
                box(0.09, 0.24, 0.06, dark(), 0.01)


def broken_tower():
    s = stone(WARM)
    left = [(-0.66, -0.88), (0.62, -0.88), (0.58, -0.30), (0.36, -0.16), (0.30, 0.06), (0.10, -0.02), (-0.06, 0.34), (-0.20, 0.28), (-0.30, 0.76), (-0.62, 0.84)]
    with at(0, 0, 0.06):
        slab(left, 0.74, s, 0.04)
        with at(-0.02, -0.88, 0.37):
            slab(arch(0.22, 0.34), 0.05, dark(), 0.0)
        with at(-0.38, 0.22, 0.38):
            slab(arch(0.09, 0.20), 0.05, dark(), 0.0)
        ink = paint("#3a2620", uneven=0, edge=0)
        tube([(0.02, 0.20, 0.375), (-0.06, 0.02, 0.38), (0.06, -0.10, 0.38), (0.00, -0.26, 0.38)], [0.035, 0.03, 0.02, 0.008], ink)
        for x, y, w in ((-0.44, -0.10, 0.22), (0.36, -0.56, 0.20), (-0.46, -0.52, 0.18), (0.22, -0.28, 0.16)):
            with at(x, y, 0.37):
                box(w, 0.10, 0.05, stone("#e6dabd"), 0.02)
    random.seed(12)
    for x, y, z, r in ((0.78, -0.80, 0.42, 0.20), (0.46, -0.84, 0.72, 0.16), (-0.70, -0.84, 0.62, 0.18), (0.98, -0.88, 0.16, 0.13)):
        with at(x, y, z, rx=random.uniform(-30, 30), ry=random.uniform(0, 90), rz=random.uniform(-30, 30)):
            box(r * 1.4, r, r * 1.1, s, 0.03)


@icon("ruin", tilt=12, turn=-14)
def ruin():
    """A broken tower that still burns."""
    broken_tower()
    c = Clay()
    c.limb([(0.30, -0.06, 0.10), (0.40, 0.26, 0.10), (0.30, 0.62, 0.08)], [0.21, 0.17, 0.02], "#f0702a", 0.05)
    c.limb([(0.52, -0.16, 0.16), (0.62, 0.08, 0.14), (0.58, 0.30, 0.12)], [0.15, 0.11, 0.02], "#ffb52e", 0.05)
    c.limb([(0.30, -0.08, 0.26), (0.34, 0.12, 0.26), (0.28, 0.32, 0.24)], [0.12, 0.10, 0.01], "#ffd35a", 0.04)
    c.make(paint(None, "glow", power=1.2), 0.02)


@icon("repair", tilt=12, turn=-14)
def repair():
    """The same tower with new stones, a scaffold and a ladder."""
    broken_tower()
    new = stone("#f6ecd2")
    for x, y, w in ((0.16, 0.12, 0.30), (0.40, -0.04, 0.26), (0.04, 0.42, 0.26)):
        with at(x, y, 0.06):
            box(w, 0.19, 0.70, new, 0.03)
    w = oak("#c08a4c")
    for x in (0.10, 0.92):
        rod((x, -0.92, 0.62), (x, 0.86, 0.62), 0.05, w)
    for y in (-0.20, 0.52):
        with at(0.51, y, 0.62):
            box(1.12, 0.09, 0.22, oak("#a86a34", "x"), 0.015)
    rod((0.12, -0.18, 0.66), (0.90, 0.50, 0.66), 0.035, w)
    for x in (-0.62, -0.30):
        rod((x, -0.92, 0.78), (x + 0.22, 0.62, 0.52), 0.045, w)
    for k in range(6):
        t = (k + 0.6) / 6.4
        rod((-0.62 + 0.22 * t, -0.92 + 1.54 * t, 0.78 - 0.26 * t), (-0.30 + 0.22 * t, -0.92 + 1.54 * t, 0.78 - 0.26 * t), 0.035, w)


# ---- honour, action cards, orders
@icon("laurel", tilt=6)
def laurel():
    """A golden wreath around the shield of who held the walls."""
    slab(ring(0.36), 0.12, steel(), 0.03, dome=lambda x, y: 0.18 * (1 - (x * x + y * y) / 0.13))
    tube([(*q, 0.05) for q in ring(0.37, 24)], 0.05, gold(), closed=True, steps=2)
    ball(0.12, gold(), 0, 0, 0.26, s=(1, 1, 0.6))
    c = Clay()
    for s in (1, -1):
        for i in range(8):
            a = math.radians(-74 + 20 * i)
            x, y = s * 0.70 * math.cos(a), 0.72 * math.sin(a)
            for k, out in ((0, 1), (1, -1)):
                d = a + math.pi / 2 - out * 0.62
                far = 0.36 if k == 0 else 0.27
                q = (x + s * far * math.cos(d), y + far * math.sin(d), 0.05 * (1 - 2 * k))
                m = ((x + q[0]) / 2 + s * 0.05 * out * math.cos(a), (y + q[1]) / 2 + 0.05 * out * math.sin(a), 0.08)
                c.limb([(x, y, 0), m, q], [0.030, 0.085 if k == 0 else 0.070, 0.010], "#ffd070" if k == 0 else "#d9962a", 0.008)
    c.make(paint(None, "metal", metallic=0.5, rough=0.32, wash=1.0), 0.018)
    blue = paint(BLUE, "cloth")
    ball(0.13, blue, 0, -0.74, 0.12)
    for s in (1, -1):
        tube([(0, -0.74, 0.12), (s * 0.18, -0.88, 0.12), (s * 0.34, -1.02, 0.06)], [0.05, 0.09, 0.11], blue, flat=0.35)


@icon("edict", tilt=8)
def edict():
    """An action card: a proclamation under a great seal."""
    with at(0.10, 0.04, -0.12, rz=-9):
        slab([(-0.62, 0.92), (0.62, 0.92), (0.62, -0.80), (-0.62, -0.80)], 0.06, paint(BLUE, "cloth"), 0.02)
    with at(-0.04, 0.04, 0.02, rz=4):
        slab([(-0.64, 0.94), (0.64, 0.94), (0.66, -0.66), (0.40, -0.78), (0.14, -0.68), (-0.16, -0.80), (-0.44, -0.70), (-0.64, -0.78)], 0.06, paint(VELLUM, "matte", uneven=0.5), 0.012)
        ink = paint("#3a2020", uneven=0, edge=0)
        with at(0, 0.66, 0.04):
            box(0.86, 0.16, 0.03, paint(RED), 0.01)
        for i, w in enumerate((0.92, 0.80, 0.90)):
            with at((w - 0.92) / 2, 0.38 - 0.20 * i, 0.04):
                box(w, 0.075, 0.02, ink, 0.005)
        for s in (1, -1):
            slab([(s * 0.05 - 0.10, -0.40), (s * 0.05 + 0.10, -0.40), (s * 0.22 + 0.11, -0.98), (s * 0.22, -0.88), (s * 0.22 - 0.11, -0.98)], 0.05, paint(GOLD, "cloth"), 0.01)
        seal_wax(0, -0.38, 0.13, 0.30)


@icon("rally", tilt=20)
def rally():
    """The drum that gets a company on its feet."""
    with at(-0.02, -0.16, 0):
        lathe([(0.70, -0.60), (0.72, -0.54), (0.72, 0.32), (0.70, 0.38)], paint(RED, "gloss", rough=0.4))
        for y in (-0.55, 0.34):
            lathe([(0.71, y - 0.09), (0.79, y - 0.07), (0.79, y + 0.07), (0.71, y + 0.09)], gold(), smooth=30)
        lathe([(0.70, 0.37), (0.02, 0.41)], paint("#f6ead0", "matte", uneven=0.4), smooth=60)
        rope = paint(CREAM, "cloth")
        n = 9
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 0.5) / n
            for u, v in ((a, b), (b, 2 * math.pi * (i + 1) / n)):
                first = u == a
                rod((0.745 * math.sin(u), 0.28 if first else -0.48, 0.745 * math.cos(u)), (0.745 * math.sin(v), -0.48 if first else 0.28, 0.745 * math.cos(v)), 0.028, rope, n=8)
    for s in (1, -1):
        rod((s * 0.10, 0.34, 0.24), (s * 0.80, 0.86, 0.10), 0.05, oak(OAK_PALE), 0.065)
        ball(0.115, oak("#e0b070"), s * 0.10, 0.34, 0.24)


@icon("promote", tilt=6)
def promote():
    """Two golden chevrons on a shield: one rank more."""
    outline = mirror([(0, 0.94), (0.80, 0.86), (0.80, 0.10), (0.62, -0.42), (0, -0.98)])
    dome = lambda x, y: 0.20 * (1 - (x / 0.86) ** 2)
    slab(outline, 0.12, paint(PLUM, "gloss", rough=0.35), 0.03, dome=dome)
    tube([(x, y, dome(x, y) + 0.04) for x, y in outline], 0.07, steel(), closed=True, steps=1)
    for y in (0.02, -0.46):
        slab([(-0.56, y), (-0.56, y + 0.24), (0, y + 0.66), (0.56, y + 0.24), (0.56, y), (0, y + 0.40)], 0.14, gold(), 0.03, dome=lambda a, b: dome(a, b) + 0.05)


@icon("march", tilt=8)
def march():
    """A soldier's boot on its way."""
    c = Clay()
    hide, light = "#8a4d26", "#a8622f"
    c.limb([(-0.30, 0.74, 0), (-0.28, 0.20, 0), (-0.34, -0.40, 0)], [0.35, 0.29, 0.28], hide, 0.10)
    c.limb([(-0.34, -0.48, 0), (0.10, -0.56, 0), (0.60, -0.62, 0)], [0.27, 0.25, 0.18], light, 0.12)
    c.limb([(-0.48, 0.86, 0.02), (-0.08, 0.86, 0.02)], [0.25, 0.25], "#c98a4a", 0.03)
    c.cut_egg(-0.28, 1.08, 0, (0.28, 0.20, 0.20), "#3a1810", 0.04)
    c.make(paint(None, "matte", wash=1.0), 0.02)
    sole = paint("#3a2015")
    slab([(-0.64, -0.92), (0.84, -0.92), (0.86, -0.80), (0.60, -0.76), (-0.64, -0.76)], 0.50, sole, 0.03)
    with at(-0.46, -0.96, 0):
        box(0.42, 0.18, 0.48, sole, 0.03)
    for y, r in ((0.20, 0.32), (-0.24, 0.31)):
        with at(-0.30, y, 0, rz=-6):
            lathe([(r - 0.02, -0.07), (r + 0.02, -0.06), (r + 0.02, 0.06), (r - 0.02, 0.07)], paint("#5b2c14"), smooth=30)
        with at(-0.24, y, r):
            box(0.20, 0.20, 0.06, gold(), 0.02)
    for y, l in ((0.34, 0.42), (0.02, 0.56), (-0.28, 0.36)):
        rod((-0.76 - l, y, 0), (-0.80, y, 0), 0.02, gold(), 0.045)


# ---- the faces of the event die that no branch has
def enamel(ground, sign, ink):
    lathe_disc = ring(0.94, 72)
    slab(lathe_disc, 0.20, paint("#33241f", "wood"), 0.03)
    tube([(*q, 0.10) for q in ring(0.88, 36)], 0.085, gold(), closed=True, steps=2)
    slab(ring(0.83, 64), 0.22, paint(ground, "gloss", rough=0.3, uneven=0.35), 0.01)
    for part in SIGNS[sign]:
        slab(moved(part, 0, 0, 0.66), 0.32, paint(ink, "gloss", rough=0.4, uneven=0.2), 0.012)


@icon("event-march", tilt=6)
def event_march():
    enamel("#f1e5c4", "march", "#241a24")


@icon("event-forced-march", tilt=6)
def event_forced_march():
    enamel("#a3241c", "forced_march", CREAM)


@icon("event-muster", tilt=6)
def event_muster():
    enamel("#f1e5c4", "muster", "#9a5a14")


# ---- the landmarks, as they stand on the table
@icon("landmark-works", tilt=12, turn=-16)
def landmark_works():
    """The clock tower, with the crane still on it."""
    s = stone("#e0d2ae")
    with at(-0.10, 0, 0):
        with at(0, -0.62, 0):
            box(0.70, 0.76, 0.66, s, 0.03)
        with at(0, -0.94, 0):
            box(0.92, 0.14, 0.86, stone(WARM), 0.03)
        with at(0, -0.98, 0.32):
            slab(arch(0.13, 0.26), 0.05, dark(), 0.0)
        with at(0, -0.22, 0):
            box(0.88, 0.09, 0.82, gold(), 0.02)
        with at(0, 0.18, 0):
            box(0.80, 0.74, 0.74, s, 0.03)
        with at(0, 0.58, 0):
            box(0.94, 0.09, 0.88, gold(), 0.02)
        with at(0, 0.18, 0.37):
            with at(rx=90):
                lathe([(0.37, 0), (0.37, 0.06), (0.32, 0.07)], gold(), smooth=30)
            slab(ring(0.31), 0.22, paint("#fff8e4", "gloss", rough=0.3, uneven=0.1, wash=0.3), 0.005)
            ink = dark()
            for k in range(12):
                a = math.radians(30 * k)
                ball(0.028, ink, 0.25 * math.sin(a), 0.25 * math.cos(a), 0.115, s=(1, 1, 0.4), n=8)
            for a, l, w in ((-58, 0.16, 0.050), (58, 0.23, 0.040)):
                with at(0, 0, 0.125, rz=a):
                    slab([(-w, -0.03), (w, -0.03), (w * 0.6, l), (-w * 0.6, l)], 0.03, ink, 0.0)
        with at(0, 0.62, 0, ry=45):
            lathe([(0.60, 0), (0.30, 0.24), (0.02, 0.56)], paint("#5a5660", "wood", grain=5), n=4, smooth=20)
        ball(0.075, gold(), 0, 1.20, 0)
    w = oak("#a86a34")
    rod((0.40, 0.44, 0.30), (0.46, 1.02, 0.30), 0.05, w)
    rod((0.24, 0.92, 0.30), (1.02, 1.00, 0.30), 0.055, w)
    rod((0.94, 0.98, 0.30), (0.94, 0.34, 0.30), 0.022, paint(CREAM, "cloth"), n=8)
    with at(0.94, 0.22, 0.30, ry=20):
        box(0.27, 0.25, 0.27, paint("#c9522f", "stone"), 0.03)


@icon("landmark-fair", tilt=18, turn=-20)
def landmark_fair():
    """The market hall under its striped roof."""
    s = stone("#e0d2ae")
    with at(0, -0.80, 0):
        box(1.84, 0.16, 1.16, stone(WARM), 0.03)
    with at(0, -0.40, -0.06):
        box(1.44, 0.72, 0.76, dark(), 0.0)
    for x in (-0.72, -0.24, 0.24, 0.72):
        for z in (0.42, -0.42):
            with at(x, -0.74, z):
                lathe([(0.085, 0), (0.07, 0.10), (0.07, 0.60), (0.10, 0.72)], s, n=20)
    for x in (-0.48, 0, 0.48):
        with at(x, -0.60, 0.34):
            box(0.28, 0.26, 0.16, paint("#ffc65a", "glow", power=1.0), 0.02)
    n, a, r, top, low, d = 7, 1.04, 0.62, 0.56, -0.06, 0.70
    from kit import _mesh

    for side in (1, -1):
        for i in range(n):
            u0, u1 = (i / n - 0.5) * 2, ((i + 1) / n - 0.5) * 2
            v = [(u0 * a, low, side * d), (u1 * a, low, side * d), (u1 * r, top, 0), (u0 * r, top, 0)]
            v += [(x, y - 0.09, z * 0.94) for x, y, z in v]
            _mesh(v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], paint("#7a4a26" if i % 2 == 0 else CREAM, "cloth"), bevel=0.012)
        v = [(side * a, low, d), (side * a, low, -d), (side * r, top, 0), (side * a * 0.94, low - 0.09, d * 0.94), (side * a * 0.94, low - 0.09, -d * 0.94), (side * r, top - 0.10, 0)]
        _mesh(v, [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], paint("#7a4a26", "cloth"), bevel=0.012)
    rod((-r - 0.06, top + 0.02, 0), (r + 0.06, top + 0.02, 0), 0.065, gold())
    lathe_y = top + 0.02
    with at(0, lathe_y, 0):
        lathe([(0.20, 0), (0.20, 0.18)], paint("#ffc65a", "glow", power=1.0), n=8, smooth=20)
        lathe([(0.28, 0.17), (0.25, 0.24), (0.10, 0.40), (0.02, 0.60)], gold(), n=24)
    for q in (1, -1):
        ball(0.10, gold(), q * (r + 0.06), top + 0.10, 0)


@icon("landmark-watch", tilt=16)
def landmark_watch():
    """The citadel and its beacon."""
    s = stone("#b9ae9c")
    lathe([(0.80, -0.98), (0.70, -0.84), (0.62, -0.10), (0.86, 0.12), (0.88, 0.40), (0.70, 0.40), (0.70, 0.28), (0.02, 0.28)], s, smooth=30)
    lathe([(0.86, 0.10), (0.905, 0.13), (0.905, 0.20), (0.87, 0.22)], gold(), smooth=30)
    for i in range(10):
        a = 2 * math.pi * (i + 0.5) / 10
        with at(0.79 * math.sin(a), 0.50, 0.79 * math.cos(a), ry=math.degrees(a)):
            box(0.30, 0.24, 0.18, s, 0.025)
    with at(0, -0.90, 0.68):
        slab(arch(0.24, 0.32), 0.10, stone("#efe5cb"), 0.02)
        slab(arch(0.16, 0.30), 0.15, dark(), 0.0)
    for x in (-0.36, 0.36):
        with at(x, -0.32, 0.53, ry=x * 90):
            box(0.09, 0.26, 0.10, dark(), 0.01)
    lathe([(0.12, 0.28), (0.12, 0.46), (0.36, 0.60), (0.38, 0.68), (0.02, 0.66)], gold(), smooth=30)
    c = Clay()
    c.limb([(0, 0.70, 0), (0.05, 0.96, 0), (-0.03, 1.32, 0)], [0.30, 0.23, 0.02], "#f0702a", 0.06)
    c.limb([(-0.16, 0.70, 0.12), (-0.20, 0.90, 0.10), (-0.15, 1.06, 0.08)], [0.15, 0.10, 0.02], "#ffb52e", 0.05)
    c.limb([(0.08, 0.70, 0.20), (0.10, 0.86, 0.20), (0.05, 1.04, 0.18)], [0.15, 0.12, 0.02], "#ffd35a", 0.05)
    c.make(paint(None, "glow", power=1.2), 0.02)
