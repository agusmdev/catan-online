"""Development cards and the two backs. A purple border and a round initial set them apart from resource cards.
No words: the interface writes the names."""
import math

import numpy as np

from kit import CARD, CREAM, GOLD, GOLD_DARK, INK, LEAF, LIME, PANEL, STEEL_LIT, TEAL, VELLUM, VERMILION, WALL, WALL_SHADE, WOOD, WOOD_DARK, arc, art, both, card, curve, paper, place, rect, star, straps
from shared.resources import sign

PURPLE, SKIN, NIGHT, RED = "#5a2a58", "#f0cf9c", "#2b437f", "#b3352a"
CX, CY, CR = PANEL[0] + 0.196, PANEL[3] - 0.196, 0.158


def initial(p, draw):
    p.disc(CX, CY, CR + 0.018, GOLD, 0.022)
    p.disc(CX, CY, CR - 0.016, PURPLE, 0.018)
    draw(p, CX, CY)


def dev(p, stripes, picture, small):
    card(p, stripes, lambda q: (picture(q), initial(q, small)), PURPLE, edge=VELLUM)


# ---- knight ----
def eye(p, x, y, w):
    """The wide almond eyes of every figure in a Beatus."""
    p.fill(curve([(x - w, y), (x, y + w * 0.62), (x + w, y), (x, y - w * 0.55)], 6), "#fffdf4", 0.012)
    p.disc(x, y, w * 0.40, INK, 0)


def rosette(p, x, y, r, rim, field, petals, n=8):
    p.disc(x, y, r, rim)
    p.disc(x, y, r * 0.80, field, 0.016)
    for i in range(n):
        p.fill(place(curve([(0, 0.16), (0.15, 0.42), (0, 0.68), (-0.15, 0.42)], 5), x, y, r, 2 * math.pi * i / n), petals, 0.011)
    p.disc(x, y, r * 0.20, GOLD, 0.014)


def helmet(p, x, y, s):
    at = lambda pts: place(pts, x, y, s)
    p.fill(at(curve([(0.30, 0.02), (0.29, 0.22), (0.17, 0.46), (0, 0.62), (-0.17, 0.46), (-0.29, 0.22), (-0.30, 0.02)], 8, closed=False)), "#a9bbdf")
    p.fill(at([(0.02, 0.05), (0.30, 0.05), (0.28, 0.22), (0.16, 0.45), (0.04, 0.55)]), "#7388bd", 0)
    p.line(at([(0, 0.05), (0, 0.60)]), 0.016)


def knight(p):
    straps(p, [[(0.335, -0.80), (0.335, 0.52)]], 0.030, "#d99a55")
    p.fill([(0.335, 0.655), (0.385, 0.56), (0.335, 0.49), (0.285, 0.56)], STEEL_LIT)
    p.fill([(0.318, 0.46), (0.318, 0.25), (-0.02, 0.30), (0.07, 0.365), (-0.02, 0.43)], "#f3c64a")
    p.line([(0.30, 0.355), (0.10, 0.365)], 0.022, VERMILION)
    # mail: shoulders and hood
    body = both([(0.0, 0.0), (0.16, -0.10), (0.33, -0.19), (0.385, -0.40), (0.40, -0.80)])
    p.fill(body, "#8d97b5")
    p.clip(body)
    for k in range(9):
        y = -0.20 - k * 0.062
        for i in range(-5, 6):
            x = (i + 0.5 * (k % 2)) * 0.082
            p.line(arc(x, y, 0.041, 180, 360, 6), 0.011, "#46568c")
    p.end()
    hood = curve([(0.0, 0.26), (0.21, 0.16), (0.225, -0.02), (0.15, -0.20), (0.0, -0.265), (-0.15, -0.20), (-0.225, -0.02), (-0.21, 0.16)], 8)
    p.fill(hood, "#8d97b5")
    for r in (0.165, 0.195):
        p.line(arc(0, -0.03, r, 200, 340, 14, r * 1.18), 0.010, "#46568c")
    p.fill(curve([(0.0, 0.18), (0.145, 0.12), (0.140, -0.04), (0.085, -0.155), (0.0, -0.185), (-0.085, -0.155), (-0.140, -0.04), (-0.145, 0.12)], 8), SKIN)
    p.fill(curve([(0.0, -0.045), (0.125, -0.085), (0.095, -0.165), (0.0, -0.205), (-0.095, -0.165), (-0.125, -0.085)], 6), "#8a4326", 0.014)
    p.line([(-0.040, -0.118), (0.040, -0.118)], 0.016, CREAM)
    for s in (-1, 1):
        eye(p, s * 0.074, 0.035, 0.046)
        p.line([(s * 0.030, 0.082), (s * 0.120, 0.086)], 0.014)
    helmet(p, 0, 0.10, 0.70)
    p.fill([(-0.225, 0.095), (0.225, 0.095), (0.225, 0.150), (-0.225, 0.150)], GOLD)
    for x in (-0.15, -0.075, 0.075, 0.15):
        p.dot(x, 0.1225, 0.011, VERMILION)
    p.fill([(-0.026, 0.150), (0.026, 0.150), (0.034, -0.035), (-0.034, -0.035)], GOLD)
    rosette(p, -0.135, -0.465, 0.245, GOLD, TEAL, CREAM)
    p.fill(curve([(0.285, -0.27), (0.385, -0.27), (0.395, -0.37), (0.285, -0.375)], 5), SKIN)
    for k in (1, 2):
        p.line([(0.30, -0.27 - k * 0.033), (0.375, -0.27 - k * 0.033)], 0.011)


