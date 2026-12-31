"""The pictures of the 15 action cards of Murallas y Estandartes. murallas.py puts border, initial and branch around them."""
import math

from development import gate, helmet, paved, tree
from kit import CREAM, CUT, GOLD, GOLD_DARK, INK, LEAF, STEEL, STEEL_LIT, TEAL, VERMILION, WALL, WALL_SHADE, WOOD, WOOD_DARK, arc, bands, curve, place, rect, star, straps
from murallas import COLOUR, YELLOW, action, azulejo, barrel
from shared.murallas import AZURE, BEER, FOAM, good, raven
from shared.resources import sign

SKIN, SHAFT = "#f0cf9c", "#d99a55"
SKY, FIELD, MEADOW = "#a9d3c8", "#b9cf76", "#8fb457"


# ---- small things that several cards use ----
def pick(p, x, y, s, turn, ink=0.018):
    at = lambda pts: place(pts, x, y, s, turn)
    straps(p, [at([(0, -0.50), (0, 0.34)])], 0.080 * s, SHAFT, ink)
    p.fill(at(curve([(-0.46, 0.10), (-0.24, 0.32), (0, 0.40), (0.24, 0.32), (0.46, 0.10), (0.22, 0.20), (0, 0.24), (-0.22, 0.20)], 5)), STEEL_LIT, ink)


def shovel(p, x, y, s, turn, ink=0.018):
    at = lambda pts: place(pts, x, y, s, turn)
    straps(p, [at([(0, -0.15), (0, 0.46)])], 0.080 * s, SHAFT, ink)
    p.fill(at(curve([(-0.17, -0.12), (0.17, -0.12), (0.17, -0.34), (0, -0.52), (-0.17, -0.34)], 4)), STEEL_LIT, ink)


def trowel(p, x, y, s, turn, ink=0.018):
    at = lambda pts: place(pts, x, y, s, turn)
    straps(p, [at([(0, 0.12), (0, 0.26)])], 0.060 * s, STEEL, ink)
    straps(p, [at([(0, 0.26), (0, 0.50)])], 0.120 * s, "#c98d4c", ink)
    p.fill(at([(0, -0.48), (0.25, 0.08), (0.10, 0.17), (-0.10, 0.17), (-0.25, 0.08)]), STEEL_LIT, ink)


def coin(p, x, y, r):
    p.disc(x, y, r, YELLOW, 0.016)
    p.disc(x, y, r * 0.58, None, 0.012, line=GOLD_DARK)


def pennant(p, x, y0, y1, long, col, flip=False, tails=2):
    s = -1 if flip else 1
    straps(p, [[(x, y0), (x, y1)]], 0.030, SHAFT, 0.016)
    h = long * 0.34
    top = y1 - 0.02
    shape = [(0, 0), (long, 0), (long * 0.72, -h), (long, -2 * h), (0, -2 * h)] if tails == 2 else [(0, 0), (long, -h), (0, -2 * h)]
    p.fill([(x + s * (0.016 + a), top + b) for a, b in shape], col, 0.020)
    p.disc(x, y1 + 0.02, 0.028, GOLD, 0.016)


def stones(p, x0, y0, x1, y1, rows, wide, col=WALL):
    """A wall of dressed stone, with joints."""
    p.fill(rect(x0, y0, x1, y1), col, 0.022)
    h = (y1 - y0) / rows
    for j in range(rows):
        y = y0 + j * h
        if j:
            p.line([(x0, y), (x1, y)], 0.012, "#8a6a3c", round_ends=False)
        x = x0 + wide * (0.5 if j % 2 else 1.0)
        while x < x1 - 0.02:
            p.line([(x, y), (x, y + h)], 0.012, "#8a6a3c", round_ends=False)
            x += wide


def flames(p, x, y, s):
    for dx, h, w in ((-0.20, 0.42, 0.17), (0.20, 0.38, 0.17), (0, 0.66, 0.24)):
        p.fill([(x + (dx + a * w) * s, y + b * h * s) for a, b in ((-0.9, 0), (0.9, 0), (0.95, 0.35), (0.35, 0.62), (0.05, 1.0), (-0.30, 0.60), (-0.95, 0.40))], VERMILION, 0)
        p.fill([(x + (dx + a * w * 0.55) * s, y + b * h * 0.62 * s) for a, b in ((-0.9, 0), (0.9, 0), (0.8, 0.40), (0.0, 1.0), (-0.8, 0.40))], YELLOW, 0)


def face(p, x, y, s, look=0.0):
    p.disc(x, y, 0.115 * s, SKIN, 0.018, ry=0.135 * s)
    for k in (-1, 1):
        p.disc(x + (k * 0.045 + look) * s, y + 0.012 * s, 0.016 * s, INK, 0)
    p.line([(x + (look - 0.030) * s, y - 0.062 * s), (x + (look + 0.035) * s, y - 0.062 * s)], 0.013)


