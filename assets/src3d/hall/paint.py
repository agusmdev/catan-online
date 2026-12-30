"""The atlas of the hall: base colour, height (which gives the normals), roughness, metal, occlusion.

Everything is painted with numpy from a fixed seed, on top of two CC0 pictures (assets/LICENSES.md).
Rows count from the top. Light is never painted in, only soft occlusion and dirt.
"""
import math
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).parent
SIZE = 2048
RNG = np.random.default_rng(1207)

LENGTH = 18.7  # units of wood along the full width of the atlas, where it repeats
PX = SIZE / LENGTH  # pixels for one unit on the wood
PLANK = 195  # rows of one plank strip
# name: (left, top, width, height) in the atlas
RECTS = {
    **{f"plank{i}": (0, i * PLANK, SIZE, PLANK) for i in range(5)},
    "end": (0, 5 * PLANK, SIZE, PLANK),
    "cloth": (0, 1170, 1210, 385),
    "stave": (1210, 1170, 480, 385),
    "leather": (1690, 1170, 358, 385),
    "mould": (0, 1555, SIZE, 110),
    "map": (0, 1665, 700, 383),
    "wax": (700, 1665, 200, 383),
    "iron": (900, 1665, 200, 383),
    "coin_gold": (1100, 1665, 190, 191),
    "coin_silver": (1100, 1856, 190, 192),
    "walnut": (1290, 1665, 256, 256),
    "hazel": (1290, 1921, 256, 127),
    "bowl": (1546, 1665, 502, 383),
}


# ------------------------------------------------------------------ tools


def srgb(text):
    return np.array([int(text[i : i + 2], 16) / 255 for i in (1, 3, 5)], "f")


def load(name):
    image = bpy.data.images.load(str(HERE / "cc0" / name))
    w, h = image.size
    px = np.empty(w * h * 4, "f")
    image.pixels.foreach_get(px)
    bpy.data.images.remove(image)
    return px.reshape(h, w, 4)[::-1, :, :3].copy()


def resize(a, h, w):
    y = np.clip((np.arange(h) + 0.5) * a.shape[0] / h - 0.5, 0, a.shape[0] - 1.001)
    x = np.clip((np.arange(w) + 0.5) * a.shape[1] / w - 0.5, 0, a.shape[1] - 1.001)
    y0, x0 = y.astype(int), x.astype(int)
    fy, fx = (y - y0)[:, None, None], (x - x0)[None, :, None]
    b = a if a.ndim == 3 else a[..., None]
    top = b[y0][:, x0] * (1 - fx) + b[y0][:, x0 + 1] * fx
    low = b[y0 + 1][:, x0] * (1 - fx) + b[y0 + 1][:, x0 + 1] * fx
    out = top * (1 - fy) + low * fy
    return out if a.ndim == 3 else out[..., 0]


def blur(a, sy, sx=None):
    """Gaussian blur that wraps at the borders."""
    sx = sy if sx is None else sx
    fy = np.fft.fftfreq(a.shape[0])[:, None]
    fx = np.fft.rfftfreq(a.shape[1])[None, :]
    k = np.exp(-2 * math.pi**2 * ((fy * sy) ** 2 + (fx * sx) ** 2))
    if a.ndim == 3:
        return np.stack([blur(a[..., i], sy, sx) for i in range(a.shape[2])], 2)
    return np.fft.irfft2(np.fft.rfft2(a) * k, a.shape).astype("f")


def noise(h, w, sy, sx=None):
    """Smooth noise that wraps, mean 0 and deviation 1."""
    n = blur(RNG.standard_normal((h, w)).astype("f"), sy, sx)
    return (n - n.mean()) / (n.std() + 1e-9)


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = t[..., None] if np.ndim(t) == 2 and np.ndim(a) == 3 else t
    return a * (1 - t) + b * t


