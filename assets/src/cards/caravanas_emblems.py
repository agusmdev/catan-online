"""The award of the bridges, and one emblem for each scenario of Caravanas y Fronteras.

An emblem is a gilded frame of four lobes with one thing in it, made for 48 px. No words, and no colour of a player."""
import math

from awards import BOX, tile
from caravanas_cards import FLAME, FOAM, NIGHT, WATER, swell
from development import paved, tree
from kit import CREAM, GOLD, INK, LEAF, STEEL_LIT, TEAL, VELLUM, VERMILION, WALL, WALL_SHADE, WOOD, WOOD_DARK, arc, art, curve, offset, place, rect, straps


# ---- the award ----
def keeper(p):
    """Two arches over the water and the tower of who keeps them."""
    p.fill(rect(-0.5, -0.5, 0.5, -0.130), WATER, 0)
    deck = [(-0.5, 0.030), (0.5, 0.030)]
    wall = [(0.5, 0.030), (-0.5, 0.030), (-0.5, -0.300), (-0.355, -0.300)] + arc(-0.205, -0.225, 0.150, 180, 0, 16) + [(-0.055, -0.300), (0.055, -0.300)] + arc(0.205, -0.225, 0.150, 180, 0, 16) + [(0.355, -0.300), (0.5, -0.300)]
    p.fill(wall, WALL)
    for x in (-0.205, 0.205):
        p.line(arc(x, -0.225, 0.186, 172, 8, 16), 0.014, "#8a6a3c", round_ends=False)
    p.fill(rect(-0.5, 0.005, 0.5, 0.060), CREAM)
    p.fill(rect(-0.110, 0.0, 0.110, 0.235), WALL)
    p.fill(rect(0.040, 0.015, 0.100, 0.230), WALL_SHADE, 0)
    p.fill([(0.052, 0.015)] + arc(0, 0.085, 0.052, 0, 180, 10) + [(-0.052, 0.015)], INK, 0)
    p.fill([(-0.150, 0.225), (0.150, 0.225), (0, 0.365)], VERMILION)
    p.fill([(0, 0.240), (0.118, 0.240), (0, 0.345)], "#96241a", 0)
    for s in (-1, 1):  # lamps at both ends
        p.line([(s * 0.285, 0.050), (s * 0.285, 0.190)], 0.024)
        p.fill([(s * 0.285 - 0.034, 0.175), (s * 0.285 + 0.034, 0.175), (s * 0.285 + 0.026, 0.255), (s * 0.285 - 0.026, 0.255)], FLAME, 0.018)
    swell(p, -0.318, INK, 0.040)
    swell(p, -0.318)
    swell(p, -0.385, "#5b78bd", 0.020, 0.09)


art("awards/bridge-keeper", BOX)(lambda p: tile(p, [("#f0c98a", 0.405), ("#a9d3c8", 0.105)], keeper))


# ---- the frame ----
def lobes(r):
    """Four round lobes with a point between them."""
    out = []
    for i in range(4):
        a = 90 * i
        cx, cy = 0.190 * math.cos(math.radians(a)), 0.190 * math.sin(math.radians(a))
        out += arc(cx, cy, r, a - 72, a + 72, 14)
        out.append(((r + 0.105) * math.cos(math.radians(a + 45)), (r + 0.105) * math.sin(math.radians(a + 45))))
    return out


def emblem(field, picture):
    def draw(p):
        p.fill(lobes(0.306), VELLUM, 0)
        p.fill(lobes(0.292), INK, 0)
        p.fill(lobes(0.272), GOLD, 0)
        inner = lobes(0.236)
        p.clip(inner)
        p.fill(rect(-0.5, -0.5, 0.5, 0.5), field, 0)
        picture(p)
        p.end()
        p.line(inner, 0.030, INK, True)
    return draw


def ground(p, y, col, bow=0.03):
    p.fill(curve([(-0.6, y - bow), (0, y + bow), (0.6, y - bow), (0.6, -0.6), (-0.6, -0.6)], 8), col)