# ==== works ====
@action("road-crew", "works", [(SKY, 0), (FIELD, 0.14), (MEADOW, -0.28)], lambda p, x, y: shovel(p, x, y + 0.004, 0.245, -0.75, 0))
def road_crew(p):
    tree(p, 0.10, 0.155, 1.0, VERMILION)
    tree(p, 0.355, 0.160, 1.25, TEAL)
    paved(p, curve([(0.52, 0.06), (0.20, 0.03), (0.02, -0.10), (0.10, -0.28), (0.02, -0.46), (-0.16, -0.80)], 12, closed=False), 0.215)
    p.fill([(-0.02, -0.03), (0.40, -0.03), (0.33, -0.21), (0.06, -0.21)], WOOD, 0.022)  # barrow with stones
    for x, y, r in ((0.09, 0.005, 0.060), (0.30, 0.005, 0.058), (0.20, 0.035, 0.075)):
        p.fill([(x + r * a, y + r * b) for a, b in ((-1, -0.6), (0.9, -0.7), (1, 0.2), (0.3, 0.9), (-0.7, 0.7))], WALL, 0.018)
    p.fill([(-0.02, -0.03), (0.40, -0.03), (0.385, -0.075), (0.0, -0.075)], "#c98d4c", 0.018)
    straps(p, [[(0.36, -0.10), (0.47, -0.14)]], 0.028, WOOD_DARK, 0.014)
    p.disc(0.10, -0.255, 0.078, "#c98d4c", 0.022)
    p.disc(0.10, -0.255, 0.024, INK, 0)
    pick(p, -0.245, -0.400, 0.50, 0.42)
    shovel(p, 0.300, -0.470, 0.46, -0.35)


@action("masons", "works", [(SKY, 0), ("#d6e4a0", -0.02), ("#d9b26a", -0.44)], lambda p, x, y: trowel(p, x, y, 0.235, -0.75, 0))
def masons(p):
    straps(p, [[(0.375, -0.46), (0.375, 0.60)], [(0.02, 0.555), (0.44, 0.555)], [(0.375, 0.36), (0.20, 0.555)]], 0.044, WOOD)  # crane
    p.line([(0.065, 0.54), (0.065, 0.300)], 0.016)
    p.fill(rect(-0.045, 0.165, 0.175, 0.300), WALL, 0.022)
    p.line([(-0.045, 0.215), (0.065, 0.305), (0.175, 0.215)], 0.014)
    stones(p, -0.42, -0.50, 0.30, -0.085, 4, 0.205)
    p.fill(rect(-0.42, -0.085, -0.215, 0.020), WALL, 0.022)
    p.fill(rect(-0.01, -0.085, 0.195, 0.020), "#fdf5df", 0.022)
    p.fill([(-0.40, -0.69), (-0.05, -0.69), (-0.09, -0.565), (-0.36, -0.565)], "#c9d0dc", 0.020)  # mortar
    trowel(p, 0.170, -0.545, 0.42, -1.15)
    p.fill([(-0.31, -0.565), (-0.225, -0.500), (-0.14, -0.565)], "#c9d0dc", 0.016)


@action("good-seam", "works", [("#f0b490", 0), ("#d2764c", 0.18)], lambda p, x, y: pick(p, x, y - 0.005, 0.245, -0.50, 0))
def good_seam(p):
    top = [(-0.5, 0.10), (-0.28, 0.17), (0.0, 0.30), (0.16, 0.36), (0.33, 0.32), (0.5, 0.22)]
    edge = curve(top, 8, closed=False)
    p.fill([(-0.5, -0.8)] + edge + [(0.5, -0.8)], "#b9573a", 0.024)
    for drop, col, w in ((0.20, "#8f3a26", 0.085), (0.60, "#8f3a26", 0.075), (0.82, "#d98a5c", 0.06)):
        p.line([(x, y - drop + 0.02 * math.sin(9 * x)) for x, y in edge], w, col, round_ends=False)
    seam = [(x, y - 0.405 + 0.03 * math.sin(8 * x)) for x, y in edge]
    p.line(seam, 0.200, INK, round_ends=False)  # the seam everybody hopes for
    p.line(seam, 0.160, AZURE, round_ends=False)
    for i, x in enumerate((-0.36, -0.20, -0.05, 0.11, 0.27, 0.40)):
        y = min(seam, key=lambda q: abs(q[0] - x))[1]
        p.fill([(x - 0.045, y), (x, y + 0.062), (x + 0.045, y), (x, y - 0.062)], (FOAM, YELLOW)[i % 2], 0.014)
    pick(p, 0.215, 0.080, 0.60, 0.62)
    for x, y, r in ((-0.02, 0.045, 0.034), (0.055, 0.115, 0.024), (-0.09, 0.105, 0.024)):
        p.fill(star(x, y, r, 4, 0.36), YELLOW, 0)
    p.fill([(-0.13, -0.70), (0.33, -0.70), (0.375, -0.52), (-0.175, -0.52)], WOOD, 0.022)
    for x in (-0.07, 0.10, 0.27):
        good(p, "tile", x, -0.495, 0.175)
    p.line([(-0.16, -0.605), (0.35, -0.605)], 0.016, WOOD_DARK, round_ends=False)


def turn_sign(p, x, y):
    """A way that bends off to an arrow."""
    p.line([(x - 0.07, y - 0.10), (x - 0.07, y + 0.035), (x + 0.03, y + 0.035)], 0.038, CREAM, round_ends=False)
    p.fill([(x + 0.02, y + 0.095), (x + 0.105, y + 0.035), (x + 0.02, y - 0.025)], CREAM, 0)
    for k in range(2):
        p.disc(x + 0.02 + 0.055 * k, y - 0.08, 0.014, YELLOW, 0)


