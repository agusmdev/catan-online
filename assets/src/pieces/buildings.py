"""Settlement and city, wholly in the player's colour. The anchor is the corner of the board they stand on.

They are as large as the numbers and ships around a corner allow: compose.py measures it."""
from shared.motifs import crest
from shared.pen import rect
from shared.spec import INK, PLAYERS
from shared.sprite import sprite

EDGE = 0.016


def settlement(p, who):
    """One low, wide house: a gable roof over a wall with a door."""
    body, lit, shade, _ = PLAYERS[who]
    p.fill(rect(-0.135, -0.150, 0.135, 0.03), body, 0)
    p.fill(rect(0.06, -0.150, 0.135, 0.03), shade, 0)
    p.fill(rect(-0.036, -0.150, 0.036, -0.056), INK, 0)
    p.fill([(-0.185, -0.012), (0.185, -0.012), (0.0, 0.215)], lit, 0)
    p.fill([(0.0, -0.012), (0.185, -0.012), (0.0, 0.215)], shade, 0)
    p.line([(-0.185, -0.012), (0.185, -0.012)], EDGE, INK, round_ends=False)
    crest(p, who, 0.0, 0.062, 0.122)


def city(p, who):
    """A wall with battlements and a tall tower with a pointed roof: much higher than a settlement."""
    body, lit, shade, _ = PLAYERS[who]
    wall = [(-0.19, -0.15), (0.18, -0.15), (0.18, 0.09), (-0.03, 0.09), (-0.03, 0.045), (-0.075, 0.045), (-0.075, 0.09), (-0.135, 0.09), (-0.135, 0.045), (-0.19, 0.045)]
    p.fill(wall, body, 0)
    p.fill(rect(0.01, -0.15, 0.18, 0.17), body, 0)
    p.fill(rect(0.12, -0.15, 0.18, 0.17), shade, 0)
    p.fill(rect(0.050, 0.035, 0.086, 0.115), INK, 0)
    p.line([(0.01, -0.15), (0.01, 0.17)], EDGE, INK, round_ends=False)
    p.fill([(-0.01, 0.155), (0.19, 0.155), (0.09, 0.33)], lit, 0)
    p.fill([(0.09, 0.155), (0.19, 0.155), (0.09, 0.33)], shade, 0)
    p.line([(-0.01, 0.155), (0.19, 0.155)], EDGE, INK, round_ends=False)
    crest(p, who, -0.090, -0.055, 0.145)
    p.shift(0, -0.03)  # low enough to stay clear of the shield of the tile above


for who in PLAYERS:
    halo = lambda kind, who=who: f"pieces/{kind}-selected" if who == "blue" else None  # one shape for all colours
    sprite(f"pieces/settlement-{who}", layer="piece", outline=1.2, shadow=True, halo=halo("settlement"))(lambda p, who=who: settlement(p, who))
    sprite(f"pieces/city-{who}", layer="piece", outline=1.2, shadow=True, halo=halo("city"))(lambda p, who=who: city(p, who))
