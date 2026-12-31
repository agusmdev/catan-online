"""The ships of the players. The anchor is the middle of the edge, and the names say how the edge runs, as for roads.

A crescent hull with a full sail over it, wholly in the colour of the player. On a slanting edge the hull lies along it,
as on the back of a wave; on an upright one the ship is short and tall. A road is a straight bar, a house has a gable
that is wider than what is under it, and a harbour ship is twice as large, with a cream sail that holds a sign.
"""
import math

from shared.motifs import crest
from shared.pen import curve, place, rect
from shared.spec import CORNERS, INK, PLAYERS
from shared.sprite import sprite

RUNS = {"v": (CORNERS[4], CORNERS[5]), "up": (CORNERS[1], CORNERS[0]), "down": (CORNERS[0], CORNERS[5])}
EDGE = 0.016
WOOD, STRAKE = "#8f5a2c", "#f3c64a"


def hull(k, h):
    """A crescent with raised ends. k: half of its length; h: its depth. The middle of the deck is at 0, 0."""
    deck = curve([(-k, h * 0.92), (-k * 0.62, h * 0.18), (0, 0), (k * 0.62, h * 0.18), (k, h * 0.92)], 6, closed=False)
    keel = curve([(k, h * 0.92), (k * 0.70, -h * 0.55), (0, -h), (-k * 0.70, -h * 0.55), (-k, h * 0.92)], 6, closed=False)
    return deck + keel[1:-1]


def sail(w, h):
    """Square, and full of the wind from the left: a belly on the right, a hollow on the left, an arched foot."""
    right = curve([(w * 0.34, h), (w * 0.60, h * 0.55), (w * 0.50, 0)], 6, closed=False)
    foot = curve([(w * 0.50, 0), (0.02 * w, h * 0.13), (-w * 0.50, 0)], 5, closed=False)
    left = curve([(-w * 0.50, 0), (-w * 0.30, h * 0.50), (-w * 0.40, h * 0.94)], 6, closed=False)
    return right + foot[1:] + left[1:]


def ship(p, who, run):
    body, lit, _, _ = PLAYERS[who]
    (ax, ay), (bx, by) = RUNS[run]
    upright = run == "v"
    turn = 0.0 if upright else math.atan2(by - ay, bx - ax)
    k, w, h, low = (0.150, 0.222, 0.232, -0.140) if upright else (0.212, 0.225, 0.196, -0.062)
    at = lambda pts, t: place(pts, 0, low, 1, t)
    lean = turn * 0.45  # the mast stands steeper than the hull lies
    p.fill(at(rect(-0.013, -0.02, 0.013, h + 0.070), lean), WOOD, 0)
    p.fill(at(hull(k, 0.070), turn), body, 0)
    p.line(at(curve([(-k * 0.72, 0.012), (0, -0.036), (k * 0.72, 0.012)], 6, closed=False), turn), 0.0145, STRAKE if who != "orange" else INK)
    cloth = place(sail(w, h), 0, 0.034)
    p.fill(at(cloth, lean), lit, EDGE * 1.25)
    (x, y), = at([(0.020, 0.034 + h * 0.52)], lean)
    crest(p, who, x, y, 0.132)


for who in PLAYERS:
    for run in RUNS:
        halo = f"pieces/ship-selected-{run}" if who == "blue" else None
        sprite(f"pieces/ship-{who}-{run}", layer="road", outline=1.2, shadow=True, halo=halo)(lambda p, who=who, run=run: ship(p, who, run))
