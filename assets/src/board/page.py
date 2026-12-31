"""The page under the tiles: vellum, gilded frame, calm sea and shallow water. Anchor: centre of the middle tile."""
import math

import numpy as np

from shared import spec
from shared.pen import circle, curve, hexagon, place, rect, tint
from shared.sprite import sprite

CHART = "#3f5b9c"  # thin lines between the hexes of the sea
SEA_W, SEA_H = 3.28, 2.62
FISH = [(-2.02, 2.26, 0.46, "#c98f3a", False, 0.12), (2.02, 2.26, 0.42, "#6f9f9a", True, -0.10), (-2.02, -2.26, 0.42, "#6f9f9a", False, -0.12), (2.02, -2.26, 0.46, "#c98f3a", True, 0.10)]
TILES = [spec.tile_xy(q, r) for q in range(-2, 3) for r in range(-2, 3) if abs(q + r) <= 2]


# The island of 5 and 6 players: rows of 3, 4, 5, 6, 5, 4 and 3 (R-BIG-1), with the same water around it.
LARGE_TILES = [(k - (n - 1) / 2, spec.ROW * (3 - r)) for r, n in enumerate((3, 4, 5, 6, 5, 4, 3)) for k in range(n)]
LARGE_W, LARGE_H = SEA_W + 0.5, SEA_H + spec.ROW
LARGE_FISH = [(x + math.copysign(0.42, x), y + math.copysign(spec.ROW, y), *rest) for x, y, *rest in FISH]


# Frames of expansions: any hex may be sea, so the page has water only, and the islands bring their own shore.
def frame(rows):
    middle = (len(rows) - 1) / 2
    return [(k - (n - 1) / 2, spec.ROW * (middle - r)) for r, n in enumerate(rows) for k in range(n)]


FRAMES = {
    "mareas-small": (frame((5, 6, 7, 8, 7, 6, 5)), 4.78, 3.36),
    "mareas-large": (frame((7, 8, 9, 10, 9, 8, 7)), 5.78, 3.36),
    "voyages-small": (frame((6, 7, 8, 9, 8, 7, 6)), 5.28, 3.36),
    "voyages-large": (frame((8, 9, 10, 11, 10, 9, 8)), 6.28, 3.36),
}


def around(d):
    """A tile outline grown by d with round corners, measured on the board and then squashed."""
    out = []
    for i in range(6):
        a0 = math.radians(60 * i + 60)
        cx, cy = math.cos(math.radians(90 + 60 * i)) / math.sqrt(3), math.sin(math.radians(90 + 60 * i)) / math.sqrt(3)
        for k in range(7):
            a = a0 + math.radians(10 * k)
            out.append((cx + d * math.cos(a), (cy + d * math.sin(a)) * spec.SQUASH))
    return out


def shore(x, y, tiles):
    """Distance from open sea to the nearest tile, in W."""
    y = y / spec.SQUASH
    return min((max(abs((x - tx) * math.cos(math.radians(a)) + (y - ty / spec.SQUASH) * math.sin(math.radians(a))) for a in (0, 60, 120)) - 0.5 for tx, ty in tiles), default=9)


def fish(p, x, y, s, col, flip, turn):
    at = lambda pts: place(pts, x, y, s, turn, flip)
    p.fill(at([(-0.34, 0.0), (-0.60, 0.17), (-0.52, 0.0), (-0.60, -0.17)]), "#b5533a", 0.018)
    p.fill(at(curve([(-0.42, 0.0), (-0.1, 0.17), (0.28, 0.13), (0.46, 0.0), (0.28, -0.12), (-0.1, -0.15)])), col, 0.018)
    for k in range(3):
        p.line(at([(-0.14 + k * 0.13, 0.09), (-0.09 + k * 0.13, 0.0), (-0.14 + k * 0.13, -0.08)]), 0.014)
    p.dot(*at([(0.30, 0.035)])[0], 0.013)


def band(p, sea_w, sea_h, o0, o1, col, relief=0):
    a, b = rect(-sea_w - o0, -sea_h - o0, sea_w + o0, sea_h + o0), rect(-sea_w - o1, -sea_h - o1, sea_w + o1, sea_h + o1)
    z = p.z
    for i in range(4):
        j = (i + 1) % 4
        p.z = z
        quad = [a[i], b[i], b[j], a[j]]
        p.raised(quad, relief, col) if relief else p.fill(quad, col, 0)


