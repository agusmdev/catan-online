"""The marker of the raid: the red shield of the black raven before three spears. Anchor: its foot."""
from shared.murallas import raven
from shared.pen import circle, rect
from shared.spec import INK, VERMILION
from shared.sprite import sprite

STEEL_LIT, SHAFT = "#dfe6f3", "#7d4a22"


@sprite("murallas/raid", layer="robber", outline=True, shadow=True, halo="murallas/raid-selected")
def raid(p):
    for x, top in ((-0.115, 0.36), (0.115, 0.36), (0.0, 0.43)):
        p.fill(rect(x - 0.013, 0, x + 0.013, top), SHAFT, 0)
        p.fill([(x - 0.036, top - 0.01), (x, top - 0.055), (x + 0.036, top - 0.01), (x, top + 0.075)], STEEL_LIT, 0)
    p.fill([(-0.155, 0), (0.155, 0), (0.130, 0.055), (-0.130, 0.055)], INK, 0)
    p.fill(circle(0, 0.175, 0.170, 36), INK, 0)
    p.fill(circle(0, 0.175, 0.146, 36), VERMILION, 0)
    p.fill(raven(-0.004, 0.166, 0.262), INK, 0)
