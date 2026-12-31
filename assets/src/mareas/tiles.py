"""The hexes of Mareas: the fair, the fog, and the shore that lies under every hex of land.

Any hex may be land, so no page can have the coast in it. Each land hex brings its own, in two rounds: first the
`tiles/shallows` of all of them, then the `tiles/shore` of all of them, then the tiles. Neighbours overlap where three
hexes meet. There each round has one flat colour, so the order does not show; lines keep to the middle of a side,
which no neighbour reaches."""
import math

from shared.pen import circle, curve, hexagon, place, rect
from shared.spec import COAST, CREAM, GOLD, INK, SAND, SHALLOWS, SQUASH, TILE_RISE, VERMILION
from shared.sprite import sprite
from shared.tile import SIDE, frame, ground

BEACH, BEACH_DARK, FOAM = "#dcb36a", "#a87a3a", "#f1faf2"
SIDE_LENGTH = 1 / math.sqrt(3)


# ---- the shore ----
def ring(reach, wave=0.0):
    """The outline of a hex grown by `reach`, with round corners, measured on the board and then squashed."""
    out = []
    for i in range(6):
        a0, c = math.radians(60 * i), math.radians(60 * i + 30)  # side i looks to a0, and its far corner to c
        for k in range(10):
            d = reach + wave * math.sin(math.pi * 3 * k / 10)
            t = -SIDE_LENGTH / 2 + SIDE_LENGTH * k / 10
            x, y = (0.5 + d) * math.cos(a0) - t * math.sin(a0), (0.5 + d) * math.sin(a0) + t * math.cos(a0)
            out.append((x, y * SQUASH))
        for k in range(7):
            a = a0 + math.radians(10 * k)
            out.append(((SIDE_LENGTH * math.cos(c) + reach * math.cos(a)), (SIDE_LENGTH * math.sin(c) + reach * math.sin(a)) * SQUASH))
    return out


def along(i, t, d):
    """The point at t along side i, 0 to 1, and d out at sea."""
    a, s = math.radians(60 * i), (t - 0.5) * SIDE_LENGTH
    return (0.5 + d) * math.cos(a) - s * math.sin(a), ((0.5 + d) * math.sin(a) + s * math.cos(a)) * SQUASH


# Voyages has the same shore under a name of its own, because a game loads the sheet of its own expansion only.
@sprite("tiles/shallows", layer="shallows")
@sprite("voyages/shallows", layer="shallows")
def shallows(p):
    p.fill(ring(SHALLOWS, 0.010), COAST, 0)


@sprite("tiles/shore", layer="shore")
@sprite("voyages/shore", layer="shore")
def shore(p):
    p.fill(ring(SAND, 0.008), BEACH, 0)
    for i in range(6):
        a, b = 0.20 + 0.03 * (i % 2), 0.80 - 0.03 * (i % 3)
        ts = [a + (b - a) * k / 24 for k in range(25)]
        p.line([along(i, t, SAND + 0.030 + 0.011 * math.sin((t - a) / (b - a) * math.pi * 3)) for t in ts], 0.026, FOAM)
        half = ts[4:15] if i % 2 else ts[10:21]
        p.line([along(i, t, SAND + 0.076 + 0.008 * math.sin(t * 24)) for t in half], 0.019, FOAM)
    for i in (3, 4, 5):  # the low sides: the tile stands a little above its beach
        p.fill([along(i, 0.03, 0), along(i, 0.12, 0.030), along(i, 0.88, 0.030), along(i, 0.97, 0)], BEACH_DARK, 0)


# ---- the fog ----
MIST = "#83788c"


def bank(p, y, puffs, col):
    """A row of clouds that covers all below it: (x, radius) of each puff. The large ones have a curl."""
    top = []
    for x in [k / 100 for k in range(-56, 57)]:
        top.append((x, y + max([math.sqrt(r * r - (x - px) ** 2) for px, r in puffs if abs(x - px) < r], default=0.02)))
    p.fill(top + [(0.6, -0.6), (-0.6, -0.6)], col, 0)
    p.line(top, 0.024, MIST, round_ends=False)
    for i, (x, r) in enumerate(puffs):
        if r > 0.11:
            s = -1 if i % 2 else 1
            curl = [((0.56 - 0.040 * k) * r * math.cos(0.50 * k + 0.6), (0.56 - 0.040 * k) * r * math.sin(0.50 * k + 0.6)) for k in range(12)]
            p.line([(x + s * a, y + r * 0.20 + b) for a, b in curl], 0.0205, MIST)


@sprite("tiles/fog", layer="tile", clip=True)
def fog(p):
    """Banks of curled cloud from edge to edge, with no frame of gold and no ground: nobody knows what it is."""
    p.fill(hexagon(), "#a79fb0", 0)
    bank(p, 0.235, [(-0.30, 0.10), (-0.13, 0.165), (0.06, 0.12), (0.22, 0.15), (0.40, 0.09)], "#c3bcc6")
    bank(p, 0.055, [(-0.47, 0.13), (-0.27, 0.18), (-0.06, 0.12), (0.13, 0.20), (0.34, 0.14), (0.50, 0.12)], "#e2dcdc")
    bank(p, -0.125, [(-0.50, 0.12), (-0.36, 0.15), (-0.14, 0.20), (0.08, 0.12), (0.28, 0.185), (0.48, 0.13)], "#f7f2e6")
    bank(p, -0.300, [(-0.40, 0.14), (-0.20, 0.13), (0.04, 0.185), (0.24, 0.12), (0.40, 0.15)], "#d6cfd3")
    bank(p, -0.440, [(-0.12, 0.13), (0.14, 0.12)], "#c3bcc6")
    p.ring(hexagon(0.012), 0.026, MIST)


