"""The five resource cards. The sign stands in the upper left corner, as the initial of a manuscript page does:
in a fanned hand the left third or the top is all a player sees."""
import math

from kit import CREAM, CUT, GOLD, INK, LIME, PANEL, STEEL, TEAL, VERMILION, WOOD, arc, art, card, curve, place, rect, scallop, star, straps
from shared.motifs import DARK, ROCK, SNOW
from shared.resources import sign

TAB = 0.345


def initial(p, kind):
    x0, y1 = PANEL[0], PANEL[3]
    p.fill(rect(x0, y1 - TAB, x0 + TAB, y1), CREAM, 0.024)
    sign(p, kind, x0 + TAB / 2, y1 - TAB / 2, 0.290)


def grass(p, x, y, s, col):
    for lean, h in ((-0.55, 0.75), (0.5, 0.8), (0, 1.0)):
        p.fill([(x - 0.16 * s, y), (x + 0.16 * s, y), (x + lean * s, y + h * s)], col, 0)


# ---- wood ----
def roundel(p, x, y, r, heart):
    p.fill(scallop(x, y, r, 14, 0.055), LIME)
    for i in range(14):
        a = 2 * math.pi * (i + 0.5) / 14
        p.line([(x + r * k * math.cos(a), y + r * k * math.sin(a)) for k in (0.66, 0.84)], 0.013, "#5b8a45")
    p.disc(x, y, r * 0.50, heart)
    p.disc(x, y, r * 0.20, CREAM, 0.012)


def log(p, x0, x1, y, r):
    p.fill(rect(x0, y - r, x1, y + r), "#8f4e26")
    for dx, dy, n in ((0.05, 0.35, 0.20), (0.16, -0.30, 0.24), (0.32, 0.30, 0.14)):
        p.line([(x0 + dx, y + dy * r), (x0 + dx + n, y + dy * r)], 0.013, "#5f3015")
    p.disc(x1, y, r * 0.86, CUT, ry=r)
    p.disc(x1, y, r * 0.52, "#e0ac66", 0, ry=r * 0.62)
    p.disc(x1, y, r * 0.22, "#8f4e26", 0, ry=r * 0.27)


def wood(p):
    for x, y in ((-0.345, 0.12), (0.365, 0.46)):
        p.fill(place(curve([(0, -0.17), (0.075, -0.06), (0.05, 0.08), (0, 0.17), (-0.05, 0.08), (-0.075, -0.06)]), x, y, 1.15), TEAL)
        p.line([(x, y - 0.14), (x, y + 0.10)], 0.014, CREAM)
    straps(p, [curve([(0.06, -0.62), (0.055, -0.25), (0.07, 0.05), (0.12, 0.30)], closed=False), curve([(0.055, -0.22), (-0.06, -0.08), (-0.20, -0.02)], closed=False), curve([(0.06, -0.15), (0.17, -0.06), (0.28, 0.0)], closed=False)], 0.075, WOOD)
    roundel(p, -0.215, -0.045, 0.165, TEAL)
    roundel(p, 0.285, -0.005, 0.145, TEAL)
    roundel(p, 0.115, 0.315, 0.215, VERMILION)
    log(p, -0.50, 0.23, -0.545, 0.105)
    log(p, -0.50, 0.08, -0.345, 0.095)
    straps(p, [[(0.375, -0.70), (0.285, -0.24)]], 0.036, "#d99a55")
    p.fill(curve([(0.325, -0.235), (0.255, -0.215), (0.130, -0.160), (0.115, -0.270), (0.165, -0.375), (0.255, -0.325), (0.315, -0.325)], 6), STEEL)
    p.line(curve([(0.142, -0.180), (0.133, -0.270), (0.172, -0.352)], closed=False), 0.016, CREAM)