class Patch:
    """One part of the atlas while it is painted. `scale` is pixels for one unit."""

    def __init__(self, h, w, scale, colour="#808080", rough=0.7, metal=0.0):
        self.h, self.w, self.scale = h, w, scale
        self.base = np.ones((h, w, 3), "f") * srgb(colour)
        self.height = np.zeros((h, w), "f")
        self.rough = np.full((h, w), rough, "f")
        self.metal = np.full((h, w), metal, "f")
        self.ao = np.ones((h, w), "f")
        self.y, self.x = np.mgrid[0:h, 0:w].astype("f")

    def tint(self, colour, mask):
        self.base = mix(self.base, np.ones_like(self.base) * srgb(colour), mask)

    def line(self, x0, y0, x1, y1):
        """Distance in pixels to a segment."""
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((self.x - x0) * dx + (self.y - y0) * dy) / (dx * dx + dy * dy + 1e-6), 0, 1)
        return np.hypot(self.x - x0 - t * dx, self.y - y0 - t * dy)

    def cut(self, x0, y0, x1, y1, width, depth):
        """A knife mark: a thin groove with a pale lip."""
        d = self.line(x0, y0, x1, y1)
        groove = np.exp(-((d / width) ** 2))
        self.height -= depth * groove
        self.base *= 1 - 0.45 * groove[..., None]
        lip = np.exp(-(((d - 2.2 * width) / width) ** 2))
        self.base *= 1 + 0.12 * lip[..., None]
        self.rough = np.clip(self.rough + 0.15 * groove, 0, 1)

    def normal(self, wrap_x=False):
        pad = "wrap" if wrap_x else "edge"
        h = np.pad(self.height, ((0, 0), (1, 1)), pad)
        dx = (h[:, 2:] - h[:, :-2]) * 0.5 * self.scale
        h = np.pad(self.height, ((1, 1), (0, 0)), "edge")
        dy = (h[2:] - h[:-2]) * 0.5 * self.scale  # down in the picture
        n = np.stack([-dx, dy, np.ones_like(dx)], 2)
        return n / np.linalg.norm(n, axis=2, keepdims=True)


# ------------------------------------------------------------------- wood

OAK = None
SEAMS = [(480, 628), (635, 790), (1131, 1289), (1576, 1725), (1732, 1907), (957, 1124)]


def oak(i, h, w):
    global OAK
    if OAK is None:
        OAK = load("oak_wood_planks_diff_2k.jpg")
    a, b = SEAMS[i]
    return resize(OAK[a:b], h, w)


def stained(raw, dark="#322015", mid="#553722", light="#7c5735", contrast=1.15):
    """Old oiled oak: the grain of the photograph with a deep, painted range of browns."""
    l = raw.mean(2)
    l = l - blur(l, 90) * 0.75
    l = (l - l.mean()) / l.std() * 0.5 * contrast
    c = mix(np.ones_like(raw) * srgb(mid), np.ones_like(raw) * srgb(light), step(l, 0.1, 1.7))
    c = mix(c, np.ones_like(raw) * srgb(dark), step(-l, 0.0, 2.0))
    return c, l


