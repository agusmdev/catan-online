"""The four peoples, all invented: Nerevi, Oskani, Veluma and Tirrun. Each tile shows homes that are cared for and
the craft that people teaches. One rose ground says "village"; roofs, silhouette and craft say whose it is.
The plaque at the foot is empty: the app puts the resource on it that the village asks for."""
import math

from shared.pen import circle, curve, place, rect, tint
from shared.spec import CREAM, GOLD, INK
from shared.sprite import sprite
from shared.tile import frame
from voyages.motifs import flame, ground, plaque

ROSE, WALL = "#e7bfc4", "#fdf3dc"
TEAL, WINE, MOSS, INDIGO = "#23808a", "#a8324a", "#4e8a4a", "#3d4a9a"


def village(p):
    ground(p, ROSE)
    p.fill([(-0.5, -0.10), (0.5, -0.10), (0.5, -0.5), (-0.5, -0.5)], "#f0d6c6", 0)


def door(p, x, y, w, h):
    p.fill([(x - w / 2, y), (x + w / 2, y)] + [(x + w / 2 * math.cos(a), y + h - w / 2 + w / 2 * math.sin(a)) for a in [math.pi * i / 8 for i in range(9)]], INK, 0)


@sprite("voyages/village-nerevi", layer="tile", clip=True)
def nerevi(p):
    """Pilots who read the currents: houses with a roof like a wave, a tide post with rings, and the channel before
    them, with every stream of it known."""
    village(p)
    channel = [(-0.5, -0.095)] + [(x / 20 * 0.5, -0.075 + 0.022 * math.sin(x * 0.5)) for x in range(-20, 21)] + [(0.5, -0.5), (-0.5, -0.5)]
    p.fill(channel, "#8fd0cf")
    for k, y in enumerate((-0.135, -0.195, -0.255)):
        p.line([(x / 16 * 0.46, y + 0.026 * math.sin(x * 0.42 + k * 0.7)) for x in range(-16, 17)], 0.020, (CREAM, TEAL, CREAM)[k])
    for x, w, h, flip in ((-0.245, 0.30, 0.31, False), (0.245, 0.30, 0.31, True)):
        at = lambda q: place(q, x, -0.065, 1, 0, flip)
        p.fill(at(rect(-w * 0.40, 0, w * 0.40, h * 0.55)), WALL)
        roof = curve([(-w * 0.60, h * 0.46), (-w * 0.30, h * 0.70), (w * 0.05, h * 1.02), (w * 0.42, h * 1.10), (w * 0.62, h * 0.90)], 7, closed=False)
        p.fill(at(roof + [(w * 0.46, h * 0.80), (w * 0.50, h * 0.46)]), TEAL)
        p.line(at([(-w * 0.18, h * 0.60), (w * 0.12, h * 0.84), (w * 0.40, h * 0.92)]), 0.016, "#9fe0dc")
        door(p, x, -0.065, 0.066, 0.115)
    p.fill(rect(-0.022, -0.165, 0.022, 0.270), CREAM, 0.018)  # the staff that measures the tide, and its float
    for i in range(6):
        p.line([(-0.018, -0.045 + i * 0.052), (0.002 if i % 2 else 0.018, -0.045 + i * 0.052)], 0.014, INK, round_ends=False)
    p.fill(circle(0, -0.110, 0.052, 24, 0.036), "#e2762f", 0.018)
    p.fill([(-0.010, 0.270), (0.010, 0.270), (0.010, 0.355), (0.115, 0.318), (0.010, 0.290)], GOLD, 0.016)
    plaque(p)
    frame(p)


@sprite("voyages/village-oskani", layer="tile", clip=True)
def oskani(p):
    """Master stowers and weavers: a long house with a great loom in its open gable, and cargo stowed without a gap."""
    village(p)
    p.fill(rect(-0.195, -0.12, 0.195, 0.115), WALL)
    p.fill([(-0.255, 0.105), (-0.165, 0.265), (0, 0.345), (0.165, 0.265), (0.255, 0.105)], WINE)
    p.line([(-0.165, 0.265), (-0.115, 0.115)], 0.016, "#e58f8a")
    p.line([(0.165, 0.265), (0.115, 0.115)], 0.016, "#6d1c33")
    p.fill(rect(-0.120, -0.105, 0.120, 0.185), "#6b3b22")  # the loom
    n, x0, y0, c = 4, -0.092, -0.080, 0.046
    for i in range(n):
        for j in range(5):
            p.fill(rect(x0 + i * c, y0 + j * c, x0 + (i + 1) * c, y0 + (j + 1) * c), ("#f0b53c", "#c9402a", "#2f7f86")[(i + j) % 3], 0)
    for i in range(n + 1):
        p.line([(x0 + i * c, y0), (x0 + i * c, 0.172)], 0.009, CREAM, round_ends=False)
    for s in (-1, 1):  # bales and crates, stowed like stones in a wall
        for x, y, w, h, col in ((0.330, -0.175, 0.205, 0.105, "#c58a4c"), (0.283, -0.070, 0.110, 0.100, "#3f8d92"), (0.388, -0.070, 0.090, 0.100, "#e0ad62"), (0.330, 0.030, 0.130, 0.090, "#c58a4c")):
            x0, x1 = sorted((s * (x - w / 2), s * (x + w / 2)))
            p.fill(rect(x0, y, x1, y + h), col, 0.018)
            p.line([(x0 + w * 0.3, y), (x0 + w * 0.3, y + h)], 0.012, CREAM, round_ends=False)
            p.line([(x1 - w * 0.3, y), (x1 - w * 0.3, y + h)], 0.012, CREAM, round_ends=False)
            p.line(rect(x0, y, x1, y + h), 0.018, closed=True)
    plaque(p)
    frame(p)


