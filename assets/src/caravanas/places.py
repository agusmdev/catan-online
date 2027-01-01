"""What stands in a place: the fair, the cargo and the beacons on a tile, the mill and the workshops on a corner, and the free settlers.

Anchors: the centre of the tile for the fair, the cargo and the beacons, the corner for the workshops and the settlers. The mill has
its foot as anchor, and `board.caravanas.mill` of the manifest says where that is, seen from the corner."""
import math

from shared.motifs import crest
from shared.pen import circle, curve, place, rect
from shared.spec import CREAM, GOLD, INK, PLAYERS, WALL, WALL_SHADE
from shared.sprite import sprite

LINE = 0.015
PURPLE, PURPLE_DARK = "#7b4a8c", "#54305f"
WOOD, WOOD_DARK, SKIN = "#b0713c", "#6d3a1c", "#f0cf9c"
SLATE, SLATE_DARK = "#7c86a0", "#59627c"
STEEL, STEEL_LIT = "#8d97b5", "#e6edf8"
TEAL, FLAME = "#4ba391", "#ffd84d"
LOG, LOG_SHADE, SHINGLE, SHINGLE_LIT = "#a89f90", "#857c6e", "#6f6a66", "#8b8681"


# ---- the wandering fair ----
def tent(p, x, y, w, h, cols, pennant=True):
    """A round pavilion: walls and a pointed roof in gores of two colours."""
    wall, eave = h * 0.42, w * 0.56
    n = 5
    for k in range(n):
        a, b = -w / 2 + w * k / n, -w / 2 + w * (k + 1) / n
        p.fill(rect(x + a, y, x + b, y + wall), cols[k % 2], 0)
        a, b = -eave + 2 * eave * k / n, -eave + 2 * eave * (k + 1) / n
        p.fill([(x + a, y + wall), (x + b, y + wall), (x, y + h)], cols[(k + 1) % 2], 0)
    p.fill([(x - w * 0.10, y), (x + w * 0.10, y), (x, y + wall * 0.86)], INK, 0)
    p.line([(x - eave, y + wall), (x + eave, y + wall)], LINE, INK, round_ends=False)
    if pennant:
        p.line([(x, y + h - 0.01), (x, y + h + 0.070)], 0.014, INK)
        p.fill([(x, y + h + 0.076), (x + 0.078, y + h + 0.052), (x, y + h + 0.026)], GOLD, 0)


@sprite("caravanas/fair", layer="piece", outline=True, shadow=True)
def fair(p):
    tent(p, -0.330, -0.165, 0.200, 0.290, (PURPLE, CREAM))
    tent(p, -0.255, -0.275, 0.130, 0.165, (GOLD, PURPLE_DARK), False)


# ---- the cargo of a ship that ran aground ----
SAND, WET, ROPE = "#f0dca8", "#a9d8d4", "#fdf5df"


def beach(p, x, y, w, h):
    """The sand it lies on, with a rim of foam. Pale, so that the wood shows on every land."""
    p.fill(circle(x, y, w, 28, h), WET, 0)
    p.fill(circle(x + 0.006, y + 0.010, w * 0.88, 28, h * 0.80), SAND, 0)


def crate(p, x, y, s, turn=0.0):
    """A box of boards with a brace across, its lid in the light, and a pale rope around it. It lies askew, as the sea left it."""
    at = lambda pts: place(pts, x, y, s, turn)
    lid = [(-0.100, 0.130), (0.100, 0.130), (0.076, 0.186), (-0.076, 0.186)]
    p.fill(at(rect(-0.100, 0, 0.100, 0.130)), "#cf9350", 0)
    p.line(at([(-0.094, 0.010), (0.094, 0.120)]), 0.044, INK, round_ends=False)
    p.line(at([(-0.094, 0.010), (0.094, 0.120)]), 0.020, "#efc587", round_ends=False)
    p.fill(at(lid), "#f0c98c", 0)
    p.line(at([(-0.100, 0.130), (0.100, 0.130)]), LINE, INK, round_ends=False)
    for w, col in ((0.050, INK), (0.026, ROPE)):
        p.line(at([(0.006, 0), (0.006, 0.130), (0.004, 0.186)]), w, col, round_ends=False)
    p.line(at([(-0.100, 0), (0.100, 0), *lid[1:], (-0.100, 0.130)]), 0.019, INK, True)