def plank(i, name):
    h, w = PLANK, SIZE
    p = Patch(h, w, PX, rough=0.5)
    p.base, grain = stained(oak(i, h, w))
    pores = grain - blur(grain, 2.0)
    p.height = 0.0016 * np.clip(grain, -2.5, 1.5) + 0.0022 * pores
    p.height += 0.006 * noise(h, w, 14, 90)  # the plane never cut it flat
    wax = step(noise(h, w, 26, 80) + 0.4 * noise(h, w, 7, 20), 0.0, 1.6)
    p.rough = 0.66 - 0.15 * wax - 0.05 * np.clip(grain, -1, 1)
    p.base *= (1 + 0.07 * noise(h, w, 30, 200) + 0.05 * wax)[..., None]
    # Dirt lies along the joints
    edge = np.minimum(p.y, h - 1 - p.y) / PX
    dirt = np.exp(-edge / 0.16) * (1 + 0.35 * noise(h, w, 8, 40))
    p.base *= (1 - 0.5 * np.clip(dirt, 0, 1))[..., None]
    p.ao = 1 - 0.55 * np.exp(-edge / 0.07)
    p.height -= 0.03 * np.exp(-edge / 0.05)
    p.rough += 0.25 * np.exp(-edge / 0.1)
    # A drying crack and a few cuts, never at the same place on two planks
    for _ in range(7):
        x, y = RNG.uniform(60, w - 260), RNG.uniform(28, h - 28)
        turn, long = RNG.normal(0, 0.5), RNG.uniform(25, 130)
        p.cut(x, y, x + long, y + long * turn * 0.5, RNG.uniform(0.6, 1.0), RNG.uniform(0.005, 0.012))
    if i in (1, 3):
        x, y = 1300 - 500 * (i == 3), h * 0.5
        for k in range(9):  # where the bread is cut
            a = RNG.normal(0.9, 0.12)
            ox, oy, r = RNG.normal(0, 40), RNG.normal(0, 14), RNG.uniform(20, 46)
            p.cut(x + ox - r * math.cos(a), y + oy - r * math.sin(a), x + ox + r * math.cos(a),
                  y + oy + r * math.sin(a), 0.8, 0.010)
    if i in (0, 2, 4):  # rings that wet tankards left
        for x, y, r in ((420 + 370 * i, 96, 78), (505 + 370 * i, 104, 78))[: 1 + (i == 2)]:
            d = np.hypot(p.x - x, p.y - y) - r - 1.5 * noise(h, w, 20)
            ring = np.exp(-((d / 3.2) ** 2)) * np.clip(0.65 + 0.5 * noise(h, w, 18), 0, 1)
            p.base *= (1 - 0.42 * ring)[..., None]
            p.base *= (1 - 0.07 * (d < 0))[..., None]
    if i == 3:  # a long drying crack
        yy = h * 0.66 + 5 * np.cumsum(RNG.standard_normal(w)) / 40
        taper = step(p.x, 900, 1000) * (1 - step(p.x, 1350, 1560))
        d = np.abs(p.y - yy[None, :])
        c = np.exp(-((d / 1.5) ** 2)) * taper
        p.height -= 0.03 * c
        p.base *= (1 - 0.8 * c)[..., None]
        p.ao *= 1 - 0.5 * c
    if name == "end":
        ends(p)
    return p


def ends(p):
    """The boards across both ends: a chip-carved band between two grooves, and oak pegs."""
    scale = 73.0  # drawn for boards of 2.67 units, then made smaller with the grain
    y = p.y / scale  # 0 at the outer edge
    for at in (0.42, 1.32):
        d = np.abs(y - at)
        p.height -= 0.035 * np.exp(-((d / 0.03) ** 2))
        p.ao *= 1 - 0.5 * np.exp(-((d / 0.045) ** 2))
        p.base *= (1 - 0.45 * np.exp(-((d / 0.035) ** 2)))[..., None]
    # Rosettes of six petals in circles, as on Castilian chests
    count = 32
    cell = SIZE / count / scale
    u = (p.x / scale) % cell - cell / 2
    v = y - 0.87
    r = np.hypot(u, v)
    carve = np.zeros_like(r)
    R = 0.36
    for k in range(6):
        a = k * math.pi / 3 + math.pi / 6
        # a petal is where two circles overlap
        cx, cy = R * math.cos(a + math.pi / 3), R * math.sin(a + math.pi / 3)
        dx, dy = R * math.cos(a - math.pi / 3), R * math.sin(a - math.pi / 3)
        lens = np.minimum(R - np.hypot(u - cx, v - cy), R - np.hypot(u - dx, v - dy))
        carve = np.maximum(carve, np.clip(lens / 0.048, 0, 1.2))
    carve *= r < R
    ring = np.exp(-(((r - R - 0.02) / 0.02) ** 2))
    corner = np.clip((r - R - 0.09) / 0.1, 0, 1) * (np.abs(v) < 0.38)
    deep = 0.055 * carve + 0.03 * ring + 0.045 * corner
    p.height -= deep
    p.base *= (1 - 0.45 * np.clip(deep / 0.055, 0, 1) ** 1.5)[..., None]
    p.ao *= 1 - 0.45 * np.clip(deep / 0.055, 0, 1)
    p.rough += 0.12 * np.clip(deep / 0.055, 0, 1)
    for k in range(16):
        x = (k + 0.5) * SIZE / 16
        d = np.hypot(p.x - x, p.y - 2.1 * scale) / scale
        p.height += 0.03 * (1 - step(d, 0.07, 0.11))
        gap = np.exp(-(((d - 0.115) / 0.018) ** 2))
        p.base *= (1 - 0.6 * gap)[..., None]
        p.base *= (1 + 0.25 * (d < 0.1))[..., None]
        p.ao *= 1 - 0.5 * gap


