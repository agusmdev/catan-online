"""A hex that nobody has seen: bare vellum with the first pen lines of a chart. No pigment, no gold and no ink
frame, so it is never a terrain and never water."""
import math

from shared.pen import circle, curve, hexagon, place
from shared.sprite import sprite

VELLUM, SEPIA, FAINT = "#f4e8c9", "#957448", "#cdb588"


def blank(p):
    p.raised(hexagon(), 0.012, "#ecdcb4", 0.012)
    p.fill(hexagon(0.024), VELLUM, 0)


def dashes(p, pts, w, col, on=0.045, off=0.035):
    """A broken pen line along the points."""
    walk, run, draw, left = [pts[0]], pts[0], True, on
    for q in pts[1:]:
        while True:
            d = math.dist(run, q)
            if d < left:
                left, run = left - d, q
                walk.append(q)
                break
            run = tuple(a + (b - a) * left / d for a, b in zip(run, q))
            walk.append(run)
            if draw:
                p.line(walk, w, col)
            draw, walk = not draw, [run]
            left = on if draw else off
    if draw and len(walk) > 1:
        p.line(walk, w, col)


def rays(p, x, y, turn=0.0):
    """The faint lines of the winds, from one point to the edges."""
    for i in range(8):
        a = turn + i * math.pi / 4
        p.line([(x + 0.06 * math.cos(a), y + 0.06 * math.sin(a)), (x + 1.2 * math.cos(a), y + 1.2 * math.sin(a))], 0.010, FAINT, round_ends=False)


def rim(p):
    outer, inner = hexagon(-0.03), hexagon(0.030)
    z = p.z
    for i in range(6):
        p.z = z
        p.fill([outer[i], outer[(i + 1) % 6], inner[(i + 1) % 6], inner[i]], "#ecdcb4", 0)
    corners = hexagon(0.030)
    for i in range(6):
        dashes(p, [corners[i], corners[(i + 1) % 6]], 0.013, SEPIA, 0.050, 0.043)


@sprite("voyages/uncharted-a", layer="tile", clip=True)
def uncharted_a(p):
    """A coast that breaks off, because nobody went on."""
    blank(p)
    rays(p, 0.20, -0.16, 0.2)
    coast = [(-0.42, 0.03), (-0.33, 0.06), (-0.27, 0.02), (-0.22, 0.09), (-0.13, 0.11), (-0.09, 0.19), (-0.01, 0.19), (0.04, 0.26)]
    p.line(curve(coast, 6, closed=False), 0.020, SEPIA)
    for (x, y), d in zip(coast[1:-1:1], (0.05, 0.07, 0.05, 0.06, 0.05, 0.05)):
        p.line([(x + 0.012, y - 0.035), (x + 0.012 + d, y - 0.035)], 0.012, SEPIA)
    dashes(p, [(0.06, 0.28), (0.14, 0.27), (0.20, 0.20)], 0.014, SEPIA, 0.022, 0.032)
    rim(p)


@sprite("voyages/uncharted-b", layer="tile", clip=True)
def uncharted_b(p):
    """A wind rose with three of its points still to be drawn."""
    blank(p)
    rays(p, 0, 0.0)
    p.fill(circle(0, 0, 0.185, 40), VELLUM, 0)
    dashes(p, circle(0, 0, 0.175, 48) + [(0.175, 0)], 0.013, SEPIA, 0.05, 0.03)
    for i, r in enumerate((0.26, 0.0, 0.15, 0.0, 0.26, 0.15, 0.0, 0.15)):
        if r:
            half = place([(0, 0), (0.034, 0.045), (0, r)], turn=-i * math.pi / 4)
            p.line(half + [place([(-0.034, 0.045)], turn=-i * math.pi / 4)[0]], 0.016, SEPIA, True)
            p.fill(half, SEPIA, 0)
    rim(p)


@sprite("voyages/uncharted-c", layer="tile", clip=True)
def uncharted_c(p):
    """A course that ends in the middle of nothing, with the depths that somebody sounded."""
    blank(p)
    rays(p, -0.16, 0.20, 0.35)
    way = [(-0.36 + 0.030 * i, -0.17 + 0.115 * math.sin(i / 5.2)) for i in range(18)]
    dashes(p, way, 0.020, SEPIA, 0.050, 0.040)
    for x, y, r in ((0.185, -0.195, 0.011), (0.225, -0.225, 0.009)):  # and there the ink runs out
        p.dot(x, y, r, SEPIA)
    for x, y in ((0.05, 0.19), (0.14, 0.25), (0.20, 0.13), (0.30, 0.18), (-0.21, -0.27), (-0.10, -0.31)):
        p.dot(x, y, 0.013, SEPIA)
    rim(p)