def knight_sign(p, x, y):
    """A sword, as in the icon."""
    at = lambda pts: place(pts, x, y - 0.012, 1, -0.70)
    p.fill(at([(0, 0.135), (0.026, 0.095), (0.026, -0.045), (-0.026, -0.045), (-0.026, 0.095)]), CREAM, 0)
    p.fill(at([(0, 0.135), (0.026, 0.095), (0.026, -0.045), (0, -0.045)]), "#a9bbdf", 0)
    p.fill(at([(-0.062, -0.040), (0.062, -0.040), (0.062, -0.066), (-0.062, -0.066)]), "#f3c64a", 0)
    p.fill(at([(-0.012, -0.060), (0.012, -0.060), (0.012, -0.105), (-0.012, -0.105)]), "#f3c64a", 0)
    p.dot(*at([(0, -0.112)])[0], 0.020, "#f3c64a")


# ---- road building ----
def gate(p, x, y, s):
    at = lambda pts: place(pts, x, y, s)
    for sx in (-1, 1):
        p.fill(at(rect(sx * 0.30 - 0.12, 0, sx * 0.30 + 0.12, 0.62)), WALL)
        p.fill(at(rect(sx * 0.30 + 0.02, 0.02, sx * 0.30 + 0.11, 0.62)), WALL_SHADE, 0)
        p.fill(at([(sx * 0.30 - 0.17, 0.60), (sx * 0.30 + 0.17, 0.60), (sx * 0.30, 0.98)]), VERMILION)
        p.fill(at(rect(sx * 0.30 - 0.03, 0.32, sx * 0.30 + 0.03, 0.46)), INK, 0)
    p.fill(at([(-0.18, 0), (0.18, 0), (0.18, 0.54), (0.10, 0.54), (0.10, 0.46), (0.035, 0.46), (0.035, 0.54), (-0.035, 0.54), (-0.035, 0.46), (-0.10, 0.46), (-0.10, 0.54), (-0.18, 0.54)]), WALL)
    p.fill(at([(0.11, 0)] + arc(0, 0.20, 0.11, 0, 180, 12) + [(-0.11, 0)]), INK, 0)


def paved(p, path, w):
    """Cream road with a joint across it at even steps."""
    straps(p, [path], w, "#f4e2b4", 0.022)
    run, due = 0.0, 0.05
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        n = math.hypot(bx - ax, by - ay)
        run += n
        if run >= due and n:
            due += 0.105
            ux, uy = (bx - ax) / n, (by - ay) / n
            p.line([(bx - uy * w * 0.46, by + ux * w * 0.46), (bx + uy * w * 0.46, by - ux * w * 0.46)], 0.014, "#8a6a3c", round_ends=False)


def tree(p, x, y, s, heart):
    p.fill(rect(x - 0.022 * s, y, x + 0.022 * s, y + 0.14 * s), WOOD, 0.016)
    p.disc(x, y + 0.20 * s, 0.105 * s, LIME, 0.018)
    p.disc(x, y + 0.20 * s, 0.046 * s, heart, 0)


