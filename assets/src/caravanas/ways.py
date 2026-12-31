"""What lies along an edge: the river, the bridges over it, paving, and the roads of the free settlers.

The anchor is the middle of the edge, as for a road. Names say how it runs on screen: v |, up /, down \\."""
import math

from shared.motifs import along, road_marks
from shared.pen import circle, rect
from shared.spec import INK, PLAYERS, ROAD_WIDTH, RUNS
from shared.sprite import sprite

WATER, GLINT, BANK = 0.068, "#c4e4e6", 0.090
RIVER = "#3b8fb5"
STONE, STONE_SHADE = "#e2dac6", "#b3a994"
LOGS = ("#a89f90", "#8f8678", "#b7ae9f", "#989082")  # undyed wood gone grey: no player has it


def stretch(p, run, r, col):
    """From corner to corner, with round ends: two of them on one corner become one."""
    at, side = along(run)
    p.fill(at(rect(-side, -r, side, r)), col, 0)
    for x in (-side, side):
        p.fill(at(circle(x, 0, r)), col, 0)


def bank(p, run):
    """The ink under the water. Its own layer: all of it is painted before any water, so no line crosses a bend."""
    stretch(p, run, BANK, INK)


def river(p, run):
    stretch(p, run, WATER, RIVER)
    at, side = along(run)
    room = side - 0.085  # the end belongs to the next stretch as well
    for y, a, b in ((0.030, -0.95, -0.10), (0.030, 0.40, 0.90), (-0.004, -0.45, 0.62), (-0.036, -0.90, -0.30), (-0.036, 0.15, 0.98)):
        n = 10
        p.line(at([(room * (a + (b - a) * i / n), y + 0.007 * math.sin((a + (b - a) * i / n) * 7)) for i in range(n + 1)]), 0.0125, GLINT)


def bridge(p, who, run):
    """The deck of its player between two walls. The arches are folded out below it, as on an old map."""
    at, side = along(run)
    half, deck = side * 0.80, 0.046
    low = -deck - 0.062
    p.fill(at(rect(-half, low, half, -deck)), STONE, 0)
    n, wide = 3, 2 * half / 3
    for i in range(n):
        x, r = -half + wide * (i + 0.5), wide * 0.36
        arch = [(x + r * math.cos(math.pi * k / 12), low + 0.046 * math.sin(math.pi * k / 12)) for k in range(13)]
        p.fill(at(arch), RIVER, 0)
        p.line(at(arch), 0.013, INK, round_ends=False)
    p.fill(at(rect(-half, -deck, half, deck)), PLAYERS[who][0], 0)
    road_marks(p, who, half * 0.92, 2 * deck, at)
    p.fill(at(rect(-half - 0.012, deck, half + 0.012, deck + 0.026)), STONE, 0)
    for k in range(1, 6):
        x = -half + 2 * half * k / 6
        p.line(at([(x, deck), (x, deck + 0.026)]), 0.010, INK, round_ends=False)
    for y in (deck, -deck):
        p.line(at([(-half, y), (half, y)]), 0.014, INK, round_ends=False)
    for s in (-1, 1):  # the ends are wider: from afar no road has this shape
        p.fill(at(rect(s * half - 0.020, low - 0.006, s * half + 0.020, deck + 0.040)), STONE, 0)
        p.line(at([(s * (half - 0.020), low - 0.006), (s * (half - 0.020), deck + 0.040)]), 0.012, INK, round_ends=False)


def paving(p, run):
    """Kerbs and thresholds of pale stone. They cover the edge of a road and never its marks."""
    at, side = along(run)
    half, n = side * 0.74, 5
    step = 2 * (half + 0.012) / n
    for s in (-1, 1):
        for k in range(n):
            x = -half - 0.012 + step * k
            y0, y1 = sorted((s * 0.048, s * 0.090))
            p.fill(at(rect(x, y0, x + step, y1)), STONE if (k + (s > 0)) % 2 else "#cfc6b1", 0.013)
        for y0, y1 in ((-0.046, 0.0), (0.0, 0.046)):
            x0, x1 = sorted((s * half * 0.86, s * (half + 0.012)))
            p.fill(at(rect(x0, y0, x1, y1)), STONE, 0.012)


def log_road(p, run):
    """Logs side by side across the way, as they were felled."""
    at, side = along(run)
    half, n = side * 0.74, 7
    step = 2 * half / n
    for k in range(n):
        x, out = -half + step * k, (0.066, 0.054, 0.061, 0.056)[k % 4]
        p.fill(at(rect(x, -out, x + step, 0.120 - out)), LOGS[k % 4], 0)
        if k:
            p.line(at([(x, -0.066), (x, 0.066)]), 0.013, INK, round_ends=False)


for run in RUNS:
    sprite(f"caravanas/river-bank-{run}", layer="bank")(lambda p, run=run: bank(p, run))
    sprite(f"caravanas/river-{run}", layer="river")(lambda p, run=run: river(p, run))
    sprite(f"caravanas/paving-{run}", layer="road")(lambda p, run=run: paving(p, run))
    sprite(f"caravanas/settler-road-{run}", layer="road", outline=1.2, shadow=True)(lambda p, run=run: log_road(p, run))
    for who in PLAYERS:
        sprite(f"caravanas/bridge-{who}-{run}", layer="road", outline=True, shadow=True)(lambda p, who=who, run=run: bridge(p, who, run))
