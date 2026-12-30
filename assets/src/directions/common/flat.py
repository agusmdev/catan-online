"""Drawn motifs for the manuscript direction: pigment shapes, quill lines and raised gold.

Everything lies on the page. Heights are multiplied by STAND, so upright motifs keep their proportions
under the tilted game camera.
"""
import math

import numpy as np

from .kit import foil, ngon, offset
from .stage import TILT

STAND = 1 / math.cos(TILT)
INK, WHITE = "#1d1420", "#fbf5e4"


class Page:
    """A Builder with a rising pen: each new stroke lies on top of the previous one."""

    def __init__(self, b, z=0.0, step=0.0005):
        self.b, self.z, self.step = b, z, step

    def fill(self, pts, col, mat="paint", ink=0.017, line=INK):
        self.z += self.step
        self.b.shape(pts, self.z, col, mat)
        if ink:
            self.line(pts, ink, line, True)
        return self

    def line(self, pts, w=0.012, col=INK, closed=False, taper=False, mat=None):
        self.z += self.step
        self.b.stroke(pts, self.z, w, col, closed, taper, mat or ("ink" if col == INK else "paint"), seed=len(pts))
        return self

    def dot(self, x, y, r, col=WHITE, mat="paint", ink=0):
        return self.fill([(x + a, y + c * STAND) for a, c in ngon(12, r)], col, mat, ink)

    def gold(self, pts, h=0.012, ink=0.014):
        """Raised gilded gesso."""
        if ink:
            self.line(pts, ink * 2, INK, True)
        self.b.prism(pts, self.z, self.z + h, "#e0a63a", "gold", inset=min(0.008, h * 0.7))
        return self


def put(pts, x, y, s=1.0, turn=0.0, flip=1):
    c, d = math.cos(turn), math.sin(turn)
    out = [(x + s * flip * (a * c - b * d), y + s * STAND * (a * d + b * c)) for a, b in pts]
    return out if flip > 0 else out[::-1]


def smooth(pts, n=6, closed=True):
    """Catmull-Rom through a few control points."""
    out, m = [], len(pts)
    for i in range(m if closed else m - 1):
        p = [pts[(i + k) % m] if closed else pts[min(max(i + k, 0), m - 1)] for k in (-1, 0, 1, 2)]
        for j in range(n):
            t = j / n
            out.append(tuple(0.5 * (2 * p[1][k] + (p[2][k] - p[0][k]) * t + (2 * p[0][k] - 5 * p[1][k] + 4 * p[2][k] - p[3][k]) * t * t + (3 * p[1][k] - p[0][k] - 3 * p[2][k] + p[3][k]) * t**3) for k in (0, 1)))
    return out if closed else out + [pts[-1]]


def spiral(x, y, r, turns=1.6, start=0.0, hand=1, n=26):
    return [(x + r * (1 - t * 0.9) * math.cos(start + hand * turns * 6.283 * t), y + r * (1 - t * 0.9) * math.sin(start + hand * turns * 6.283 * t)) for t in np.linspace(0, 1, n)]


# ---- motifs ----
def leaf_tree(p, x, y, h, col, vein="#e9d98a", trunk="#8c3b22"):
    """Pointed Romanesque tree with veins and white pearls."""
    p.fill(put([(-0.035, -0.02), (0.035, -0.02), (0.028, 0.3), (-0.028, 0.3)], x, y, h), trunk)
    body = smooth([(0, 0.18), (0.17, 0.24), (0.24, 0.44), (0.17, 0.70), (0.0, 1.02), (-0.17, 0.70), (-0.24, 0.44), (-0.17, 0.24)])
    p.fill(put(body, x, y, h), col, ink=0.019)
    p.line(put([(0, 0.24), (0, 0.55), (0, 0.88)], x, y, h), 0.012, vein)
    for k in range(4):
        z = 0.32 + k * 0.13
        w = (0.15, 0.155, 0.12, 0.075)[k]
        for s in (-1, 1):
            p.line(put([(0, z), (s * w * 0.6, z + 0.05), (s * w, z + 0.13)], x, y, h), 0.010, vein, taper=True)