@action("new-route", "works", [(SKY, 0), (FIELD, 0.20), (MEADOW, -0.26)], turn_sign)
def new_route(p):
    for k in range(6):  # what is left of the old way
        x, y = -0.115 - 0.058 * k, -0.265 + 0.045 * k
        p.fill(place(rect(-0.024, -0.030, 0.024, 0.030), x, y - 0.03, 1, -0.65), WALL, 0.013)
    gate(p, 0.235, 0.185, 0.44)
    paved(p, curve([(0.235, 0.185), (0.26, 0.06), (0.12, -0.06), (0.08, -0.22), (0.03, -0.44), (-0.08, -0.80)], 12, closed=False), 0.165)
    straps(p, [[(0.300, -0.62), (0.300, -0.02)]], 0.044, WOOD)
    p.fill([(0.175, -0.155), (0.385, -0.155), (0.445, -0.095), (0.385, -0.035), (0.175, -0.035)], CUT, 0.022)
    p.fill([(0.405, -0.310), (0.225, -0.310), (0.165, -0.250), (0.225, -0.190), (0.405, -0.190)], CUT, 0.022)
    p.line([(0.215, -0.095), (0.345, -0.095)], 0.016, WOOD)
    p.line([(0.255, -0.250), (0.375, -0.250)], 0.016, WOOD)
    tree(p, -0.340, -0.620, 1.55, VERMILION)
    tree(p, 0.02, 0.235, 0.85, TEAL)


@action("full-kilns", "works", [("#6b3a5a", 0), ("#8f3f3a", 0.10), ("#5c2a24", -0.42)], lambda p, x, y: flames(p, x, y - 0.098, 0.31))
def full_kilns(p):
    for x, y, s in ((0.245, 0.02, 0.74), (0.0, -0.40, 1.14)):
        dome = [(x + a * s, y + b * s) for a, b in arc(0, 0.10, 0.345, 0, 180, 30, 0.42)]
        p.fill([(x - 0.075 * s, y + 0.46 * s), (x + 0.075 * s, y + 0.46 * s), (x + 0.060 * s, y + 0.62 * s), (x - 0.060 * s, y + 0.62 * s)], "#a8402a", 0.020)
        p.fill([(x + 0.345 * s, y)] + dome + [(x - 0.345 * s, y)], "#d2603c", 0.022)
        for h, half in ((0.13, 0.335), (0.26, 0.300), (0.39, 0.215)):
            p.line([(x - half * s, y + h * s), (x + half * s, y + h * s)], 0.013, "#7d2a1a", round_ends=False)
        p.fill([(x + 0.235 * s, y)] + [(x + a * s, y + b * s) for a, b in arc(0, 0.115, 0.235, 0, 180, 20)] + [(x - 0.235 * s, y)], "#f3b48c", 0.018)
        p.fill([(x + 0.185 * s, y)] + [(x + a * s, y + b * s) for a, b in arc(0, 0.115, 0.185, 0, 180, 20)] + [(x - 0.185 * s, y)], INK, 0)
        flames(p, x, y + 0.004, 0.36 * s)
    p.fill(rect(-0.50, -0.80, 0.50, -0.400), "#7d4a22", 0)
    p.line([(-0.5, -0.400), (0.5, -0.400)], 0.022, round_ends=False)
    for i, x in enumerate((-0.285, -0.095, 0.095, 0.285)):
        azulejo(p, x, -0.545, 0.088, i % 2 == 1)


# ==== fair ====
def stall_sign(p, x, y):
    for i in range(4):
        x0 = x - 0.105 + i * 0.0525
        p.fill([(x0, y + 0.015), (x0 + 0.0525, y + 0.015), (x0 + 0.0525, y + 0.090), (x0, y + 0.090)], (CREAM, VERMILION)[i % 2], 0)
        p.disc(x0 + 0.02625, y + 0.015, 0.02625, (CREAM, VERMILION)[i % 2], 0)
    p.fill(rect(x - 0.095, y - 0.055, x + 0.095, y - 0.025), CREAM, 0)
    for k in (-1, 1):
        p.fill(rect(x + k * 0.080 - 0.012, y - 0.115, x + k * 0.080 + 0.012, y + 0.02), CREAM, 0)


@action("market-day", "fair", [("#a6d6d0", 0), ("#f0cc6a", 0.02), ("#d99a35", -0.42)], stall_sign)
def market_day(p):
    for x in (-0.335, 0.365):
        straps(p, [[(x, -0.50), (x, 0.24)]], 0.040, WOOD)
    p.fill(rect(-0.32, -0.12, 0.35, 0.16), "#8a3a1c", 0)
    n, x0, w = 6, -0.415, 0.143
    for i in range(n):
        a, b = x0 + i * w, x0 + (i + 1) * w
        ta, tb = 0.0 + (a - 0.015) * 0.76 + 0.015, 0.0 + (b - 0.015) * 0.76 + 0.015
        col = (VERMILION, CREAM)[i % 2]
        p.fill([(a, 0.09)] + arc((a + b) / 2, 0.09, w / 2, 180, 360, 8, 0.055) + [(b, 0.09), (tb, 0.295), (ta, 0.295)], col, 0.018)
    p.fill(rect(-0.415, -0.52, 0.445, -0.155), WOOD, 0.022)
    p.fill(rect(-0.435, -0.200, 0.465, -0.130), CUT, 0.022)
    for x in (-0.20, 0.015, 0.23):
        p.line([(x, -0.52), (x, -0.20)], 0.014, WOOD_DARK, round_ends=False)
    sign(p, "wool", -0.285, -0.030, 0.235)
    good(p, "ale", -0.060, -0.030, 0.225)
    sign(p, "wheat", 0.135, -0.025, 0.235)
    good(p, "tile", 0.300, -0.035, 0.200)
    for x, y in ((-0.28, -0.615), (-0.17, -0.610), (0.20, -0.620), (0.31, -0.600)):
        coin(p, x, y, 0.050)


