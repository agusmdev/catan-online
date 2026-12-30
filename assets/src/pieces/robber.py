from shared.pen import curve
from shared.spec import INK, VERMILION
from shared.sprite import sprite

CLOAK, FOLD = "#2c2233", "#54445f"


@sprite("pieces/robber", layer="robber", outline=True, shadow=True, halo="pieces/robber-selected")
def robber(p):
    """Hooded figure. The anchor is its foot: spec.ROBBER, beside the shield."""
    p.fill([(-0.105, 0), (0.105, 0), (0.088, 0.13), (0.055, 0.245), (-0.055, 0.245), (-0.088, 0.13)], CLOAK, 0)
    p.fill([(-0.075, 0.012), (-0.035, 0.012), (-0.022, 0.20), (-0.045, 0.20)], FOLD, 0)
    hood = curve([(0.0, 0.215), (0.070, 0.235), (0.082, 0.30), (0.045, 0.365), (0.012, 0.405), (-0.045, 0.375), (-0.082, 0.30), (-0.070, 0.235)], 8)
    p.fill(hood, CLOAK, 0)
    p.fill(curve([(0.0, 0.238), (0.043, 0.268), (0.036, 0.322), (0.0, 0.345), (-0.036, 0.322), (-0.043, 0.268)], 6), "#f0cf9c", 0)
    p.fill([(-0.05, 0.300), (0.05, 0.300), (0.030, 0.345), (0.0, 0.358), (-0.030, 0.345)], INK, 0)  # brim shadow over the eyes
    p.fill([(-0.078, 0.185), (0.078, 0.185), (0.062, 0.232), (-0.062, 0.232)], VERMILION, 0)  # scarf
    p.fill([(0.018, 0.075), (0.062, 0.075), (0.056, 0.195), (0.024, 0.195)], VERMILION, 0)
