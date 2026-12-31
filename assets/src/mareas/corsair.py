"""The corsair: a low black galley with a hooked prow, two torn sails and a red eye. The anchor is the middle of its sea hex.

It wears the plum and the vermilion of the robber, and it is the only thing at sea with oars and two masts."""
from shared.pen import curve, place, rect
from shared.spec import INK, VERMILION
from shared.sprite import sprite

HULL, LIT, SAIL, FOLD = "#2c2233", "#54445f", "#453550", "#6b5878"
# A sail from its foot: pointed, leaning forward, with a torn hem.
TORN = [(-0.100, 0.020), (-0.060, 0.0), (-0.030, 0.026), (0.010, -0.004), (0.045, 0.028), (0.085, 0.004)]
TORN += curve([(0.110, 0.060), (0.085, 0.170), (0.000, 0.285)], 6, closed=False) + curve([(-0.045, 0.190), (-0.095, 0.090)], 4, closed=False)


@sprite("pieces/corsair", layer="robber", outline=1.0, shadow=True, halo="pieces/corsair-selected")
def corsair(p):
    for x in (-0.135, -0.035, 0.065):  # oars, all in one stroke
        p.line([(x + 0.02, -0.130), (x - 0.050, -0.230)], 0.024, "#b9773c")
        p.fill(place([(-0.016, 0.02), (0.016, 0.02), (0.028, -0.070), (-0.028, -0.070)], x - 0.045, -0.215, 1, -0.60), "#b9773c", 0)
    for x, y, s in ((-0.105, -0.050, 0.86), (0.060, -0.045, 1.12)):
        p.fill(rect(x - 0.012, -0.12, x + 0.012, y + 0.30 * s), "#7d4a22", 0)
        p.fill(place(TORN, x, y, s), SAIL, 0.016)
        band = [(-0.080, 0.090), (0.103, 0.075), (0.098, 0.128), (-0.066, 0.143)]
        p.fill(place(band, x, y, s), VERMILION, 0)
    p.line(curve([(0.195, -0.095), (0.262, -0.060), (0.268, 0.020), (0.215, 0.030)], 6, closed=False), 0.040, HULL)  # the hook of the prow
    p.line(curve([(-0.225, -0.080), (-0.268, -0.020), (-0.240, 0.040)], 6, closed=False), 0.034, HULL)
    p.fill(curve([(-0.255, -0.050), (-0.10, -0.082), (0.10, -0.082), (0.240, -0.060), (0.205, -0.140), (0.110, -0.178), (-0.110, -0.178), (-0.205, -0.140)], 5), HULL, 0)
    p.line(curve([(-0.215, -0.092), (0.0, -0.113), (0.150, -0.105)], 6, closed=False), 0.018, VERMILION)
    p.fill(curve([(0.140, -0.118), (0.175, -0.090), (0.212, -0.108), (0.175, -0.135)], 5), "#ffc94a", 0)
    p.dot(0.177, -0.112, 0.012, INK)