def interlace(p, x0, y0, x1, y1):
    """Two ribbons that cross over and under."""
    n = math.hypot(x1 - x0, y1 - y0)
    ux, uy, waves = (x1 - x0) / n, (y1 - y0) / n, round(n / 0.40)
    at = lambda s, k: (x0 + ux * s - uy * 0.052 * k * math.sin(math.pi * waves * s / n), y0 + uy * s + ux * 0.052 * k * math.sin(math.pi * waves * s / n))
    for cell in range(waves * 2):
        s0, s1 = n * cell / (waves * 2), n * (cell + 1) / (waves * 2)
        for k in (1, -1) if cell % 4 in (0, 3) else (-1, 1):
            pts = [at(s, k) for s in np.linspace(s0 - 0.002, s1 + 0.002, 8)]
            p.line(pts, 0.054, spec.INK, round_ends=False)
            p.line(pts, 0.034, "#f3dfae" if k > 0 else "#6aa3a8", round_ends=False)


@sprite("board/page", layer="board", shadow=False, samples=8, quality=82)
def page(p):
    paint(p, SEA_W, SEA_H, TILES, FISH)


@sprite("board/page-large", layer="board", shadow=False, samples=8, quality=78)
def page_large(p):
    paint(p, LARGE_W, LARGE_H, LARGE_TILES, LARGE_FISH)


for name, (hexes, sea_w, sea_h) in FRAMES.items():
    x = sea_w - 0.62  # in the corners that no hex reaches
    shoal = [(-x, 2.86, 0.62, "#c98f3a", False, 0.16), (x, 2.86, 0.56, "#6f9f9a", True, -0.12), (-x, -2.86, 0.56, "#6f9f9a", False, -0.14), (x, -2.86, 0.62, "#c98f3a", True, 0.12)]
    # These frames are wide, so a hexagon of theirs is never as large on screen as one of the base game: fewer pixels do.
    sprite(f"board/page-{name}", layer="board", samples=8, quality=80, scale=0.75)(lambda p, a=(sea_w, sea_h, [], shoal, hexes): paint(p, *a))


