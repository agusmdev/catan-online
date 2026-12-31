"""Drawings that several asset groups reuse: terrains, port goods, cards and icons."""
import math

from .pen import circle, curve, place, rect
from .spec import CREAM, MARKS, PLAYERS, RUNS

EAR, STALK = "#e29a16", "#8a5514"
ROCK, DARK, SNOW = "#6478b0", "#46568c", "#fbf8ee"
WOOL, FACE = "#fdf8ea", "#3a2a30"


def wheat(p, x, y, h, lean=0.0):
    """One fat ear: three pairs of grains and a tip. It has to survive at 20 px."""
    p.line(place([(0, 0), (lean * 0.4, 0.5)], x, y, h), 0.024, STALK)
    for k in range(3):
        for s in (-1, 1):
            g = place(circle(0, 0, 0.082, 14, 0.125), 0, 0, 1, -s * 0.42)
            p.fill([(x + h * (lean * (0.4 + k * 0.16) + s * 0.088 + a), y + h * (0.42 + k * 0.165 + b)) for a, b in g], EAR, 0.014)
    p.fill([(x + h * (lean * 0.9 + a), y + h * (0.90 + b)) for a, b in circle(0, 0, 0.078, 14, 0.125)], EAR, 0.014)


def peak(p, x, y, w, h):
    """A sharp peak: lit side, shaded side and a jagged snow cap."""
    at = lambda pts: place([(a * w, b * h) for a, b in pts], x, y)
    p.fill(at([(-0.5, 0), (0.5, 0), (0, 1)]), ROCK, 0)
    p.fill(at([(0.06, 0), (0.5, 0), (0, 1)]), DARK, 0)
    p.fill(at([(-0.21, 0.58), (-0.10, 0.48), (-0.01, 0.62), (0.09, 0.47), (0.21, 0.58), (0, 1)]), SNOW, 0.018)
    p.line(at([(-0.5, 0), (0.5, 0), (0, 1)]), 0.022, closed=True)


def sheep(p, x, y, w, flip=False):
    """Centred on x, standing on y, w wide."""
    at = lambda pts: place(pts, x, y, w, 0, flip)
    for lx in (-0.24, -0.06, 0.12):
        p.line(at([(lx, 0.02), (lx, 0.22)]), 0.024)
    body = [(-0.08 + 0.38 * math.cos(a) * (1 + 0.08 * abs(math.sin(4 * a))), 0.40 + 0.25 * math.sin(a) * (1 + 0.1 * abs(math.sin(4 * a)))) for a in [2 * math.pi * i / 64 for i in range(64)]]
    p.fill(at(body), WOOL)
    curl = [(-0.10 + (0.13 - 0.0045 * i) * math.cos(i * 0.33), 0.40 + (0.13 - 0.0045 * i) * math.sin(i * 0.33)) for i in range(24)]
    p.line(at(curl), 0.0205, "#8794b4")
    p.fill(at(curve([(0.20, 0.60), (0.32, 0.68), (0.46, 0.52), (0.45, 0.40), (0.32, 0.38), (0.22, 0.46)])), FACE)


def leaf_tree(p, x, y, h, col, vein=CREAM):
    """A pointed tree with one pale vein, standing on x, y."""
    p.fill(place([(-0.07, 0), (0.07, 0), (0.055, 0.3), (-0.055, 0.3)], x, y, h), "#8a4326", 0.018)
    p.fill(place(curve([(0, 0.18), (0.22, 0.27), (0.275, 0.48), (0.17, 0.78), (0, 1.0), (-0.17, 0.78), (-0.275, 0.48), (-0.22, 0.27)]), x, y, h), col)
    p.line(place([(0, 0.30), (0, 0.80)], x, y, h), 0.0205, vein)
    if h > 0.3:
        for s in (-1, 1):
            p.line(place([(0, 0.40), (s * 0.13, 0.55)], x, y, h), 0.018, vein)


def round_tree(p, x, y, h, col, heart):
    p.fill(place([(-0.08, 0), (0.08, 0), (0.06, 0.4), (-0.06, 0.4)], x, y, h), "#8a4326", 0.018)
    p.fill(circle(x, y + h * 0.64, h * 0.36), col)
    p.dot(x, y + h * 0.64, h * 0.15, heart)


def tuft(p, x, y, col="#5d8a3c", s=1.0):
    for k in (-1, 0, 1):
        p.line([(x + k * 0.014 * s, y), (x + k * 0.034 * s, y + (0.055 if k else 0.07) * s)], 0.0205, col)


def flower(p, x, y, col, heart="#f3c64a"):
    p.line([(x, y - 0.055), (x, y)], 0.018, "#4d7a35")
    for i in range(5):
        p.dot(x + 0.023 * math.cos(1.571 + i * 1.257), y + 0.023 * math.sin(1.571 + i * 1.257), 0.0155, col)
    p.dot(x, y, 0.0115, heart)