def keg(p, x, y, s, turn=0.0):
    """A small barrel with two hoops."""
    at = lambda pts: place(pts, x, y, s, turn)
    side = curve([(-0.060, 0), (-0.090, 0.090), (-0.060, 0.180)], 8, closed=False)
    body = side + [(-a, b) for a, b in reversed(side)]
    p.fill(at(body), "#b5682f", 0)
    p.fill(at([(0.030, 0), (0.060, 0), (0.090, 0.090), (0.060, 0.180), (0.030, 0.180), (0.044, 0.090)]), "#8d4a24", 0)
    p.fill(at(circle(0, 0.180, 0.060, 20, 0.018)), "#efc587", 0.013)
    for h, w in ((0.040, 0.079), (0.132, 0.081)):
        p.line(at([(-w, h), (w, h)]), 0.030, INK, round_ends=False)
        p.line(at([(-w, h), (w, h)]), 0.015, STEEL_LIT, round_ends=False)
    p.line(at(side), 0.019, INK)
    p.line(at([(-a, b) for a, b in side]), 0.019, INK)
    p.line(at([(-0.060, 0), (0.060, 0)]), 0.019, INK)


def splinter(p, a, b, w=0.046):
    """A plank of the hull, sawn at one end and torn at the other."""
    (ax, ay), (bx, by) = a, b
    long, turn = math.dist(a, b), math.atan2(by - ay, bx - ax)
    shape = [(0, -w / 2), (long * 0.90, -w / 2), (long * 0.84, -w * 0.10), (long, w * 0.12), (long * 0.88, w / 2), (0, w / 2)]
    p.fill(place(shape, ax, ay, 1, turn), "#c98a4b", LINE)
    p.dot(ax + 0.030 * math.cos(turn), ay + 0.030 * math.sin(turn), 0.008)


@sprite("caravanas/cargo-1", layer="piece", outline=True, shadow=True)
def cargo_1(p):
    """One roped crate on the sand, and a broken plank behind it."""
    beach(p, -0.325, -0.140, 0.136, 0.068)
    splinter(p, (-0.395, -0.060), (-0.265, 0.150), 0.056)
    crate(p, -0.330, -0.150, 1.10, 0.10)
    p.shift(-0.022, 0)


@sprite("caravanas/cargo-2", layer="piece", outline=True, shadow=True)
def cargo_2(p):
    """Two, one above the other and not alike: a barrel behind, a crate in front."""
    beach(p, -0.325, 0.050, 0.110, 0.050)
    beach(p, -0.315, -0.185, 0.134, 0.062)
    keg(p, -0.325, 0.045, 1.02, -0.10)
    crate(p, -0.320, -0.200, 1.02, 0.09)
    p.shift(-0.034, 0)