def purse_sign(p, x, y):
    p.fill(curve([(x - 0.045, y + 0.040), (x + 0.045, y + 0.040), (x + 0.108, y - 0.045), (x + 0.060, y - 0.108), (x - 0.060, y - 0.108), (x - 0.108, y - 0.045)], 5), CREAM, 0)
    p.fill([(x - 0.040, y + 0.062), (x + 0.040, y + 0.062), (x + 0.075, y + 0.115), (x, y + 0.095), (x - 0.075, y + 0.115)], CREAM, 0)
    p.line([(x - 0.045, y + 0.048), (x + 0.045, y + 0.048)], 0.022, "#8a3a1c")
    p.disc(x, y - 0.036, 0.034, "#8a3a1c", 0)


@action("toll", "fair", [("#a9d3c8", 0), (FIELD, 0.02), ("#8fb457", -0.34)], purse_sign)
def toll(p):
    paved(p, [(0.05, -0.80), (0.05, 0.0)], 0.40)
    stones(p, 0.255, -0.42, 0.475, 0.30, 7, 0.13)
    stones(p, -0.375, -0.42, -0.155, 0.06, 5, 0.13)
    for x, y in ((0.365, 0.30), (-0.265, 0.06)):
        p.fill([(x - 0.150, y), (x + 0.150, y), (x + 0.150, y + 0.085), (x + 0.085, y + 0.085), (x + 0.085, y + 0.045), (x + 0.032, y + 0.045), (x + 0.032, y + 0.085), (x - 0.032, y + 0.085), (x - 0.032, y + 0.045), (x - 0.085, y + 0.045), (x - 0.085, y + 0.085), (x - 0.150, y + 0.085)], WALL, 0.020)
    straps(p, [[(-0.26, -0.215), (0.36, -0.125)]], 0.076, CREAM)  # the bar is down
    for i in range(4):
        x = -0.20 + i * 0.155
        y = -0.215 + (x + 0.26) * 0.145
        p.fill([(x, y - 0.038), (x + 0.065, y - 0.029), (x + 0.085, y + 0.048), (x + 0.020, y + 0.039)], VERMILION, 0)
    p.fill([(-0.330, -0.69), (0.010, -0.69), (0.045, -0.560), (0.005, -0.455), (-0.095, -0.400), (-0.225, -0.400), (-0.325, -0.455), (-0.365, -0.560)], "#a8683a", 0.022)  # purse
    p.fill([(-0.245, -0.400), (-0.075, -0.400), (-0.040, -0.335), (-0.280, -0.335)], "#a8683a", 0.018)
    p.line([(-0.245, -0.398), (-0.075, -0.398)], 0.026, YELLOW)
    coin(p, -0.160, -0.545, 0.068)
    for x, y in ((0.175, -0.560), (0.290, -0.610), (0.255, -0.475)):
        coin(p, x, y, 0.056)


def swap_sign(p, x, y):
    for k in (-1, 1):
        q = lambda pts: [(x + k * a, y + k * (b + 0.045)) for a, b in pts]
        p.fill(q([(-0.105, -0.018), (0.030, -0.018), (0.030, -0.052), (0.110, 0.0), (0.030, 0.052), (0.030, 0.018), (-0.105, 0.018)]), CREAM if k > 0 else YELLOW, 0)


def arm(p, y, s, sleeve, kind):
    """A hand with a card, from the side s."""
    at = lambda pts: [(s * a, y + b) for a, b in pts]
    p.fill(at([(-0.60, -0.125), (-0.255, -0.095), (-0.255, 0.095), (-0.60, 0.125)]), sleeve, 0.022)
    p.fill(at([(-0.285, -0.110), (-0.220, -0.110), (-0.220, 0.110), (-0.285, 0.110)]), GOLD, 0.018)
    p.fill(place(rect(-0.125, -0.165, 0.125, 0.165), s * 0.085, y + 0.045, 1, -s * 0.16), CREAM, 0.022)
    kind(p, s * 0.095, y + 0.065)
    p.fill(at(curve([(-0.225, 0.065), (-0.12, 0.075), (-0.015, 0.045), (0.050, 0.010), (0.045, -0.035), (-0.02, -0.075), (-0.12, -0.085), (-0.225, -0.070)], 5)), SKIN, 0.018)
    for k in (0.012, -0.022):
        p.line(at([(-0.045, k), (0.035, k - 0.008)]), 0.012)


@action("forced-barter", "fair", [("#e8a860", 0), ("#c4581f", 0.02)], swap_sign)
def forced_barter(p):
    p.fill(rect(-0.5, -0.80, 0.5, -0.545), "#6f2015", 0)
    p.line([(-0.5, -0.545), (0.5, -0.545)], 0.018, round_ends=False)
    arm(p, 0.105, -1, AZURE, lambda q, x, y: sign(q, "wheat", x, y, 0.200))
    arm(p, -0.330, 1, "#3f7d4e", lambda q, x, y: good(q, "steel", x, y, 0.200))
    for k, y in ((-1, 0.440), (1, -0.625)):
        q = lambda pts: [(0.12 * (y > 0) + k * a, y + b) for a, b in pts]
        p.fill(q([(-0.24, -0.028), (0.09, -0.028), (0.09, -0.075), (0.24, 0.0), (0.09, 0.075), (0.09, 0.028), (-0.24, 0.028)]), CREAM, 0.020)


