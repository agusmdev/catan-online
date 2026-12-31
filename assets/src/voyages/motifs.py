"""What several pictures of the voyages share: the moonbloom, a flame, and the plaque where the app writes."""
import math

from shared.pen import circle, curve, hexagon, place
from shared.spec import CREAM, GOLD, TILE_RISE
from shared.tile import FRAME

PETAL, PETAL_SHADE, HEART = "#f7f5ff", "#c3c4ea", "#f3c64a"
NIGHT, LEAF = "#4d437c", "#5fa287"
PLAQUE = (0.0, -0.282)  # a village: the resource it asks for. A grove: how many blooms are left


def ground(p, col):
    """As shared.tile.ground, in a colour that no terrain has: a site is no land hex."""
    p.raised(hexagon(), TILE_RISE, "#f3e2b4", 0.014)
    p.fill(hexagon(FRAME), col, 0)


def moonbloom(p, x, y, s, ink=0.018):
    """Five broad petals around a crescent of gold. s: its width. Never a daisy: the petals are few and pointed."""
    petal = curve([(0, 0.05), (0.17, 0.20), (0.15, 0.37), (0, 0.52), (-0.15, 0.37), (-0.17, 0.20)], 5)
    for i in range(5):
        p.fill(place(petal, x, y, s, i * math.tau / 5), PETAL, ink)
    for i in range(5):
        p.fill(place([(0, 0.10), (0.055, 0.25), (0, 0.38), (-0.055, 0.25)], x, y, s, i * math.tau / 5), PETAL_SHADE, 0)
    p.fill(circle(x, y, 0.135 * s, 20), HEART, ink * 0.8)


def crescent(x, y, r, bite=0.42):
    """A moon that opens to the upper right."""
    outer = [(r * math.cos(a), r * math.sin(a)) for a in [math.radians(75 + 300 * i / 28) for i in range(29)]]
    inner = [(r * bite + r * 0.80 * math.cos(a), r * bite + r * 0.80 * math.sin(a)) for a in [math.radians(255 - 240 * i / 20 + 60) for i in range(21)]]
    return [(x + a, y + b) for a, b in outer + [q for q in inner if math.hypot(*q) < r * 0.97]]


def flame(p, x, y, s, ink=0.018):
    p.fill(place(curve([(0, 0), (0.30, 0.12), (0.34, 0.42), (0.16, 0.62), (0.04, 1.0), (-0.12, 0.72), (-0.34, 0.46), (-0.30, 0.12)], 5), x, y, s), "#e8542a", ink)
    p.fill(place(curve([(0, 0.05), (0.16, 0.16), (0.12, 0.38), (0, 0.60), (-0.14, 0.36), (-0.16, 0.16)], 5), x, y, s), "#ffd35c", 0)


def plaque(p):
    """An empty cream disc at the foot of the tile. The app puts a sign or a number on it."""
    p.fill(circle(*PLAQUE, 0.140, 40), GOLD, 0.0205)
    p.fill(circle(*PLAQUE, 0.118, 40), CREAM, 0.010)