# ---- brick ----
def brick(p):
    for i, (x, y) in enumerate(((0.02, 0.51), (0.165, 0.585), (0.315, 0.52))):  # smoke
        p.line([(x + (0.075 - 0.0028 * k) * math.cos(0.36 * k + i), y + (0.065 - 0.0024 * k) * math.sin(0.36 * k + i)) for k in range(22)], 0.022, "#8d4a35")
    dome = arc(0.0, -0.22, 0.385, 0, 180, 40, 0.60)
    p.fill([(0.075, 0.30), (0.225, 0.30), (0.215, 0.46), (0.085, 0.46)], "#a8402a")
    p.fill(rect(0.060, 0.435, 0.240, 0.485), CREAM)
    p.fill([(0.385, -0.46)] + dome + [(-0.385, -0.46)], "#d2603c")
    for k in range(7):  # courses
        y = -0.36 + k * 0.105
        half = 0.385 * math.sqrt(max(0, 1 - max(0, (y + 0.22) / 0.60) ** 2))
        if half < 0.13:
            continue
        p.line([(-half, y), (half, y)], 0.012, "#7d2a1a", round_ends=False)
        for i in range(-3, 4):
            x = (i + 0.5 * (k % 2)) * 0.150
            if abs(x) < half - 0.03:
                p.line([(x, y), (x, y + 0.105)], 0.012, "#7d2a1a", round_ends=False)
    p.line([(0.385, -0.46)] + dome + [(-0.385, -0.46)], closed=True)
    for r, col in ((0.255, "#f3b48c"), (0.200, "#a8402a"), (0.150, INK)):
        p.fill([(r, -0.46)] + arc(0, -0.235, r, 0, 180, 24) + [(-r, -0.46)], col)
    for x, h, w in ((-0.075, 0.20, 0.055), (0.075, 0.19, 0.055), (0.0, 0.29, 0.075)):
        p.fill([(x - w, -0.45), (x + w, -0.45), (x + w * 0.75, -0.45 + h * 0.45), (x + 0.005, -0.45 + h), (x - w * 0.85, -0.45 + h * 0.4)], VERMILION, 0)
        p.fill([(x - w * 0.5, -0.45), (x + w * 0.5, -0.45), (x, -0.45 + h * 0.62)], "#f3c64a", 0)
    for x, y in ((-0.41, -0.675), (-0.135, -0.675), (0.14, -0.675), (-0.27, -0.555), (0.005, -0.555)):
        p.fill(rect(x, y, x + 0.255, y + 0.105), "#c9402a")
        p.line([(x + 0.035, y + 0.074), (x + 0.215, y + 0.074)], 0.020, "#ea7d58", round_ends=False)


# ---- wool ----
def ewe(p, x, y, s, flip=False):
    at = lambda pts, turn=0.0: place(pts, x, y, s, turn, flip)
    for lx in (-0.26, -0.12, 0.10, 0.22):
        p.fill(at([(lx - 0.030, -0.44), (lx + 0.030, -0.44), (lx + 0.034, -0.12), (lx - 0.034, -0.12)]), "#3a2a30", 0)
    p.fill(at(scallop(-0.04, 0.02, 0.385, 14, 0.055, 0.285)), "#fffdf4")
    for cx, cy, r in ((-0.25, 0.08, 0.090), (-0.03, 0.12, 0.095), (-0.14, -0.10, 0.085), (0.09, -0.08, 0.085)):
        p.line(at([(cx + (r - r * 0.036 * i) * math.cos(0.36 * i + 1), cy + (r - r * 0.036 * i) * math.sin(0.36 * i + 1)) for i in range(24)]), 0.019 * max(s, 0.6), "#8794b4")
    p.fill(at(curve([(0.17, 0.22), (0.05, 0.245), (0.0, 0.17), (0.10, 0.135), (0.19, 0.16)])), "#3a2a30")
    p.fill(at(curve([(0.17, 0.27), (0.30, 0.32), (0.40, 0.20), (0.475, 0.02), (0.42, -0.06), (0.31, -0.03), (0.20, 0.09)])), "#3a2a30")
    p.disc(*at([(0.295, 0.155)])[0], 0.043 * s, CREAM, 0, 0.034 * s)
    p.disc(*at([(0.305, 0.155)])[0], 0.019 * s, INK, 0)


def flower(p, x, y, col):
    p.line([(x, y - 0.10), (x, y)], 0.014, "#5b8a45")
    for i in range(5):
        a = math.pi / 2 + 2 * math.pi * i / 5
        p.disc(x + 0.030 * math.cos(a), y + 0.030 * math.sin(a), 0.020, col, 0)
    p.disc(x, y, 0.016, GOLD, 0)


def wool(p):
    p.disc(0.185, 0.475, 0.115, "#f3c64a")
    p.disc(0.185, 0.475, 0.055, VERMILION, 0.014)
    for x, y, s in ((-0.36, 0.17, 0.09), (0.36, 0.17, 0.08), (-0.36, -0.36, 0.09), (0.33, -0.63, 0.10), (-0.10, -0.66, 0.09)):
        grass(p, x, y, s, "#5b8a45")
    ewe(p, -0.015, 0.03, 0.85)
    for x, y, c in ((-0.36, -0.52, VERMILION), (0.375, -0.28, CREAM), (0.02, -0.46, CREAM)):
        flower(p, x, y, c)
    ewe(p, 0.10, -0.47, 0.50, True)


# ---- wheat ----
def ear(p, x, y, h, turn):
    at = lambda pts: place(pts, x, y, h, turn)
    for s in (-1, 1):
        p.line(at([(s * 0.05, 0.72), (s * 0.16, 1.10)]), 0.011, "#8a5514")
    p.line(at([(0, 0.8), (0, 1.16)]), 0.011, "#8a5514")
    for k in range(4):
        for s in (-1, 1):
            grain = place(curve([(0, -0.13), (0.072, -0.02), (0, 0.16), (-0.072, -0.02)], 6), s * 0.105, 0.14 + k * 0.17, 1, -s * 0.55)
            p.fill(at(grain), "#efab1f", 0.016)
    p.fill(at(curve([(0, 0.70), (0.072, 0.83), (0, 1.0), (-0.072, 0.83)], 6)), "#f8cf28", 0.016)


