"""The banners: ranks 1 to 3, ready and resting, for every player. Anchor: the corner of the board they stand on.

The shape says it all. The rank is the number of tails of the cloth: one, two or three. A ready banner is tall
and its cloth flies to the side; a resting one lies low across two forked stakes and its cloth hangs down.
"""
import math

from shared.motifs import crest
from shared.pen import place, rect
from shared.spec import GOLD, INK, PLAYERS
from shared.sprite import sprite

POLE, POLE_DARK = "#c98d4c", "#7d4a22"
EDGE = 0.016
# Cloth from its hoist at x = 0: length, half of its height, and where the mark of the player goes.
CLOTH = {1: (0.375, 0.120, 0.105), 2: (0.365, 0.110, 0.115), 3: (0.385, 0.165, 0.118)}


def cloth(rank):
    length, h, _ = CLOTH[rank]
    if rank == 1:
        return [(0, -h), (length, 0), (0, h)]
    if rank == 2:
        return [(0, -h), (length, -h), (length - 0.165, 0), (length, h), (0, h)]
    notch = length - 0.160
    return [(0, -h), (length, -h), (notch, -h * 0.42), (length, 0), (notch, h * 0.42), (length, h), (0, h)]


def finial(p, rank, x, y):
    """The head of the pole: a knob, a blade, a crown of three."""
    if rank == 1:
        p.dot(x, y + 0.006, 0.030, GOLD)
    elif rank == 2:
        p.fill([(x - 0.032, y + 0.005), (x, y - 0.03), (x + 0.032, y + 0.005), (x, y + 0.062)], GOLD, 0)
    else:
        p.fill([(x - 0.040, y - 0.02), (x + 0.040, y - 0.02), (x + 0.058, y + 0.055), (x + 0.022, y + 0.020), (x, y + 0.062), (x - 0.022, y + 0.020), (x - 0.058, y + 0.055)], GOLD, 0)


def ready(p, rank, who):
    lit = PLAYERS[who][1]
    _, h, mark = CLOTH[rank]
    x, top = -0.155, 0.245
    y = top - h - 0.012
    p.fill([(x - 0.075, -0.170), (x + 0.075, -0.170), (x + 0.036, -0.110), (x - 0.036, -0.110)], POLE_DARK, 0)
    p.fill(rect(x - 0.021, -0.15, x + 0.021, top + 0.01), POLE, 0)
    p.fill(rect(x + 0.004, -0.15, x + 0.021, top + 0.01), POLE_DARK, 0)
    at = lambda pts: place(pts, x + 0.021, y)
    p.fill(at(cloth(rank)), lit, 0)
    p.line(at([(0, -h), (0, h)]), EDGE, INK, round_ends=False)
    crest(p, who, x + 0.021 + mark, y, 0.128)
    finial(p, rank, x, top + 0.005)


def resting(p, rank, who):
    body, _, shade, _ = PLAYERS[who]
    _, h, mark = CLOTH[rank]
    bar, k = 0.060, 0.70
    for s in (-1, 1):
        x = s * 0.205
        p.fill(rect(x - 0.018, -0.185, x + 0.018, bar + 0.02), POLE_DARK, 0)
        p.fill([(x - 0.018, bar), (x + 0.018, bar), (x + 0.050, bar + 0.075), (x + 0.018, bar + 0.075), (x, bar + 0.035), (x - 0.018, bar + 0.075), (x - 0.050, bar + 0.075)], POLE_DARK, 0)
    p.fill(rect(-0.245, bar - 0.018, 0.245, bar + 0.018), POLE, 0)
    hang = [(a, bar - 0.010 + b * k) for a, b in place(cloth(rank), turn=-math.pi / 2)]
    p.fill(hang, shade if who != "brown" else body, 0)
    p.line([(-h, bar - 0.014), (h, bar - 0.014)], EDGE, INK, round_ends=False)
    crest(p, who, 0, bar - 0.010 - mark * k, 0.120)


for rank in CLOTH:
    for state, draw in (("ready", ready), ("resting", resting)):
        for who in PLAYERS:
            halo = f"murallas/banner-{rank}-{state}-selected" if who == "blue" else None  # one shape for all colours
            sprite(f"murallas/banner-{rank}-{state}-{who}", layer="piece", outline=1.2, shadow=True, halo=halo)(lambda p, d=draw, r=rank, w=who: d(p, r, w))
