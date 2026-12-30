"""Hills: banks of layered clay on each side of the shield, and the bricks made from them."""
from shared.motifs import clay_hill, tuft
from shared.pen import circle, curve, rect
from shared.sprite import sprite
from shared.tile import SIDE, frame, ground

CLAY, SEAM, SHADE = "#c4532f", "#f4c08e", "#a13f25"
GRASS = "#6d8a3a"


def base(p):
    ground(p, "hills")
    clay_hill(p, 0.0, 0.13, 0.60, 0.235, "#d9733f", "#f4c08e", "#bf5c31")
    clay_hill(p, -SIDE - 0.01, -0.165, 0.60, 0.345, CLAY, SEAM, SHADE)
    clay_hill(p, SIDE + 0.01, -0.165, 0.60, 0.345, CLAY, SEAM, SHADE)
    for x, y in ((0.0, 0.352), (-SIDE, 0.172), (SIDE, 0.172)):
        tuft(p, x, y, GRASS)


def brick(p, x, y):
    p.fill(rect(x - 0.046, y, x + 0.046, y + 0.056), "#b23521", 0.018)


@sprite("tiles/hills-a", layer="tile", clip=True)
def hills_a(p):
    base(p)
    for x, y in ((-0.095, -0.36), (0.0, -0.36), (0.095, -0.36), (-0.048, -0.302), (0.048, -0.302)):
        brick(p, x, y)
    for s in (-1, 1):
        tuft(p, s * 0.27, -0.285, GRASS)
    frame(p)


@sprite("tiles/hills-b", layer="tile", clip=True)
def hills_b(p):
    base(p)
    jar = curve([(-0.045, -0.40), (0.045, -0.40), (0.085, -0.325), (0.04, -0.265), (0.045, -0.235), (-0.045, -0.235), (-0.04, -0.265), (-0.085, -0.325)], 5)
    p.fill(jar, "#b23521", 0.020)  # clay jar
    p.line([(-0.07, -0.325), (0.07, -0.325)], 0.0205, SEAM)
    for x, y in ((-0.23, -0.305), (0.23, -0.305)):
        brick(p, x, y)
    frame(p)


@sprite("tiles/hills-c", layer="tile", clip=True)
def hills_c(p):
    base(p)
    pit = circle(0.0, -0.325, 0.135, 28, 0.062)
    p.fill(pit, "#a13f25", 0.0205)  # clay pit with a spade
    p.fill(circle(0.0, -0.338, 0.085, 24, 0.032), "#7c2c1b", 0)
    p.line([(0.045, -0.335), (0.115, -0.215)], 0.024, "#5b3015")
    for s in (-1, 1):
        tuft(p, s * 0.24, -0.29, GRASS)
    frame(p)