def wheat(p):
    knot = (0.03, -0.335)
    for t in (0.62, 0.40, 0.18, -0.05, -0.28, -0.52):
        end = (knot[0] + math.sin(t) * 0.42, knot[1] - math.cos(t) * 0.34)
        straps(p, [[knot, end]], 0.030, "#e0a83c", 0.014)
    # Turn, length of the stalk, size of the ear. The left ones stay below the initial.
    for t, far, size in ((0.72, 0.36, 0.31), (-0.72, 0.42, 0.32), (0.38, 0.375, 0.33), (-0.42, 0.52, 0.36), (-0.10, 0.60, 0.39)):
        x, y = knot[0] - math.sin(t) * far, knot[1] + math.cos(t) * far
        straps(p, [[knot, (x, y)]], 0.026, "#e0a83c", 0.014)
        ear(p, x, y - 0.01, size, t)
    p.fill([(-0.10, -0.395), (0.14, -0.395), (0.125, -0.275), (-0.085, -0.275)], VERMILION)
    p.line([(-0.09, -0.335), (0.13, -0.335)], 0.016, "#f3c64a", round_ends=False)
    p.fill([(0.08, -0.37), (0.20, -0.52), (0.115, -0.53), (0.045, -0.40)], VERMILION, 0.016)
    blade = arc(-0.24, -0.51, 0.150, 40, 285, 24) + arc(-0.213, -0.525, 0.108, 285, 52, 24)
    p.fill(blade, STEEL)
    straps(p, [[(-0.200, -0.645), (-0.035, -0.625)]], 0.042, WOOD)


# ---- ore ----
def mountain(p, x, y, w, h, snow=True):
    at = lambda pts: place([(a * w, b * h) for a, b in pts], x, y)
    p.fill(at([(-0.5, 0), (0.5, 0), (0, 1)]), ROCK, 0)
    p.fill(at([(0.08, 0), (0.5, 0), (0, 1), (-0.03, 0.72), (0.06, 0.45), (0.0, 0.25)]), DARK, 0)
    if snow:
        p.fill(at([(-0.20, 0.60), (-0.115, 0.50), (-0.04, 0.62), (0.03, 0.49), (0.11, 0.61), (0.20, 0.60), (0, 1)]), SNOW, 0.017)
    p.line(at([(-0.5, 0), (0.5, 0), (0, 1)]), 0.0225, closed=True)


def ore(p):
    for x, y in ((0.36, 0.60), (0.02, 0.63), (0.37, 0.34)):
        p.fill(star(x, y, 0.040, 4, 0.36), CREAM, 0)
    mountain(p, -0.30, -0.30, 0.56, 0.60)
    mountain(p, 0.37, -0.30, 0.52, 0.52)
    mountain(p, 0.07, -0.30, 0.80, 0.90)
    p.fill([(-0.10, -0.31)] + arc(0.05, -0.14, 0.15, 180, 0, 16) + [(0.20, -0.31)], INK, 0)
    straps(p, [[(-0.12, -0.31), (-0.10, -0.03)], [(0.22, -0.31), (0.20, -0.03)]], 0.044, WOOD)
    straps(p, [[(-0.165, -0.015), (0.265, -0.015)]], 0.050, "#c98d4c")
    sign(p, "ore", -0.235, -0.555, 0.335)
    sign(p, "ore", 0.265, -0.590, 0.250)
    sign(p, "ore", 0.045, -0.440, 0.300)
    straps(p, [[(0.395, -0.44), (0.155, -0.17)]], 0.032, "#d99a55")
    p.fill(curve([(0.325, -0.045), (0.245, -0.110), (0.170, -0.185), (0.060, -0.340), (0.115, -0.205), (0.190, -0.105)], 6), "#dfe6f3")


STRIPES = {
    "wood": [("#5c9a62", 0.69), ("#3f7d4e", 0.13), ("#2c5f45", -0.30)],
    "brick": [("#f0b490", 0.69), ("#e0936c", 0.10), ("#b9573a", -0.46)],
    "wool": [("#d6e4a0", 0.69), ("#b9cf76", 0.17), ("#9dbd5e", -0.36)],
    "wheat": [("#f8e6ae", 0.69), ("#f0cc6a", 0.13), ("#d99a35", -0.40)],
    "ore": [("#cdd6ea", 0.69), ("#a4b1d6", 0.13), ("#7787b8", -0.30)],
}
SCENES = {"wood": wood, "brick": brick, "wool": wool, "wheat": wheat, "ore": ore}


def resource_card(p, kind):
    card(p, STRIPES[kind], lambda q: (SCENES[kind](q), initial(q, kind)))


for kind in SCENES:
    art(f"cards/{kind}", (-0.5, -0.75, 0.5, 0.75))(lambda p, kind=kind: resource_card(p, kind))
