"""Mountains: one snowy peak on each side of the shield and a far one above it."""
import math

from shared.motifs import peak
from shared.pen import circle, curve, rect
from shared.spec import CREAM, INK
from shared.sprite import sprite
from shared.tile import SIDE, frame, ground


def base(p, far=0.0):
    ground(p, "mountains")
    peak(p, far, 0.16, 0.36, 0.265)
    for s in (-1, 1):
        peak(p, s * SIDE, -0.205, 0.40, 0.45)


@sprite("tiles/mountains-a", layer="tile", clip=True)
def mountains_a(p):
    base(p)
    for x, y, r in ((-0.09, -0.300, 0.050), (0.02, -0.325, 0.060), (0.135, -0.290, 0.042)):  # boulders
        p.fill(curve([(x - r, y - r * 0.6), (x - r * 0.8, y + r * 0.4), (x, y + r * 0.8), (x + r * 0.8, y + r * 0.3), (x + r, y - r * 0.6)], 4), "#8b9cc8", 0.018)
    frame(p)


@sprite("tiles/mountains-b", layer="tile", clip=True)
def mountains_b(p):
    base(p)
    door = [(-0.075, -0.365), (0.075, -0.365)] + [(0.075 * math.cos(math.pi * i / 12), -0.300 + 0.075 * math.sin(math.pi * i / 12)) for i in range(13)]
    p.fill(door, INK, 0.05, "#8a5a30")  # mine in a timber frame
    p.ring(door, 0.016, INK)
    frame(p)


@sprite("tiles/mountains-c", layer="tile", clip=True)
def mountains_c(p):
    base(p)
    p.fill(circle(0.0, -0.305, 0.155, 32, 0.060), "#4d7fc0", 0.0205)  # mountain lake
    for x, y in ((-0.05, -0.295), (0.045, -0.320)):
        p.line([(x - 0.045, y), (x + 0.045, y)], 0.018, CREAM)
    frame(p)