@sprite("voyages/village-veluma", layer="tile", clip=True)
def veluma(p):
    """Growers: beds that follow the bends of a slope, one over the other, and a home with a garden on its roof."""
    village(p)
    n = 24
    terraces = ((0.000, 0.105, "#8cba5c", (2, 6)), (-0.105, 0.095, "#cbd672", (3, 9, 21)), (-0.215, 0.085, "#8cba5c", (3, 21)))
    for i, (y, rise, green, bushes) in enumerate(terraces):
        top = [(-0.47 + 0.94 * k / n, y + rise * (0.5 - 0.5 * math.cos(math.pi * k / n)) + 0.010 * math.sin(k * 0.6 + i * 2)) for k in range(n + 1)]
        p.fill(top + [(0.47, -0.5), (-0.47, -0.5)], "#f0d3a0")  # a wall of pale stone, and the bed on it
        p.fill(top + [(x, h - 0.052) for x, h in reversed(top)], green, 0.018)
        for k in bushes:
            x, h = top[k]
            p.fill(circle(x, h + 0.040, 0.054, 20), "#3f8d55", 0.0205)
            for dx, dy in ((-0.022, 0.030), (0.022, 0.030), (0.0, 0.062)):
                p.dot(x + dx, h + dy, 0.0145, "#f0a23c" if i % 2 else "#e2542f")
    x, y = 0.180, 0.085
    p.fill(rect(x - 0.135, y - 0.01, x + 0.135, y + 0.115), WALL)
    door(p, x - 0.055, y - 0.01, 0.062, 0.095)
    p.fill(rect(x + 0.025, y + 0.038, x + 0.092, y + 0.080), "#8fd0cf", 0.014)
    p.fill(rect(x - 0.165, y + 0.108, x + 0.165, y + 0.142), "#b9824a", 0.018)
    for k in range(-2, 3):  # a garden on the roof too
        p.fill(circle(x + k * 0.063, y + 0.160, 0.042, 16), MOSS if k % 2 else "#a5cb5e", 0.016)
    p.fill(circle(-0.165, 0.265, 0.066, 24), "#f0c33c")  # the sun that ripens it
    plaque(p)
    frame(p)


@sprite("voyages/village-tirrun", layer="tile", clip=True)
def tirrun(p):
    """Lookouts: three slender towers with a bridge between them, a gallery on each and a light that never goes out."""
    village(p)
    for x, h, w in ((-0.275, 0.235, 0.115), (0.275, 0.235, 0.115), (0.0, 0.335, 0.130)):
        y = -0.155
        body = [(x - w * 0.62, y), (x + w * 0.62, y), (x + w * 0.42, y + h), (x - w * 0.42, y + h)]
        if x:
            a, b = sorted((x, 0))
            p.fill(rect(a, -0.030, b, 0.006), "#b9824a", 0.018)
        p.fill(body, WALL)
        p.fill([(x + w * 0.12, y), body[1], body[2], (x + w * 0.10, y + h)], "#dcc59a", 0)
        p.line(body, closed=True)
        for k in range(1, 3):
            r = w * (0.62 - 0.20 * k * 0.3)
            p.fill(rect(x - r, y + h * k * 0.30, x + r, y + h * k * 0.30 + 0.026), INDIGO, 0)
        door(p, x, y, 0.046, 0.062)
        p.fill(rect(x - w * 0.72, y + h, x + w * 0.72, y + h + 0.030), "#b9824a", 0.018)
        p.fill(rect(x - w * 0.42, y + h + 0.030, x + w * 0.42, y + h + 0.105), "#2a2550", 0.016)
        flame(p, x, y + h + 0.036, 0.062, 0)
        p.fill([(x - w * 0.80, y + h + 0.100), (x + w * 0.80, y + h + 0.100), (x, y + h + 0.185)], INDIGO)
        p.line([(x - w * 0.40, y + h + 0.122), (x - w * 0.05, y + h + 0.160)], 0.013, tint(INDIGO, "#ffffff", 0.5))
    plaque(p)
    frame(p)
