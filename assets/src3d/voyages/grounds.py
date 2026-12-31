"""The painted ground of the eight tiles, and the shape of their waters, which the mesh follows too (tiles.py)."""
import hashlib
import math
import os
import tempfile
from pathlib import Path

import numpy as np

from common import ground
from shapes import TAU

ground.SIZE = 512  # px. The top of a tile gets about 250 px of the atlas
rgb, step, mix, fbm = ground.rgb, ground.step, ground.mix, ground.fbm
NOWHERE = ((-3.0, 3.0), (-3.0, 3.1))  # a tile without the trodden way of the robber


# ---------------------------------------------------------------- waters: one list for the mesh and for the paint

CHANNELS = {
    "nerevi": [([(-0.95, 0.22), (-0.70, 0.30), (-0.52, 0.42), (-0.24, 0.55), (0.08, 0.52), (0.36, 0.50), (0.56, 0.30), (0.70, 0.12), (0.95, 0.06)], [0.10, 0.085, 0.10, 0.12, 0.12, 0.10, 0.09, 0.085, 0.10]),
               ([(-0.66, -0.66), (-0.50, -0.46), (-0.26, -0.47), (0.02, -0.50), (0.30, -0.46), (0.52, -0.30), (0.70, -0.14), (0.95, -0.10)], [0.09, 0.080, 0.075, 0.080, 0.080, 0.075, 0.075, 0.08])],
    "den": [([(0.56, -0.96), (0.42, -0.72), (0.33, -0.56), (0.26, -0.47)], [0.22, 0.20, 0.165, 0.09])],
    "veluma": [([(-0.30, 0.42), (-0.40, 0.30), (-0.45, 0.10), (-0.44, -0.14), (-0.34, -0.34), (-0.40, -0.60), (-0.46, -0.85)], [0.022, 0.026, 0.030, 0.032, 0.034, 0.038, 0.044])],
}
ISLET = [0.690, 0.655, 0.700, 0.640, 0.665, 0.715, 0.660, 0.640, 0.690, 0.650, 0.625, 0.680]  # shore of the infirmary, every 30 degrees


def shore(degrees):
    k = (degrees % 360) / 30
    a, b, t = ISLET[int(k) % 12], ISLET[(int(k) + 1) % 12], k % 1
    return a + (b - a) * (t * t * (3 - 2 * t))


def to_water(x, y, which):
    """Distance to the edge of the water in the picture of the ground. Negative inside."""
    best = np.full(x.shape, 9.0, np.float32)
    for points, widths in CHANNELS[which]:
        for (p, q, w0, w1) in zip(points, points[1:], widths, widths[1:]):
            dx, dy = q[0] - p[0], q[1] - p[1]
            t = np.clip(((x - p[0]) * dx + (y - p[1]) * dy) / (dx * dx + dy * dy), 0, 1)
            best = np.minimum(best, np.hypot(x - p[0] - dx * t, y - p[1] - dy * t) - (w0 + (w1 - w0) * t))
    return best


# ---------------------------------------------------------------- painted grounds

def wet(which, bank, foam="#f6f1dc", wide=0.055):
    """Banks along the water."""
    def extra(c, h, at):
        d = to_water(at["x"], at["y"], which) + at["wave"] * 0.18
        c = mix(c, rgb(bank), (1 - step(d, wide * 0.5, wide)) * 0.9)
        return mix(c, rgb(foam), np.exp(-(((d - 0.010) / 0.011) ** 2)) * 0.85), h
    return extra


def chart(c, h, at):
    """An empty chart: bare vellum, the lines of the winds, a rose without names, and nothing else."""
    x, y, seed = at["x"], at["y"], at["seed"]
    r, a = np.hypot(x, y), np.arctan2(y, x)
    cloud, skin = fbm(x + 5, y + 5, 2.2, seed, 4), fbm(x + 7, y + 7, 21, seed + 9, 3)
    c = mix(rgb("#b3aa97"), rgb("#ded7c6"), step(cloud * 0.75 + skin * 0.25, 0.28, 0.62))
    c = mix(c, rgb("#a8967a"), step(cloud, 0.60, 0.80) * 0.30)
    c = mix(c, rgb("#8d7a60"), (1 - step(at["edge"] + at["wave"] * 0.35, 0.0, 0.055)) * 0.55)
    ink = rgb("#2c4a6b")
    def draw(c, d, wide, strength=0.75):
        return mix(c, ink, np.exp(-((d / wide) ** 2)) * strength * (0.65 + 0.5 * skin))
    for k in range(6):  # winds to the six corners and the six sides
        for turn, strength in ((30, 0.85), (0, 0.55)):
            q = math.radians(turn + 60 * k)
            along, off = x * math.cos(q) + y * math.sin(q), np.abs(-x * math.sin(q) + y * math.cos(q))
            c = draw(c, np.where(along > 0.268, off, 9), 0.0130 if turn else 0.0105, strength)
    for ring, wide in ((0.272, 0.0150), (0.665, 0.0120)):
        c = draw(c, np.abs(r - ring), wide, 0.80)
    dash = step(np.abs(((a / TAU * 30) % 1) - 0.5), 0.20, 0.28)
    c = draw(c, np.where(dash > 0.5, np.abs(r - 0.455), 9), 0.0130, 0.80)
    points = 0.075 + 0.170 * np.abs(((a / (TAU / 6) - 0.5) % 1) * 2 - 1) ** 1.8
    c = mix(c, ink * 0.95, (1 - step(r - points, -0.004, 0.004)) * np.where(((a / (TAU / 12)) % 2) < 1, 0.80, 0.14))
    c = draw(c, np.abs(r - points), 0.0110, 0.85)
    fold = np.minimum(np.abs(x * 0.5 + y * 0.866 - 0.06), np.abs(x * 0.94 - y * 0.34 + 0.20))
    c = mix(c, rgb("#9c8c73"), np.exp(-((fold / 0.010) ** 2)) * 0.40)
    return c, skin * 0.004 - np.exp(-((fold / 0.012) ** 2)) * 0.006


