"""The part every terrain tile has in common: raised vellum edge, pen frame and coloured ground."""
from . import spec
from .pen import hexagon, tint

SIDE = 0.325  # the main motif stands here, left and right of the shield, where no building covers it
FRAME = 0.052  # vellum border on each side of an edge; roads lie on it


def ground(pen, terrain, horizon=None):
    """Draw this first. horizon: points of a line across the tile; the land above it is a lighter tone."""
    col = spec.GROUND[terrain]
    pen.raised(hexagon(), spec.TILE_RISE, "#f3e2b4", 0.014)
    pen.fill(hexagon(FRAME), col, 0)
    if horizon:
        inner = hexagon(FRAME)
        x = inner[5][0]
        pen.fill(horizon + [(x, inner[5][1]), inner[0], (-x, inner[1][1])], tint(col, "#fff6da", 0.30), 0)
    return col


def frame(pen):
    """Draw this last. It covers whatever ran past the picture, so nothing crosses the edge."""
    outer, inner = hexagon(-0.03), hexagon(FRAME)
    pen.z += 0.0004
    z = pen.z
    for i in range(6):
        j = (i + 1) % 6
        pen.z = z
        pen.fill([outer[i], outer[j], inner[j], inner[i]], "#f3e2b4", 0)
    for i, light in enumerate((1, 1, 0, 0, 0, 1)):  # the raised edge: lit from the upper left
        a, b = hexagon(0.006)[i], hexagon(0.006)[(i + 1) % 6]
        pen.line([a, b], 0.014, "#fff6d8" if light and i != 5 else "#cfb27a", round_ends=False)
    pen.ring(hexagon(FRAME), 0.0205, spec.INK)
    pen.ring(hexagon(FRAME - 0.017), 0.014, spec.GOLD)
