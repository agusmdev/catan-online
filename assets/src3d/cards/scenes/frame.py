"""The frame of all cards, and the back: carved relief, gilded over coloured enamel. Heights come from formulas.

One unit is the width of the card. The colour of the enamel (material 2) and of the stones (3) is set in card.py.
"""
import numpy as np
from kit import *

RIM, CORNER = 0.074, 0.048  # width of the frame, radius of the card's corners


def bump(d, w):
    """A round rib of half width w around d = 0."""
    return np.sqrt(np.clip(1 - (d / w) ** 2, 0, 1))


def slope(d, w):
    return np.clip(0.5 - d / w, 0, 1)


def leaf(x, y, length, width, veins=9):
    """Points along +x from 0. Height 0 to 1."""
    t = x / length
    edge = width * np.sin(np.pi * np.clip(t, 0, 1) ** 0.75) * (1 + 0.13 * np.cos(t * veins * 2 * np.pi))
    body = np.where((t > 0) & (t < 1), np.clip(1 - (np.abs(y) / (edge + 1e-6)) ** 2, 0, 1), 0) ** 0.5
    return body * (1 - 0.40 * np.exp(-((y / (width * 0.12)) ** 2))) * (0.86 + 0.14 * np.cos((t * veins + np.abs(y) / width * 1.6) * 2 * np.pi))


def turned(x, y, cx, cy, angle):
    a = np.radians(angle)
    u, v = x - cx, y - cy
    return u * np.cos(a) + v * np.sin(a), -u * np.sin(a) + v * np.cos(a)


def vine(s, v, period):
    """A stem that waves along s, with a leaf in each bow. v from -1 to 1."""
    q = s / period
    h = bump(v - 0.55 * np.sin(2 * np.pi * q), 0.26) * 0.85
    for k in (-1, 0, 1):
        half = np.floor(q * 2) + k
        side = np.where(half % 2 == 0, 1.0, -1.0)
        c = (half + 0.10) / 2
        x, y = (q - c) * period / 0.030 * 1.0, (v - side * 0.42) * side
        a = np.radians(-38)
        u, w = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a)
        h = np.maximum(h, leaf(u, w, 2.0, 0.66, 3))
    return h


def flower(x, y, r, petals=8):
    d, a = np.hypot(x, y) / r, np.arctan2(y, x)
    p = np.abs(np.cos(a * petals / 2)) ** 0.6
    return np.where(d < 0.45 + 0.55 * p, (0.55 + 0.45 * np.sin(np.pi * np.clip(d, 0, 1))) * (0.65 + 0.35 * p), 0)


def materials():
    gold = Mat("gold", "#d9a23c", 0.30, 1.0)
    old = gold.ramp(gold.noise(16, 6, 0.65), (0.34, "#a86f22"), (0.55, "#dca640"), (0.80, "#f2cc70"))
    ao = gold.node("ShaderNodeAmbientOcclusion", samples=4)
    ao.inputs["Distance"].default_value = 0.022
    deep = gold.node("ShaderNodeMapRange")
    gold.link(ao.outputs["AO"], deep.inputs["Value"])
    deep.inputs["From Min"].default_value, deep.inputs["From Max"].default_value = 0.35, 0.85
    gold.to(gold.mix(deep.outputs["Result"], "#3a1c08", old))
    gold.to(gold.ramp(gold.noise(40, 5, 0.7), (0.3, "#3a3a3a"), (0.7, "#707070")), "Roughness")
    gold.bump(gold.noise(70, 4, 0.7), 0.18, 0.004)
    enamel = Mat("enamel", "#c8c8c8", 0.30, Coat_Weight=0.5)
    enamel.bump(enamel.noise(26, 4), 0.12, 0.004)
    stone = Mat("stone", "#c8c8c8", 0.06, Coat_Weight=1.0)
    for i, m in enumerate((gold, enamel, stone)):
        m.m.pass_index = i + 1
    return [gold.m, enamel.m, stone.m]


