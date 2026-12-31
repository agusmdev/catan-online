"""Flat signs of the expansion, as outlines from -1 to 1 (x to the right, y up), counter-clockwise.

The die, the cloth of the raid and the track carve them, and ../icons/murallas.py paints with the same
raven, so that a thing looks the same everywhere. Drawn by hand for this game. Plain Python.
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


def ribbon(path, widths):
    """A band along a path: a horn, a handle."""
    left, right = [], []
    for i, (x, y) in enumerate(path):
        (ax, ay), (bx, by) = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
        long = math.hypot(bx - ax, by - ay)
        nx, ny = -(by - ay) / long * widths[i] / 2, (bx - ax) / long * widths[i] / 2
        left.append((x + nx, y + ny))
        right.append((x - nx, y - ny))
    return right + left[::-1]


def arc(a0, a1, n, r=0.78, x=0.0, y=0.0):
    return [(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def banner():
    """A company that stands ready: a cloth with two tails on its pole."""
    return [
        [(-0.60, -0.95), (-0.40, -0.95), (-0.40, 0.95), (-0.60, 0.95)],
        [(-0.34, -0.12), (0.92, -0.12), (0.56, 0.36), (0.92, 0.84), (-0.34, 0.84)],
    ]


def trowel():
    """The mason's tool, point down."""
    parts = [
        [(0.0, -0.98), (0.56, 0.02), (0.38, 0.20), (-0.38, 0.20), (-0.56, 0.02)],
        [(-0.09, 0.20), (0.09, 0.20), (0.09, 0.40), (-0.09, 0.40)],
        [(-0.17, 0.42), (0.17, 0.42), (0.20, 0.90), (0.10, 0.99), (-0.10, 0.99), (-0.20, 0.90)],
    ]
    return [moved(p, turn=-38) for p in parts]


def stall():
    """The booth of a fair: a striped awning with a waved hem, over its counter."""
    parts = []
    for i in range(5):  # each stripe ends in a round tongue; every second one is left open
        if i % 2:
            continue
        a, b = -0.96 + i * 0.384, -0.96 + (i + 1) * 0.384
        top = 0.62
        hem = [(b + (a - b) * k / 6, -0.02 - 0.19 * math.sin(math.pi * k / 6)) for k in range(1, 6)]
        parts.append([(a, 0.0), *hem[::-1], (b, 0.0), (b * top, 0.80), (a * top, 0.80)])
    parts.append([(-0.66, 0.84), (0.66, 0.84), (0.66, 0.98), (-0.66, 0.98)])
    parts.append([(-0.86, -0.92), (0.86, -0.92), (0.86, -0.50), (-0.86, -0.50)])
    return parts


def horn():
    """The horn that calls the guard, its mouth up on the right, with one band left open."""
    path = arc(172, 362, 20, 0.70, -0.06, 0.22)
    wide = [0.16 + 0.58 * (i / 20) ** 1.5 for i in range(21)]
    cuts = ((0, 14), (16, 20))
    return [ribbon(path[a : b + 1], wide[a : b + 1]) for a, b in cuts]


def tower():
    """The gate of the city that waits at the end of the track."""
    body = [(-0.62, -0.90), (-0.22, -0.90), (-0.22, -0.42), (-0.12, -0.26), (0.12, -0.26), (0.22, -0.42), (0.22, -0.90), (0.62, -0.90), (0.62, 0.22)]
    teeth = [(0.84, 0.30), (0.84, 0.86), (0.46, 0.86), (0.46, 0.58), (0.19, 0.58), (0.19, 0.86), (-0.19, 0.86), (-0.19, 0.58), (-0.46, 0.58), (-0.46, 0.86), (-0.84, 0.86), (-0.84, 0.30)]
    return [body + teeth + [(-0.62, 0.22)]]


def tent():
    """The camp from which the army sets out."""
    return [[(-0.95, -0.72), (-0.20, -0.72), (0.0, 0.42), (0.0, 0.92)], [(0.20, -0.72), (0.95, -0.72), (0.0, 0.92), (0.0, 0.42)]]


SIGNS = {
    "march": [moved(RAVEN, 0, 0.08, 0.98)],
    "forced_march": [moved(RAVEN, -0.30, 0.52, 0.60), moved(RAVEN, 0.30, -0.46, 0.60)],
    "muster": banner(),
    "works": trowel(),
    "fair": stall(),
    "watch": horn(),
    "tower": tower(),
    "tent": tent(),
}
