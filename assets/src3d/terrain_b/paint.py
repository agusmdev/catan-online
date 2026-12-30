"""The painted atlas of the family: every surface as numbers, no picture from outside.

A region is painted as a colour and a height. `finish` then does what a miniature painter does: a dark
wash that settles in the hollows and a dry brush that catches the edges. The normal map comes from the
same height, so light and paint agree. Colours are sRGB from 0 to 1. S runs right, T runs up.
"""
from concurrent.futures import ThreadPoolExecutor

import numpy as np

SIZE = 2048
PER_UNIT = 340  # texels for one board unit on the ground of a tile
CELL = (584, 672)  # one tile seen from above
TOPS = {n: ((i % 3) * CELL[0], (i // 3) * CELL[1]) for i, n in enumerate(
    ("fields_a", "mountains_a", "desert_a", "fields_b", "mountains_b", "desert_b"))}
# name: x, y from the top left, width, height
RECTS = {
    "rim_fields": (1752, 0, 296, 64), "rim_mountains": (1752, 64, 296, 64), "rim_desert": (1752, 128, 296, 64),
    "sail": (1752, 192, 296, 96), "wheel": (1752, 288, 144, 144), "tunic": (1900, 288, 148, 144),
    "plank": (1752, 432, 296, 64), "plank_dark": (1752, 496, 296, 64), "timber": (1752, 560, 296, 64),
    "deadwood": (1752, 624, 296, 128), "bone": (1752, 752, 296, 64), "ear": (1752, 816, 148, 160),
    "ore": (1900, 816, 148, 160), "leaf": (1752, 976, 148, 120), "poppy": (1900, 976, 148, 60),
    "iron": (1900, 1036, 148, 60), "dark": (1752, 1096, 148, 60), "rope": (1900, 1096, 148, 60),
    "hide": (1752, 1156, 148, 90), "glow": (1900, 1156, 148, 90),
    "crag": (0, 1344, 768, 704), "wheat": (768, 1344, 640, 256), "straw": (1408, 1344, 320, 256),
    "wall": (1728, 1344, 320, 256), "sandstone": (768, 1600, 320, 224), "pine": (1088, 1600, 320, 224),
    "boulder": (1408, 1600, 320, 224), "shingle": (1728, 1600, 320, 224), "snow": (768, 1824, 320, 224),
    "sand": (1088, 1824, 320, 224), "cloth": (1408, 1824, 320, 224), "grass": (1728, 1824, 320, 224),
}


def rgb(code):
    return np.array([int(code[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)


def noise(x, y, seed, period=256):
    table = np.random.default_rng(seed).random((period, period)).astype(np.float32)
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = table[yi % period, xi % period], table[yi % period, (xi + 1) % period]
    c, d = table[(yi + 1) % period, xi % period], table[(yi + 1) % period, (xi + 1) % period]
    return (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy


def fbm(x, y, seed, octaves=4, period=None):
    total, weight = 0, 0
    for k in range(octaves):
        f = 2 ** k
        total = total + noise(x * f, y * f, seed + k, (period * f) if period else 256) / f
        weight += 1 / f
    return total / weight


def cells(x, y, seed, period=256):
    """Distance to the nearest and second nearest point, and a random number for each cell."""
    rng = np.random.default_rng(seed)
    px, py, tag = (rng.random((period, period)).astype(np.float32) for _ in range(3))
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    f1, f2, who = np.full(x.shape, 9.0), np.full(x.shape, 9.0), np.zeros(x.shape)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx, cy = (xi + dx) % period, (yi + dy) % period
            d = np.hypot(xi + dx + px[cy, cx] - x, yi + dy + py[cy, cx] - y)
            near = d < f1
            f2 = np.where(near, f1, np.minimum(f2, d))
            who = np.where(near, tag[cy, cx], who)
            f1 = np.where(near, d, f1)
    return f1, f2, who


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * np.asarray(t)[..., None]


def ramp(t, *stops):
    """Colour along (place, colour) stops."""
    at = [s[0] for s in stops]
    cols = np.array([rgb(s[1]) for s in stops])
    return np.stack([np.interp(t, at, cols[:, k]) for k in range(3)], -1).astype(np.float32)


def blur(a, sigma):
    pad = int(sigma * 3) + 1
    b = np.pad(a, pad, mode="edge")
    fy, fx = np.fft.fftfreq(b.shape[0])[:, None], np.fft.rfftfreq(b.shape[1])[None]
    k = np.exp(-2 * (np.pi * sigma) ** 2 * (fx * fx + fy * fy))
    return np.fft.irfft2(np.fft.rfft2(b) * k, b.shape)[pad:-pad, pad:-pad].astype(np.float32)


def finish(col, height, rough=0.85, metal=0.0, wash=0.5, brush=0.35, bump=1.0):
    """height is in texels. Returns colour, normal and (occlusion, roughness, metal)."""
    fine, wide = height - blur(height, 2.5), height - blur(height, 9)
    hollow = np.clip(-(fine * 0.5 + wide * 0.35), 0, 1)
    edge = np.clip(fine * 0.55 + wide * 0.2, 0, 1)
    out = col * (1 - wash * hollow)[..., None] ** np.array([0.85, 1.0, 1.05])  # the wash is warm brown
    out = out + (np.minimum(col * 1.35 + 0.16, 1) - out) * (brush * edge)[..., None]
    gy, gx = np.gradient(height)
    n = np.stack([-gx * bump, gy * bump, np.ones_like(gx)], -1)  # rows run down, green points up
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    orm = np.stack([1 - 0.55 * hollow, np.broadcast_to(rough, height.shape) - 0.08 * edge,
                    np.broadcast_to(metal, height.shape)], -1)
    return np.clip(out, 0, 1), n * 0.5 + 0.5, np.clip(orm, 0.03, 1) * np.array([1, 1, 1]) if np.any(metal) else np.clip(orm, 0, 1)


# ---- the ground of each tile: x to the right, z towards the player ----
AP = 0.97 * np.sqrt(3) / 2


def side(x, z):
    """Distance to the nearest side of the tile, inwards."""
    x, z = np.abs(x), np.abs(z)
    return AP - np.maximum(x, x * 0.5 + z * np.sqrt(3) / 2)


def corner(x, z):
    """Distance to the nearest corner of the board's hexagon."""
    a = np.arange(6) * np.pi / 3 + np.pi / 2
    return np.min([np.hypot(x - np.cos(t), z - np.sin(t)) for t in a], axis=0)


def work(x, z):
    """1 where a tile may have details, 0 on the places kept for number, houses and roads."""
    return step(0.31, 0.36, np.hypot(x, z)) * step(0.13, 0.17, side(x, z)) * step(0.24, 0.28, corner(x, z))


ROW = 0.092


def furrow(x, z, v):
    """Counts the rows of a field. They bend like a real one, ploughed around the hill."""
    s = 1 if v == "a" else -1
    return (z * 0.94 + s * x * 0.30 + 0.20 * (x + s * 0.25) ** 2) / ROW


def strokes(x, z, seed, turn=-24, width=0.045, long=5.0):
    """Marks of a broad brush that follow a slow bend, as a hand does."""
    bend, a = (fbm(x * 1.3 + 9, z * 1.3 + 9, seed, 2) - 0.5) * 0.55, np.radians(turn)
    u, v = x * np.cos(a) + z * np.sin(a) + bend, -x * np.sin(a) + z * np.cos(a) + bend * 0.8
    return (noise(u / (width * long) + 50, v / width + 50, seed + 1) * 0.65
            + noise(u / (width * long * 0.6) + 90, v / (width * 0.45) + 90, seed + 2) * 0.35)


def calm(x, z, seed, tones, verge, worn=0.55, turn=-24):
    """What every tile of the game has, with the measures of G3's grounds: broad strokes, a trodden way
    from the west side past the robber's place to an open middle, and a worn verge where roads lie.
    Returns the colour, the height and the masks: brush, grain, open, border."""
    wave = (fbm(x * 5 + 9, z * 5 + 9, seed) - 0.5) * 0.13
    grain, brush = fbm(x * 38 + 60, z * 38 + 60, seed + 30, 3), strokes(x, z, seed + 10, turn)
    border = 1 - step(0.02, 0.15, side(x, z) + wave * 0.6)
    middle = 1 - step(0.29, 0.37, np.hypot(x, z) + wave)
    way = (1 - step(0.045, 0.085, np.abs(z + 0.018 * np.sin(x * 11)) + wave * 0.35)) * step(0.05, -0.05, x)
    tone = fbm(x * 1.9 + 9, z * 1.9 + 9, seed + 20, 3) * 0.62 + brush * 0.38
    col = ramp(tone, (0.30, tones[0]), (0.51, tones[1]), (0.74, tones[2]))
    return mix(col, rgb(verge), border * worn), brush * 2, (brush, grain, np.maximum(middle, way), border)


def ground_fields(x, z, v, seed):
    turn = 17 if v == "a" else -17  # the brush follows the plough
    col, height, (brush, grain, trod, border) = calm(x, z, seed, ("#8f5f27", "#b98337", "#d8a84e"), "#a3943f", 0.8, turn)
    c = furrow(x, z, v) + (brush - 0.5) * 0.3
    ridge = (0.5 + 0.5 * np.cos(c * 2 * np.pi)) * (1 - border)
    col = mix(col, rgb("#8f5f28"), 0.38 * (1 - ridge) * (1 - border) * (1 - trod))
    # stubble: short bright straws along the rows
    f1, _, tag = cells(c * 2.2, (x * 0.95 - z * (0.3 if v == "a" else -0.3)) * 9, seed + 3)
    straw = step(0.40, 0.18, f1) * (tag > 0.45) * (1 - border) * (1 - 0.6 * trod)
    col = mix(col, ramp(brush, (0.3, "#d6a052"), (0.7, "#efcd86")), trod * 0.8)
    col = mix(col, rgb("#fbe29a"), 0.55 * straw)
    return finish(col, height + ridge * 1.6 * (1 - trod) + straw * 1.4 + grain * trod * 1.5, 0.88, wash=0.4, brush=0.3)


def ground_mountains(x, z, v, seed):
    col, height, (brush, grain, trod, border) = calm(x, z, seed, ("#56627b", "#68758f", "#7d8aa3"), "#959cab", 0.6)
    # a few long cracks in the rock, only where nobody walks
    wob, wob2 = fbm(x * 4 + 7, z * 4 + 3, seed, 3) - 0.5, fbm(x * 4 + 31, z * 4 + 13, seed + 4, 3) - 0.5
    f1, f2, tag = cells(x * 2.9 + wob * 1.5 + 20, z * 2.9 + wob2 * 1.5 + 20, seed)
    crack = (1 - step(0.0, 0.05, f2 - f1)) * (1 - trod) * (1 - border) * step(0.40, 0.58, fbm(x * 3 + 60, z * 3 + 9, seed + 15, 2))
    col = mix(col, rgb("#46506a"), 0.35 * crack)
    col = mix(col, ramp(brush, (0.3, "#8891a4"), (0.7, "#a0a7b6")), trod * 0.8)
    # snow that the wind left behind the peaks and in the hollows
    snow = step(0.66, 0.74, fbm(x * 2.6 + 5, z * 2.6 + 8, seed + 11, 3) + 0.24 * step(0.1, -0.75, z) - 0.08) * (1 - trod)
    col = mix(col, ramp(brush, (0.3, "#d3e0ef"), (0.6, "#f6fafe")), snow * 0.95)
    return finish(col, height * 0.4 - crack * 1.5 + grain * trod * 2 + snow * 1.5, 0.82 - 0.2 * snow, wash=0.45, brush=0.35)


def ground_desert(x, z, v, seed):
    col, height, (brush, grain, trod, border) = calm(x, z, seed, ("#c98f69", "#e2b48b", "#f3d4ad"), "#ecc9a0", 0.5, 14 if v == "a" else -14)
    # wind ripples lie in a few patches, the rest is smooth sand
    s = 1 if v == "a" else -1
    p = (z * 0.9 + s * x * 0.42) * 11 + fbm(x * 2.2 + 11, z * 2.2 + 5, 71, 2) * 4
    t = p - np.floor(p)
    wave = np.where(t < 0.68, t / 0.68, (1 - t) / 0.32)  # slow to climb, quick to fall: wind from one side
    patch = step(0.50, 0.64, fbm(x * 2.3 + 40, z * 2.3 + 2, seed + 8, 2)) * (1 - trod) * (1 - border)
    col = mix(col, ramp(wave, (0.1, "#d09a78"), (0.9, "#fbe6c8")), 0.45 * patch)
    col = mix(col, ramp(brush, (0.3, "#e6bd94"), (0.7, "#f5dab6")), trod * 0.7)
    return finish(col, height + wave * 1.8 * patch + grain * 0.6, 0.93, wash=0.3, brush=0.25)


GROUND = {"fields": ground_fields, "mountains": ground_mountains, "desert": ground_desert}


# ---- the parts that stand on the tiles ----
def grain_wood(s, t, w, h, seed, dark, mid, light, frame=True):
    x, y = s * w, t * h
    lines = fbm(x / 60, y / 5 + 2.5 * noise(x / 70, y / 40, seed + 5), seed, 3)
    col = ramp(lines, (0.25, dark), (0.5, mid), (0.78, light))
    height = lines * 5
    if frame:  # every face shows its own worn edge
        e = np.minimum(np.minimum(x, w - x) * 0.8, np.minimum(y, h - y))
        height = height + 3 * step(0, 6, e)
        col = mix(col, rgb(light) * 1.12, 0.6 * step(9, 4, e))
    return col, height


def paint_part(name, s, t, w, h):
    x, y = s * w, t * h
    if name == "crag":
        a = s * 8
        tilt = t * 9 + 1.1 * np.sin(s * 2 * np.pi * 2) + 2.2 * fbm(a, t * 4, 21, 3, 8)
        strata = noise(np.zeros_like(tilt), tilt * 2.4, 22)
        f1, f2, tag = cells(s * 14, t * 7 + strata, 23, 14)
        crack = 1 - (1 - step(0, 0.07, f2 - f1)) * step(0.35, 0.7, noise(s * 9, t * 9, 29, 9))
        n = fbm(s * 32, t * 26, 25, 4, 32)
        col = ramp(np.clip(0.45 * strata + 0.35 * tag + 0.4 * n - 0.1, 0, 1), (0.1, "#3a455d"), (0.45, "#5a6886"), (0.8, "#8c99b5"))
        col = mix(col, rgb("#7f7a80"), 0.25 * step(0.62, 0.8, strata))
        col = mix(col, rgb("#39415a"), 0.6 * (1 - crack))
        col = mix(col, rgb("#59664f"), 0.55 * step(0.24, 0.02, t + (n - 0.5) * 0.5))
        height = crack * 3 + strata * 5 + n * 5 + tag * 2
        line = 0.50 + 0.26 * (noise(s * 14, np.zeros_like(s), 27, 14) - 0.5) + 0.12 * (noise(s * 40, np.zeros_like(s), 28, 40) - 0.5)
        snow = step(-0.012, 0.012, t - line)
        ledge = step(0.60, 0.70, strata + 0.25 * n) * step(0.34, 0.5, t) * (1 - snow)
        white = ramp(n, (0.2, "#dcebfb"), (0.45, "#f4f9ff"), (0.65, "#ffffff"))
        col = mix(col, white, np.maximum(snow, ledge * 0.85))
        height = height * (1 - 0.92 * snow) + 9 * snow + 3 * ledge
        return finish(col, height, 0.8 - 0.25 * snow, wash=0.62 * (1 - 0.85 * snow), brush=0.5)
    if name == "wheat":  # T 0 at the ground, 0.5 at the crest, then down the other side
        up = 1 - np.abs(t * 2 - 1)
        stalk = fbm(x / 7, y / 90, 31, 2)
        k = x / 15
        lane = np.floor(k)
        off = (lane * 0.618) % 1
        row = up * 5 + off + np.abs(k - lane - 0.5) * 1.3
        grain = np.abs(row - np.floor(row) - 0.5) * 2
        ears = step(0.34, 0.50, up + (off - 0.5) * 0.22)
        col = ramp(stalk, (0.2, "#8a4d0c"), (0.5, "#c07818"), (0.8, "#e39f30"))
        col = col * (0.55 + 0.45 * step(0, 0.4, up))[..., None]
        gold = ramp(np.clip(1 - grain * 0.8 + (off - 0.5) * 0.35, 0, 1), (0.1, "#b0650a"), (0.45, "#ec9812"), (0.95, "#ffca44"))
        col = mix(col, gold, ears)
        height = (1 - ears) * stalk * 6 + ears * (5 + 5 * (1 - grain) - 9 * np.abs(k - lane - 0.5) ** 2)
        return finish(col, height, 0.55, wash=0.5, brush=0.4)
    if name == "ear":
        k = s * 4
        row = t * 7 + np.abs(k - np.floor(k) - 0.5) * 1.6
        grain = np.abs(row - np.floor(row) - 0.5) * 2
        col = ramp(1 - grain, (0.1, "#c4780e"), (0.5, "#f6aa1a"), (0.95, "#ffd75c"))
        col = mix(col, rgb("#ffe06a"), 0.6 * step(0.35, 0.95, t))  # the tips catch the light
        return finish(col, (1 - grain) * 6, 0.55, wash=0.5, brush=0.5)
    if name == "straw":
        n = fbm(x / 4.5 + 2 * noise(x / 40, y / 40, 41), y / 70, 42, 3)
        band = noise(x / 30, y / 26, 44)
        col = ramp(np.clip(n * 0.8 + band * 0.3, 0, 1), (0.25, "#a06c22"), (0.5, "#dba63e"), (0.8, "#f8d982"))
        return finish(col, n * 12, 0.8, wash=0.65, brush=0.5)
    if name in ("wall", "sandstone"):
        rows = 6 if name == "wall" else 1
        a, b = (("#bdb39c", "#f3ead2") if name == "wall" else ("#a8674a", "#dba27a"))
        n = fbm(x / 14, y / 14, 51 + rows, 4)
        if rows > 1:
            r = np.floor(t * rows)
            c = s * 9 + (r % 2) * 0.5 + 0.12 * (n - 0.5)
            tag = np.random.default_rng(5).random((rows + 1, 12))[r.astype(int), np.floor(c).astype(int) % 9]
            e = np.minimum(np.minimum(c % 1, 1 - c % 1) * w / 9, np.minimum(t * rows % 1, 1 - t * rows % 1) * h / rows)
        else:
            tag, e = 0.5 * np.ones_like(s), np.minimum(np.minimum(x, w - x), np.minimum(y, h - y)) + (n - 0.5) * 10
        col = ramp(np.clip(tag * 0.6 + n * 0.7 - 0.15, 0, 1), (0.1, a), (0.9, b))
        joint = step(1, 6 if rows > 1 else 12, e)
        col = mix(rgb("#b5a88b") if rows > 1 else rgb("#fbe3bd"), col, joint if rows > 1 else 0.5 + 0.5 * joint)
        chips = step(0.66, 0.72, fbm(x / 22, y / 22, 58, 3))
        return finish(col, joint * 6 + n * 7 - chips * 5, 0.9, wash=0.6, brush=0.5)
    if name in ("plank", "plank_dark", "timber"):
        shades = {"plank": ("#8a5528", "#b67a3e", "#dba865"), "plank_dark": ("#4c3322", "#745036", "#a57c55"),
                  "timber": ("#5b3517", "#8c5726", "#c08a4a")}[name]
        return finish(*grain_wood(s, t, w, h, len(name), *shades), 0.75, wash=0.6, brush=0.5)
    if name == "deadwood":
        col, height = grain_wood(s, t, w, h, 61, "#4a3830", "#7a6455", "#b39e88", False)
        return finish(col, height * 1.6, 0.85, wash=0.7, brush=0.5)
    if name == "bone":
        n = fbm(x / 30, y / 12, 63, 3)
        return finish(ramp(n, (0.2, "#e8dabb"), (0.5, "#fbf4e2"), (0.8, "#ffffff")), n * 4, 0.55, wash=0.6)
    if name == "sail":
        lat = np.abs((s * 5) % 1 - 0.5) * w / 5
        weave = fbm(x / 9, y / 9, 65, 3)
        col = ramp(weave, (0.2, "#efe2c0"), (0.8, "#fffbee"))
        e = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y))
        bar = np.maximum(step(4, 2.5, lat), step(7, 5, e))
        return finish(mix(col, rgb("#a9733c"), bar), bar * 3 + weave * 2, 0.85, wash=0.15)
    if name == "wheel":
        r, a = np.hypot(s - 0.5, t - 0.5) * 2, np.arctan2(t - 0.5, s - 0.5)
        spoke = step(0.10, 0.07, np.abs(((a / np.pi * 4) % 1) - 0.5) * r * 0.9)
        wood = np.maximum(np.maximum(step(0.70, 0.74, r), step(0.27, 0.22, r)), spoke)
        n = fbm(x / 10, y / 10, 66, 3)
        col = mix(rgb("#2a1c12"), ramp(n, (0.2, "#7a4a22"), (0.8, "#c48d4e")), wood)
        col = mix(col, rgb("#5a5f68"), step(0.88, 0.91, r))
        return finish(col, wood * 7 + n * 2, 0.75, wash=0.5)
    if name == "tunic":
        n = fbm(x / 8, y / 24, 67, 3)
        col = ramp(n, (0.2, "#28466f"), (0.5, "#3c69a0"), (0.8, "#6d97c4"))
        patch = (np.abs(s - 0.35) < 0.12) & (np.abs(t - 0.45) < 0.13)
        return finish(np.where(patch[..., None], ramp(n, (0.2, "#9c3327"), (0.8, "#d9694a")), col), n * 7 + patch * 4, 0.95)
    if name == "ore":
        f1, f2, tag = cells(s * 4, t * 4, 68, 4)
        n = fbm(x / 12, y / 12, 69, 4)
        vein = step(0.40, 0.48, noise(x / 24, y / 24, 70))
        col = mix(ramp(tag * 0.6 + n * 0.4, (0.1, "#454c60"), (0.9, "#8b95ad")), ramp(n, (0.3, "#ffb43c"), (0.65, "#ffe89a")), vein)
        return finish(col, step(0, 0.15, f2 - f1) * 5 + n * 6, 0.75 - 0.40 * vein, 0.45 * vein, brush=0.5)
    if name in ("pine", "leaf", "grass"):
        n = fbm(x / 6, y / 16, 73, 3)
        shades = {"pine": ("#1d3d36", "#2f5f4d", "#6d9a72"), "leaf": ("#5d6420", "#87902f", "#b9bb55"),
                  "grass": ("#6d6a25", "#938c36", "#c9bb58")}[name]
        col = ramp(n + 0.12 * (0.5 - t), (0.2, shades[0]), (0.5, shades[1]), (0.8, shades[2]))
        if name == "pine":  # snow rests on the tips at the lower edge of each tier
            col = mix(col, rgb("#eaf2fa"), step(0.30, 0.10, t + 0.35 * noise(x / 13, y / 13, 75)) * 0.85)
        return finish(col, n * 10, 0.85, wash=0.65, brush=0.5)
    if name == "boulder":
        f1, f2, tag = cells(s * 5, t * 4, 76, 20)
        n = fbm(x / 20, y / 20, 77, 4)
        col = ramp(np.clip(n * 0.8 + tag * 0.3, 0, 1), (0.2, "#5a6377"), (0.5, "#838da1"), (0.85, "#b4bac6"))
        return finish(col, step(0, 0.08, f2 - f1) * 4 + n * 9, 0.85, wash=0.6, brush=0.5)
    if name == "shingle":
        r = np.floor(t * 6)
        c = s * 12 + (r % 2) * 0.5
        low = 1 - (t * 6) % 1
        tag = np.random.default_rng(7).random((7, 14))[r.astype(int), np.floor(c).astype(int) % 12]
        n = fbm(x / 8, y / 20, 78, 3)
        col = ramp(np.clip(tag * 0.6 + n * 0.5, 0, 1), (0.1, "#6b2f22"), (0.5, "#9c4a30"), (0.9, "#cd7a4e"))
        return finish(col, low * 7 + step(0, 0.1, np.minimum(c % 1, 1 - c % 1)) * 4, 0.8, wash=0.65, brush=0.5)
    if name.startswith("rim_"):
        n = fbm(x / 26, y / 7, 81, 4)
        c = {"rim_fields": ("#5a3a1c", "#805427", "#ab7a3e"), "rim_mountains": ("#3b3a40", "#5f626c", "#99a1b1"),
             "rim_desert": ("#a06d4c", "#c8946a", "#e8be92")}[name]
        lip = step(0.80, 0.92, t + (n - 0.5) * 0.3)
        col = mix(ramp(n, (0.25, c[0]), (0.5, c[1]), (0.8, c[2])), rgb(c[2]), 0.6 * lip) * (0.7 + 0.3 * step(0, 0.5, t))[..., None]
        return finish(col, n * 9 + lip * 3, 0.9, wash=0.6, brush=0.45)
    flat = {"poppy": ("#a81d12", "#ee4a2a", 0.6, 0), "iron": ("#3a3e47", "#7b828e", 0.45, 0.8), "dark": ("#0c0a0c", "#1c1718", 1, 0),
            "rope": ("#8f2a20", "#c94a34", 0.9, 0), "hide": ("#1a1a20", "#3b3c48", 0.7, 0), "glow": ("#f29a2e", "#ffe08a", 0.6, 0),
            "snow": ("#cfdeef", "#ffffff", 0.55, 0), "sand": ("#dcae82", "#f3d5a9", 0.93, 0), "cloth": ("#c9b48a", "#f1e2bd", 0.9, 0)}[name]
    n = fbm(x / 11, y / 11, 83, 3)
    return finish(ramp(n, (0.2, flat[0]), (0.8, flat[1])), n * 4, flat[2], flat[3])


def atlas():
    """Colour, normal and occlusion-roughness-metal, rows from the top."""
    col, nor, orm = (np.zeros((SIZE, SIZE, 3), np.float32) for _ in range(3))
    nor[:] = (0.5, 0.5, 1)

    def put(x, y, w, h, layers):
        for sheet, layer in zip((col, nor, orm), layers):
            sheet[y:y + h, x:x + w] = layer
    jobs = []
    w, h = CELL
    gx, gz = np.meshgrid((np.arange(w) + 0.5 - w / 2) / PER_UNIT, (np.arange(h) + 0.5 - h / 2) / PER_UNIT)
    for k, (name, (x, y)) in enumerate(TOPS.items()):
        kind, v = name.split("_")
        jobs.append((name, x, y, w, h, lambda kind=kind, v=v, k=k: GROUND[kind](gx, gz, v, 100 + 20 * k)))
    for name, (x, y, w, h) in RECTS.items():
        s, t = np.meshgrid((np.arange(w) + 0.5) / w, 1 - (np.arange(h) + 0.5) / h)
        jobs.append((name, x, y, w, h, lambda name=name, s=s, t=t, w=w, h=h: paint_part(name, s, t, w, h)))
    with ThreadPoolExecutor(2) as pool:  # numpy works outside Python's lock, and a light slot has two threads
        list(pool.map(lambda j: put(*j[1:5], j[5]()), jobs))
    return col, nor, orm