def relief(x, y, inside):
    """Height and material of the frame. x, y from the centre; inside: the distance to the edge of the card."""
    v = inside / RIM
    along = np.where(np.minimum(0.5 - np.abs(x), 9) < np.minimum(0.75 - np.abs(y), 9), np.abs(y), np.abs(x))
    h = 0.030 * slope(-inside + 0.004, 0.012)
    h += 0.012 * bump(v - 0.10, 0.10)
    rope = 0.62 + 0.38 * np.abs(np.sin((along / 0.030 + (v - 0.86) * 0.9) * np.pi))
    h += 0.014 * bump(v - 0.86, 0.13) * rope
    h -= 0.012 * slope(np.abs(v - 0.47) - 0.27, 0.04)
    band = np.abs(v - 0.47) < 0.255
    kind = np.where(band, 2, 1)
    carve = np.where(band, vine(along - 0.02, (v - 0.47) / 0.25, 0.150), 0)
    h += 0.015 * carve
    kind = np.where(carve > 0.12, 1, kind)
    # corners: a gilded block with a flower and a stone
    cx, cy = 0.5 - RIM * 0.56, 0.75 - RIM * 0.56
    u, w = np.abs(x) - cx, np.abs(y) - cy
    block = np.maximum(np.abs(u), np.abs(w)) / (RIM * 0.60)
    on = block < 1
    r = np.hypot(u, w)
    hb = 0.026 + 0.008 * bump(block - 0.90, 0.10) + 0.012 * flower(u, w, RIM * 0.50) * (r < RIM * 0.5)
    gem = r < RIM * 0.235
    hb = np.where(gem, 0.032 + 0.016 * np.sqrt(np.clip(1 - (r / (RIM * 0.235)) ** 2, 0, 1)), hb)
    h, kind = np.where(on, hb, h), np.where(on, np.where(gem, 3, 1), kind)
    return h, kind


def hexagon(x, y, flat=False):
    """Distance from the centre to the side, so that 1 is a hexagon of inner radius 1. It stands on a point."""
    a = [np.radians(k) for k in ((30, 90, 150) if flat else (0, 60, 120))]
    return np.max([np.abs(x * np.cos(t) + y * np.sin(t)) for t in a], axis=0)


def cover(x, y):
    """The field of the back: tooled leather with a gilded hexagon, like the clasp of a book."""
    # blind tooling: small hexagons pressed into the leather, a point in each
    p = 0.058
    row = np.round(y / (p * 0.866))
    cx = x - p * (np.round(x / p - 0.5 * (row % 2)) + 0.5 * (row % 2))
    cy = y - row * p * 0.866
    near = hexagon(cx, cy) / (p / 2)
    h = 0.0042 - 0.0030 * np.clip((near - 0.86) / 0.10, 0, 1) + 0.0022 * bump(np.hypot(cx, cy) / p, 0.11)
    kind = np.full(x.shape, 2)

    def add(height, k=1, over=0.10, most=1.0):
        nonlocal h, kind
        h = np.where(height > over, np.maximum(h, 0.004 + height * most), h)
        kind = np.where(height > over * 1.0, k, kind)

    d = hexagon(x, y)
    a = np.arctan2(y, x)
    add(bump(d - 0.300, 0.017) * (0.7 + 0.3 * np.abs(np.sin(a * 48))), most=0.016)
    add(bump(d - 0.262, 0.008), most=0.010)
    for k in range(6):  # six leaves to the sides, six stones in the corners
        u, w = turned(x, y, 0, 0, 60 * k)
        add(leaf(u - 0.095, w, 0.150, 0.046, 5), most=0.020)
        u, w = turned(x, y, 0, 0, 60 * k + 30)
        add(leaf(u - 0.085, w, 0.120, 0.026, 4), most=0.014)
        r = np.hypot(u - 0.262, w)
        add(bump(r - 0.030, 0.009), most=0.018)
        add(np.where(r < 0.024, np.sqrt(np.clip(1 - (r / 0.024) ** 2, 0, 1)), 0), 3, most=0.022)
    r = np.hypot(x, y)
    add(bump(r - 0.082, 0.012) * (0.6 + 0.4 * np.abs(np.sin(a * 12))), most=0.020)
    add(np.where(r < 0.068, np.sqrt(np.clip(1 - (r / 0.068) ** 2, 0, 1)), 0), 3, 0.02, 0.040)
    ax, ay = np.abs(x), np.abs(y)
    for turn, l, w0 in ((52, 0.20, 0.036), (16, 0.15, 0.028), (88, 0.15, 0.028)):  # a spray in each corner
        u, w = turned(0.378 - ax, 0.628 - ay, 0, 0, turn)
        add(leaf(u, w, l, w0, 5), most=0.015)
    add(bump(np.maximum(ax - 0.405, ay - 0.655), 0.006), most=0.010)
    for s in (-1, 1):  # above and below the hexagon
        u, w = turned(x, y, 0, s * 0.375, 90 * s)
        add(leaf(u, w, 0.17, 0.045, 5), most=0.018)
        for t in (-1, 1):
            u, w = turned(x, y, 0, s * 0.375, 90 * s + t * 50)
            add(leaf(u, w, 0.13, 0.030, 4), most=0.014)
        r = np.hypot(x, y - s * 0.385)
        add(np.where(r < 0.020, np.sqrt(np.clip(1 - (r / 0.020) ** 2, 0, 1)), 0), 3, most=0.024)
    return h, kind