def roads(p):
    gate(p, 0.205, 0.115, 0.46)
    a = curve([(0.205, 0.115), (0.17, 0.02), (-0.05, -0.02), (-0.27, -0.10), (-0.22, -0.25), (0.02, -0.32), (0.06, -0.48), (-0.06, -0.80)], 10, closed=False)
    b = curve([(0.02, -0.32), (0.20, -0.28), (0.34, -0.22), (0.52, -0.21)], 10, closed=False)
    paved(p, b, 0.105)
    paved(p, a, 0.125)
    tree(p, -0.30, 0.06, 1.0, VERMILION)
    tree(p, -0.12, 0.075, 0.75, TEAL)
    tree(p, 0.36, -0.115, 0.75, VERMILION)
    # milestone and mallet
    p.fill([(-0.37, -0.52), (-0.21, -0.52), (-0.21, -0.37)] + arc(-0.29, -0.37, 0.08, 0, 180, 10) + [(-0.37, -0.37)], CREAM)
    for k in range(2):
        p.line([(-0.310 + k * 0.040, -0.45), (-0.310 + k * 0.040, -0.36)], 0.018)
    straps(p, [[(0.395, -0.64), (0.215, -0.44)]], 0.036, "#d99a55")
    p.fill(place(rect(-0.115, -0.065, 0.115, 0.065), 0.215, -0.435, 1, math.radians(48)), WOOD)
    p.fill(place(rect(-0.115, 0.020, 0.115, 0.065), 0.215, -0.435, 1, math.radians(48)), "#c98d4c", 0)


def roads_sign(p, x, y):
    for dx in (-0.052, 0.052):
        q = place(rect(-0.031, -0.095, 0.031, 0.095), x + dx, y, 1, -0.38)
        p.fill(q, CREAM, 0.012)
        for k in (-0.035, 0.035):
            p.line(place([(-0.028, k), (0.028, k)], x + dx, y, 1, -0.38), 0.012, INK, round_ends=False)


# ---- invention ----
def wheel(p, x, y, r):
    for i in range(8):
        a = 2 * math.pi * i / 8 + 0.2
        straps(p, [[(x, y), (x + r * math.cos(a), y + r * math.sin(a))]], 0.026, "#d99a55", 0.016)
    p.disc(x, y, r, None, 0.092)
    p.disc(x, y, r, None, 0.052, line="#c98d4c")
    for i in range(8):  # buckets
        a = 2 * math.pi * (i + 0.5) / 8 + 0.2
        p.fill(place([(-0.055, -0.045), (0.055, -0.045), (0.070, 0.050), (-0.070, 0.050)], x + r * 1.07 * math.cos(a), y + r * 1.07 * math.sin(a), 1, a - math.pi / 2), VERMILION if i % 2 else "#f3c64a", 0.018)
    p.disc(x, y, 0.075, GOLD)
    p.disc(x, y, 0.026, INK, 0)


def invention(p):
    x, y, r = 0.045, 0.02, 0.300
    straps(p, [[(x - 0.02, y), (x - 0.24, -0.60)], [(x + 0.02, y), (x + 0.24, -0.60)]], 0.052, WOOD_DARK)
    wheel(p, x, y, r)
    p.fill(rect(-0.5, -0.80, 0.5, -0.455), "#1f3266", 0)
    for k, c in enumerate(("#a6d6d0", "#6aa3a8", "#36508c")):
        yy = -0.455 - k * 0.080
        p.line([(-0.46 + 0.02 * i, yy + 0.032 * abs(math.sin((0.02 * i + 0.07 * k) * math.pi / 0.18))) for i in range(47)], 0.026, c)
    p.line([(-0.46 + 0.02 * i, -0.428 + 0.032 * abs(math.sin(0.02 * i * math.pi / 0.18))) for i in range(47)], 0.020)
    for dx, dy in ((0.375, -0.20), (0.40, -0.32), (-0.36, -0.24)):
        p.fill(place(curve([(0, 0.055), (0.030, -0.01), (0, -0.035), (-0.030, -0.01)], 6), dx, dy), "#a6d6d0", 0.013)
    p.fill(star(0.33, 0.53, 0.075, 8, 0.45), "#f3c64a", 0.016)


