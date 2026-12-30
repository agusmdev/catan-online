"""Pasture: one sheep on each side of the shield and one behind it."""
from shared.motifs import flower, sheep, tuft
from shared.pen import circle, rect
from shared.sprite import sprite
from shared.tile import SIDE, frame, ground


def base(p, flips):
    ground(p, "pasture")
    for x, y in ((-0.37, 0.175), (0.37, 0.175), (-0.36, -0.215), (0.36, -0.215)):
        tuft(p, x, y)
    sheep(p, 0.0, 0.235, 0.255, flips[0])
    sheep(p, -SIDE - 0.005, -0.10, 0.275, flips[1])
    sheep(p, SIDE + 0.005, -0.10, 0.275, flips[2])


@sprite("tiles/pasture-a", layer="tile", clip=True)
def pasture_a(p):
    base(p, (False, False, True))
    flower(p, -0.11, -0.285, "#fdf5df")
    flower(p, 0.12, -0.30, "#fdf5df")
    flower(p, 0.0, -0.355, "#d8391f")
    frame(p)


@sprite("tiles/pasture-b", layer="tile", clip=True)
def pasture_b(p):
    base(p, (True, True, True))
    for y in (-0.275, -0.338):  # fence
        p.fill(rect(-0.21, y - 0.018, 0.21, y + 0.018), "#d39a58", 0.012)
    for x in (-0.15, 0.0, 0.15):
        p.fill(rect(x - 0.023, -0.375, x + 0.023, -0.235), "#d39a58", 0.012)
    frame(p)


@sprite("tiles/pasture-c", layer="tile", clip=True)
def pasture_c(p):
    base(p, (False, True, False))
    p.fill(circle(0.0, -0.325, 0.165, 32, 0.062), "#f4ecc8", 0)
    p.fill(circle(0.0, -0.325, 0.145, 32, 0.050), "#5fa9c4", 0.018)  # pond
    p.line([(-0.07, -0.325), (0.02, -0.325)], 0.016, "#fdf5df")
    frame(p)