def drum(p, x, y, s, ink=0.020, skin=CREAM):
    at = lambda pts: place(pts, x, y, s)
    p.fill(at([(-0.38, -0.26), (0.38, -0.26), (0.38, 0.22), (-0.38, 0.22)]), VERMILION, ink)
    zig = [(-0.38 + 0.19 * i, 0.17 if i % 2 else -0.20) for i in range(5)]
    p.line(at(zig), 0.050 * s, YELLOW)
    p.fill(at(rect(-0.41, -0.32, 0.41, -0.22)), GOLD, ink)
    p.disc(x, y + 0.22 * s, 0.41 * s, skin, ink, 0.13 * s)


def drum_sign(p, x, y):
    drum(p, x, y - 0.025, 0.225, 0.0)
    p.line([(x - 0.085, y + 0.105), (x - 0.02, y + 0.03)], 0.020, YELLOW)
    p.line([(x + 0.085, y + 0.105), (x + 0.02, y + 0.03)], 0.020, YELLOW)


@action("town-feast", "fair", [("#2b437f", 0), ("#3f5a9c", 0.06), ("#8a3a1c", -0.38)], drum_sign)
def town_feast(p):
    for (x0, y0), (x1, y1), sag, n in (((-0.05, 0.62), (0.50, 0.56), 0.10, 5), ((-0.24, 0.17), (0.50, 0.33), 0.10, 7)):
        at = lambda t: (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t - sag * 4 * t * (1 - t))
        p.line([at(i / 16) for i in range(17)], 0.016)
        for i in range(n):
            (ax, ay), (bx, by) = at((i + 0.12) / n), at((i + 0.88) / n)
            p.fill([(ax, ay), (bx, by), ((ax + bx) / 2, (ay + by) / 2 - 0.115)], (VERMILION, YELLOW, TEAL, CREAM)[i % 4], 0.016)
    for x, y, r in ((0.10, 0.415, 0.026), (0.37, 0.075, 0.024), (-0.35, 0.06, 0.024), (0.40, 0.42, 0.020)):
        p.fill(star(x, y, r, 4, 0.36), YELLOW, 0)
    body = curve([(0.0, 0.17), (0.165, 0.05), (0.205, -0.13), (0.115, -0.28), (0, -0.315), (-0.115, -0.28), (-0.205, -0.13), (-0.165, 0.05)], 6)  # lute
    lay = lambda pts: place(pts, 0.160, -0.105, 1.0, -0.42)
    straps(p, [lay([(0, 0.10), (0, 0.42)])], 0.060, WOOD_DARK)
    p.fill(lay(rect(-0.060, 0.40, 0.060, 0.50)), WOOD, 0.018)
    p.fill(lay(body), "#e0a048", 0.022)
    p.fill(lay([(0.060 * math.cos(a / 8 * math.pi), -0.045 + 0.060 * math.sin(a / 8 * math.pi)) for a in range(16)]), WOOD_DARK, 0.016)
    for k in (-0.020, 0.0, 0.020):
        p.line(lay([(k, -0.215), (k, 0.40)]), 0.008, CREAM)
    p.fill(lay(rect(-0.065, -0.235, 0.065, -0.200)), WOOD_DARK, 0)
    drum(p, -0.200, -0.440, 0.520)
    straps(p, [[(-0.400, -0.180), (-0.235, -0.315)], [(-0.030, -0.215), (-0.165, -0.330)]], 0.024, CUT, 0.013)
    good(p, "ale", 0.250, -0.530, 0.270)


def wagon(p, x, y, s, ink=0.022, plain=False):
    at = lambda pts: place(pts, x, y, s)
    top = arc(0, 0.02, 0.40, 0, 180, 20, 0.44)
    p.fill(at([(0.40, 0.02)] + top + [(-0.40, 0.02)]), CREAM, ink)
    if not plain:
        for r in (0.14, 0.28):
            for k in (-1, 1):
                p.line(at([(k * r * (1 - 0.25 * t * t), 0.02 + 0.44 * math.sqrt(1 - (r / 0.40) ** 2 * (1 - 0.25 * t * t) ** 2) * t) for t in (0, 0.33, 0.66, 1)]), 0.014, WALL_SHADE)
        p.disc(*at([(0, 0.18)])[0], 0.085 * s, VERMILION, ink * 0.7)
    p.fill(at([(-0.46, 0.05), (0.46, 0.05), (0.40, -0.16), (-0.40, -0.16)]), WOOD if not plain else YELLOW, ink)
    for k in (-0.26, 0.26):
        cx, cy = at([(k, -0.19)])[0]
        p.disc(cx, cy, 0.135 * s, "#c98d4c" if not plain else CREAM, ink)
        if not plain:
            for i in range(3):
                a = math.pi / 3 * i + 0.3
                p.line([(cx - 0.12 * s * math.cos(a), cy - 0.12 * s * math.sin(a)), (cx + 0.12 * s * math.cos(a), cy + 0.12 * s * math.sin(a))], 0.014, WOOD_DARK)
        p.disc(cx, cy, 0.040 * s, INK if not plain else COLOUR["fair"], 0)