def moonlit(c, h, at):
    """Light of the moon in pools between the blue shadows."""
    x, y = at["x"], at["y"]
    glow = step(fbm(x + 4, y + 4, 3.1, at["seed"] + 5, 3), 0.50, 0.70) * (1 - at["open"])
    c = mix(c, rgb("#7fc0b4"), glow * 0.55)
    ring = np.exp(-(((np.hypot(x, y) + at["wave"] * 0.2 - 0.325) / 0.018) ** 2))
    return mix(c, rgb("#dfe9e4"), ring * 0.55), h


def shoal(c, h, at):
    """The sea around the infirmary: pale sand under it, and foam where it ends."""
    x, y = at["x"], at["y"]
    a = (np.degrees(np.arctan2(y, x)) % 360) / 30
    k = a.astype(int) % 12
    t = a % 1
    edge = np.array(ISLET, np.float32)
    line = edge[k] + (edge[(k + 1) % 12] - edge[k]) * (t * t * (3 - 2 * t))
    d = np.hypot(x, y) - line + at["wave"] * 0.10
    c = mix(c, rgb("#f0dfb4"), step(d, -0.115, -0.045) * 0.95)
    return mix(c, rgb("#fffbea"), np.exp(-(((d - 0.0) / 0.014) ** 2)) * 0.9), h


def beds(c, h, at):
    """The runnel of the Veluma, with moss along it."""
    d = to_water(at["x"], at["y"], "veluma")
    return mix(c, rgb("#3f6f2a"), (1 - step(d, 0.012, 0.040)) * 0.85), h


GROUNDS = {
    "ground_uncharted": dict(seed=310, tones=("#c9bda6", "#ddd3bf", "#efe8d8"), earth=("#c9bda6", "#efe8d8"), verge="#c9bda6", extra=chart),
    "ground_den": dict(seed=320, tones=("#2c2a2b", "#454040", "#655c55"), earth=("#6a4a38", "#9a7253"), verge="#4d4643", worn=0.4, spots=[("#241d20", -0.10, -0.50, 0.14), ("#2b2326", -0.36, 0.40, 0.15)], extra=wet("den", "#8f8172", "#b9c4c2")),
    "ground_grove": dict(seed=330, tones=("#143c44", "#1f5a58", "#34806f"), earth=("#6f9a94", "#a3c4ba"), verge="#3b7f74", worn=0.45, extra=moonlit),
    "ground_infirmary": dict(seed=340, tones=("#7fae58", "#9cc468", "#bcd884"), earth=("#e0cda2", "#f7ecd0"), verge="#e8d6a6", worn=0.3, extra=shoal),
    "ground_nerevi": dict(seed=350, tones=("#c9a566", "#e2c684", "#f3e0ab"), earth=("#cdb07a", "#f1deae"), verge="#d9c08a", worn=0.4, extra=wet("nerevi", "#c6a062")),
    "ground_oskani": dict(seed=360, tones=("#a85a34", "#c67a44", "#dc9a5c"), earth=("#c98a52", "#edc58c"), verge="#c98e56", worn=0.5, spots=[("#7a3326", -0.46, 0.22, 0.11), ("#2f5277", 0.02, -0.52, 0.10)]),
    "ground_veluma": dict(seed=370, tones=("#4f8a2c", "#78ad38", "#a5cb4c"), earth=("#b98f55", "#dcb878"), verge="#a9b94e", worn=0.5, spots=[("#6f4a2c", -0.005, -0.485, 0.17), ("#6f4a2c", 0.275, -0.445, 0.15)], extra=beds),
    "ground_tirrun": dict(seed=380, tones=("#625770", "#857493", "#a896ac"), earth=("#a39a96", "#d6cec2"), verge="#93879a", worn=0.45),
}


def paint_ground(name):
    """The material of a ground. Its picture is kept in the temporary folder while the sources do not change."""
    key = hashlib.sha256(Path(__file__).read_bytes() + Path(ground.__file__).read_bytes()).hexdigest()[:12]
    kept = Path(tempfile.gettempdir()) / f"comarca-{name}-{key}.npz"
    if not kept.exists():
        colour, height = ground.picture(way=NOWHERE, **GROUNDS[name])
        part = kept.with_suffix(f".{os.getpid()}.npz")
        np.savez(part, colour=colour, height=height)
        part.replace(kept)  # two runs at once never see half a file
    with np.load(kept) as f:
        return ground.paint(name, f["colour"], f["height"])