def wheel_sign(p, x, y):
    for i in range(2):
        a = math.pi * i / 2 + 0.26
        p.line([(x - 0.08 * math.cos(a), y - 0.08 * math.sin(a)), (x + 0.08 * math.cos(a), y + 0.08 * math.sin(a))], 0.024, CREAM)
    p.disc(x, y, 0.082, None, 0.030, line=CREAM)
    for i in range(6):
        a = math.pi * (i + 0.5) / 3 + 0.26
        p.fill(place(rect(-0.027, -0.018, 0.027, 0.018), x + 0.110 * math.cos(a), y + 0.110 * math.sin(a), 1, a - math.pi / 2), "#f3c64a", 0)
    p.dot(x, y, 0.026, "#f3c64a")


# ---- monopoly ----
def key(p, x, y, s, turn, col, ink):
    at = lambda pts: place(pts, x, y, s, turn)
    outline = [(-0.045, 0.10), (-0.045, -0.50), (0.20, -0.50), (0.20, -0.40), (0.13, -0.40), (0.13, -0.34), (0.20, -0.34), (0.20, -0.24), (0.045, -0.24), (0.045, 0.10)]
    p.fill(at(outline), col, ink)
    for a in (90, 210, 330):
        c = at([(0.115 * math.cos(math.radians(a)), 0.24 + 0.115 * math.sin(math.radians(a)))])[0]
        p.disc(*c, 0.115 * s, col, ink)
    p.disc(*at([(0, 0.24)])[0], 0.10 * s, col, 0)
    p.disc(*at([(0, 0.24)])[0], 0.052 * s, INK, 0)


def monopoly(p):
    p.fill([(-0.36, -0.10), (0.36, -0.10), (0.33, 0.235), (-0.33, 0.235)], WOOD_DARK)  # open lid
    p.fill([(-0.29, -0.06), (0.29, -0.06), (0.27, 0.180), (-0.27, 0.180)], "#3a1d10", 0.016)
    for sx in (-1, 1):
        p.fill([(sx * 0.17, -0.10), (sx * 0.23, -0.10), (sx * 0.215, 0.235), (sx * 0.16, 0.235)], GOLD, 0.014)
    sign(p, "wheat", -0.215, 0.055, 0.30)
    sign(p, "wheat", -0.07, 0.115, 0.32)
    sign(p, "wheat", 0.085, 0.115, 0.32)
    sign(p, "wheat", 0.225, 0.055, 0.30)
    for x, y in ((-0.27, -0.10), (-0.13, -0.065), (0.01, -0.085), (0.15, -0.065), (0.28, -0.10), (-0.20, -0.135), (-0.05, -0.135), (0.09, -0.135), (0.22, -0.135)):
        p.disc(x, y, 0.066, "#f3c64a", 0.017)
        p.disc(x, y, 0.038, None, 0.011, line=GOLD_DARK)
    p.fill(rect(-0.375, -0.545, 0.375, -0.155), WOOD)
    for y in (-0.285, -0.415):
        p.line([(-0.37, y), (0.37, y)], 0.014, WOOD_DARK)
    p.fill(rect(-0.395, -0.205, 0.395, -0.140), GOLD)
    p.fill(rect(-0.395, -0.580, 0.395, -0.515), GOLD)
    for sx in (-1, 1):
        p.fill(rect(sx * 0.255 - 0.040, -0.580, sx * 0.255 + 0.040, -0.140), GOLD)
        for y in (-0.172, -0.28, -0.36, -0.44, -0.547):
            p.dot(sx * 0.255, y, 0.015)
    p.fill(both([(0.105, -0.140), (0.105, -0.33), (0.0, -0.42)]), CREAM)
    p.disc(0, -0.225, 0.034, INK, 0)
    p.fill([(-0.016, -0.225), (0.016, -0.225), (0.026, -0.325), (-0.026, -0.325)], INK, 0)
    key(p, 0.195, 0.415, 0.42, math.radians(128), "#f3c64a", 0.018)


# ---- victory points: one arch, five places of a town ----
def fountain(p):
    p.fill(rect(-0.030, -0.40, 0.030, 0.02), WALL)
    p.fill([(-0.15, -0.075), (0.15, -0.075), (0.085, -0.15), (-0.085, -0.15)], WALL)
    p.disc(0, 0.045, 0.038, GOLD, 0.016)
    for s in (-1, 1):
        p.line(curve([(s * 0.02, 0.09), (s * 0.075, 0.155), (s * 0.125, 0.085), (s * 0.135, -0.05)], 6, closed=False), 0.022, "#a6d6d0")
        p.line(curve([(s * 0.115, -0.085), (s * 0.170, -0.045), (s * 0.205, -0.13), (s * 0.210, -0.27)], 6, closed=False), 0.022, "#a6d6d0")
    p.fill([(-0.255, -0.30), (0.255, -0.30), (0.215, -0.49), (-0.215, -0.49)], WALL)
    p.fill(rect(-0.275, -0.335, 0.275, -0.285), CREAM)
    for x in (-0.14, 0, 0.14):
        p.disc(x, -0.40, 0.040, TEAL, 0.014)