# ---- the beacon ----
def beacon(p, who):
    """A fire basket on a pole, and the banner of who lit it."""
    x = -0.345
    body, _, shade, _ = PLAYERS[who]
    p.fill([(x - 0.075, -0.205), (x + 0.075, -0.205), (x + 0.045, -0.150), (x - 0.045, -0.150)], "#b3a994", LINE)
    p.fill(rect(x - 0.014, -0.155, x + 0.014, 0.150), WOOD_DARK, 0)
    p.fill([(x - 0.088, 0.105), (x + 0.088, 0.105), (x + 0.088, -0.085), (x, -0.045 - 0.075), (x - 0.088, -0.085)], body, LINE)
    p.fill([(x + 0.055, 0.098), (x + 0.081, 0.098), (x + 0.081, -0.080), (x + 0.055, -0.092)], shade, 0)
    crest(p, who, x, 0.008, 0.130)
    flame = [(0, 0.175), (0.038, 0.095), (0.078, 0.060), (0.068, 0.0), (0, -0.012), (-0.068, 0.0), (-0.078, 0.070), (-0.036, 0.095)]
    p.fill(place(curve(flame, 6), x, 0.175), "#e8641c", LINE)
    p.fill(place(curve([(0.004, 0.105), (0.034, 0.040), (0, 0.004), (-0.036, 0.040)], 6), x, 0.175), FLAME, 0)
    p.fill([(x - 0.082, 0.190), (x + 0.082, 0.190), (x + 0.050, 0.120), (x - 0.050, 0.120)], "#46506a", LINE)
    for k in (-0.026, 0.026):
        p.line([(x + k * 1.35, 0.185), (x + k, 0.125)], 0.011, STEEL_LIT, round_ends=False)


for who in PLAYERS:
    sprite(f"caravanas/beacon-{who}", layer="piece", outline=True, shadow=True)(lambda p, who=who: beacon(p, who))


# ---- the mill ----
@sprite("caravanas/mill", layer="piece", outline=True, shadow=True)
def mill(p):
    """A stone house, narrow and high, with its wheel in the race."""
    x, y = 0.010, 0.012
    p.fill(rect(x - 0.052, y + 0.02, x + 0.060, y + 0.150), WALL, 0)
    p.fill(rect(x + 0.026, y + 0.02, x + 0.060, y + 0.150), WALL_SHADE, 0)
    p.fill([(x - 0.076, y + 0.142), (x + 0.084, y + 0.142), (x + 0.004, y + 0.245)], SLATE, 0)
    p.fill([(x + 0.004, y + 0.142), (x + 0.084, y + 0.142), (x + 0.004, y + 0.245)], SLATE_DARK, 0)
    p.line([(x - 0.076, y + 0.142), (x + 0.084, y + 0.142)], LINE, INK, round_ends=False)
    p.fill(rect(x + 0.028, y + 0.075, x + 0.050, y + 0.110), INK, 0)
    cx, cy, r = x - 0.030, y + 0.066, 0.068
    for k in range(8):
        a = 2 * math.pi * k / 8 + 0.2
        p.fill(place(rect(-0.019, -0.013, 0.019, 0.013), cx + r * math.cos(a), cy + r * math.sin(a), 1, a - math.pi / 2), WOOD_DARK, 0)
    p.fill(circle(cx, cy, r), INK, 0)
    p.fill(circle(cx, cy, r * 0.82), "#dcae72", 0)
    for k in range(4):
        a = math.pi * k / 4 + 0.2
        p.line([(cx - r * 0.8 * math.cos(a), cy - r * 0.8 * math.sin(a)), (cx + r * 0.8 * math.cos(a), cy + r * 0.8 * math.sin(a))], 0.011, INK, round_ends=False)
    p.dot(cx, cy, 0.017)
    p.fill(rect(x - 0.105, y - 0.012, x + 0.085, y + 0.020), "#3b8fb5", 0)
    p.line([(x - 0.090, y + 0.006), (x - 0.02, y + 0.006)], 0.011, "#c4e4e6")
    p.line([(x + 0.020, y + 0.006), (x + 0.070, y + 0.006)], 0.011, "#c4e4e6")


# ---- the workshops: each one is its own ware, as large as a house ----
def step(p, w=0.180):
    """The threshold that all of them share."""
    p.fill(rect(-w, -0.165, w, -0.128), "#cfc6b1", 0)
    p.line([(-w, -0.128), (w, -0.128)], LINE, INK, round_ends=False)


