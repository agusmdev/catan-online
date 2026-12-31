"""The crests of the four peoples of the voyages. All are invented, and each shows what that people teaches.

Their frame is a tablet of wood with a rope of gold, never a shield or a seal: those belong to the players."""
import math

from kit import CREAM, GOLD, INK, VELLUM, art, circle, curve, offset, rect
from shared.pen import place

TEAL, WINE, MOSS, INDIGO = "#23808a", "#a8324a", "#4e8a4a", "#3d4a9a"  # the roofs of voyages/villages.py


def tablet(p, col, picture):
    """A square with cut corners. The picture stays inside."""
    k, c = 0.455, 0.17
    shape = [(k, k - c), (k - c, k), (-k + c, k), (-k, k - c), (-k, -k + c), (-k + c, -k), (k - c, -k), (k, -k + c)]
    p.fill(offset(shape, 0.035), VELLUM, 0)
    p.fill(offset(shape, 0.012), INK, 0)
    p.fill(offset(shape, -0.020), GOLD, 0)
    inner = offset(shape, -0.075)
    p.clip(inner)
    p.fill(inner, col, 0)
    picture(p)
    p.end()
    p.line(inner, 0.030, closed=True)


def nerevi(p):
    """A swell that curls over, and the streams under it."""
    crest = curve([(-0.40, -0.10), (-0.22, 0.02), (-0.10, 0.21), (0.08, 0.27), (0.25, 0.17), (0.25, 0.02), (0.13, -0.01), (0.10, 0.08), (0.02, 0.06), (0.02, -0.07), (0.16, -0.14), (0.40, -0.10)], 7, closed=False)
    p.fill(crest + [(0.5, -0.5), (-0.5, -0.5)], CREAM, 0.030)
    for y, col in ((-0.185, TEAL), (-0.285, "#e2762f")):
        p.line([(x / 16 * 0.45, y + 0.030 * math.sin(x * 0.62)) for x in range(-16, 17)], 0.042, col)


def oskani(p):
    """Three bands over and under three: cloth and cargo hold in the same way."""
    at = (-0.21, 0.0, 0.21)
    w = 0.066
    for y in at:
        p.fill(rect(-0.5, y - w, 0.5, y + w), CREAM, 0.026)
    for i, x in enumerate(at):
        p.fill(rect(x - w, -0.5, x + w, 0.5), "#f0b53c", 0.026)
        for j, y in enumerate(at):
            if (i + j) % 2:
                p.fill(rect(x - w - 0.022, y - w, x + w + 0.022, y + w), CREAM, 0)
                for s in (-1, 1):
                    p.line([(x - w - 0.024, y + s * w), (x + w + 0.024, y + s * w)], 0.026, round_ends=False)


def veluma(p):
    """Terraces, one before the other, and what grows on the highest."""
    p.line([(0, 0.00), (0, 0.14)], 0.040)
    leaf = curve([(0, 0), (0.095, 0.075), (0.085, 0.20), (0, 0.285), (-0.085, 0.20), (-0.095, 0.075)], 5)
    for turn in (-0.95, 0.95, 0.0):
        p.fill(place(leaf, 0, 0.055, 0.98, turn), "#e2762f" if not turn else "#8cba5c", 0.026)
    for half, y in ((0.17, 0.045), (0.30, -0.095), (0.50, -0.235)):
        p.fill(rect(-half, -0.5, half, y), CREAM, 0.028)
        p.fill(rect(-half, y - 0.052, half, y), "#cbd672", 0.024)


def tirrun(p):
    """A tower that keeps its light, and the night around it."""
    for s in (-1, 1):
        p.fill([(0, 0.105), (s * 0.5, 0.265), (s * 0.5, -0.02)], "#f3c64a", 0)
    p.fill([(-0.125, -0.5), (0.125, -0.5), (0.080, 0.02), (-0.080, 0.02)], CREAM, 0.028)
    for y, half in ((-0.115, 0.092), (-0.270, 0.105)):
        p.fill(rect(-half, y - 0.030, half, y + 0.030), "#e2762f", 0)
    p.fill(rect(-0.095, 0.035, 0.095, 0.185), INK, 0)
    p.fill(circle(0, 0.108, 0.055), "#ffd35c", 0)
    p.fill(rect(-0.140, 0.005, 0.140, 0.050), "#b9824a", 0.024)
    p.fill([(-0.155, 0.180), (0.155, 0.180), (0, 0.325)], "#e2762f", 0.028)


for name, col, picture in (("nerevi", TEAL, nerevi), ("oskani", WINE, oskani), ("veluma", MOSS, veluma), ("tirrun", INDIGO, tirrun)):
    art(f"voyages/people-{name}", (-0.5, -0.5, 0.5, 0.5), "icon")(lambda p, col=col, picture=picture: tablet(p, col, picture))