def cloud_tree(p, x, y, h, col, inner, trunk="#8c3b22"):
    """Round crown of lobes around a flower-like heart."""
    p.fill(put([(-0.045, -0.02), (0.045, -0.02), (0.03, 0.4), (-0.03, 0.4)], x, y, h), trunk)
    p.fill(put([(a, b + 0.62) for a, b in foil(7, 0.36, 0.20, 70, 0.4)], x, y, h), col, ink=0.019)
    p.fill(put([(a, b + 0.62) for a, b in foil(7, 0.22, 0.22, 56, 0.4)], x, y, h), inner, ink=0.010)
    for a, b in ngon(7, 0.285, 0.4):
        p.dot(*put([(a, b + 0.62)], x, y, h)[0], 0.011)
    p.dot(*put([(0, 0.62)], x, y, h)[0], 0.026, "#d8452e", ink=0.008)


def sheep(p, x, y, s, wool="#fbf5e4", face="#3a2a30", flip=1):
    for lx in (-0.24, -0.12, 0.14, 0.26):
        p.line(put([(lx, 0.16), (lx + 0.01, -0.08)], x, y, s, 0, flip), 0.022, INK)
    body = [(0.42 * math.cos(a) * (1 + 0.07 * abs(math.sin(a * 5.5))), 0.34 + 0.25 * math.sin(a) * (1 + 0.1 * abs(math.sin(a * 5.5)))) for a in np.linspace(0, 6.283, 67)[:-1]]
    p.fill(put(body, x, y, s, 0, flip), wool, ink=0.018)
    for cx, cy in ((-0.22, 0.36), (0.02, 0.44), (0.0, 0.22), (0.22, 0.33)):
        p.line(put(spiral(cx, cy, 0.095, 1.3, cx * 9), x, y, s, 0, flip), 0.010, "#6f7fa8" if wool == WHITE else "#c9b48a")
    p.fill(put(smooth([(0.34, 0.50), (0.42, 0.62), (0.54, 0.58), (0.64, 0.42), (0.58, 0.36), (0.44, 0.38)]), x, y, s, 0, flip), face, ink=0.013)
    p.line(put([(0.40, 0.58), (0.30, 0.57), (0.27, 0.50)], x, y, s, 0, flip), 0.028, face if wool == WHITE else INK)
    p.dot(*put([(0.50, 0.51)], x, y, s, 0, flip)[0], 0.009)


def wheat(p, x, y, h, lean=0.0):
    """One ripe ear with ink awns."""
    p.line(put([(0, 0), (lean * 0.3, 0.35), (lean * 0.6, 0.62)], x, y, h), 0.016, "#7a4a12")
    for k in range(4):
        z = 0.52 + k * 0.105
        for s in (-1, 1):
            c = (lean * (0.6 + k * 0.1) + s * 0.070, z)
            grain = [(c[0] + s * 0.012 + 0.066 * math.cos(a) * 0.8, c[1] + 0.080 * math.sin(a)) for a in np.linspace(0, 6.283, 9)[:-1]]
            p.fill(put(grain, x, y, h), "#f7bd2e", ink=0.009)
    top = lean * 1.0
    p.fill(put([(top + 0.048 * math.cos(a), 0.97 + 0.085 * math.sin(a)) for a in np.linspace(0, 6.283, 9)[:-1]], x, y, h), "#f7bd2e", ink=0.009)
    for s in (-1, 0, 1):
        p.line(put([(top + s * 0.05, 0.98), (top + s * 0.12, 1.18)], x, y, h), 0.007, INK)


def lump(p, x, y, w, h, bands, point=1.0, pearls=True):
    """Mountain or hill as nested bands of colour, the way Mozarabic painters stacked them."""
    n = 28

    def outline(k):
        pts = []
        for i in range(n + 1):
            t = i / n * 2 - 1
            up = (1 - abs(t) ** (1.25 if point > 0.5 else 2.2)) ** (1.0 if point > 0.5 else 0.6)
            pts.append((x + w * k * t * (1 - 0.18 * point * up), y + h * STAND * k * up * (1 + 0.03 * math.sin(i * 2.1))))
        return pts

    for i, c in enumerate(bands):
        k = 1 - i * 0.235
        p.fill(outline(k)[::-1], c, ink=0.020 if i == 0 else 0.010)
    if pearls:
        for q in outline(0.885)[3:-3:3]:
            p.dot(*q, 0.0105)