def potter(p):
    """A bottle kiln that burns, and a jar with two handles."""
    kiln = [(-0.180, -0.13), (-0.182, 0.0), (-0.140, 0.095), (-0.098, 0.150), (-0.094, 0.225), (-0.024, 0.225), (-0.020, 0.150), (0.022, 0.095), (0.062, 0.0), (0.060, -0.13)]
    p.fill(kiln, "#b7795a", 0)
    p.fill([(-0.040, 0.225), (-0.024, 0.225), (-0.020, 0.150), (0.022, 0.095), (0.062, 0.0), (0.060, -0.13), (0.015, -0.13), (0.015, 0.0), (-0.030, 0.10)], "#94573d", 0)
    for y, a, b in ((0.150, -0.098, -0.020), (0.070, -0.152, 0.034), (-0.020, -0.178, 0.058)):
        p.line([(a, y), (b, y)], 0.012, INK, round_ends=False)
    p.fill([(-0.115, -0.13), (-0.115, -0.075), (-0.085, -0.048), (-0.055, -0.075), (-0.055, -0.13)], INK, 0)
    p.fill([(-0.103, -0.13), (-0.085, -0.075), (-0.067, -0.13)], "#f2851d", 0)
    for s in (-1, 1):
        p.line(curve([(0.115 + s * 0.030, 0.035), (0.115 + s * 0.082, 0.020), (0.115 + s * 0.055, -0.045)], 6, closed=False), 0.036, INK)
        p.line(curve([(0.115 + s * 0.030, 0.035), (0.115 + s * 0.082, 0.020), (0.115 + s * 0.055, -0.045)], 6, closed=False), 0.014, TEAL)
    jar = [(-0.036, 0.075), (0.036, 0.075), (0.028, 0.035), (0.066, -0.025), (0.060, -0.085), (0.034, -0.128), (-0.034, -0.128), (-0.060, -0.085), (-0.066, -0.025), (-0.028, 0.035)]
    p.fill(place(curve(jar, 4), 0.115), TEAL, LINE)
    p.line([(0.056, -0.045), (0.174, -0.045)], 0.018, CREAM, round_ends=False)
    step(p)


def weaver(p):
    """An upright loom with half a cloth on it."""
    for s in (-1, 1):
        p.fill(rect(s * 0.158 - 0.018, -0.14, s * 0.158 + 0.018, 0.235), WOOD, 0)
    p.fill(rect(-0.145, -0.02, 0.145, 0.19), "#f3e6c8", 0)
    for k in range(9):
        x = -0.120 + k * 0.030
        p.line([(x, -0.02), (x, 0.19)], 0.010, "#8a7a5c", round_ends=False)
    p.fill(rect(-0.140, -0.115, 0.140, 0.055), PURPLE, LINE)
    p.fill([(-0.140 + 0.035 * k, -0.018 + (0.036 if k % 2 else 0)) for k in range(9)] + [(0.140 - 0.035 * k, -0.052 + (0 if k % 2 else -0.036) + 0.036) for k in range(9)], FLAME, 0)
    p.fill(rect(-0.140, 0.022, 0.140, 0.040), TEAL, 0)
    p.fill(rect(-0.140, -0.100, 0.140, -0.082), TEAL, 0)
    p.fill(rect(-0.198, 0.185, 0.198, 0.232), WOOD, LINE)
    for x in (-0.158, 0.158):
        p.dot(x, 0.208, 0.010)
    step(p, 0.190)


def bookbinder(p):
    """An open book is the roof of the house."""
    p.fill(rect(-0.125, -0.14, 0.125, 0.06), WALL, 0)
    p.fill(rect(0.060, -0.14, 0.125, 0.06), WALL_SHADE, 0)
    p.fill([(-0.034, -0.14), (-0.034, -0.070), (0, -0.040), (0.034, -0.070), (0.034, -0.14)], INK, 0)
    cover = [(0, 0.0), (0.205, 0.045), (0.205, 0.225), (0, 0.185), (-0.205, 0.225), (-0.205, 0.045)]
    p.fill(cover, PURPLE, 0)
    for s in (-1, 1):
        page = [(0, 0.028), (s * 0.095, 0.075), (s * 0.182, 0.070), (s * 0.182, 0.238), (s * 0.095, 0.246), (0, 0.200)]
        p.fill(page, CREAM, LINE)
        for k in range(3):
            y = 0.196 - k * 0.043
            p.line([(s * 0.038, y - 0.012), (s * 0.095, y + 0.012), (s * 0.150, y + 0.006)], 0.013, "#7d6a58", round_ends=False)
    p.fill([(0.050, 0.190), (0.080, 0.205), (0.080, 0.110), (0.065, 0.125), (0.050, 0.095)], "#c8452f", 0)  # ribbon
    step(p, 0.160)