def clay_hill(p, x, y, w, h, col, seam, shade):
    """An earth hill: soft shoulders, level seams of clay and a shaded flank. Never a half circle."""
    n = 40
    f = lambda t: (math.exp(-(abs(t * 1.62) ** 2.7)) - math.exp(-(1.62**2.7))) / (1 - math.exp(-(1.62**2.7))) * (1 + 0.045 * math.sin(t * 6 + 0.6))
    ts = [i / n * 2 - 1 for i in range(n + 1)]
    top = [(x + w / 2 * t, y + h * f(t)) for t in ts]
    p.fill(top, col, 0)
    p.fill([(x + w / 2 * t, y + h * f(t)) for t in ts if t >= 0.12] + [(x + w * 0.22, y)], shade, 0)
    for level in (0.20, 0.44, 0.68):  # seams run level, so the eye reads layers of earth and not an arch
        inside = [t for t in ts if f(t) > level + 0.03]
        if len(inside) > 3:
            a, b = inside[0], inside[-1]
            p.line([(x + w / 2 * (a + (b - a) * k / 10), y + h * (level + 0.022 * math.sin(k * 1.5 + level * 9))) for k in range(11)], 0.0225, seam, round_ends=False)
    p.line(top, 0.0225)


def saltire(x, y, a, b):
    """An upright square of half width a, cut to a cross whose arms are b wide, measured along the side."""
    pts = [(0, b), (a - b, a), (a, a), (a, a - b), (b, 0), (a, b - a), (a, -a), (a - b, -a), (0, -b), (b - a, -a), (-a, -a), (-a, b - a), (-b, 0), (-a, a - b), (-a, a), (b - a, a)]
    return [(x + px, y + py) for px, py in pts]


def crest(p, who, x, y, w):
    """The mark of a player that is not colour: the same sign on roofs and on roads. w: total width of the sign, at least 0.09."""
    col, kind = PLAYERS[who][3], MARKS[who]
    if kind == "bars":
        for k in (-1, 0, 1):
            p.fill(rect(x + (k * 0.37 - 0.13) * w, y - 0.36 * w, x + (k * 0.37 + 0.13) * w, y + 0.36 * w), col, 0)
    elif kind == "line":
        p.fill(rect(x - 0.5 * w, y - 0.20 * w, x + 0.5 * w, y + 0.20 * w), col, 0)
    elif kind == "chevron":
        p.fill([(x - 0.5 * w, y - 0.36 * w), (x - 0.5 * w, y - 0.02 * w), (x, y + 0.40 * w), (x + 0.5 * w, y - 0.02 * w), (x + 0.5 * w, y - 0.36 * w), (x, y + 0.06 * w)], col, 0)
    elif kind == "diamond":
        p.fill([(x, y - 0.50 * w), (x + 0.44 * w, y), (x, y + 0.50 * w), (x - 0.44 * w, y)], col, 0)
    elif kind == "cross":
        p.fill(saltire(x, y, 0.44 * w, 0.17 * w), col, 0)
    else:
        p.fill(circle(x, y, 0.40 * w), col, 0)


def along(run):
    """An edge laid flat: a function that turns points on it into the sprite, and half its length. Below it is the right of a v edge."""
    (ax, ay), (bx, by) = RUNS[run]
    turn = math.atan2(by - ay, bx - ax)
    return (lambda pts: place(pts, 0, 0, 1, turn)), math.hypot(bx - ax, by - ay) / 2


def road_marks(p, who, half, width, at):
    """The pattern of a player on a road that lies from -half to half. Thin marks, three to a road: from afar a road is one colour."""
    col, kind = PLAYERS[who][3], MARKS[who]
    if kind == "line":
        p.fill(at(rect(-half * 0.80, -0.0125, half * 0.80, 0.0125)), col, 0)
        return
    for x in (-half * 0.6, 0, half * 0.6):
        if kind == "bars":
            p.fill(at(rect(x - 0.0125, -width / 2, x + 0.0125, width / 2)), col, 0)
        elif kind == "dot":
            p.fill(at(circle(x, 0, 0.025, 16)), col, 0)
        elif kind == "diamond":
            p.fill(at([(x - 0.032, 0), (x, -0.036), (x + 0.032, 0), (x, 0.036)]), col, 0)
        elif kind == "cross":
            p.fill(at(saltire(x, 0, 0.032, 0.013)), col, 0)
        else:
            y = width * 0.36
            p.fill(at([(x - 0.028, -y), (x - 0.004, -y), (x + 0.026, 0), (x - 0.004, y), (x - 0.028, y), (x + 0.002, 0)]), col, 0)
