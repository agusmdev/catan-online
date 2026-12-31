"""Signs of the expansion Murallas y Estandartes. Cards, icons, awards, the die and the board draw them from here.

    good(pen, "tile", x, y, size)       a good, like resources.sign: large silhouette, sharp from 16 px up
    branch(pen, "works", x, y, size)    the sign of a branch, in one or two flat colours
    raven(x, y, size)                   the points of the bird of the raid
    landmark(pen, "works", x, y, size)  a landmark that stands on x, y, size high
"""
import math

from .pen import circle, curve, place, rect
from .spec import CREAM, GOLD, INK

GOODS = ("tile", "ale", "steel")  # the codes of contracts/murallas.md
BRANCHES = ("works", "fair", "watch")
STONE, STONE_LIT, STONE_DARK = "#b9ab95", "#d8ccb6", "#8a7b69"
AZURE, AZURE_DARK, FOAM, BEER = "#2b62b8", "#1d3f86", "#fffaf0", "#eda21c"
IRON, IRON_LIT, IRON_DARK = "#9aa9c4", "#eef3fb", "#4d5c80"
INK_SHARE = 0.062  # as in resources.py


# ---- goods ----
def good(p, kind, x, y, size):
    ink = size * INK_SHARE
    at = lambda pts, turn=0.0: place(pts, x, y, size, turn)
    {"tile": _tile, "ale": _ale, "steel": _steel}[kind](p, at, ink)
    return p


def _tile(p, at, ink):
    """One glazed tile that stands on its corner: no other sign is a diamond."""
    p.fill(at([(0, -0.48), (0.48, 0), (0, 0.48), (-0.48, 0)]), FOAM, ink)
    for a in range(4):
        turn = math.pi / 2 * a
        p.fill(at([(0, 0.425), (0.160, 0.265), (0, 0.105), (-0.160, 0.265)], turn), AZURE, 0)
    p.fill(at(circle(0, 0, 0.105, 20)), BEER, ink * 0.8)


def _ale(p, at, ink):
    """A tankard with its handle and a head of foam."""
    handle = at(curve([(0.16, 0.16), (0.40, 0.14), (0.43, -0.10), (0.36, -0.28), (0.16, -0.28)], closed=False))
    p.line(handle, at([(0.115, 0)])[0][0] - at([(0, 0)])[0][0] + ink * 2, INK)
    p.line(handle, at([(0.100, 0)])[0][0] - at([(0, 0)])[0][0], "#b9773c")
    p.fill(at([(-0.34, -0.46), (0.20, -0.46), (0.17, 0.20), (-0.31, 0.20)]), BEER, ink)
    p.fill(at([(-0.325, -0.36), (0.185, -0.36), (0.18, -0.24), (-0.32, -0.24)]), "#8f4e26", 0)
    p.fill(at(curve([(-0.38, 0.12), (-0.41, 0.28), (-0.27, 0.36), (-0.20, 0.47), (-0.02, 0.42), (0.10, 0.46), (0.20, 0.34), (0.27, 0.22), (0.20, 0.10), (0.07, 0.15), (0.00, 0.02), (-0.10, 0.14), (-0.25, 0.10)], 5)), FOAM, ink)


def _steel(p, at, ink):
    """An anvil with a bright face. Its waist and its horn are like nothing else."""
    body = [(-0.48, 0.26), (-0.22, 0.26), (-0.22, 0.34), (0.46, 0.34), (0.46, 0.10), (0.20, 0.04), (0.14, -0.14), (0.34, -0.24), (0.34, -0.40), (-0.30, -0.40), (-0.30, -0.24), (-0.10, -0.14), (-0.14, 0.04), (-0.34, 0.10)]
    p.fill(at(body), IRON, 0)
    p.fill(at([(-0.48, 0.26), (-0.22, 0.26), (-0.22, 0.34), (0.46, 0.34), (0.46, 0.215), (-0.41, 0.195)]), IRON_LIT, 0)
    p.fill(at([(0.20, 0.04), (0.14, -0.14), (0.34, -0.24), (0.34, -0.40), (0.04, -0.40), (0.02, 0.04)]), IRON_DARK, 0)
    p.line(at(body), ink, closed=True)


# ---- branches ----
def branch(p, kind, x, y, size, col=CREAM, accent="#f3c64a"):
    at = lambda pts, turn=0.0: place(pts, x, y, size, turn)
    {"works": _dividers, "fair": _scales, "watch": _helmet}[kind](p, at, size, col, accent)
    return p


def _dividers(p, at, s, col, accent):
    """The dividers of a master builder, over the arc they draw."""
    p.line(at([(0.36 * math.cos(math.radians(a)), 0.02 + 0.36 * math.sin(math.radians(a))) for a in range(215, 326, 10)]), 0.075 * s, accent)
    for k in (-1, 1):
        p.fill(at([(k * 0.02, 0.36), (k * 0.13, 0.30), (k * 0.37, -0.46), (k * 0.33, -0.48), (k * 0.23, -0.40)]), col, 0)
    p.fill(at(circle(0, 0.33, 0.145, 20)), col, 0)
    p.fill(at(circle(0, 0.33, 0.060, 14)), accent, 0)


def _scales(p, at, s, col, accent):
    """A balance with two full pans."""
    p.line(at([(0, 0.38), (0, -0.36)]), 0.085 * s, col, round_ends=False)
    p.line(at([(-0.38, 0.24), (0.38, 0.24)]), 0.085 * s, col)
    p.fill(at([(-0.20, -0.46), (0.20, -0.46), (0.10, -0.33), (-0.10, -0.33)]), col, 0)
    p.fill(at(circle(0, 0.40, 0.075, 16)), accent, 0)
    for k in (-1, 1):
        p.line(at([(k * 0.38 - 0.13, -0.06), (k * 0.38, 0.24), (k * 0.38 + 0.13, -0.06)]), 0.040 * s, col)
        p.fill(at([(k * 0.35 + 0.155 * math.cos(math.radians(a)) + k * 0.03, -0.06 + 0.17 * math.sin(math.radians(a))) for a in range(180, 361, 15)]), accent, 0)