def cooper(p):
    """One great barrel, a small one, and a mallet."""
    barrel = lambda w, h: curve([(-w * 0.76, 0), (-w * 1.02, h * 0.5), (-w * 0.76, h)], 8, closed=False) + curve([(w * 0.76, h), (w * 1.02, h * 0.5), (w * 0.76, 0)], 8, closed=False)
    x, y = -0.040, -0.135
    p.fill(place(barrel(0.130, 0.345), x, y), WOOD, 0)
    p.fill(place([(0.055, 0.345), (0.099, 0.345), (0.128, 0.21), (0.128, 0.13), (0.099, 0), (0.055, 0), (0.068, 0.17)], x, y), "#8d5429", 0)
    for k in (-0.072, -0.012, 0.050):
        p.line(place([(k * 0.86, 0), (k * 1.08, 0.172), (k * 0.86, 0.345)], x, y), 0.011, WOOD_DARK, round_ends=False)
    for h, w in ((0.050, 0.112), (0.120, 0.128), (0.225, 0.128), (0.295, 0.112)):
        p.line(place([(-w, h), (w, h)], x, y), 0.026, INK, round_ends=False)
        p.line(place([(-w, h), (w, h)], x, y), 0.011, STEEL_LIT, round_ends=False)
    p.fill(place(circle(0, 0, 0.078), 0.135, -0.060), WOOD, LINE)
    p.fill(place(circle(0, 0, 0.050), 0.135, -0.060), "#dcae72", LINE)
    p.line([(0.135, -0.108), (0.135, -0.012)], 0.010, WOOD_DARK, round_ends=False)
    p.line([(0.118, 0.06), (0.160, 0.16)], 0.022, WOOD_DARK)
    p.fill(place(rect(-0.050, -0.027, 0.050, 0.027), 0.166, 0.170, 1, -0.40), "#d99a55", LINE)
    step(p, 0.205)


def glazier(p):
    """A pointed window of coloured glass, higher than any house."""
    def lancet(w, top):
        side = [(w * (1 - (k / 8) ** 1.9), 0.10 + (top - 0.10) * math.sin(math.pi / 2 * k / 8)) for k in range(9)]
        return [(-w, -0.135), (w, -0.135)] + side + [(-x, y) for x, y in reversed(side[:-1])]
    p.fill(lancet(0.150, 0.275), WALL, 0)
    glass = lancet(0.112, 0.232)
    p.fill(glass, "#3b6fb0", 0)
    inside = lambda y: 0.112 if y < 0.10 else 0.112 * (1 - (2 / math.pi * math.asin(min(1, (y - 0.10) / 0.132))) ** 1.9)
    rows = [-0.135, -0.055, 0.025, 0.100, 0.160, 0.228]
    cols = (("#d9473a", FLAME, TEAL), (TEAL, "#3b6fb0", "#d9473a"), (FLAME, "#d9473a", "#7fc4d8"), ("#7fc4d8", TEAL, FLAME), ("#d9473a", FLAME, PURPLE))
    for r, (y0, y1) in enumerate(zip(rows, rows[1:])):
        for c in range(3):
            q = lambda t, y: (-1 + 2 * t / 3) * inside(y)
            ys = [y0 + (y1 - y0) * k / 4 for k in range(5)]
            p.fill([(q(c, y), y) for y in ys] + [(q(c + 1, y), y) for y in reversed(ys)], cols[r][c], 0.013)
    p.line(glass, 0.018, INK, True)
    step(p, 0.175)


