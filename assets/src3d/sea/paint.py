"""The painted trim sheet of the sea family, and the moving waves of the water. Only numpy.

The sheet is a stack of strips. Each one repeats along U, so a long rim or beach may run past 1. The colours
are light: the mesh tints them with its vertex colours, so one strip of wood serves oak, pine and paint.
"""
import numpy as np

SIZE = 2048
PX = 512.0  # pixels of the sheet for one unit of the board
# name: height in pixels, from the top of the sheet
STRIPS = {
    "water": 512, "braid": 208, "rope": 64, "oak": 200, "planks": 160, "sand": 208, "rock": 160,
    "canvas": 104, "wool": 104, "straw": 96, "bark": 72, "paint": 64, "foam": 48, "gilt": 48,
}
assert sum(STRIPS.values()) == SIZE


def noise(h, w, fy, fx, seed):
    """Smooth noise that repeats on both axes, 0 to 1."""
    grid = np.random.default_rng(seed).random((fy, fx))
    y, x = np.arange(h) * fy / h, np.arange(w) * fx / w
    y0, x0 = y.astype(int), x.astype(int)
    ty, tx = y - y0, x - x0
    ty, tx = (ty * ty * (3 - 2 * ty))[:, None], (tx * tx * (3 - 2 * tx))[None, :]
    y1, x1 = (y0 + 1) % fy, (x0 + 1) % fx
    top = grid[np.ix_(y0, x0)] * (1 - tx) + grid[np.ix_(y0, x1)] * tx
    low = grid[np.ix_(y1, x0)] * (1 - tx) + grid[np.ix_(y1, x1)] * tx
    return top * (1 - ty) + low * ty


def fbm(h, w, fy, fx, seed, octaves=4):
    total, weight, out = 0.0, 1.0, 0
    for k in range(octaves):
        if fy << k > h or fx << k > w:
            break
        out = out + weight * noise(h, w, fy << k, fx << k, seed + k)
        total += weight
        weight *= 0.5
    return out / total