def open_road(p):
    """One road to the horizon, where the sun comes up."""
    p.disc(0, 0.085, 0.140, FLAME)
    for i in range(7):
        a = math.pi * (i + 0.5) / 7
        p.line([(0.185 * math.cos(a), 0.085 + 0.185 * math.sin(a)), (0.265 * math.cos(a), 0.085 + 0.265 * math.sin(a))], 0.032, FLAME)
    ground(p, 0.060, "#5c9a62", 0.012)
    left = curve([(-0.030, 0.066), (-0.105, 0.010), (0.010, -0.080), (-0.110, -0.200), (-0.230, -0.480)], 8, closed=False)
    right = curve([(0.030, 0.066), (-0.020, 0.010), (0.150, -0.080), (0.120, -0.200), (0.170, -0.480)], 8, closed=False)
    p.fill(left + right[::-1], "#f4e2b4", 0.026)
    tree(p, -0.250, -0.060, 1.0, VERMILION)
    tree(p, 0.270, -0.095, 1.15, VERMILION)


def cot(p, x, y, s, roof, flip=1):
    p.fill(place(rect(-0.080, 0, 0.080, 0.110), x, y, s), WALL, 0.024)
    p.fill(place(rect(-0.026, 0, 0.026, 0.065), x, y, s), INK, 0)
    p.fill(place([(-0.120, 0.100), (0.120, 0.100), (0, 0.235)], x, y, s), roof, 0.024)


def duel(p):
    """Two houses face each other, and on the way between them stands the grey cabin of nobody."""
    ground(p, 0.055, "#8fb457", 0.02)
    straps(p, [curve([(-0.225, 0.030), (-0.170, -0.150), (0.0, -0.200), (0.170, -0.150), (0.225, 0.030)], 8, closed=False)], 0.090, "#f4e2b4", 0.026)
    cot(p, -0.215, 0.020, 1.45, VERMILION)
    cot(p, 0.215, 0.020, 1.45, NIGHT)
    y = -0.275
    p.fill(rect(-0.125, y, 0.125, y + 0.135), "#a89f90", 0.026)
    p.line([(-0.125, y + 0.068), (0.125, y + 0.068)], 0.020, round_ends=False)
    p.fill(rect(-0.032, y, 0.032, y + 0.092), INK, 0)
    p.fill([(-0.172, y + 0.128), (0.172, y + 0.128), (0.100, y + 0.255), (-0.100, y + 0.255)], "#77716c", 0.026)


def fair(p):
    """The great tent."""
    ground(p, -0.215, "#8fb457", 0.01)
    n, cols = 5, ("#7b4a8c", CREAM)
    for k in range(n):
        a, b = -0.200 + 0.400 * k / n, -0.200 + 0.400 * (k + 1) / n
        p.fill(rect(a, -0.225, b, 0.030), cols[k % 2], 0.018)
        a, b = -0.270 + 0.540 * k / n, -0.270 + 0.540 * (k + 1) / n
        p.fill([(a, 0.020), (b, 0.020), (0, 0.270)], cols[(k + 1) % 2], 0.018)
        p.fill([(a, 0.026)] + arc((a + b) / 2, 0.022, 0.054, 180, 360, 8) + [(b, 0.026)], cols[k % 2], 0.018)
    p.fill([(-0.075, -0.225), (0.075, -0.225), (0, -0.045)], INK, 0)
    p.line([(0, 0.255), (0, 0.375)], 0.026)
    p.fill([(0, 0.385), (0.125, 0.345), (0, 0.300)], FLAME, 0.020)
    for x, y in ((-0.225, -0.250), (0.225, -0.250), (0.130, -0.305), (-0.130, -0.305)):
        p.disc(x, y, 0.062, FLAME, 0.022)
        p.disc(x, y, 0.024, "#a8701c", 0)