def belfry(p):
    p.fill(rect(-0.135, -0.49, 0.135, 0.02), WALL)
    p.fill(rect(0.055, -0.48, 0.125, 0.02), WALL_SHADE, 0)
    p.fill([(0.075, -0.20)] + arc(0, -0.09, 0.075, 0, 180, 12) + [(-0.075, -0.20)], INK, 0)
    p.fill(both([(0.0, -0.045), (0.028, -0.06), (0.036, -0.13), (0.058, -0.165)]), "#f3c64a", 0)
    p.dot(0, -0.178, 0.015, "#f3c64a")
    p.fill(rect(-0.160, -0.265, 0.160, -0.225), CREAM, 0.016)
    p.fill([(0.040, -0.49)] + arc(0, -0.39, 0.040, 0, 180, 10) + [(-0.040, -0.49)], INK, 0)
    p.fill([(-0.180, 0.01), (0.180, 0.01), (0, 0.175)], VERMILION)
    p.fill([(0.0, 0.02), (0.150, 0.02), (0, 0.155)], "#96241a", 0)


def bridge(p):
    p.fill(rect(-0.40, -0.52, 0.40, -0.36), "#4f9c9a", 0)
    for y in (-0.43, -0.475):
        p.line([(-0.30 + 0.02 * i, y + 0.020 * abs(math.sin(0.02 * i * math.pi / 0.12))) for i in range(31)], 0.014, "#a6d6d0")
    top = [(-0.36, -0.17), (0, -0.03), (0.36, -0.17)]
    p.fill(top + [(0.36, -0.40), (0.255, -0.40)] + arc(0.0, -0.40, 0.165, 0, 180, 18, 0.235) + [(-0.255, -0.40), (-0.36, -0.40)], WALL)
    p.line([(-0.36, -0.215), (0, -0.075), (0.36, -0.215)], 0.014, "#8a6a3c")
    p.fill(rect(-0.075, -0.05, 0.075, 0.075), WALL)
    p.fill([(0.030, -0.045)] + arc(0, 0.005, 0.030, 0, 180, 8) + [(-0.030, -0.045)], INK, 0)
    p.fill([(-0.105, 0.07), (0.105, 0.07), (0, 0.170)], VERMILION)


def inn(p):
    p.fill(rect(-0.195, -0.49, 0.195, -0.11), WALL)
    p.fill(rect(0.095, -0.48, 0.185, -0.11), WALL_SHADE, 0)
    for a, b in (((-0.195, -0.29), (0.195, -0.29)), ((-0.075, -0.29), (-0.075, -0.11)), ((0.075, -0.29), (0.075, -0.11))):
        p.line([a, b], 0.024, WOOD_DARK, round_ends=False)
    p.fill([(-0.245, -0.12), (0.245, -0.12), (0.150, 0.10), (-0.150, 0.10)], "#a8402a")
    for y in (-0.055, 0.015):
        p.line([(-0.19 + (y + 0.055) * 0.3, y), (0.19 - (y + 0.055) * 0.3, y)], 0.014, "#6f2015")
    p.fill(rect(0.070, 0.05, 0.130, 0.165), WALL)
    p.fill([(0.055, -0.49)] + arc(0, -0.40, 0.055, 0, 180, 10) + [(-0.055, -0.49)], INK, 0)
    for x in (-0.135, 0.135, 0.0):
        p.fill(rect(x - 0.026, -0.235, x + 0.026, -0.165), "#f3c64a", 0.013)
    p.line([(-0.195, -0.325), (-0.285, -0.325)], 0.020)
    p.disc(-0.262, -0.385, 0.045, "#f3c64a", 0.016)


