"""The pennant of a new island. The anchor is the corner of the board, as for the settlement: paint it just after it.

It flies over the low side of the building. Further out it would touch the number of the next hex.
"""
from shared.motifs import crest
from shared.pen import rect
from shared.spec import GOLD, INK, PLAYERS
from shared.sprite import sprite

POLE, X = "#c98d4c", -0.222


def flag(p, who):
    _, lit, _, _ = PLAYERS[who]
    p.fill(rect(X - 0.014, -0.170, X + 0.014, 0.290), POLE, 0)
    p.fill([(X + 0.014, 0.148), (X + 0.185, 0.148), (X + 0.140, 0.210), (X + 0.185, 0.272), (X + 0.014, 0.272)], lit, 0)
    p.line([(X + 0.014, 0.148), (X + 0.014, 0.272)], 0.013, INK, round_ends=False)
    crest(p, who, X + 0.076, 0.210, 0.096)
    p.dot(X, 0.292, 0.024, GOLD)


for who in PLAYERS:
    sprite(f"pieces/flag-{who}", layer="piece", outline=1.0)(lambda p, who=who: flag(p, who))