def river_mills(p):
    """The wheel, as large as the house."""
    p.fill(rect(-0.040, -0.270, 0.270, 0.080), WALL, 0.026)
    p.fill(rect(0.180, -0.260, 0.258, 0.080), WALL_SHADE, 0)
    p.fill([(-0.095, 0.070), (0.325, 0.070), (0.115, 0.290)], VERMILION, 0.026)
    p.fill(rect(0.150, -0.045, 0.205, 0.025), INK, 0)
    x, y, r = -0.090, -0.075, 0.185
    for i in range(8):
        a = 2 * math.pi * i / 8 + 0.2
        p.fill(place(rect(-0.046, -0.034, 0.046, 0.034), x + r * 1.10 * math.cos(a), y + r * 1.10 * math.sin(a), 1, a - math.pi / 2), WOOD, 0.020)
    p.disc(x, y, r, "#d99a55", 0.026)
    p.disc(x, y, r * 0.66, TEAL, 0.022)
    for i in range(4):
        a = math.pi * i / 4 + 0.2
        p.line([(x - r * 0.8 * math.cos(a), y - r * 0.8 * math.sin(a)), (x + r * 0.8 * math.cos(a), y + r * 0.8 * math.sin(a))], 0.030)
    p.disc(x, y, 0.046, FLAME, 0.022)
    p.fill(rect(-0.5, -0.5, 0.5, -0.235), WATER, 0)
    swell(p, -0.238, INK, 0.052)
    swell(p, -0.238, FOAM, 0.026)
    swell(p, -0.325, "#7f9ad8", 0.026, 0.09)


def lanterns(p):
    """One lantern in the night, and two more on their way behind it."""
    for x, y, r in ((-0.225, 0.170, 0.030), (0.215, 0.215, 0.026), (0.110, 0.345, 0.020), (-0.110, 0.335, 0.018)):
        p.disc(x, y, r * 0.6, CREAM, 0)
    ground(p, -0.215, "#2f6a5a", 0.02)
    for s in (-1, 1):
        x, y = s * 0.270, -0.120
        p.line([(x, y + 0.090), (x, y - 0.125)], 0.024)
        p.fill([(x - 0.044, y + 0.040), (x + 0.044, y + 0.040), (x + 0.034, y - 0.055), (x - 0.034, y - 0.055)], FLAME, 0.022)
        p.line([(x - 0.056, y + 0.045), (x + 0.056, y + 0.045)], 0.030)
    p.disc(0, 0.005, 0.225, "#5c6596", 0)
    p.line(arc(0, 0.215, 0.080, 0, 180, 12), 0.032)
    p.fill([(-0.150, 0.130), (0.150, 0.130), (0.055, 0.225), (-0.055, 0.225)], VERMILION, 0.026)
    p.fill([(-0.125, 0.130), (0.125, 0.130), (0.095, -0.160), (-0.095, -0.160)], FLAME, 0.026)
    p.fill(curve([(0, 0.085), (0.060, -0.045), (0.034, -0.120), (-0.034, -0.120), (-0.060, -0.045)], 7), "#e8641c", 0.020)
    p.fill(curve([(0, -0.010), (0.024, -0.070), (0, -0.108), (-0.024, -0.070)], 6), CREAM, 0)
    p.fill(rect(-0.130, -0.215, 0.130, -0.155), VERMILION, 0.026)


