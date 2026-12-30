"""Desert: a gilded sun over dunes. It has no shield, so the picture fills the tile."""
import math

from shared.motifs import tuft
from shared.pen import circle, place
from shared.spec import GOLD, INK, VERMILION
from shared.sprite import sprite
from shared.tile import frame, ground


def dune(p, y, h, phase, col):
    top = [(x / 20 * 0.46, y + h * (0.5 + 0.5 * math.sin(x / 20 * 4.2 + phase))) for x in range(-20, 21)]
    p.fill(top + [(0.46, -0.44), (-0.46, -0.44)], col, 0)
    p.line(top, 0.0205, "#a8651f")


@sprite("tiles/desert-a", layer="tile", clip=True)
def desert_a(p):
    ground(p, "desert")
    x, y, r = 0.0, 0.165, 0.115
    for i in range(12):
        ray = [(r * 0.95, -0.030), (r * 1.72, 0.0), (r * 0.95, 0.030)]
        p.fill(place(ray, x, y, 1, i * math.pi / 6), VERMILION if i % 2 else "#efb63a", 0.013)
    p.fill(circle(x, y, r), "#f0b93c")
    for s in (-1, 1):
        p.dot(x + s * 0.042, y + 0.022, 0.0125)
    p.line([(x - 0.040, y - 0.034), (x, y - 0.052), (x + 0.040, y - 0.034)], 0.018)
    dune(p, -0.105, 0.070, 0.4, "#e9c47c")
    dune(p, -0.215, 0.075, 2.6, "#deb066")
    dune(p, -0.335, 0.075, 4.6, "#e9c47c")
    p.fill([(-0.300, -0.20), (-0.262, -0.20), (-0.262, -0.03), (-0.300, -0.03)], "#5f9150", 0.018)  # cactus, left of the robber
    for s in (-1, 1):
        p.line([(-0.281, -0.13), (-0.281 + s * 0.055, -0.13), (-0.281 + s * 0.055, -0.075)], 0.046, INK)
        p.line([(-0.281, -0.13), (-0.281 + s * 0.055, -0.13), (-0.281 + s * 0.055, -0.075)], 0.020, "#5f9150")
    p.line([(-0.281, -0.19), (-0.281, -0.045)], 0.022, "#5f9150")
    frame(p)