def scales(p, x, y, w, rows, cols, a, b):
    """Overlapping scallops: worked clay."""
    s = 2 * w / cols
    for r in range(rows):
        k = cols - r
        for i in range(k):
            cx, cy = x + (i - (k - 1) / 2) * s, y + (rows - 1 - (rows - 1 - r)) * s * 0.62 * STAND
            arc = [(cx + s * 0.53 * math.cos(t), cy + s * 0.72 * STAND * math.sin(t)) for t in np.linspace(0, math.pi, 13)]
            p.fill(arc, a if (i + r) % 2 else b, ink=0.014)
            p.line([(cx + s * 0.31 * math.cos(t), cy + s * 0.43 * STAND * math.sin(t)) for t in np.linspace(0.1, math.pi - 0.1, 9)], 0.010, "#f6d7a8")


def flower(p, x, y, r, col="#c8321f"):
    p.line([(x, y - r * 3.2), (x, y)], 0.010, "#39592c")
    for a, b in ngon(5, r, 0.3):
        p.dot(x + a, y + b, r * 0.62, col)
    p.dot(x, y, r * 0.5, "#f3c64a")


def tuft(p, x, y, s, col="#4d7a35"):
    for k in (-1, 0, 1):
        p.line([(x + k * 0.012, y), (x + k * 0.03 * s, y + 0.075 * s)], 0.013, col, taper=False)


def fish(p, x, y, s, col, flip=1, turn=0.0):
    body = smooth([(-0.42, 0.0), (-0.1, 0.17), (0.28, 0.13), (0.46, 0.0), (0.28, -0.12), (-0.1, -0.15)])
    tail = [(-0.36, 0.0), (-0.62, 0.18), (-0.54, 0.0), (-0.62, -0.18)]
    p.fill(put(tail[::-1], x, y, s, turn, flip), "#d8452e", ink=0.014)
    p.fill(put(body[::-1], x, y, s, turn, flip), col, ink=0.016)
    for k in range(4):
        cx = -0.16 + k * 0.11
        p.line(put([(cx, 0.10), (cx + 0.05, 0.0), (cx, -0.09)], x, y, s, turn, flip), 0.009, INK)
    p.dot(*put([(0.32, 0.04)], x, y, s, turn, flip)[0], 0.020, WHITE, ink=0.007)


def volute(p, x, y, r, start, hand, col, leafcol):
    """A vine scroll that ends in a flower."""
    pts = spiral(x, y, r, 1.35, start, hand, 40)
    p.line(pts, 0.085, INK)
    p.line(pts, 0.058, col)
    p.line(pts, 0.012, WHITE)
    ex, ey = pts[-1]
    for i, (a, b) in enumerate(ngon(5, r * 0.26, start)):
        p.fill([(ex + a + r * 0.17 * math.cos(t), ey + b + r * 0.17 * math.sin(t)) for t in np.linspace(0, 6.283, 13)[:-1]], leafcol, ink=0.014)
    p.gold([(ex + r * 0.15 * math.cos(t), ey + r * 0.15 * math.sin(t)) for t in np.linspace(0, 6.283, 17)[:-1]], 0.02, 0.012)


def vine_leaf(p, x, y, s, turn, col):
    c, d = math.cos(turn), math.sin(turn)
    pts = smooth([(0, 0), (0.18, 0.20), (0.34, 0.16), (0.46, 0.27), (0.62, 0.10), (0.86, 0.0), (0.62, -0.10), (0.46, -0.27), (0.34, -0.16), (0.18, -0.20)], 4)
    pts = [(x + s * (a * c - b * d), y + s * (a * d + b * c)) for a, b in pts][::-1]
    p.fill(pts, col, ink=0.016)
    p.line([(x + s * a * c, y + s * a * d) for a in (0.05, 0.4, 0.75)], 0.012, WHITE)


__all__ = ["Page", "offset"]