@action("caravan", "fair", [("#f6d9a0", 0), ("#eebf62", 0.16), ("#cf8a3a", -0.36)], lambda p, x, y: wagon(p, x, y - 0.012, 0.235, 0, True))
def caravan(p):
    p.disc(0.255, 0.455, 0.105, "#f08a3c", 0.020)
    p.fill([(-0.5, 0.05)] + curve([(-0.5, 0.17), (-0.25, 0.22), (0.05, 0.16), (0.30, 0.25), (0.5, 0.20)], 8, closed=False) + [(0.5, 0.05)], "#d9a24c", 0.018)
    p.fill(rect(-0.5, -0.37, 0.5, 0.09), "#eebf62", 0)
    wagon(p, 0.275, 0.120, 0.27)
    path = curve([(0.52, -0.10), (0.1, -0.115), (-0.5, -0.10)], 6, closed=False)
    p.line(path, 0.016, "#a8662a")
    wagon(p, 0.145, -0.355, 0.74)
    mule = lambda pts: place(pts, -0.240, -0.430, 0.54)
    for lx in (-0.13, 0.13):
        p.fill(mule([(lx - 0.035, -0.31), (lx + 0.035, -0.31), (lx + 0.045, 0.0), (lx - 0.045, 0.0)]), "#6b5548", 0.016)
    p.fill(mule(curve([(0.24, 0.10), (0.22, -0.08), (0.05, -0.12), (-0.14, -0.10), (-0.21, 0.02), (-0.22, 0.20), (-0.34, 0.16), (-0.37, 0.26), (-0.27, 0.42), (-0.15, 0.40), (-0.06, 0.17), (0.12, 0.17)], 5)), "#8a7262", 0.020)
    for dx in (-0.235, -0.165):
        p.fill(mule([(dx - 0.028, 0.38), (dx + 0.028, 0.38), (dx + 0.012, 0.56)]), "#8a7262", 0.015)
    p.disc(*mule([(-0.265, 0.305)])[0], 0.015, INK, 0)
    straps(p, [mule([(-0.09, 0.22), (0.02, 0.02)])], 0.030, VERMILION, 0.012)
    p.line([(-0.5, -0.605), (0.5, -0.605)], 0.018, round_ends=False)


# ==== watch ====
def bell(p, x, y, s, turn, ink=0.022, col=YELLOW, dark=GOLD_DARK):
    at = lambda pts: place(pts, x, y, s, turn)
    p.disc(*at([(0, -0.43)])[0], 0.095 * s, dark, ink)
    p.fill(at(curve([(-0.42, -0.36), (-0.27, -0.20), (-0.23, 0.12), (-0.13, 0.32), (0.13, 0.32), (0.23, 0.12), (0.27, -0.20), (0.42, -0.36)], 6, closed=False)), col, ink)
    p.disc(*at([(0, 0.38)])[0], 0.080 * s, None, 0.055 * s + ink, line=col)
    if ink:
        p.fill(at([(0.06, -0.33), (0.36, -0.345), (0.245, -0.20), (0.205, 0.12), (0.10, 0.29)]), "#dba032", 0)
        p.line(at([(-0.285, -0.225), (0.285, -0.225)]), 0.018, round_ends=False)
        p.line(at([(-0.225, 0.13), (0.225, 0.13)]), 0.018, round_ends=False)


@action("alarm-bell", "watch", [("#e59a4c", 0), ("#c4442a", 0.10), ("#7d2a2a", -0.40)], lambda p, x, y: bell(p, x, y + 0.012, 0.235, 0, 0, YELLOW, CREAM))
def alarm_bell(p):
    stones(p, 0.345, -0.80, 0.50, 0.50, 11, 0.12)
    straps(p, [[(-0.10, 0.445), (0.40, 0.445)], [(0.345, 0.22), (0.17, 0.445)]], 0.055, WOOD)
    bell(p, 0.045, 0.045, 0.80, -0.30)
    for r in (0.0, 0.085):
        p.line(arc(0.02, -0.06, 0.375 + r, 186, 222, 8), 0.024, CREAM)
    p.line(arc(0.02, -0.06, 0.345, 318, 345, 8), 0.024, CREAM)
    straps(p, [curve([(0.04, -0.33), (0.00, -0.44), (0.035, -0.54), (0.02, -0.80)], 6, closed=False)], 0.024, CUT, 0.013)
    p.fill([(-0.50, -0.80)] + [(-0.50, -0.50), (-0.40, -0.41), (-0.31, -0.50), (-0.27, -0.50), (-0.27, -0.56), (-0.17, -0.47), (-0.07, -0.56), (-0.07, -0.80)], "#3a1d2a", 0.018)
    for x, y in ((-0.40, -0.555), (-0.17, -0.61), (-0.33, -0.63)):
        p.fill(rect(x - 0.022, y - 0.028, x + 0.022, y + 0.028), YELLOW, 0)


def flag_sign(p, x, y):
    p.line([(x - 0.065, y - 0.115), (x - 0.065, y + 0.115)], 0.024, YELLOW)
    p.fill([(x - 0.053, y + 0.105), (x + 0.110, y + 0.105), (x + 0.065, y + 0.045), (x + 0.110, y - 0.015), (x - 0.053, y - 0.015)], CREAM, 0)