def mould():
    """The edge of the table: a rope carved between two beads."""
    _, _, w, h = RECTS["mould"]
    p = Patch(h, w, PX, rough=0.5)
    p.base, grain = stained(oak(5, h, w))
    p.height = 0.003 * grain
    v = p.y / h
    n = 60
    twist = ((p.x / w * n + (v - 0.4) * 1.1) % 1) - 0.5
    rope = np.sqrt(np.clip(1 - (twist * 2) ** 2, 0, 1)) * np.sqrt(np.clip(1 - ((v - 0.4) / 0.2) ** 2, 0, 1))
    inside = np.abs(v - 0.4) < 0.2
    p.height += 0.15 * rope - 0.08 * inside
    cavity = np.clip(1 - rope, 0, 1) * inside
    p.base *= (1 - 0.6 * cavity)[..., None]
    p.base *= (1 + 0.22 * np.clip(rope - 0.6, 0, 1))[..., None]
    p.ao *= 1 - 0.55 * cavity
    for at in (0.14, 0.66, 0.74):
        d = np.abs(v - at)
        g = np.exp(-((d / 0.018) ** 2))
        p.height -= 0.03 * g
        p.ao *= 1 - 0.5 * g
        p.base *= (1 - 0.5 * g)[..., None]
    p.base *= (1 - 0.35 * step(v, 0.75, 1))[..., None]
    return p


# ------------------------------------------------------------------ cloth