def build(icon, back=False):
    n = 620
    ys, xs = np.mgrid[-0.75:0.75:int(n * 1.5) * 1j, -0.5:0.5:n * 1j]
    qx, qy = np.abs(xs) - (0.5 - CORNER), np.abs(ys) - (0.75 - CORNER)
    inside = -(np.hypot(np.clip(qx, 0, None), np.clip(qy, 0, None)) + np.minimum(np.maximum(qx, qy), 0) - CORNER)
    flat = np.minimum(0.5 - np.abs(xs), 0.75 - np.abs(ys))
    h, kind = relief(xs, ys, flat)
    h = np.where(inside < 0.012, h * np.clip(inside / 0.012, 0, 1) ** 0.5, h)
    keep = inside > 0
    if back:
        hc, kc = cover(xs, ys)
        field = flat > RIM
        field &= ~((np.abs(xs) > 0.5 - RIM * 1.16) & (np.abs(ys) > 0.75 - RIM * 1.16))
        h, kind = np.where(field, hc, h), np.where(field, kc, kind)
    else:
        keep &= (flat < RIM) | ((np.abs(xs) > 0.5 - RIM * 1.16) & (np.abs(ys) > 0.75 - RIM * 1.16))
    faces = grid_faces(*xs.shape)
    faces = faces[keep.ravel()[faces].all(1)]
    kinds = np.minimum.reduce([kind.ravel()[faces[:, k]] for k in range(4)]) - 1
    used, faces = np.unique(faces, return_inverse=True)
    pts = np.stack([xs, ys, h], -1).reshape(-1, 3)[used]
    mesh("frame", pts, faces.reshape(-1, 4), None, materials(), kinds)
    w = Mat("room", "#000000")  # something for the gold to mirror: a bright window and a dark hall
    world("#5a4a3a", 0.5)
    area((-1.6, 2.0, 1.7), (0, 0, 0), 26, "#ffe8c0", 1.1)
    area((1.8, -1.4, 1.2), (0, 0, 0), 8, "#ffb878", 0.9)
    area((0.0, 0.4, 3.0), (0, 0, 0), 9, "#dfe8ff", 1.6)
    cam = camera((0, 0, 5), (0, 0, 0))
    cam.rotation_euler = (0, 0, 0)
    cam.data.type, cam.data.ortho_scale = "ORTHO", 1.5
    return {"by_material": True, "ratio": 1.5}