@action("levy", "watch", [("#d6e4a0", 0), (FIELD, 0.10), (MEADOW, -0.36)], flag_sign)
def levy(p):
    pennant(p, 0.120, -0.30, 0.555, 0.270, VERMILION)
    for x, y, s, coat in ((-0.225, -0.120, 0.80, TEAL), (0.265, -0.120, 0.80, "#c98d4c"), (0.020, -0.255, 1.02, AZURE)):
        p.fill(curve([(x - 0.215 * s, y - 0.62), (x - 0.200 * s, y - 0.28 * s), (x - 0.10 * s, y - 0.15 * s), (x + 0.10 * s, y - 0.15 * s), (x + 0.200 * s, y - 0.28 * s), (x + 0.215 * s, y - 0.62)], 6), coat, 0.022)
        p.line([(x, y - 0.17 * s), (x, y - 0.62)], 0.014)
        p.disc(x, y, 0.125 * s, SKIN, 0.018, ry=0.150 * s)
        for k in (-1, 1):
            p.disc(x + k * 0.048 * s, y - 0.005, 0.017 * s, INK, 0)
        p.line([(x - 0.035 * s, y - 0.075 * s), (x + 0.035 * s, y - 0.075 * s)], 0.013)
        helmet(p, x, y + 0.045 * s, 0.46 * s)
        p.fill(rect(x - 0.150 * s, y + 0.030 * s, x + 0.150 * s, y + 0.075 * s), GOLD, 0.016)
    straps(p, [[(-0.400, -0.80), (-0.400, 0.02)]], 0.028, SHAFT, 0.016)
    p.fill([(-0.400, 0.125), (-0.360, 0.04), (-0.400, -0.01), (-0.440, 0.04)], STEEL_LIT, 0.018)


def bow_sign(p, x, y):
    q = lambda pts: place(pts, x, y, 1, -0.70)
    p.line(q(arc(-0.045, 0, 0.105, -80, 80, 12)), 0.024, YELLOW)
    p.line(q([(-0.025, -0.103), (-0.060, 0.0), (-0.025, 0.103)]), 0.011, CREAM)
    p.line(q([(-0.060, 0), (0.090, 0)]), 0.018, CREAM)
    p.fill(q([(0.080, 0.036), (0.135, 0), (0.080, -0.036)]), CREAM, 0)


@action("ambush", "watch", [("#3f6b64", 0), ("#2c5045", 0.12), ("#1f3a38", -0.34)], bow_sign)
def ambush(p):
    for x, h, w in ((0.10, 0.60, 0.30), (0.40, 0.66, 0.34), (-0.36, 0.10, 0.34)):
        p.fill([(x - w / 2, -0.10), (x + w / 2, -0.10), (x, h)], "#234a3f", 0.018)
    for x, y, s in ((0.255, 0.215, 1.0), (-0.045, 0.110, 0.8)):  # eyes in the dark
        p.fill(curve([(x - 0.125 * s, y - 0.075 * s), (x - 0.115 * s, y + 0.055 * s), (x, y + 0.115 * s), (x + 0.115 * s, y + 0.055 * s), (x + 0.125 * s, y - 0.075 * s)], 5), INK, 0)
        for k in (-1, 1):
            p.fill([(x + (k * 0.016) * s, y - 0.005 * s), (x + k * 0.085 * s, y + 0.032 * s), (x + k * 0.075 * s, y - 0.026 * s)], YELLOW, 0)
    for i, (x, y, r) in enumerate(((-0.36, -0.30, 0.20), (-0.02, -0.14, 0.17), (0.34, -0.16, 0.22))):
        p.fill([(x + r * k * math.cos(a), y + r * 0.85 * k * math.sin(a)) for j in range(20) for a, k in [(math.pi * j / 10, 1.0 if j % 2 else 0.78)]], ("#5c9a62", "#4a8560", "#5c9a62")[i], 0.020)
    lay = lambda pts: place(pts, 0.030, -0.350, 1, 0.42)
    p.line(lay([(-0.10, -0.275), (-0.265, 0), (-0.10, 0.275)]), 0.016, CREAM)
    straps(p, [lay(curve([(-0.115, -0.285), (0.04, -0.20), (0.10, 0), (0.04, 0.20), (-0.115, 0.285)], 6, closed=False))], 0.044, "#d99a55")
    straps(p, [lay([(-0.265, 0), (0.285, 0)])], 0.022, CUT, 0.014)
    p.fill(lay([(0.270, 0.050), (0.385, 0), (0.270, -0.050)]), STEEL_LIT, 0.018)
    for k in (-1, 1):
        p.fill(lay([(-0.265, 0), (-0.155, 0), (-0.195, k * 0.055), (-0.305, k * 0.055)]), VERMILION, 0.013)
    p.fill([(-0.5, -0.80), (-0.5, -0.58)] + [(-0.5 + i * 0.0625, -0.60 + (0.085 if i % 2 else 0.0)) for i in range(1, 16)] + [(0.5, -0.58), (0.5, -0.80)], "#5c9a62", 0.020)


def eye_sign(p, x, y):
    p.fill(curve([(x - 0.118, y), (x, y + 0.078), (x + 0.118, y), (x, y - 0.078)], 6), CREAM, 0)
    p.disc(x, y, 0.046, "#27325e", 0)
    p.disc(x + 0.014, y + 0.014, 0.014, CREAM, 0)


