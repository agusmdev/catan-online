"""Forest: one tall tree on each side of the shield, tree tops above it, small life below."""
from shared.motifs import leaf_tree, tuft
from shared.pen import circle, curve, place, rect
from shared.spec import CREAM
from shared.sprite import sprite
from shared.tile import SIDE, frame, ground

PINE, LEAF, RED = "#2b6a5c", "#a5cb5e", "#d8391f"


def base(p, tops, sides):
    ground(p, "forest")
    for x, col in zip((-0.135, 0.135), tops[:2]):
        leaf_tree(p, x, 0.205, 0.155, col)
    leaf_tree(p, 0.0, 0.215, 0.205, tops[2])
    for s, col in zip((-1, 1), sides):
        leaf_tree(p, s * (SIDE - 0.015), -0.215, 0.445, col)


@sprite("tiles/forest-a", layer="tile", clip=True)
def forest_a(p):
    base(p, (PINE, PINE, LEAF), (LEAF, LEAF))
    for dx, dy in ((-0.035, 0), (0.035, 0), (0, 0.055)):  # felled logs
        p.fill(rect(-0.10 + dx, -0.345 + dy, 0.06 + dx, -0.295 + dy), "#8f4e26", 0.016)
        p.fill(circle(0.06 + dx, -0.32 + dy, 0.024), "#f6d79c", 0.014)
    frame(p)


@sprite("tiles/forest-b", layer="tile", clip=True)
def forest_b(p):
    base(p, (LEAF, LEAF, PINE), (PINE, PINE))
    for x, y, s in ((-0.055, -0.36, 1.0), (0.06, -0.335, 0.75)):  # mushrooms
        p.fill(rect(x - 0.018 * s, y, x + 0.018 * s, y + 0.06 * s), CREAM, 0.016)
        p.fill(place(curve([(-0.07, 0), (0.07, 0), (0.05, 0.05), (0, 0.068), (-0.05, 0.05)], 5), x, y + 0.05 * s, s), RED, 0.018)
        p.dot(x - 0.02 * s, y + 0.082 * s, 0.011, CREAM)
        p.dot(x + 0.024 * s, y + 0.075 * s, 0.010, CREAM)
    frame(p)


@sprite("tiles/forest-c", layer="tile", clip=True)
def forest_c(p):
    base(p, (PINE, PINE, LEAF), (PINE, LEAF))
    for x, y in ((-0.09, -0.33), (0.10, -0.34), (0.0, -0.385)):  # ferns
        tuft(p, x, y, "#d6dc7a", 1.15)
    frame(p)