def smith(p):
    """An anvil with its horn, on a block, under the chimney of the forge."""
    p.fill(rect(-0.175, -0.14, -0.075, 0.245), "#8b8088", 0)
    p.fill(rect(-0.190, 0.215, -0.060, 0.250), "#6b616a", 0)
    for y in (0.150, 0.085, 0.020):
        p.line([(-0.175, y), (-0.075, y)], 0.011, INK, round_ends=False)
    p.fill([(-0.160, -0.14), (-0.160, -0.075), (-0.125, -0.040), (-0.090, -0.075), (-0.090, -0.14)], INK, 0)
    p.fill(place(curve([(0, 0), (0.026, 0.0), (0.024, 0.038), (0.002, 0.078), (-0.024, 0.038), (-0.026, 0.0)], 4), -0.125, -0.13), "#f2851d", 0)
    p.fill(rect(0.005, -0.14, 0.125, -0.055), WOOD, LINE)
    anvil = [(-0.050, 0.095), (0.145, 0.095), (0.215, 0.080), (0.150, 0.035), (0.105, 0.025), (0.095, -0.015), (0.130, -0.058), (0.0, -0.058), (0.035, -0.015), (0.025, 0.025), (-0.050, 0.045)]
    p.fill(anvil, "#46506a", LINE)
    p.fill([(-0.042, 0.088), (0.145, 0.088), (0.185, 0.080), (0.140, 0.068), (-0.042, 0.068)], STEEL_LIT, 0)
    p.line([(0.020, 0.165), (0.140, 0.215)], 0.024, WOOD_DARK)
    p.fill(place(rect(-0.030, -0.050, 0.030, 0.050), 0.030, 0.168, 1, 0.395), STEEL, LINE)
    step(p, 0.195)


for i, draw in enumerate((potter, weaver, bookbinder, cooper, glazier, smith), 1):
    sprite(f"caravanas/workshop-{i}", layer="piece", outline=True, shadow=True)(draw)


# ---- the free settlers ----
@sprite("caravanas/settler-settlement", layer="piece", outline=1.2, shadow=True)
def settler_settlement(p):
    """A cabin of grey logs under a blunt roof of shingles. No dye and no mark: it is nobody's."""
    p.fill(rect(-0.145, -0.150, 0.145, 0.03), LOG, 0)
    p.fill(rect(0.075, -0.150, 0.145, 0.03), LOG_SHADE, 0)
    for k in range(4):  # the ends of the logs stick out
        y = -0.150 + 0.045 * k
        for s in (-1, 1):
            p.fill(circle(s * 0.152, y + 0.0225, 0.021, 14), LOG if s < 0 else LOG_SHADE, 0)
        if k:
            p.line([(-0.165, y), (0.165, y)], 0.012, INK, round_ends=False)
    p.fill(rect(-0.036, -0.150, 0.036, -0.050), INK, 0)
    p.fill([(-0.190, -0.008), (0.190, -0.008), (0.105, 0.165), (-0.105, 0.165)], SHINGLE_LIT, 0)
    p.fill([(0.030, -0.008), (0.190, -0.008), (0.105, 0.165), (0.030, 0.165)], SHINGLE, 0)
    for y, w in ((0.050, 0.162), (0.108, 0.133)):
        p.line([(-w, y), (w, y)], 0.013, INK, round_ends=False)
    for y0, xs in ((-0.008, (-0.10, 0.0, 0.10)), (0.050, (-0.05, 0.05)), (0.108, (-0.075, 0.0, 0.075))):
        for x in xs:
            p.line([(x, y0), (x, y0 + 0.057)], 0.011, INK, round_ends=False)
    p.line([(-0.190, -0.008), (0.190, -0.008)], 0.016, INK, round_ends=False)