# ---- the fair ----
RED, TEAL, OCHRE = "#c8412c", "#2c8c8c", "#efb63a"


def tent(p, x, y, w, h, col):
    """A round tent of striped cloth: a pointed roof with a scalloped hem, and an open door."""
    p.fill([(x - w * 0.40, y), (x + w * 0.40, y), (x + w * 0.44, y + h * 0.48), (x - w * 0.44, y + h * 0.48)], CREAM, 0.0205)
    for s in (-1, 1):
        p.fill([(x + s * w * 0.40, y), (x + s * w * 0.26, y), (x + s * w * 0.27, y + h * 0.46), (x + s * w * 0.43, y + h * 0.46)], col, 0)
    p.fill([(x - w * 0.13, y), (x + w * 0.13, y), (x, y + h * 0.40)], INK, 0)
    roof = [(x - w * 0.5, y + h * 0.44), (x + w * 0.5, y + h * 0.44), (x + w * 0.12, y + h * 0.74), (x, y + h * 0.94), (x - w * 0.12, y + h * 0.74)]
    p.fill(roof, col, 0)
    p.fill([(x - w * 0.17, y + h * 0.44), (x + w * 0.17, y + h * 0.44), (x, y + h * 0.90)], CREAM, 0)
    p.line(roof, 0.0205, closed=True)
    p.line([(x, y + h * 0.92), (x, y + h * 1.14)], 0.018)
    p.fill([(x, y + h * 1.16), (x + w * 0.28, y + h * 1.08), (x, y + h * 1.00)], OCHRE, 0.013)


def stall(p, x, y, w, h, col, goods):
    """A counter with an awning in stripes, and round goods in a row."""
    for s in (-1, 1):
        p.line([(x + s * w * 0.42, y), (x + s * w * 0.42, y + h * 0.66)], 0.026, "#7d4a22", round_ends=False)
    p.fill(rect(x - w * 0.46, y, x + w * 0.46, y + h * 0.26), "#b9773c", 0.0205)
    for k in (-1, 0, 1):
        p.fill(circle(x + k * w * 0.27, y + h * 0.34, w * 0.115, 18), goods, 0.016)
    n = 5
    for i in range(n):  # the awning
        a, b = -0.5 + i / n, -0.5 + (i + 1) / n
        low = [(x + w * (a + (b - a) * (0.5 - 0.5 * math.cos(math.pi * k / 6))), y + h * (0.62 - 0.12 * math.sin(math.pi * k / 6))) for k in range(7)]
        p.fill(low + [(x + w * b * 0.80, y + h * 0.95), (x + w * a * 0.80, y + h * 0.95)], CREAM if i % 2 else col, 0.014)
    p.line([(x - w * 0.40, y + h * 0.95), (x + w * 0.40, y + h * 0.95)], 0.024)


def bunting(p, y, sag):
    """A string of small flags over the shield."""
    line = [(-0.24 + 0.48 * k / 12, y - sag * (1 - ((k - 6) / 6) ** 2)) for k in range(13)]
    p.line(line, 0.016)
    for i, k in enumerate((1, 4, 7, 10)):
        (a, b), (c, d) = line[k], line[k + 1]
        p.fill([(a, b), (c + 0.018, d), ((a + c) / 2 + 0.009, (b + d) / 2 - 0.062)], (RED, OCHRE, TEAL, CREAM)[i], 0.013)


def paving(p):
    for x, y in ((-0.17, -0.315), (0.0, -0.285), (0.17, -0.315), (-0.09, -0.365), (0.09, -0.365)):
        p.fill(circle(x, y, 0.070, 18, 0.022), "#eccbd9", 0)


@sprite("tiles/fair-a", layer="tile", clip=True)
def fair_a(p):
    ground(p, "fair")
    paving(p)
    bunting(p, 0.345, 0.050)
    tent(p, -SIDE, -0.175, 0.300, 0.385, RED)
    stall(p, SIDE, -0.175, 0.285, 0.370, TEAL, OCHRE)
    for x, y in ((-0.075, -0.400), (0.010, -0.400), (-0.032, -0.348)):  # cheeses
        p.fill(circle(x, y, 0.046, 20, 0.032), OCHRE, 0.018)
    p.fill(curve([(0.095, -0.405), (0.150, -0.405), (0.172, -0.350), (0.140, -0.310), (0.140, -0.288), (0.105, -0.288), (0.105, -0.310), (0.073, -0.350)], 5), RED, 0.018)
    frame(p)


@sprite("tiles/fair-b", layer="tile", clip=True)
def fair_b(p):
    ground(p, "fair")
    paving(p)
    bunting(p, 0.345, 0.050)
    stall(p, -SIDE, -0.175, 0.285, 0.370, OCHRE, RED)
    tent(p, SIDE, -0.175, 0.300, 0.385, TEAL)
    p.fill([(-0.125, -0.330), (0.095, -0.330), (0.070, -0.392), (-0.100, -0.392)], "#b9773c", 0.018)  # a cart with bales
    for x, col in ((-0.070, CREAM), (0.035, TEAL)):
        p.fill(rect(x - 0.045, -0.328, x + 0.045, -0.272), col, 0.016)
    for x in (-0.065, 0.040):
        p.fill(circle(x, -0.400, 0.032, 18), "#7d4a22", 0.016)
    p.line([(0.095, -0.335), (0.185, -0.300)], 0.022, "#7d4a22")
    frame(p)