def dovecote(p):
    side = curve([(0.120, 0.0), (0.132, -0.20), (0.165, -0.49)], 5, closed=False)
    p.fill(side + [(-x, y) for x, y in reversed(side)], CREAM)
    p.fill([(0.050, 0.0), (0.110, 0.0), (0.122, -0.20), (0.154, -0.48), (0.070, -0.48)], WALL_SHADE, 0)
    for k in range(4):
        for i in (-1, 0, 1) if k % 2 else (-0.5, 0.5):
            x, y = i * 0.078, -0.085 - k * 0.075
            p.fill([(x + 0.020, y - 0.022)] + arc(x, y, 0.020, 0, 180, 8) + [(x - 0.020, y - 0.022)], INK, 0)
    p.fill([(0.036, -0.49)] + arc(0, -0.425, 0.036, 0, 180, 10) + [(-0.036, -0.49)], INK, 0)
    p.fill(rect(-0.160, -0.030, 0.160, 0.012), WALL)
    p.fill(both([(0.0, 0.190), (0.055, 0.125), (0.150, 0.012)]), "#a8402a")
    p.fill([(0.0, 0.170), (0.047, 0.118), (0.125, 0.024), (0.0, 0.024)], "#7d2a1a", 0)
    for x, y, s in ((-0.190, 0.095, 1), (0.195, 0.135, -1), (0.230, -0.300, -1)):
        at = lambda q: [(x + s * 1.1 * a, y + 1.1 * b) for a, b in q]
        p.fill(at(curve([(0.075, 0.020), (0.045, 0.042), (0.012, 0.012), (-0.075, 0.010), (-0.035, -0.030), (0.025, -0.030)], 6)), "#fffdf4", 0.013)
        p.fill(at(curve([(0.010, 0.0), (-0.030, 0.080), (-0.055, 0.075), (-0.030, 0.0)], 6)), "#fffdf4", 0.012)


PLACES = {"fountain": fountain, "belfry": belfry, "bridge": bridge, "inn": inn, "dovecote": dovecote}


def horseshoe(r, wide=38, n=30):
    """Mozarabic arch: more than half a circle."""
    return arc(0.0, 0.06, r, -wide, 180 + wide, n)


def place_of_town(p, draw):
    outer, inner = horseshoe(0.415), horseshoe(0.300)
    x1, y1 = inner[0]
    x2, y2 = outer[0]
    p.fill(rect(-0.44, -0.69, 0.44, -0.12), "#a8322a", 0)
    p.fill([(x1, y1)] + inner[1:] + [(-x1, -0.52), (x1, -0.52)], NIGHT, 0)
    p.fill(rect(-0.32, -0.53, 0.32, y1 + 0.02), NIGHT, 0)
    for x, y in ((-0.17, 0.20), (0.18, 0.22), (0.0, 0.285), (-0.235, 0.09), (0.245, 0.10)):
        p.fill(star(x, y, 0.026, 4, 0.38), "#f3c64a", 0)
    p.fill(rect(-0.32, -0.535, 0.32, -0.465), LEAF, 0)
    draw(p)
    n = 13  # voussoirs, red and cream by turns
    for i in range(n):
        a0, a1 = -38 + 256 * i / n, -38 + 256 * (i + 1) / n
        p.fill(arc(0, 0.06, 0.415, a0, a1, 4) + arc(0, 0.06, 0.300, a1, a0, 4), VERMILION if i % 2 == 0 else CREAM, 0.015)
    for s in (-1, 1):
        p.fill(rect(s * 0.355 - 0.045, -0.52, s * 0.355 + 0.045, -0.235), "#8fb9b2")
        p.line([(s * 0.355 - 0.018, -0.50), (s * 0.355 - 0.018, -0.25)], 0.014, CREAM)
        p.fill([(s * 0.355 - 0.080, -0.175), (s * 0.355 + 0.080, -0.175), (s * 0.355 + 0.050, -0.245), (s * 0.355 - 0.050, -0.245)], GOLD)
    p.fill(rect(-0.46, -0.72, 0.46, -0.52), GOLD)
    for i in range(7):
        x = -0.39 + i * 0.13
        p.fill([(x, -0.545), (x + 0.045, -0.605), (x, -0.665), (x - 0.045, -0.605)], VERMILION if i % 2 else NIGHT, 0.014)


def star_sign(p, x, y):
    p.fill(star(x, y, 0.118, 8, 0.50), "#f3c64a", 0)
    p.dot(x, y, 0.030, VERMILION)