@action("scouts", "watch", [("#b9c6ea", 0), ("#d6e4a0", 0.02), ("#8fb457", -0.40)], eye_sign)
def scouts(p):
    p.fill([(-0.5, -0.10)] + curve([(-0.5, 0.07), (-0.30, 0.12), (-0.05, 0.03), (0.2, 0.10), (0.5, 0.04)], 8, closed=False) + [(0.5, -0.10)], "#8fa7a0", 0.018)
    for i, x in enumerate((-0.355, -0.255, -0.155)):  # the host far away
        p.line([(x, 0.07), (x, 0.205)], 0.014)
        p.fill([(x, 0.205), (x + 0.075, 0.178), (x, 0.150)], INK, 0)
    p.fill(raven(0.015, 0.320, 0.170, flip=True), INK, 0)
    stones(p, 0.075, -0.80, 0.405, -0.095, 6, 0.165)
    p.fill([(0.030, -0.095), (0.450, -0.095), (0.450, 0.035), (0.365, 0.035), (0.365, -0.030), (0.290, -0.030), (0.290, 0.035), (0.190, 0.035), (0.190, -0.030), (0.115, -0.030), (0.115, 0.035), (0.030, 0.035)], WALL, 0.022)
    p.fill([(0.275, -0.60)] + arc(0.24, -0.38, 0.045, 0, 180, 8) + [(0.195, -0.60)], INK, 0)
    # the lookout: green hood, hand over the eyes
    body = curve([(0.095, -0.030), (0.110, 0.115), (0.190, 0.190), (0.290, 0.190), (0.370, 0.115), (0.385, -0.030)], 6, closed=False)
    p.fill(body, "#3f7d4e", 0.022)
    p.fill(curve([(0.240, 0.470), (0.350, 0.400), (0.370, 0.270), (0.310, 0.165), (0.170, 0.165), (0.110, 0.270), (0.130, 0.400)], 6), "#3f7d4e", 0.022)
    p.disc(0.215, 0.285, 0.085, SKIN, 0.016, ry=0.100)
    for x in (0.165, 0.225):
        p.disc(x, 0.285, 0.014, INK, 0)
    p.line([(0.170, 0.232), (0.215, 0.232)], 0.012)
    straps(p, [[(0.345, 0.115), (0.385, 0.245), (0.300, 0.335)]], 0.052, "#6fae6a", 0.018)
    p.fill(place(curve([(-0.095, -0.022), (-0.095, 0.022), (0.05, 0.032), (0.05, -0.032)], 4), 0.225, 0.345, 1, -0.10), SKIN, 0.016)
    p.fill(rect(0.030, -0.095, 0.450, -0.030), WALL, 0)
    p.line([(0.030, -0.095), (0.450, -0.095)], 0.018, round_ends=False)
    tree(p, -0.270, -0.430, 1.35, VERMILION)
    tree(p, -0.090, -0.560, 1.35, TEAL)


def scroll_sign(p, x, y):
    p.fill(rect(x - 0.065, y - 0.080, x + 0.065, y + 0.090), CREAM, 0)
    for k in (-1, 1):
        p.disc(x, y + k * 0.086, 0.090, CREAM, 0, 0.022)
    for k in (0.045, 0.015):
        p.line([(x - 0.038, y + k), (x + 0.038, y + k)], 0.012, "#27325e")
    p.disc(x, y - 0.042, 0.036, VERMILION, 0)


@action("safe-conduct", "watch", [("#f0d9a4", 0), ("#d9b26a", -0.10)], scroll_sign)
def safe_conduct(p):
    for i in range(9):
        a = math.radians(-14 + i * 26)
        p.fill([(0.06, 0.0), (0.06 + 0.9 * math.cos(a), 0.9 * math.sin(a)), (0.06 + 0.9 * math.cos(a + 0.22), 0.9 * math.sin(a + 0.22))], "#f6e6bd", 0)
    sheet = [(-0.195, -0.43), (0.325, -0.43), (0.325, 0.40), (-0.195, 0.40)]
    p.fill(sheet, "#fdf5df", 0.022)
    for y in (0.415, -0.445):
        p.fill(rect(-0.255, y - 0.042, 0.385, y + 0.042), "#f3dfb0", 0.022)
        for x in (-0.255, 0.385):
            p.disc(x, y, 0.024, WOOD, 0.018, ry=0.058)
    # a raised hand: let this one pass
    hand = [(-0.005, -0.09), (-0.035, 0.03), (-0.085, 0.105), (-0.055, 0.135), (0.000, 0.075), (0.000, 0.245), (0.045, 0.245), (0.048, 0.285), (0.092, 0.285), (0.095, 0.255), (0.138, 0.255), (0.141, 0.205), (0.180, 0.205), (0.180, 0.02), (0.150, -0.09)]
    p.fill(hand, SKIN, 0.018)
    for x in (0.047, 0.094, 0.140):
        p.line([(x, 0.105), (x, 0.235)], 0.012)
    p.fill(rect(-0.030, -0.145, 0.175, -0.085), AZURE, 0.016)
    for y, x1 in ((-0.205, 0.255), (-0.265, 0.255)):
        p.line([(-0.125, y), (x1, y)], 0.016, "#8a6a3c")
    for s in (-1, 1):
        p.fill([(0.065 + s * 0.012, -0.42), (0.065 + s * 0.095, -0.44), (0.065 + s * 0.125, -0.665), (0.065 + s * 0.075, -0.620), (0.065 + s * 0.030, -0.655)], AZURE, 0.018)
    p.disc(0.065, -0.405, 0.110, VERMILION, 0.022)
    p.disc(0.065, -0.405, 0.080, "#a8241a", 0.012)
    p.fill(star(0.065, -0.405, 0.058, 6, 0.45), YELLOW, 0)