def paint(p, sea_w, sea_h, tiles, fishes, chart=()):
    """tiles: the island that is part of the page. chart: hexes that show as thin lines on the water."""
    m = 0.30
    w, h = sea_w + 0.33 + m, sea_h + 0.33 + 0.16
    wavy = lambda x, y: (x + 0.012 * math.sin(y * 5.1) + 0.008 * math.sin(y * 13), y + 0.012 * math.sin(x * 4.3) + 0.008 * math.sin(x * 11))
    edge = [(-w + 2 * w * t, -h) for t in np.linspace(0, 1, 60)] + [(w, -h + 2 * h * t) for t in np.linspace(0, 1, 60)][1:]
    edge += [(w - 2 * w * t, h) for t in np.linspace(0, 1, 60)][1:] + [(-w, h - 2 * h * t) for t in np.linspace(0, 1, 60)][1:-1]
    p.fill([wavy(*q) for q in edge], "#b98d55", 0)
    p.fill([wavy(x * 0.996, y * 0.996) for x, y in edge], "#e6cc96", 0)
    p.fill([(x * 0.978, y * 0.978) for x, y in edge], "#eed9a8", 0)
    p.fill(rect(-sea_w, -sea_h, sea_w, sea_h), spec.SEA, 0)
    lines = {}
    for x, y in chart:
        for i, (a, b) in enumerate(hexagon()):
            c, d = hexagon()[(i + 1) % 6]
            ends = sorted([(round(x + a, 3), round(y + b, 3)), (round(x + c, 3), round(y + d, 3))])
            lines[tuple(ends)] = ends
    for a, b in lines.values():
        p.line([a, b], 0.0130, CHART, round_ends=False)
    # Few, quiet waves: short runs that leave the water calm.
    for r in range(round(sea_h * 6.9)):
        y0, run = -sea_h + 0.16 + r * 0.30, []
        for i, x in enumerate(np.arange(-sea_w + 0.10, sea_w - 0.06, 0.02)):
            y = y0 + 0.030 * abs(math.sin((x + 0.13 * (r % 2)) * math.pi / 0.26))
            free = (x + 0.65 * (r % 3)) % 1.95 < 1.15 and shore(x, y, tiles) > 0.27 and all(abs(x - f[0]) > 0.36 or abs(y - f[1]) > 0.17 for f in fishes)
            if free:
                run.append((x, y))
            if run and (not free or x > sea_w - 0.10):
                if len(run) > 10:
                    p.line(run, spec.MIN_LINE, spec.SEA_LINE)
                run = []
    for f in fishes:
        fish(p, *f)
    for grow, col in ((0.222, "#d9efe6"), (0.200, spec.COAST)):
        for x, y in tiles:
            p.fill([(x + a, y + b) for a, b in around(grow)], col, 0)
    # The island stands a little above the water.
    for x, y in tiles:
        p.fill([(x + a + 0.016, y + b - 0.036) for a, b in hexagon(0, 1.04)], "#4f9391", 0)
    for x, y in tiles:
        p.fill([(x + a, y + b - spec.TILE_RISE * 0.7) for a, b in hexagon(-0.012)], spec.INK, 0)
    for x, y in tiles:
        p.fill([(x + a, y + b - spec.TILE_RISE * 0.7) for a, b in hexagon()], "#c9a566", 0)
    for x, y in tiles:
        p.fill([(x + a, y + b) for a, b in hexagon(-0.012)], spec.INK, 0)
        p.fill([(x + a, y + b) for a, b in hexagon()], "#c9a566", 0)
    band(p, sea_w, sea_h, -0.012, 0.012, spec.INK)
    band(p, sea_w, sea_h, 0.012, 0.060, spec.GOLD, 0.010)
    band(p, sea_w, sea_h, 0.060, 0.075, spec.INK)
    band(p, sea_w, sea_h, 0.075, 0.255, "#a8322a")
    band(p, sea_w, sea_h, 0.255, 0.270, spec.INK)
    band(p, sea_w, sea_h, 0.270, 0.318, spec.GOLD, 0.010)
    band(p, sea_w, sea_h, 0.318, 0.330, spec.INK)
    c = 0.165
    interlace(p, -sea_w, sea_h + c, sea_w, sea_h + c)
    interlace(p, -sea_w, -sea_h - c, sea_w, -sea_h - c)
    interlace(p, -sea_w - c, -sea_h, -sea_w - c, sea_h)
    interlace(p, sea_w + c, -sea_h, sea_w + c, sea_h)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (sea_w + c), sy * (sea_h + c)
            p.fill(circle(x, y, 0.225), spec.INK, 0)
            p.raised(circle(x, y, 0.212, 48), 0.014, spec.GOLD)
            p.fill(circle(x, y, 0.140), tint(spec.SEA, "#4a72c0", 0.4), 0.016)
            for i in range(8):
                p.dot(x + 0.083 * math.cos(i * math.pi / 4), y + 0.083 * math.sin(i * math.pi / 4), 0.029, "#d8391f" if i % 2 else spec.CREAM, 0.008)
            p.dot(x, y, 0.036, "#f3c64a", 0.010)


@sprite("board/table", layer="table", samples=6, quality=80, scale=0.5)
def table(p):
    """Dark oak planks, 11 x 7 W. The app scales it to cover the screen."""
    rng = np.random.default_rng(4)
    for i in range(7):
        y0 = -3.5 + i
        base = tint(spec.OAK, "#1d1009" if i % 2 else "#4a2e18", 0.15 + 0.20 * rng.random())
        p.fill(rect(-5.5, y0, 5.5, y0 + 1), base, 0)
        knots = [(rng.uniform(-5, 5), y0 + rng.uniform(0.25, 0.75)) for _ in range(2)]
        for k in range(17):
            y, f, ph = y0 + 0.05 + k * 0.053, rng.uniform(0.5, 1.2), rng.uniform(0, 6)
            pts = []
            for x in np.linspace(-5.5, 5.5, 90):
                push = sum(0.10 * math.copysign(1, y - ky) * math.exp(-(((x - kx) / 0.55) ** 2) - ((y - ky) / 0.22) ** 2) for kx, ky in knots)
                pts.append((x, min(y0 + 0.985, max(y0 + 0.015, y + push + 0.016 * math.sin(x * f + ph)))))
            p.line(pts, rng.uniform(0.012, 0.028), tint(base, "#120a05" if k % 3 else "#7a5230", rng.uniform(0.08, 0.24)), round_ends=False)
        p.fill(rect(-5.5, y0 - 0.014, 5.5, y0 + 0.014), "#0d0704", 0)
    for x, y in ((-5.5, -3.5), (5.5, 3.5)):
        p.fill(rect(x - 0.001, y - 0.001, x + 0.001, y + 0.001), "#0d0704", 0)
