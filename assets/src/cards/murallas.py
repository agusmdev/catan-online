"""Murallas y Estandartes: the awards. The goods and the edicts are painted: assets/src3d/murallas_cards."""
import math

from awards import BOX, tile
from kit import STEEL_LIT, VERMILION, WALL, art, curve, place, rect, star
from shared.murallas import BRANCHES, branch, landmark

YELLOW = "#f3c64a"


def hill(p, col, y=-0.27):
    p.fill([(-0.5, -0.5)] + curve([(-0.5, y - 0.05), (-0.2, y + 0.01), (0.15, y + 0.015), (0.5, y - 0.06)], 8, closed=False) + [(0.5, -0.5)], col, 0.018)


def award_landmark(p, kind):
    for x, y, r in ((-0.27, 0.25, 0.030), (0.28, 0.27, 0.030), (-0.32, 0.02, 0.022), (0.32, 0.03, 0.022)):
        p.fill(star(x, y, r, 4, 0.38), YELLOW, 0)
    hill(p, "#8fb457")
    landmark(p, kind, 0, -0.27, 0.62, 0.020, 0.018)
    for s in (-1, 1):  # two houses at its foot give the size
        x = s * 0.285
        p.fill(rect(x - 0.060, -0.31, x + 0.060, -0.20), WALL, 0.017)
        p.fill([(x - 0.085, -0.205), (x + 0.085, -0.205), (x, -0.105)], VERMILION, 0.017)


def laurel(p):
    for s in (-1, 1):
        stem = [(s * 0.285 * math.sin(math.radians(a)), -0.015 - 0.285 * math.cos(math.radians(a))) for a in range(4, 153, 8)]
        p.line(stem, 0.024, "#2c5f45")
        for a in range(16, 160, 23):
            x, y = s * 0.285 * math.sin(math.radians(a)), -0.015 - 0.285 * math.cos(math.radians(a))
            for out in (-1, 1):
                p.fill(place(curve([(0, 0), (0.042, 0.065), (0, 0.140), (-0.042, 0.065)], 5), x, y, 1, s * (math.radians(a) - math.pi / 2 - out * 0.62)), "#8cba5c" if out > 0 else "#5c9a62", 0.014)
    p.fill([(-0.075, -0.295), (0.075, -0.295), (0.125, -0.385), (0.045, -0.365), (0, -0.325), (-0.045, -0.365), (-0.125, -0.385)], VERMILION, 0.016)
    branch(p, "watch", 0, 0.005, 0.285, STEEL_LIT, YELLOW)


SKY = {"works": [("#7fc3bd", 0.405), ("#4ba391", 0.05)], "fair": [("#f2c879", 0.405), ("#e59a4c", 0.05)], "watch": [("#7c8cc4", 0.405), ("#4c5b98", 0.05)]}
for kind in BRANCHES:
    art(f"murallas/award-{kind}", BOX)(lambda p, kind=kind: tile(p, SKY[kind], lambda q: award_landmark(q, kind)))
art("murallas/award-laurel", BOX)(lambda p: tile(p, [("#b3352a", 0.405), ("#8d2a22", 0.0)], laurel))