def _helmet(p, at, s, col, accent):
    """A pointed helmet with cheeks and a nose guard, seen from the front."""
    dome = curve([(0.37, -0.06), (0.33, 0.14), (0.19, 0.34), (0, 0.50), (-0.19, 0.34), (-0.33, 0.14), (-0.37, -0.06)], 6, closed=False)
    p.fill(at(dome), col, 0)
    for k in (-1, 1):
        p.fill(at([(k * 0.37, -0.02), (k * 0.37, -0.24), (k * 0.27, -0.42), (k * 0.10, -0.50), (k * 0.13, -0.34), (k * 0.24, -0.22), (k * 0.24, -0.02)]), col, 0)
    p.fill(at(rect(-0.37, -0.07, 0.37, 0.05)), accent, 0)
    p.fill(at([(-0.065, 0.0), (0.065, 0.0), (0.080, -0.31), (-0.080, -0.31)]), accent, 0)


# ---- the raid ----
RAVEN = [(0.52, 0.10), (0.40, 0.205), (0.30, 0.255), (0.19, 0.235), (0.11, 0.13), (0.10, 0.30), (0.04, 0.50), (-0.04, 0.33), (-0.12, 0.47), (-0.16, 0.28), (-0.27, 0.38), (-0.26, 0.19), (-0.39, 0.23), (-0.32, 0.05), (-0.25, -0.05), (-0.50, -0.12), (-0.44, -0.20), (-0.49, -0.27), (-0.38, -0.29), (-0.36, -0.38), (-0.20, -0.24), (0.00, -0.20), (0.02, -0.33), (0.07, -0.18), (0.22, -0.08), (0.29, 0.08), (0.38, 0.105)]


def raven(x, y, size, turn=0.0, flip=False):
    """A flying raven: ragged wing, wedge of a tail, a beak as long as its head. Always dark, or it is a dove."""
    return place(RAVEN, x, y, size, turn, flip)


# ---- landmarks, of bare stone and gold: they belong to nobody ----
def landmark(p, kind, x, y, h, edge=0.016, ink=0):
    """ink: a contour. The board gives its sprites one of their own."""
    at = lambda pts: place(pts, x, y, h)
    {"works": _clock_tower, "fair": _exchange, "watch": _citadel}[kind](p, at, h, edge, ink)
    return p


def _clock_tower(p, at, h, edge, ink):
    p.fill(at(rect(-0.135, 0, 0.135, 0.80)), STONE_LIT, ink)
    p.fill(at(rect(0.05, 0.02, 0.120, 0.80)), STONE, 0)
    p.fill(at([(-0.18, 0.79), (0.18, 0.79), (0, 1.0)]), GOLD, ink)
    p.line(at([(-0.18, 0.79), (0.18, 0.79)]), edge, INK, round_ends=False)
    p.fill(at(circle(0, 0.625, 0.200, 32)), INK, 0)
    p.fill(at(circle(0, 0.625, 0.165, 32)), CREAM, 0)
    p.line(at([(0, 0.735), (0, 0.625), (0.080, 0.580)]), 0.048 * h, INK)


def _exchange(p, at, h, edge, ink):
    p.fill(at(rect(-0.23, 0, 0.23, 0.62)), STONE_LIT, ink)
    p.fill(at(circle(0, 0.935, 0.062, 18)), GOLD, ink)
    p.fill(at([(-0.21, 0.62)] + [(0.21 * math.cos(math.radians(a)), 0.62 + 0.27 * math.sin(math.radians(a))) for a in range(180, -1, -10)]), GOLD, ink)
    for k in (-1, 0, 1):
        p.fill(at([(k * 0.140 + 0.045, 0.24)] + [(k * 0.140 + 0.045 * math.cos(math.radians(a)), 0.47 + 0.045 * math.sin(math.radians(a))) for a in range(0, 181, 20)] + [(k * 0.140 - 0.045, 0.24)]), INK, 0)
    p.fill(at(rect(-0.27, 0.575, 0.27, 0.645)), INK, 0)


def _citadel(p, at, h, edge, ink):
    """A broad keep: the wide crown of battlements and the fire on it tell it from any wall."""
    p.fill(at(curve([(0.015, 1.03), (0.060, 0.91), (0.115, 0.85), (0.075, 0.74), (-0.075, 0.74), (-0.115, 0.86), (-0.045, 0.90)], 5)), GOLD, ink)
    p.fill(at(rect(-0.165, 0, 0.165, 0.60)), STONE_LIT, ink)
    p.fill(at(rect(0.05, 0.02, 0.150, 0.60)), STONE, 0)
    p.fill(at([(-0.165, 0.46), (0.165, 0.46), (0.255, 0.57), (0.255, 0.80), (0.135, 0.80), (0.135, 0.705), (0.060, 0.705), (0.060, 0.76), (-0.060, 0.76), (-0.060, 0.705), (-0.135, 0.705), (-0.135, 0.80), (-0.255, 0.80), (-0.255, 0.57)]), STONE_LIT, ink)
    p.line(at([(-0.25, 0.575), (0.25, 0.575)]), edge, INK, round_ends=False)
    p.fill(at(rect(-0.045, 0.24, 0.045, 0.43)), INK, 0)