def coast_fires(p):
    """A beacon on its tower, its light on the water, and a merchant ship that steers for it."""
    p.fill([(0.150, 0.150), (-0.6, 0.330), (-0.6, -0.130)], "#f7cf8a", 0)
    p.fill(rect(-0.5, -0.5, 0.5, -0.115), WATER, 0)
    p.fill([(0.060, -0.115), (-0.420, -0.115), (-0.320, -0.215), (0.0, -0.170)], "#c98f5c", 0)
    p.line([(-0.5, -0.115), (0.5, -0.115)], 0.020, round_ends=False)
    p.line([(-0.265, -0.090), (-0.265, 0.180)], 0.028)
    p.fill([(-0.265, 0.205), (-0.150, 0.170), (-0.265, 0.135)], TEAL, 0.018)
    sail = curve([(-0.265, 0.120), (-0.150, 0.105), (-0.055, 0.030), (-0.045, -0.045)], 7, closed=False) + [(-0.265, -0.045)]
    p.fill(sail, CREAM, 0.024)
    p.clip(sail)
    p.fill(rect(-0.4, 0.005, 0.1, 0.060), VERMILION, 0)
    p.end()
    p.line(sail, 0.024, INK, True)
    p.fill([(-0.365, -0.085), (-0.010, -0.085), (-0.075, -0.195), (-0.310, -0.195)], WOOD, 0.024)
    p.line([(-0.375, -0.200), (-0.020, -0.200)], 0.026, FOAM)
    p.fill(curve([(-0.260, -0.5), (-0.080, -0.290), (0.080, -0.235), (0.300, -0.200), (0.6, -0.190), (0.6, -0.5)], 7), "#5c9a62", 0.026)
    p.fill([(0.030, -0.245), (0.270, -0.245), (0.240, 0.005), (0.060, 0.005)], WALL, 0.026)
    p.fill([(0.180, -0.235), (0.258, -0.235), (0.230, 0.000), (0.172, 0.000)], WALL_SHADE, 0)
    p.fill([(0.185, -0.245)] + arc(0.150, -0.170, 0.035, 0, 180, 8) + [(0.115, -0.245)], INK, 0)
    p.fill([(0.022, 0.070), (0.278, 0.070), (0.240, -0.005), (0.060, -0.005)], "#46506a", 0.026)
    p.fill(curve([(0.150, 0.350), (0.195, 0.235), (0.252, 0.200), (0.244, 0.085), (0.150, 0.060), (0.056, 0.085), (0.040, 0.180), (0.092, 0.225)], 7), "#e8641c", 0.026)
    p.fill(curve([(0.154, 0.235), (0.198, 0.145), (0.150, 0.075), (0.098, 0.140)], 7), FLAME, 0)


def workshops(p):
    """A wagon under its load: a barrel, a jar and a roll of cloth."""
    ground(p, -0.215, "#b98a4e", 0.01)
    p.fill(curve([(-0.215, -0.040), (-0.245, 0.070), (-0.215, 0.180), (-0.085, 0.180), (-0.055, 0.070), (-0.085, -0.040)], 6), WOOD, 0.026)
    for y in (0.015, 0.125):
        p.line([(-0.236, y), (-0.064, y)], 0.026, STEEL_LIT, round_ends=False)
    p.fill(curve([(0.020, -0.040), (-0.030, 0.060), (0.020, 0.150), (0.010, 0.225), (0.100, 0.225), (0.090, 0.150), (0.140, 0.060), (0.090, -0.040)], 6), TEAL, 0.026)
    p.line([(-0.020, 0.070), (0.130, 0.070)], 0.028, CREAM, round_ends=False)
    p.fill(rect(0.150, -0.040, 0.275, 0.085), "#7b4a8c", 0.026)
    p.disc(0.212, 0.085, 0.063, CREAM, 0.024, 0.036)
    p.disc(0.212, 0.085, 0.022, "#7b4a8c", 0, 0.013)
    p.fill([(-0.310, -0.020), (0.310, -0.020), (0.275, -0.125), (-0.275, -0.125)], VERMILION, 0.026)
    for x in (-0.160, 0.160):
        p.disc(x, -0.165, 0.108, "#d99a55", 0.028)
        for k in range(3):
            a = math.pi * k / 3 + 0.5
            p.line([(x - 0.1 * math.cos(a), -0.165 - 0.1 * math.sin(a)), (x + 0.1 * math.cos(a), -0.165 + 0.1 * math.sin(a))], 0.024)
        p.disc(x, -0.165, 0.030, FLAME, 0.018)


for name, field, picture in (
    ("open-road", "#a9d3e8", open_road),
    ("duel", "#f0d493", duel),
    ("fair", "#8fcfd0", fair),
    ("river-mills", "#cfe3c0", river_mills),
    ("lanterns", NIGHT, lanterns),
    ("coast-fires", "#e9a07c", coast_fires),
    ("workshops", "#f0d493", workshops),
):
    art(f"scenarios/{name}", BOX, "icon")(emblem(field, picture))
