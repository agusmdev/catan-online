"""Flat signs of the expansion, as outlines from -1 to 1 (x to the right, y up), counter-clockwise.

The cloths of the raid and its track carve them, and ../icons/murallas.py paints with the same raven, so
that a thing looks the same everywhere. Drawn by hand for this game. Plain Python.
"""

import math

# The raven of the army: wings spread, its head turned to the left.
RAVEN = [
    (0.0, -0.76), (0.27, -0.92), (0.15, -0.50), (0.19, -0.27), (0.42, -0.31), (0.46, -0.10), (0.74, -0.10), (0.70, 0.11),
    (0.96, 0.20), (0.83, 0.37), (1.0, 0.66), (0.56, 0.74), (0.25, 0.40), (0.11, 0.38), (0.12, 0.60), (-0.02, 0.73), (-0.17, 0.66),
    (-0.42, 0.50), (-0.13, 0.43), (-0.11, 0.38), (-0.25, 0.40), (-0.56, 0.74), (-1.0, 0.66), (-0.83, 0.37), (-0.96, 0.20), (-0.70, 0.11),
    (-0.74, -0.10), (-0.46, -0.10), (-0.42, -0.31), (-0.19, -0.27), (-0.15, -0.50), (-0.27, -0.92),
]  # fmt: skip


def moved(outline, x=0.0, y=0.0, s=1.0, turn=0.0):
    c, k = math.cos(math.radians(turn)) * s, math.sin(math.radians(turn)) * s
    return [(x + a * c - b * k, y + a * k + b * c) for a, b in outline]


def tower():
    """The gate of the city that waits at the end of the track."""
    body = [(-0.62, -0.90), (-0.22, -0.90), (-0.22, -0.42), (-0.12, -0.26), (0.12, -0.26), (0.22, -0.42), (0.22, -0.90), (0.62, -0.90), (0.62, 0.22)]
    teeth = [(0.84, 0.30), (0.84, 0.86), (0.46, 0.86), (0.46, 0.58), (0.19, 0.58), (0.19, 0.86), (-0.19, 0.86), (-0.19, 0.58), (-0.46, 0.58), (-0.46, 0.86), (-0.84, 0.86), (-0.84, 0.30)]
    return [body + teeth + [(-0.62, 0.22)]]


def tent():
    """The camp from which the army sets out."""
    return [[(-0.95, -0.72), (-0.20, -0.72), (0.0, 0.42), (0.0, 0.92)], [(0.20, -0.72), (0.95, -0.72), (0.0, 0.92), (0.0, 0.42)]]


SIGNS = {
    "tower": tower(),
    "tent": tent(),
}
