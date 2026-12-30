"""What the cards, awards, avatars and emblem have in common. One entry in ART per picture."""
import math

import svgpen  # noqa: F401  (first: it lets shared.pen load without Blender)
from shared.pen import circle, curve, offset, place, rect, tint  # noqa: F401
from shared.spec import CREAM, GOLD, GOLD_DARK, INK, VELLUM, VERMILION, WALL, WALL_SHADE  # noqa: F401

ART = {}  # name -> (draw, box, layer, ink)
TEAL, LIME, LEAF = "#4ba391", "#cbd672", "#8cba5c"
WOOD, WOOD_DARK, CUT = "#a8683a", "#6d3a1c", "#f6d79c"
STEEL, STEEL_LIT, STEEL_DARK = "#8ea3d3", "#e6edf8", "#46568c"
CARD = (-0.5, -0.75, 0.5, 0.75)
PANEL = (-0.440, -0.690, 0.440, 0.690)


def art(name, box, layer="card", ink=0.0205):
    def register(draw):
        assert name not in ART, name
        ART[name] = (draw, box, layer, ink)
        return draw

    return register


def rounded(x0, y0, x1, y1, r, n=6):
    out = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        out += [(cx + r * math.cos(math.radians(a0 + 90 * i / n)), cy + r * math.sin(math.radians(a0 + 90 * i / n))) for i in range(n + 1)]
    return out


def both(right):
    """A symmetric shape from its right half, listed from top to bottom."""
    return right + [(-x, y) for x, y in reversed(right) if abs(x) > 1e-6]


def arc(x, y, r, a0, a1, n=16, ry=None):
    return [(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + (ry or r) * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def scallop(x, y, r, n, deep=0.10, ry=None):
    """A cloud-like edge: leaves, wool, petals."""
    pts = [2 * math.pi * i / (n * 8) for i in range(n * 8)]
    return [(x + r * math.cos(a) * (1 - deep + deep * abs(math.sin(n * a / 2)) * 2), y + (ry or r) * math.sin(a) * (1 - deep + deep * abs(math.sin(n * a / 2)) * 2)) for a in pts]


def straps(p, paths, w, col, ink=None, round_ends=False):
    """Bands of colour with a contour, joined where they meet: limbs, handles, roads, ribbons."""
    ink = p.ink if ink is None else ink
    for q in paths:
        p.line(q, w + ink * 2, INK, round_ends=round_ends)
    for q in paths:
        p.line(q, w, col, round_ends=round_ends)


def star(x, y, r, n=8, k=0.42, turn=0.0):
    return [(x + (r if i % 2 == 0 else r * k) * math.sin(math.pi * i / n + turn), y + (r if i % 2 == 0 else r * k) * math.cos(math.pi * i / n + turn)) for i in range(2 * n)]


def bands(p, box, stripes):
    """The flat bands of colour behind every picture of a Beatus. stripes: (colour, top edge), from the top down."""
    x0, y0, x1, _ = box
    for i, (col, top) in enumerate(stripes):
        low = stripes[i + 1][1] if i + 1 < len(stripes) else y0
        p.fill(rect(x0, low, x1, top), col, 0)
    for _, top in stripes[1:]:
        p.line([(x0, top), (x1, top)], 0.010, round_ends=False)


def paper(p, border, edge=INK):
    """The blank card. A dark border takes a vellum edge, or it would vanish on the oak table."""
    p.fill(rounded(-0.489, -0.739, 0.489, 0.739, 0.060), border, 0.022, edge)


def card(p, stripes, picture, border=CREAM, line=GOLD, edge=INK):
    """Border, bands, picture. The picture is cut at the panel."""
    paper(p, border, edge)
    p.clip(rect(*PANEL))
    bands(p, PANEL, stripes)
    picture(p)
    p.end()
    p.line(rect(*PANEL), 0.036, INK, True)
    p.line(rect(*PANEL), 0.014, line, True)
