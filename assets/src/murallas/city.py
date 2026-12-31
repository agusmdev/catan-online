"""What happens to a city: a ruin in its place, a wall around it, a landmark behind it.

All of them have the anchor of the city, the corner of the board. Paint the landmark before the city or the ruin
and the wall after it. Landmark and wall are of bare stone, and neither covers the mark of the player.
"""
from shared.motifs import crest
from shared.murallas import BRANCHES, STONE, STONE_DARK, STONE_LIT, landmark
from shared.pen import rect
from shared.spec import INK, PLAYERS
from shared.sprite import sprite

EDGE = 0.016
LOW = -0.18  # where the walls of a city meet the ground
CORE = "#d8c7a4"  # what is inside a broken wall


def broken(p, top, col, low):
    """A wall with a jagged top that shows its core of pale stone."""
    p.fill([(top[0][0], low), (top[-1][0], low)] + [(x, y - 0.026) for x, y in reversed(top)], col, 0)
    p.fill(top + [(x, y - 0.030) for x, y in reversed(top)], CORE, 0)
    p.line([(x, y - 0.030) for x, y in top], 0.011, INK, round_ends=False)


def ruin(p, who):
    """The city after the sack: the tower open and half as high, a breach beside it, its stones on the ground."""
    body, lit, shade, _ = PLAYERS[who]
    broken(p, [(-0.19, 0.030), (-0.150, -0.005), (-0.100, 0.020), (-0.060, -0.015), (-0.028, -0.090)], body, LOW)
    broken(p, [(0.030, 0.150), (0.062, 0.085), (0.098, 0.105), (0.128, 0.035), (0.180, 0.000)], body, LOW)
    p.fill([(0.130, LOW), (0.180, LOW), (0.180, -0.040), (0.130, -0.005)], shade, 0)
    p.fill(rect(0.062, -0.045, 0.098, 0.030), INK, 0)
    crest(p, who, -0.110, -0.092, 0.135)
    for x, y, s in ((0.000, LOW + 0.030, 0.042), (0.215, LOW + 0.022, 0.034)):
        p.fill([(x - s, y - s * 0.8), (x + s, y - s * 0.8), (x + s * 0.7, y + s * 0.7), (x - s * 0.5, y + s)], CORE, 0.012)


@sprite("murallas/wall", layer="piece", outline=0.75)  # no shadow: it would grey the mark of the city
def wall(p):
    """The front of a ring: a low curtain between two round towers. It stays under the mark of the city."""
    top, low = -0.190, -0.232
    p.fill(rect(-0.23, low, 0.23, top), STONE, 0)
    for i in range(6):
        x = (i - 2.5) * 0.066
        p.fill(rect(x - 0.019, top - 0.002, x + 0.019, top + 0.022), STONE, 0)
    for s in (-1, 1):
        x = s * 0.226
        p.fill(rect(x - 0.036, low - 0.004, x + 0.036, -0.055), STONE_LIT, 0)
        p.fill(rect(x + 0.008, low - 0.004, x + 0.036, -0.055), STONE, 0)
        p.fill([(x - 0.048, -0.075), (x + 0.048, -0.075), (x + 0.048, -0.012), (x + 0.018, -0.012), (x + 0.018, -0.036), (x - 0.018, -0.036), (x - 0.018, -0.012), (x - 0.048, -0.012)], STONE_LIT, 0)
        p.line([(x - 0.046, -0.075), (x + 0.046, -0.075)], 0.011, STONE_DARK, round_ends=False)


for kind in BRANCHES:  # behind the low part of the city, left of its tower
    sprite(f"murallas/landmark-{kind}", layer="piece", outline=1.0, shadow=True)(lambda p, kind=kind: landmark(p, kind, -0.142, -0.13, 0.440))
for who in PLAYERS:
    halo = "murallas/ruin-selected" if who == "blue" else None
    sprite(f"murallas/ruin-{who}", layer="piece", outline=1.2, shadow=True, halo=halo)(lambda p, who=who: ruin(p, who))