# ---- backs ----
def ribbon(p, x0, x1, y, waves, amp, w, cols):
    """The braid of the board's frame. Each piece holds one crossing and ends where the strands are far apart."""
    n = (x1 - x0) / (waves * 2)
    for turn, cross in enumerate(range(0, waves * 2 + 1, 2)):
        for k in (1, -1) if turn % 2 else (-1, 1):
            strand = lambda over: [(x0 + n * t, y + k * amp * math.sin(math.pi * t / 2)) for t in np.linspace(max(0, cross - 1 - over), min(waves * 2, cross + 1 + over), 17)]
            p.line(strand(0.0), w + 0.018, INK, round_ends=False)
            p.line(strand(0.04), w, cols[k > 0], round_ends=False)


def back(p, field, border, band, middle, edge=INK):
    paper(p, border, edge)
    p.clip(rect(*PANEL))
    p.fill(rect(*PANEL), field, 0)
    for s in (-1, 1):
        p.fill(rect(-0.5, s * 0.600 - 0.090, 0.5, s * 0.600 + 0.090), band)
        ribbon(p, -0.48, 0.48, s * 0.600, 4, 0.036, 0.030, ("#6aa3a8", "#f3dfae"))
        p.line([(-0.5, s * 0.508), (0.5, s * 0.508)], 0.020, GOLD)
    middle(p)
    p.end()
    p.line(rect(*PANEL), 0.036, INK, True)
    p.line(rect(*PANEL), 0.014, GOLD, True)


def island(p):
    """Resources: six fields around one, on the sea."""
    for y in (-0.40, 0.40):
        for x in (-0.24, 0.24):
            p.line([(x - 0.10 + 0.01 * i, y + 0.024 * abs(math.sin(0.01 * i * math.pi / 0.10))) for i in range(21)], 0.020, "#5b78bd")
    r = 0.138
    hexa = lambda x, y, k: [(x + k * math.sin(math.pi * i / 3), y + k * math.cos(math.pi * i / 3)) for i in range(6)]
    cells = [(0, 0)] + [(r * math.sqrt(3) * math.cos(math.pi * i / 3), r * math.sqrt(3) * math.sin(math.pi * i / 3)) for i in range(6)]
    for x, y in cells:
        p.fill(hexa(x, y, r + 0.045), INK, 0)
    for x, y in cells:
        p.fill(hexa(x, y, r + 0.024), GOLD, 0)
    for (x, y), c in zip(cells, ("#f4e4bc", "#3f7d4e", "#e8c25c", "#e0936c", "#b9cf76", "#b7c0da", "#e0936c")):
        p.fill(hexa(x, y, r - 0.016), c, 0.016)
    p.disc(0, 0, 0.062, VERMILION, 0.016)
    p.disc(0, 0, 0.024, CREAM, 0)


def sun(p):
    """Development: a great rosette."""
    for i in range(16):
        a = 2 * math.pi * i / 16
        p.fill(place([(-0.045, 0.24), (0.045, 0.24), (0, 0.385)], 0, 0, 1, a), "#f3c64a" if i % 2 else CREAM, 0.015)
    rosette(p, 0, 0, 0.270, GOLD, TEAL, CREAM, 8)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.fill(star(sx * 0.325, sy * 0.415, 0.055, 4, 0.40), GOLD, 0)


P = PANEL[3]
art("cards/knight", CARD)(lambda p: dev(p, [("#d8573c", P), ("#b3352a", 0.10), ("#8d2a22", -0.35)], knight, knight_sign))
art("cards/road-building", CARD)(lambda p: dev(p, [("#a9d3c8", P), ("#b9cf76", 0.115), ("#8fb457", -0.30)], roads, roads_sign))
art("cards/year-of-plenty", CARD)(lambda p: dev(p, [("#8fd0bd", P), ("#4ba391", 0.10), ("#2f7f73", -0.28)], invention, wheel_sign))
art("cards/monopoly", CARD)(lambda p: dev(p, [("#b48ab8", P), ("#8f6296", 0.10), ("#65406e", -0.34)], monopoly, lambda q, x, y: key(q, x - 0.014, y + 0.006, 0.245, 0, "#f3c64a", 0)))
for name, draw in PLACES.items():
    art(f"cards/victory-point-{name}", CARD)(lambda p, draw=draw: dev(p, [("#e7b548", P), ("#dba032", 0.0)], lambda q: place_of_town(q, draw), star_sign))
art("cards/back-resource", CARD)(lambda p: back(p, "#1f3266", CREAM, "#a8322a", island))
art("cards/back-development", CARD)(lambda p: back(p, "#a8322a", PURPLE, "#2b437f", sun, VELLUM))