def rgb(hexa):
    return np.array([int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def mix(a, b, t):
    a, b = (rgb(c) if isinstance(c, str) else c for c in (a, b))
    return a + (b - a) * np.clip(t, 0, 1)[..., None]


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def braid(h, w):
    """Three interlaced bands, as on a carved Romanesque chest, over a dark sunk ground."""
    y, x = np.mgrid[0:h, 0:w].astype(float)
    y = (y + 0.5) / h * 2 - 1
    period = w / 7
    best, tone = np.full((h, w), -1.0), np.zeros((h, w))
    for k in range(3):
        a = 2 * np.pi * (x / period + k / 3)
        centre = 0.56 * np.sin(a)
        slope = 0.56 * np.cos(a) * 2 * np.pi / period * h / 2
        d = np.abs(y - centre) / np.sqrt(1 + slope**2) / 0.17
        over = 0.24 * np.cos(2 * a + np.pi / 2)  # which band passes above
        band = np.where(d < 1, 0.62 + 0.28 * np.sqrt(np.clip(1 - d**2, 0, 1)) + over - 0.16 * (d < 0.16), -1)
        tone = np.where(band > best, k / 3, tone)
        best = np.maximum(best, band)
    ground = 0.10 + 0.05 * noise(h, w, 12, 90, 3)
    border = smooth(0.88, 0.93, np.abs(y))
    height = np.maximum(np.maximum(best, ground), border * 0.75)
    grain = fbm(h, w, 24, 5, 4)
    col = mix("#5b3a22", "#e9c48c", smooth(0.12, 0.85, height)) * (0.82 + 0.3 * grain)[..., None]
    return col, height * 16, 0.62 - 0.14 * smooth(0.4, 1, height)


def rope(h, w):
    y, x = np.mgrid[0:h, 0:w].astype(float)
    y = (y + 0.5) / h
    s = (x / (w / 88) + y * 1.5) % 1
    height = np.sqrt(np.clip(1 - (2 * s - 1) ** 2, 0, 1))
    col = mix("#6d4a28", "#f3d79c", height ** 1.3) * (0.86 + 0.24 * noise(h, w, 20, 256, 9))[..., None]
    return col, height * 9, np.full((h, w), 0.6)


def wood(h, w, seed, boards):
    y, x = np.mgrid[0:h, 0:w].astype(float)
    warp = fbm(h, w, 3, 4, seed) * 1.4
    rings = 0.5 + 0.5 * np.sin((y / h * 9 + warp * 5) * 2 * np.pi)
    grain = 0.55 * fbm(h, w, 40, 6, seed + 9) + 0.45 * rings
    col = mix("#a98a66", "#f2dfc2", grain * 1.1)
    height = grain * 4
    if boards:
        k = y / h * boards
        gap = np.abs(k - np.round(k)) * h / boards
        tone = np.random.default_rng(seed).random(boards)[np.minimum(k.astype(int), boards - 1)]
        col = col * (0.86 + 0.2 * tone)[..., None] * (0.42 + 0.58 * smooth(0, 5, gap))[..., None]
        height = height + 12 * smooth(0, 6, gap)
    return col, height, 0.74 - 0.12 * grain


def sand(h, w):
    """From the grass edge of the tiles (top) to the wet sand under the foam (bottom)."""
    y, x = np.mgrid[0:h, 0:w].astype(float)
    y = (y + 0.5) / h
    n = fbm(h, w, 6, 40, 21)
    ripple = 0.5 + 0.5 * np.sin((y * 11 + 1.6 * fbm(h, w, 2, 14, 25)) * 2 * np.pi)
    col = mix("#f2d9a0", "#dcb878", n)
    wet = smooth(0.60, 0.86, y + 0.16 * (n - 0.5))
    col = mix(col, "#a98453", wet * 0.85)
    turf = smooth(0.20, 0.08, y + 0.22 * (fbm(h, w, 5, 70, 28) - 0.5))
    col = mix(col, mix("#76813f", "#a9a656", n), turf)
    grit = np.random.default_rng(29).random((h, w))
    col = col * (0.93 + 0.12 * ripple * (1 - turf))[..., None]
    col = np.where((grit > 0.992)[..., None] & (turf < 0.4)[..., None], col * 0.7, col)
    return np.clip(col, 0, 1), ripple * 4.5 * (1 - turf) + turf * (5 + 7 * n), 0.92 - 0.5 * wet


def rock(h, w):
    n, m = fbm(h, w, 5, 40, 41), fbm(h, w, 14, 90, 47, 3)
    crack = np.abs(fbm(h, w, 4, 30, 52) - 0.5)
    col = mix("#a79f93", "#f0e8da", n * 1.15) * (0.80 + 0.2 * smooth(0, 0.035, crack))[..., None] * (0.88 + 0.22 * m)[..., None]
    return np.clip(col, 0, 1), n * 11 + m * 5 + 5 * smooth(0, 0.04, crack), 0.88 - 0.1 * n


def canvas(h, w):
    y, x = np.mgrid[0:h, 0:w].astype(float)
    weave = 0.5 + 0.25 * np.sin(x * np.pi / 4) + 0.25 * np.sin(y * np.pi / 4)
    stain = fbm(h, w, 3, 24, 61)
    return np.clip(mix("#e6d4ac", "#fff6de", stain * 1.3) * (0.96 + 0.05 * weave)[..., None], 0, 1), weave * 0.9, np.full((h, w), 0.86)


def wool(h, w):
    y, x = np.mgrid[0:h, 0:w].astype(float)
    pts = np.random.default_rng(71).random((560, 2)) * [h, w]
    best = np.full((h, w), 1e9)
    for py, px in pts:
        dy = np.minimum(np.abs(y - py), h - np.abs(y - py))
        dx = np.minimum(np.abs(x - px), w - np.abs(x - px))
        best = np.minimum(best, np.hypot(dy, dx))
    lump = np.clip(1 - best / 16, 0, 1)
    curl = 0.5 + 0.5 * np.sin(best * 1.0)
    return mix("#e2d6bc", "#fffdf6", 0.25 + lump * 1.0 + 0.12 * curl), lump * 10 + curl * 2, np.full((h, w), 0.95)


def straw(h, w):
    """Stalks run across the strip (along V)."""
    n = 0.6 * noise(h, w, 2, 512, 81) + 0.4 * noise(h, w, 5, 256, 83)
    return mix("#b0762a", "#ffe08a", smooth(0.2, 0.8, n)), n * 10, np.full((h, w), 0.8)


def bark(h, w):
    n = 0.65 * noise(h, w, 14, 22, 91) + 0.35 * noise(h, w, 28, 90, 92)
    return mix("#6f543c", "#dcbd95", smooth(0.25, 0.8, n)), n * 14, np.full((h, w), 0.9)


def paint(h, w):
    n = 0.6 * fbm(h, w, 10, 10, 101) + 0.4 * fbm(h, w, 4, 30, 105)
    return mix("#d9d4ca", "#ffffff", n * 1.3), n * 1.6, 0.42 + 0.25 * n


def foam(h, w):
    n = fbm(h, w, 5, 90, 111)
    return mix("#cfe6df", "#ffffff", 0.2 + n), n * 5, np.full((h, w), 0.55)


def gilt(h, w):
    """Gold leaf, rubbed to the red ground here and there."""
    fold, rub = fbm(h, w, 5, 60, 121), fbm(h, w, 4, 44, 127)
    col = mix(mix("#c98a24", "#ffd877", fold * 1.3), "#8c4a24", smooth(0.62, 0.72, rub) * 0.8)
    return col, fold * 5, 0.28 + 0.3 * fold


DEEP = 1.7  # how far from the shore the strip of the water reaches


def water(h, w):
    """From the shore (top) to the deep (bottom), with swells that run along the coast."""
    y, _ = np.mgrid[0:h, 0:w].astype(float)
    dist = ((y + 0.5) / h) ** (1 / 0.7) * DEEP
    streak, patch = fbm(h, w, 26, 12, 301) - 0.5, fbm(h, w, 6, 22, 311) - 0.5
    d = dist + 0.42 * patch + 0.12 * streak
    col = mix("#7ccbb4", "#328b88", smooth(0.0, 0.22, d))
    col = mix(col, "#18505f", smooth(0.16, 0.52, d))
    col = mix(col, "#0f3445", smooth(0.45, 1.1, d))
    warp = fbm(h, w, 3, 26, 341, 3)
    swell = 1 - np.abs(np.sin(np.pi * (y / h * 8 + 2.6 * warp))) ** 0.8
    swell = swell * (0.3 + 0.9 * noise(h, w, 6, 30, 351))
    col = mix(col, "#a9e0d4", smooth(0.62, 1.05, swell) * 0.14)
    return np.clip(col * (1 + 0.24 * streak)[..., None], 0, 1), swell * 26, 0.17 + 0.05 * (streak + 0.5)


def normals(height, strength=1.0, wrap_y=False):
    """Tangent space, green up, as glTF wants it. `height` is in pixels."""
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / 2
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / 2 if wrap_y else np.gradient(height, axis=0)
    n = np.dstack([-dx * strength, dy * strength, np.ones_like(height)])
    return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5


def sheet():
    """Base colour, normal, and occlusion + roughness + metal; rows from the top."""
    makers = {
        "water": water, "braid": braid, "rope": rope, "oak": lambda h, w: wood(h, w, 11, 0), "planks": lambda h, w: wood(h, w, 15, 4),
        "sand": sand, "rock": rock, "canvas": canvas, "wool": wool, "straw": straw, "bark": bark, "paint": paint, "foam": foam, "gilt": gilt,
    }
    col, nrm, orm = [], [], []
    for name, h in STRIPS.items():
        c, height, rough = makers[name](h, SIZE)
        col.append(c)
        nrm.append(normals(height, 0.55))
        low = height - (height + np.roll(height, 5, 1) + np.roll(height, -5, 1) + np.roll(height, 5, 0) + np.roll(height, -5, 0)) / 5
        orm.append(np.dstack([np.clip(1 + low * 0.10, 0.55, 1), rough, np.full_like(rough, 0.9 if name == "gilt" else 0.0)]))
    return tuple(np.clip(np.vstack(x), 0, 1) for x in (col, nrm, orm))


def waves(n=512):
    """Rows of carved swells with a sharp crest and a hollow made by the gouge. Repeats on both axes."""
    y, x = np.mgrid[0:n, 0:n] / n
    wx, wy = fbm(n, n, 3, 3, 201, 3) - 0.5, fbm(n, n, 3, 3, 211, 3) - 0.5
    out = np.zeros((n, n))
    for kx, ky, weight, phase in ((1, 6, 1.0, 0.0), (-3, 5, 0.55, 0.3), (4, 9, 0.35, 0.7)):
        a = kx * (x + 0.42 * wx) + ky * (y + 0.30 * wy) + phase
        crest = 1 - np.abs(np.sin(np.pi * a)) ** 0.8  # sharp above, round below
        out += weight * crest * (0.35 + 0.95 * noise(n, n, 5, 4, 220 + int(phase * 10)))
    gouge = fbm(n, n, 40, 8, 231, 3)
    return normals(out * 22 + gouge * 1.4, 0.6, wrap_y=True)
