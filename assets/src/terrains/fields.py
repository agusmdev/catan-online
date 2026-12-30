"""Fields: ripe ears on each side of the shield, more behind it, ploughed land below."""
import math

from shared.motifs import flower, wheat
from shared.pen import curve
from shared.sprite import sprite
from shared.tile import SIDE, frame, ground

FURROW = "#cf9a48"


def base(p, bend=0.0):
    ground(p, "fields")
    for k in range(3):
        y, w = -0.235 - k * 0.075, 0.38 - k * 0.12
        p.line([(t * w, y + 0.012 * math.sin(t * 5 + k)) for t in [i / 8 - 1 for i in range(17)]], 0.022, FURROW)
    for x, h in ((-0.13, 0.175), (0.13, 0.175), (0.0, 0.215)):
        wheat(p, x, 0.205, h, x * 0.6)
    for s in (-1, 1):
        wheat(p, s * (SIDE + 0.075), -0.185, 0.36, s * 0.05 + bend)
        wheat(p, s * (SIDE - 0.055), -0.205, 0.43, bend)


@sprite("tiles/fields-a", layer="tile", clip=True)
def fields_a(p):
    base(p)
    frame(p)


@sprite("tiles/fields-b", layer="tile", clip=True)
def fields_b(p):
    base(p, 0.07)
    p.fill(curve([(-0.075, -0.40), (0.075, -0.40), (0.035, -0.33), (0.095, -0.245), (0.0, -0.225), (-0.095, -0.245), (-0.035, -0.33)], 5), "#e29a16")  # sheaf
    for x in (-0.045, 0.0, 0.045):
        p.line([(x * 0.4, -0.315), (x * 1.3, -0.255)], 0.016, "#8a5514")
    p.line([(-0.045, -0.335), (0.045, -0.335)], 0.030, "#b4282d")
    frame(p)


@sprite("tiles/fields-c", layer="tile", clip=True)
def fields_c(p):
    base(p, -0.07)
    for x, y in ((-0.13, -0.29), (0.02, -0.335), (0.15, -0.28)):
        flower(p, x, y, "#d8391f", "#1d1420")  # poppies
    frame(p)
