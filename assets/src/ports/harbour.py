"""Ships and piers. A port is one ship sprite plus the pier sprite of its coast side.

Ship: the anchor is the middle of the sail. Pier: the anchor is the middle of the coast edge, and its two
planks end exactly at the two harbour corners.
"""
import math

from shared.pen import curve, rect
from shared.resources import KINDS, sign
from shared.spec import CORNERS, CREAM, INK, PORT, VERMILION
from shared.sprite import sprite

SIDES = {"ne": 5, "nw": 0, "w": 1, "sw": 2, "se": 3, "e": 4}  # first corner of that side, counter-clockwise


def ship(p, kind):
    """A sail that is all sign: the resource large, the ratio small below it."""
    hull = curve([(-0.215, -0.165), (-0.15, -0.228), (0.0, -0.245), (0.15, -0.228), (0.215, -0.165)], 6, closed=False)
    p.fill(rect(-0.013, -0.18, 0.013, 0.262), "#7a3d22", 0)
    p.fill(hull, "#a8452a", 0)
    p.line([(-0.18, -0.193), (0.18, -0.193)], 0.018, "#f3c64a", round_ends=False)
    p.fill([(0.0, 0.232), (0.085, 0.250), (0.0, 0.272)], VERMILION, 0)
    p.fill(rect(-0.198, -0.155, 0.198, 0.220), INK, 0)
    p.fill(rect(-0.185, -0.142, 0.185, 0.207), CREAM, 0)
    if kind == "any":
        p.text("3:1", 0, 0.032, 0.160, INK)
        return
    sign(p, kind, 0, 0.080, 0.245)
    p.text("2:1", 0, -0.091, 0.080, INK)


def pier(p, side):
    i = SIDES[side]
    a, b = CORNERS[i], CORNERS[(i + 1) % 6]
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    sx, sy = PORT[side]
    for cx, cy in (a, b):
        cx, cy = cx - mx, cy - my
        n = math.hypot(cx - sx, cy - sy)
        ux, uy = (cx - sx) / n, (cy - sy) / n
        plank = lambda s, t, w: [(sx + ux * s - uy * w, sy + uy * s + ux * w), (sx + ux * s + uy * w, sy + uy * s - ux * w), (sx + ux * t + uy * w, sy + uy * t - ux * w), (sx + ux * t - uy * w, sy + uy * t + ux * w)]
        p.fill(plank(0.12, n, 0.036), "#c98d4c", 0)
        for k in range(3):
            t = n - 0.05 - k * 0.075
            p.fill(plank(t - 0.0075, t + 0.0075, 0.036), INK, 0)


for kind in ("any", *KINDS):
    sprite(f"ports/ship-{kind}", layer="ship", outline=True, shadow=True)(lambda p, kind=kind: ship(p, kind))
for side in SIDES:
    sprite(f"ports/pier-{side}", layer="pier", outline=True)(lambda p, side=side: pier(p, side))
