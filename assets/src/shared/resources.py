"""The five resource signs. Ports, cards and icons all draw them from here, so a resource looks the same everywhere.

    sign(pen, "wood", x, y, size)     centred on x, y; fills a square of this size (W)

Built for 16 px: one large silhouette each, three colours at most, line width in proportion to the size.
"""
import math

from .pen import circle, curve, place, rect

KINDS = ("wood", "brick", "wool", "wheat", "ore")  # the codes of contracts/rules.md
INK_SHARE = 0.062  # contour as a share of the size: 1 px at 16 px


def sign(p, kind, x, y, size):
    ink = size * INK_SHARE
    at = lambda pts, turn=0.0: place(pts, x, y, size, turn)
    globals()["_" + kind](p, at, ink)
    return p


def _wood(p, at, ink):
    """Two felled logs, pale cut ends towards the viewer."""
    for dx, dy in ((0.05, 0.215), (-0.05, -0.215)):
        p.fill(at(rect(-0.40 + dx, dy - 0.19, 0.24 + dx, dy + 0.19)), "#8f4e26", ink)
        p.fill(at(circle(0.235 + dx, dy, 0.165, 28, 0.20)), "#f6d79c", ink)
        p.fill(at(circle(0.235 + dx, dy, 0.055, 16, 0.070)), "#b9773c", 0)
        p.line(at([(-0.27 + dx, dy + 0.02), (-0.04 + dx, dy + 0.02)]), ink * 0.9, "#5f3015")


def _brick(p, at, ink):
    """Three bricks, stacked."""
    for x0, y0 in ((-0.475, -0.36), (0.02, -0.36), (-0.2275, 0.01)):
        p.fill(at(rect(x0, y0, x0 + 0.455, y0 + 0.33)), "#c9402a", ink)
        p.fill(at(rect(x0 + 0.055, y0 + 0.21, x0 + 0.40, y0 + 0.275)), "#ea7d58", 0)


def _wool(p, at, ink):
    """One fat sheep looking at you sideways."""
    for lx in (-0.27, 0.02):
        p.fill(at(rect(lx - 0.05, -0.45, lx + 0.05, -0.15)), "#2c2233", 0)
    body = [(-0.12 + 0.335 * math.cos(a) * (1 + 0.1 * abs(math.sin(4 * a))), 0.02 + 0.30 * math.sin(a) * (1 + 0.1 * abs(math.sin(4 * a)))) for a in [2 * math.pi * i / 72 for i in range(72)]]
    p.fill(at(body), "#ffffff", ink)
    p.line(at([(-0.17 + (0.15 - 0.005 * i) * math.cos(0.36 * i), 0.02 + (0.15 - 0.005 * i) * math.sin(0.36 * i)) for i in range(22)]), ink * 0.85, "#93a0c0")
    p.fill(at(curve([(0.04, 0.26), (-0.02, 0.14), (0.10, 0.10), (0.18, 0.20)])), "#2c2233", 0)  # ear
    p.fill(at(curve([(0.13, 0.30), (0.27, 0.33), (0.38, 0.16), (0.45, -0.06), (0.36, -0.15), (0.22, -0.08), (0.12, 0.10)])), "#2c2233", 0)
    p.fill(at(circle(0.265, 0.13, 0.045, 14)), "#ffffff", 0)


def _wheat(p, at, ink):
    """One thick gold ear."""
    p.line(at([(0, -0.47), (0, 0.10)]), ink * 1.5, "#8a5514")
    for k in range(3):
        for s in (-1, 1):
            grain = place(curve([(0, -0.17), (0.085, -0.02), (0.0, 0.20), (-0.085, -0.02)]), s * 0.135, -0.12 + k * 0.185, 1, -s * 0.62)
            p.fill(at(grain), "#efab1f", ink * 0.85)
    p.fill(at(curve([(0, 0.15), (0.085, 0.29), (0.0, 0.485), (-0.085, 0.29)])), "#efab1f", ink * 0.85)


def _ore(p, at, ink):
    """A jagged lump of ore with three bright faces. Wide and low, so it is never a house or a peak."""
    rock = [(-0.47, -0.20), (-0.42, 0.06), (-0.20, 0.33), (0.02, 0.20), (0.18, 0.36), (0.40, 0.17), (0.47, -0.12), (0.33, -0.36), (-0.27, -0.36)]
    p.fill(at(rock), "#5f77b0", 0)
    p.fill(at([(0.02, 0.20), (0.40, 0.17), (0.47, -0.12), (0.33, -0.36), (0.12, -0.10)]), "#37497c", 0)
    p.fill(at([(-0.42, 0.06), (-0.20, 0.33), (0.02, 0.20), (-0.14, 0.00)]), "#e6edf8", 0)
    p.fill(at([(0.02, 0.20), (0.18, 0.36), (0.40, 0.17), (0.17, 0.10)]), "#b9c8e8", 0)
    p.fill(at([(-0.27, -0.36), (-0.14, 0.00), (0.12, -0.10), (0.04, -0.36)]), "#8ea3d3", 0)
    p.line(at([(-0.42, 0.06), (-0.14, 0.00), (0.02, 0.20)]), ink * 0.6)
    p.line(at([(-0.14, 0.00), (0.12, -0.10), (0.33, -0.36)]), ink * 0.6)
    p.line(at(rock), ink, closed=True)
