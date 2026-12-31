"""The fever: a brazier whose smoke has the colour of sickness and lies over the land. Its foot is where the robber of
the base game stands. The smoke goes around the shield, so the number stays free, and leaves the corners to buildings."""
import math

from shared.pen import circle, curve
from shared.spec import INK, ROBBER
from shared.sprite import sprite

SMOKE, SMOKE_LIT, SMOKE_DEEP = "#b79be0", "#e4d8f7", "#6f4aa8"
BRONZE, BRONZE_LIT, BRONZE_DARK = "#b5822f", "#e8bc62", "#6f4a1c"

# The billows of the smoke, from the bowl on, large and small by turns: x, y from the centre of the tile, and radius.
PUFFS = [(0.330, 0.006, 0.046), (0.330, 0.090, 0.078), (0.302, 0.202, 0.068), (0.356, 0.166, 0.040), (0.200, 0.300, 0.054), (0.088, 0.322, 0.040), (-0.030, 0.316, 0.050), (-0.150, 0.308, 0.042), (-0.280, 0.238, 0.064)]
TAIL = [(-0.280, 0.238), (-0.324, 0.198), (-0.350, 0.148), (-0.354, 0.108)]  # it thins out
THICK = [0.120, 0.090, 0.056, 0.026]
LOOSE = [(-0.306, 0.062, 0.034), (-0.348, 0.014, 0.026)]  # and two puffs of it have come loose
CURLS = [(0.324, 0.090, 0.050, 250, 1), (-0.274, 0.234, 0.041, 330, 1)]  # x, y, radius, where it begins, way
FOLDS = [[(0.258, 0.166), (0.282, 0.234), (0.236, 0.276)], [(0.138, 0.284), (0.142, 0.324), (0.098, 0.340)], [(-0.076, 0.288), (-0.080, 0.326), (-0.040, 0.342)]]


def curl(x, y, r, begin, way, n=22):
    """A thread of smoke that winds in: a turn and a half."""
    return [(x + r * (1 - 0.80 * i / n) * math.cos(math.radians(begin + way * 480 * i / n)), y + r * (1 - 0.80 * i / n) * math.sin(math.radians(begin + way * 480 * i / n))) for i in range(n + 1)]


@sprite("voyages/fever", layer="robber", outline=True, shadow=True)
def fever(p):
    ox, oy = ROBBER
    at = lambda pts: [(x - ox, y - oy) for x, y in pts]
    tail = lambda more: [p.line(at([a, b]), w + more, INK if more > 0 else SMOKE) for a, b, w in steps]
    line = curve(TAIL, 6, closed=False)
    wide = [THICK[min(k // 6, 3)] + (THICK[min(k // 6 + 1, 3)] - THICK[min(k // 6, 3)]) * (k % 6) / 6 for k in range(len(line))]
    steps = list(zip(line, line[1:], wide))
    tail(0.010)
    for x, y, r in PUFFS + LOOSE:
        p.fill(at(circle(x, y, r + 0.004, 28)), INK, 0)
    tail(-0.012)
    for x, y, r in PUFFS + LOOSE:
        p.fill(at(circle(x, y, r - 0.007, 28)), SMOKE, 0)
    p.line(at(curve([(x, y) for x, y, _ in PUFFS if (x, y) != (0.356, 0.166)], 5, closed=False)), 0.050, SMOKE)
    for x, y, r in PUFFS[1:3] + PUFFS[4:] + LOOSE:  # lit from the upper left
        p.fill(at(circle(x - r * 0.16, y + r * 0.24, r * 0.56, 24)), SMOKE_LIT, 0)
    for one in CURLS:
        p.line(at(curl(*one)), 0.0150, SMOKE_DEEP)
    for one in FOLDS:
        p.line(at(curve(one, 6, closed=False)), 0.0150, SMOKE_DEEP)
    for foot, top in ((-0.072, -0.044), (0.072, 0.044), (0.0, 0.0)):
        p.line([(top, 0.085), (foot, 0.006)], 0.026, BRONZE_DARK)
    p.fill([(-0.088, 0.140), (0.088, 0.140), (0.076, 0.088), (0.040, 0.056), (-0.040, 0.056), (-0.076, 0.088)], BRONZE, 0)
    p.fill([(-0.072, 0.134), (-0.036, 0.134), (-0.024, 0.064), (-0.038, 0.060), (-0.062, 0.090)], BRONZE_LIT, 0)
    p.fill([(-0.098, 0.126), (0.098, 0.126), (0.098, 0.156), (-0.098, 0.156)], BRONZE_LIT, 0)
    p.line([(-0.094, 0.124), (0.094, 0.124)], 0.012, INK, round_ends=False)
    p.line([(-0.094, 0.159), (0.094, 0.159)], 0.012, INK, round_ends=False)
