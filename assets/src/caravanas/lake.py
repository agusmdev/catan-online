"""The desert of the river mills: a lake. It has no shield, and its middle is calm."""
import math

from shared.motifs import flower
from shared.pen import circle, curve, hexagon, place, rect, tint
from shared.spec import CREAM, INK, TILE_RISE, VERMILION
from shared.sprite import sprite
from shared.tile import FRAME, frame

SHORE, SHALLOW, WATER, WAVE = "#9cc07a", "#a9dbd6", "#4b9dc0", "#bfe3ea"


def ring(k):
    """The shore: an uneven round that keeps its distance from the frame."""
    pts = []
    for i in range(14):
        a = 2 * math.pi * i / 14
        r = 0.345 + 0.022 * math.sin(3 * a + 0.8) + 0.014 * math.sin(5 * a)
        pts.append((k * r * math.cos(a), k * r * 0.98 * math.sin(a)))
    return curve(pts, 6)


def reeds(p, x, y, s, n=3):
    for k in range(n):
        dx, h = (k - (n - 1) / 2) * 0.040 * s, (0.125, 0.165, 0.110)[k % 3] * s
        p.line([(x + dx, y), (x + dx * 1.5, y + h)], 0.0205, "#3f7a3f")
        p.fill(place(circle(0, 0, 0.015, 12, 0.036), x + dx * 1.5, y + h, s), "#7a4322", 0.012)


def lily(p, x, y, s, bloom):
    pad = [(0, 0)] + [(math.cos(math.radians(a)), 0.62 * math.sin(math.radians(a))) for a in range(-20, 291, 20)]
    p.fill(place(pad, x, y, 0.050 * s), "#5d9e55", 0.014)
    if bloom:
        p.dot(x - 0.008, y + 0.012, 0.019 * s, "#fbe3ea", 0.010)
        p.dot(x - 0.008, y + 0.012, 0.007 * s, "#f0b93c")


def boat(p, x, y, s):
    at = lambda pts: place(pts, x, y, s)
    p.fill(at(curve([(-0.5, 0.17), (-0.38, -0.10), (0.0, -0.18), (0.38, -0.10), (0.5, 0.17)], 6, closed=False)), "#a8623a", 0.018)
    p.fill(at(circle(0, 0.16, 0.47, 24, 0.085)), "#6d3a1c", 0.014)
    p.line(at([(-0.12, 0.10), (-0.12, 0.23)]), 0.018, "#d99a55", round_ends=False)
    p.line(at([(0.10, 0.18), (0.62, -0.16)]), 0.0205, INK)


@sprite("caravanas/lake", layer="tile", clip=True)
def lake(p):
    p.raised(hexagon(), TILE_RISE, "#f3e2b4", 0.014)
    p.fill(hexagon(FRAME), SHORE, 0)
    p.fill(ring(1.0), SHALLOW, 0.0225)
    p.fill(ring(0.86), WATER, 0)
    p.line(ring(0.86), 0.013, tint(WATER, "#1d1420", 0.35), closed=True)
    # Few waves, and none in the middle.
    for x, y, n in ((-0.13, 0.205, 3), (0.155, 0.150, 2), (-0.215, 0.02, 2), (0.05, -0.225, 3), (0.225, 0.015, 1)):
        q = [(x + (i / 8 - n / 2) * 0.060, y + 0.016 * abs(math.sin(math.pi * i / 8))) for i in range(8 * n + 1)]
        p.line(q, 0.0205, WAVE)
    boat(p, -0.155, 0.105, 0.165)
    lily(p, -0.150, -0.185, 1.1, True)
    lily(p, -0.225, -0.120, 0.8, False)
    lily(p, 0.135, 0.255, 0.8, False)
    reeds(p, -0.315, -0.185, 1.0)
    reeds(p, 0.300, 0.115, 0.95)
    reeds(p, 0.045, -0.375, 0.8, 2)
    flower(p, -0.075, 0.375, VERMILION)
    flower(p, 0.185, -0.330, CREAM)
    frame(p)