def cloth():
    """A quarter of the runner: x from the middle to its end, y from its middle line to the hem."""
    _, _, w, h = RECTS["cloth"]
    s = 110.0
    p = Patch(h, w, s, "#3a1517", rough=0.95)
    X, Y = p.x / s, p.y / s  # units, 11 long and 3.5 wide
    long, wide = w / s, h / s
    side, tip = wide - Y, long - X
    shade = noise(h, w, 40)
    p.base *= (1 + 0.05 * shade)[..., None]
    # Field: a net of lozenges, tone on tone, each with a small flower
    a, b = (X * 1.1 + Y * 1.1) % 1 - 0.5, (X * 1.1 - Y * 1.1) % 1 - 0.5
    net = np.exp(-((np.minimum(0.5 - np.abs(a), 0.5 - np.abs(b)) / 0.035) ** 2))
    r = np.hypot(a, b)
    t = np.arctan2(a, b)
    flower = 1 - step(r, 0.10 + 0.085 * np.abs(np.cos(2 * t)), 0.13 + 0.085 * np.abs(np.cos(2 * t)))
    inner = np.minimum(side, tip) > 0.98
    p.tint("#521f1e", 0.7 * net * inner)
    p.tint("#7a5229", 0.45 * flower * inner)
    gold = flower * inner * 0.5

    def band(along, d, mask):
        """The braid of the house, between two cords, `d` units from the hem."""
        nonlocal gold
        dark = (d > 0.2) & (d < 0.86) & mask
        p.tint("#191a26", 0.92 * dark)
        for at in (0.2, 0.86):
            c = np.exp(-(((d - at) / 0.03) ** 2)) * mask
            p.tint("#8a6631", c)
            gold = np.maximum(gold, c)
        k = 2 * math.pi / 0.72
        for turn, tone in ((0, "#94713a"), (math.pi, "#77301f")):
            c = 0.53 + 0.17 * np.sin(along * k + turn)
            slope = np.sqrt(1 + (0.17 * k * np.cos(along * k + turn)) ** 2)
            strand = 1 - step(np.abs(d - c) / slope, 0.045, 0.062)
            over = np.sin(along * k * 1 + turn + math.pi / 2) > -0.02
            m = strand * mask * np.where(over, 1.0, np.where(gold > 0.6, 0.0, 1.0))
            p.tint(tone, m)
            gold = np.maximum(gold * (1 - 0.7 * m), m)
        knot = np.hypot(((along + 0.18) % 0.36) - 0.18, d - 0.53)
        p.tint("#a3946f", (1 - step(knot, 0.025, 0.04)) * dark)

    corner = side < tip
    band(X, side, corner)
    band(Y, tip, ~corner)
    p.tint("#2a1012", 1 - step(np.minimum(side, tip), 0.05, 0.1))
    # Weave
    warp = np.sin(p.x * math.pi / 1.5) * np.sin(p.y * math.pi / 1.5 + (p.x // 3) * math.pi)
    p.height = 0.0022 * warp + 0.016 * np.clip(gold, 0, 1) + 0.01 * noise(h, w, 24)
    stitch = 0.5 + 0.5 * np.sin((p.x + p.y) * math.pi / 2.2)
    p.base *= (1 - 0.18 * np.clip(gold, 0, 1) * stitch)[..., None]
    p.height += 0.004 * gold * stitch
    p.rough = 0.93 - 0.35 * np.clip(gold, 0, 1)
    p.base *= (1 + 0.05 * noise(h, w, 1.2))[..., None]
    return p


# ------------------------------------------------------------------ props


def stave():
    """The side of the tankard: v 0..0.86 the staves with two pewter hoops, the rest is the ale."""
    _, _, w, h = RECTS["stave"]
    p = Patch(h, w, 75, rough=0.55)
    raw = oak(1, w, h * 3)[:, 300 : 300 + h].transpose(1, 0, 2)
    p.base, grain = stained(raw, "#3a2110", "#7c5029", "#b98546", 1.2)
    p.height = 0.004 * grain
    n = 12
    f = (p.x / w * n) % 1
    d = np.minimum(f, 1 - f) * w / n
    j = np.exp(-((d / 1.8) ** 2))
    p.height -= 0.03 * j
    p.base *= (1 - 0.6 * j)[..., None]
    p.ao *= 1 - 0.5 * j
    p.base *= (1 + 0.1 * np.sin(np.floor(p.x / w * n) * 2.4))[..., None]
    v = p.y / h
    for a, b in ((0.0, 0.07), (0.17, 0.27), (0.62, 0.74), (0.80, 0.86)):
        m = step(v, a, a + 0.008) * (1 - step(v, b - 0.008, b))
        p.tint("#8d8a80", m)
        dull = np.clip(0.5 + 0.35 * noise(h, w, 10), 0, 1)
        p.base *= (1 - 0.3 * m * dull)[..., None]
        p.metal = np.maximum(p.metal, m)
        p.rough = mix(p.rough, 0.36 + 0.16 * dull, m)
        p.height = mix(p.height, 0.05 + 0.004 * noise(h, w, 3), m)
        if b - a > 0.09:  # rivets
            u = (p.x / w * 12) % 1 - 0.5
            r = np.hypot(u * w / 12, p.y - (a + b) / 2 * h)
            p.height += 0.03 * np.sqrt(np.clip(1 - (r / 5) ** 2, 0, 1))
        for e in (a, b):
            p.ao *= 1 - 0.45 * np.exp(-(((v - e) / 0.012) ** 2)) * (1 - m)
    # Ale with foam at the wall. Row = distance from the middle
    ale = v > 0.875
    t = (v - 0.875) / 0.125
    foam = step(t + 0.16 * noise(h, w, 5) + 0.1 * noise(h, w, 2), 0.35, 0.6)
    c = mix(np.ones_like(p.base) * srgb("#7a3d10"), np.ones_like(p.base) * srgb("#e7d3a4"), foam)
    p.base = np.where(ale[..., None], c * (1 + 0.05 * noise(h, w, 1.5))[..., None], p.base)
    p.rough = np.where(ale, 0.12 + 0.6 * foam, p.rough)
    p.height = np.where(ale, 0.02 * foam, p.height)
    p.metal[ale] = 0
    p.ao[ale] = 1
    return p


def leather():
    _, _, w, h = RECTS["leather"]
    p = Patch(h, w, 80, rough=0.6)
    raw = load("brown_leather_albedo_1k.jpg")[: 2 * h, : 2 * w]
    raw = resize(raw, h, w)
    l = raw.mean(2)
    l = (l - blur(l, 30)) / l.std()
    p.base = np.ones_like(p.base) * srgb("#5a2f17") * (1 + 0.12 * l + 0.10 * noise(h, w, 30))[..., None]
    p.height = 0.006 * l
    v = p.y / h
    for a in (0.12, 0.16, 0.72, 0.76):  # tooled lines
        g = np.exp(-(((v - a) / 0.007) ** 2))
        p.height -= 0.02 * g
        p.base *= (1 - 0.45 * g)[..., None]
    n = 10  # tooled lozenges and dots
    u = np.abs(((p.x / w * n) % 1) - 0.5) * w / n
    q = np.abs(v - 0.44) * h * 0.30 + u
    g = np.exp(-(((q - 15) / 1.6) ** 2)) + (1 - step(np.hypot(u, (v - 0.44) * h), 4, 6))
    p.height -= 0.02 * g
    p.base *= (1 - 0.42 * np.clip(g, 0, 1))[..., None]
    st = (np.abs(v - 0.06) < 0.012) & ((p.x % 11) < 7)  # stitches
    soft = blur(st.astype("f"), 0.7)
    p.tint("#cfae74", soft)
    p.height += 0.025 * soft
    wear = np.exp(-v / 0.03) + np.exp(-(1 - v) / 0.04)
    p.base *= (1 + 0.45 * np.clip(wear, 0, 1))[..., None]
    p.rough = np.clip(0.58 + 0.08 * noise(h, w, 12) - 0.15 * wear, 0.3, 1)
    return p


def chart():
    """The rolled map: an unknown coast in ink, with a rose of the winds and a dotted way."""
    _, _, w, h = RECTS["map"]
    p = Patch(h, w, 120, "#d8bd87", rough=0.85)
    age = noise(h, w, 45) + 0.4 * noise(h, w, 12)
    p.base *= (1 + 0.055 * age)[..., None]
    p.tint("#a9803f", 0.35 * step(noise(h, w, 30), 1.0, 2.2))
    edge = np.minimum(np.minimum(p.y, h - 1 - p.y), np.minimum(p.x, w - 1 - p.x))
    p.base *= (1 - 0.45 * np.exp(-edge / 10))[..., None]
    land = 1.05 - np.hypot((p.x - 270) / 200, (p.y - 185) / 120) + 0.20 * noise(h, w, 26) + 0.07 * noise(h, w, 8)
    p.tint("#b99a55", 0.55 * step(land, 0, 0.05))
    ink = np.exp(-((land / 0.014) ** 2))
    for k in range(1, 4):  # water lines along the coast
        ink = np.maximum(ink, 0.45 / k * np.exp(-(((land + 0.06 * k) / 0.010) ** 2)))
    for cx, cy in ((200, 150), (228, 138), (256, 152), (215, 172), (244, 176)):  # peaks
        for x1 in (-13, 13):
            ink = np.maximum(ink, 0.9 * np.exp(-((p.line(cx, cy - 18, cx + x1, cy + 8) / 1.4) ** 2)))
    rx, ry = 560, 235
    a = np.arctan2(p.y - ry, p.x - rx)
    r = np.hypot(p.y - ry, p.x - rx)
    star = 62 * (0.30 + 0.70 * np.abs(np.cos(2 * a)) ** 7) + 14 * np.abs(np.cos(2 * a + math.pi / 2)) ** 5
    p.tint("#8f2c20", (1 - step(r, star - 1, star + 1)) * (np.sin(4 * a) > 0))
    ink = np.maximum(ink, np.exp(-(((r - star) / 1.5) ** 2)))
    ink = np.maximum(ink, 0.8 * np.exp(-(((r - 70) / 1.4) ** 2)))
    way = np.abs(p.y - (300 - 90 * np.sin(p.x / 210)))
    p.tint("#8f2c20", (1 - step(way, 1.6, 2.8)) * ((p.x % 20) < 11) * (p.x > 330) * (p.x < 520))
    for off in (16, 22):
        ink = np.maximum(ink, 0.85 * np.exp(-(((edge - off) / 1.2) ** 2)))
    p.tint("#33200f", np.clip(ink, 0, 1) * np.clip(0.85 + 0.12 * noise(h, w, 4), 0, 1))
    p.height = 0.004 * age + 0.002 * noise(h, w, 1.4)
    return p


def wax():
    _, _, w, h = RECTS["wax"]
    p = Patch(h, w, 70, "#e2cfa2", rough=0.42)
    v = p.y / h
    p.base = mix(np.ones_like(p.base) * srgb("#f3dfae"), np.ones_like(p.base) * srgb("#cdb27c"), step(v, 0, 0.9))
    p.base *= (1 + 0.04 * noise(h, w, 18, 9))[..., None]
    p.height = 0.02 * noise(h, w, 45, 8)
    wick = v > 0.93  # the wick, and the soot around it
    p.base[wick] = srgb("#20140e")
    p.rough[wick] = 0.95
    return p


def iron():
    """Forged iron, a little brown, bright where hands touch it."""
    _, _, w, h = RECTS["iron"]
    p = Patch(h, w, 70, "#3d342d", rough=0.5, metal=0.6)
    beat = noise(h, w, 7)
    p.height = 0.008 * beat
    p.base *= (1 + 0.12 * beat)[..., None]
    rust = step(noise(h, w, 16) + 0.4 * noise(h, w, 3), 0.9, 2.0)
    p.tint("#6b3a1e", 0.7 * rust)
    p.metal -= 0.6 * rust
    p.rough = np.clip(0.46 + 0.3 * rust - 0.05 * beat, 0, 1)
    return p


def coin(gold):
    """Face of a coin: a castle or a cross inside a ring of pearls. No letters."""
    _, _, w, h = RECTS["coin_gold" if gold else "coin_silver"]
    h = min(h, w)
    p = Patch(h, w, 300, "#c8923a" if gold else "#aaa69a", rough=0.34, metal=1)
    c = (w - 1) / 2
    x, y = (p.x - c) / c, (p.y - (h - 1) / 2) / c
    r, a = np.hypot(x, y), np.arctan2(y, x)
    up = np.exp(-(((r - 0.93) / 0.03) ** 2))
    pearls = np.hypot((((a / (2 * math.pi) * 30) % 1) - 0.5) * 2 * math.pi * 0.8 / 30, r - 0.8)
    up += np.sqrt(np.clip(1 - (pearls / 0.055) ** 2, 0, 1))
    up += np.exp(-(((r - 0.67) / 0.02) ** 2))
    if gold:
        tower = (np.abs(x) < 0.34) & (y > -0.12) & (y < 0.4)
        tower |= (np.abs(np.abs(x) - 0.26) < 0.09) & (y > -0.36) & (y < 0)
        tower |= (np.abs(x) < 0.12) & (y > -0.5) & (y < 0)
        tower &= ~((np.abs(x) < 0.09) & (y > 0.14))
        up += blur(tower.astype("f"), 1.6)
    else:
        arm = 0.07 + 0.16 * np.clip(r, 0, 1) ** 2
        cross = ((np.abs(x) < arm) | (np.abs(y) < arm)) & (r < 0.58)
        up += blur(cross.astype("f"), 1.6)
    up = np.clip(up, 0, 1.2)
    p.height = 0.028 * up + 0.002 * noise(h, w, 6)
    p.base *= (0.62 + 0.45 * np.clip(up, 0, 1))[..., None]
    p.rough = 0.5 - 0.2 * np.clip(up, 0, 1)
    p.ao = 0.7 + 0.3 * np.clip(up, 0, 1)
    return p


def shell(name, dark, light):
    _, _, w, h = RECTS[name]
    p = Patch(h, w, 130, rough=0.62)
    if name == "walnut":
        web = 0.45 + 0.4 * np.abs(noise(h, w, 16, 7)) + 0.3 * np.abs(noise(h, w, 6, 2.5))
        ridge = np.clip(web, 0, 1.2)
        seam = np.abs(((p.x / w * 2) % 1) - 0.5) * w / 2
        p.height = 0.035 * ridge + 0.09 * np.exp(-((seam / 6) ** 2))
    else:
        ridge = np.clip(0.6 + 0.25 * noise(h, w, 40, 2.5), 0, 1.2)
        p.height = 0.004 * ridge
        p.rough[:] = 0.38
    p.base = mix(np.ones_like(p.base) * srgb(dark), np.ones_like(p.base) * srgb(light), np.clip(ridge, 0, 1))
    p.ao = 0.65 + 0.35 * np.clip(ridge * 1.4, 0, 1)
    if name == "hazel":
        cap = step(p.y / h, 0.72, 0.8)
        p.tint("#c9a877", 0.8 * cap)
        p.rough = mix(p.rough, 0.85, cap)
    return p


def bowl():
    _, _, w, h = RECTS["bowl"]
    p = Patch(h, w, 75, rough=0.5)
    p.base, grain = stained(oak(4, h, w), "#321a0d", "#6b3f20", "#a06a35", 1.2)
    v = p.y / h
    p.height = 0.004 * grain + 0.004 * np.sin(v * 160)
    for at in (0.12, 0.17, 0.23):
        g = np.exp(-(((v - at) / 0.007) ** 2))
        p.height -= 0.03 * g
        p.base *= (1 - 0.5 * g)[..., None]
    p.base *= (1 - 0.45 * step(v, 0.62, 1.0))[..., None]  # the inside is deep
    p.ao *= 1 - 0.6 * step(v, 0.6, 1.0)
    return p


# ------------------------------------------------------------------ atlas


def paint():
    """All pictures of the atlas, rows from the top: base (sRGB), normal, ORM."""
    patches = {f"plank{i}": plank(i, f"plank{i}") for i in range(5)}
    patches["end"] = plank(5, "end")
    patches |= {
        "cloth": cloth(), "stave": stave(), "leather": leather(), "mould": mould(), "map": chart(),
        "wax": wax(), "iron": iron(), "coin_gold": coin(True), "coin_silver": coin(False),
        "walnut": shell("walnut", "#6e4a28", "#a07446"), "hazel": shell("hazel", "#5a2a10", "#9a5424"),
        "bowl": bowl(),
    }
    base = np.zeros((SIZE, SIZE, 3), "f")
    normal = np.zeros((SIZE, SIZE, 3), "f")
    normal[..., 2] = 1
    orm = np.zeros((SIZE, SIZE, 3), "f")
    orm[..., 0], orm[..., 1] = 1, 0.7
    for name, p in patches.items():
        x, y, w, h = RECTS[name]
        area = (slice(y, y + p.h), slice(x, x + w))
        base[area] = np.clip(p.base, 0.004, 1)
        normal[area] = p.normal(wrap_x=w == SIZE)
        orm[area] = np.clip(np.stack([p.ao, p.rough, p.metal], 2), 0, 1)
    return base, normal * 0.5 + 0.5, orm


def image(name, rows, data=False):
    h, w = rows.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=False, is_data=data)
    px = np.ones((h, w, 4), "f")
    px[..., :3] = rows[::-1]
    im.pixels.foreach_set(px.ravel())
    im.update()
    im.pack()
    return im
