"""The painted ground of a terrain tile: broad calm strokes, and fine marks only where something happens.

    from common import ground
    colour, height = ground.picture(seed, tones=("#3c5a2c", "#5f8a3a", "#8db04e"), earth=("#8a6238", "#c09a62"),
                                    verge="#a9b56a", spots=[("#7a5a3a", 0.3, -0.4, 0.15)])
    top = ground.paint("ground_x_a", colour, height)      # a material for the top of the tile

Every tile gets the same three things, so that the six terrains are one world: an open middle under the
number, a trodden way from the west edge over the place of the robber, and a worn verge where roads lie.
Coordinates are those of the tile in Blender: X right, Y away from the player. The mesh needs the attribute
`spot`, its corners in units. Colours are given as sRGB and kept as linear light. Heights are in units.
"""
import math

import bpy
import numpy as np

from .nodes import V, attribute, node
from .paint import material
from .palette import linear

SIZE = 1024
APOTHEM = 0.97 * math.sqrt(3) / 2
WAY = ((-0.90, 0.015), (-0.62, -0.02), (-0.42, 0.0), (-0.20, 0.01), (0, 0))


def rgb(colour):
    return np.array(linear(colour), np.float32)


def noise(x, y, seed):
    table = np.random.default_rng(seed).random((256, 256)).astype(np.float32)
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = table[yi % 256, xi % 256], table[yi % 256, (xi + 1) % 256]
    c, d = table[(yi + 1) % 256, xi % 256], table[(yi + 1) % 256, (xi + 1) % 256]
    return (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy


def fbm(x, y, scale, seed, octaves=4):
    """Clouds from 0 to 1."""
    total = sum(noise(x * scale * 2**k, y * scale * 2**k, seed + k) / 2**k for k in range(octaves))
    return total / sum(1 / 2**k for k in range(octaves))


def strokes(x, y, seed, width=0.045, long=5.0):
    """Marks of a broad brush, 0 to 1. They follow a slow bend, as a hand does, and fade into each other."""
    bend = (fbm(x + 4, y + 4, 1.3, seed, 2) - 0.5) * 0.55
    turn = math.radians(24) + 0.0 * x
    u = x * np.cos(turn) + y * np.sin(turn) + bend
    v = -x * np.sin(turn) + y * np.cos(turn) + bend * 0.8
    return noise(u / (width * long) + 50, v / width + 50, seed + 1) * 0.65 + noise(u / (width * long * 0.6) + 90, v / (width * 0.45) + 90, seed + 2) * 0.35


def step(v, low, high):
    t = np.clip((v - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * np.asarray(t)[..., None]


def line(x, y, points):
    """Distance to a line through points."""
    best = np.full(x.shape, 9.0, np.float32)
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        best = np.minimum(best, np.hypot(x - x0 - dx * t, y - y0 - dy * t))
    return best


def picture(seed, tones, earth, verge, worn=0.55, rut=0.5, way=WAY, spots=(), extra=None):
    """tones: dark, middle and light of the terrain. earth: dark and light of the trodden places. verge: the
    colour of the edge and `worn` how much of it. spots: (colour, x, y, radius) around a pond, a fire or a chopping
    block. extra(colour, height, place) may paint more; place has x, y, seed and the masks edge, middle, way, open.
    """
    s = np.linspace(-1, 1, SIZE, dtype=np.float32)
    x, y = np.meshgrid(s, s)
    wave = (fbm(x + 3, y + 3, 5, seed) - 0.5) * 0.13
    edge = APOTHEM - np.max([np.abs(x * math.cos(a) + y * math.sin(a)) for a in (0, math.pi / 3, 2 * math.pi / 3)], axis=0)
    border = 1 - step(edge + wave * 0.6, 0.02, 0.15)
    middle = 1 - step(np.hypot(x, y) + wave, 0.29, 0.37)
    off = line(x, y, way) + wave * 0.35
    path = 1 - step(off, 0.045, 0.085)
    ruts = np.exp(-(((off - 0.036) / 0.012) ** 2)) * path
    open_ = np.maximum(middle, path)

    brush = strokes(x, y, seed + 10)
    tone = fbm(x + 9, y + 9, 1.9, seed + 20, 3) * 0.62 + brush * 0.38
    c = mix(rgb(tones[0]), rgb(tones[1]), step(tone, 0.30, 0.52))
    c = mix(c, rgb(tones[2]), step(tone, 0.50, 0.74) * 0.8)
    c = mix(c, rgb(verge), border * worn)
    height = brush * 0.006 * (1 - open_)

    # fine marks: grain on what is trodden, crumbs along its rim
    grain = fbm(x + 9, y + 9, 38, seed + 30, 3)
    c = mix(c, mix(rgb(earth[0]), rgb(earth[1]), step(brush * 0.55 + grain * 0.45, 0.3, 0.68)), open_ * 0.95)
    c = mix(c, rgb(earth[0]) * 0.55, ruts * rut)
    rim = np.exp(-(((np.hypot(x, y) + wave - 0.345) / 0.022) ** 2)) * (1 - path) + np.exp(-(((off - 0.075) / 0.014) ** 2)) * (1 - middle)
    c = mix(c, rgb(tones[0]) * 0.8, rim * step(grain, 0.42, 0.60) * 0.55)
    height = height + grain * 0.005 * open_ - ruts * 0.008 - open_ * 0.004
    for colour, px, py, size in spots:
        near = 1 - step(np.hypot(x - px, y - py) + wave * 0.5, size * 0.55, size)
        c = mix(c, rgb(colour) * (0.8 + 0.4 * grain[..., None]), near * 0.8)
        height = height + near * (grain - 0.5) * 0.008
    if extra:
        place = dict(x=x, y=y, seed=seed, edge=edge, border=border, middle=middle, way=path, open=open_, wave=wave, grain=grain, brush=brush)
        c, height = extra(c, height, place)
    return np.clip(c, 0, 1).astype(np.float32), height.astype(np.float32)


def paint(name, colour, height):
    """The picture as a material of the shared line: bake.py adds the wash in the hollows."""
    n = colour.shape[0]
    image = bpy.data.images.new(name, n, n, alpha=True, float_buffer=True, is_data=True)
    image.pixels.foreach_set(np.dstack([colour, height * 20 + 0.5]).astype(np.float32).ravel())
    image.pack()

    def make(p, seed):
        spot = V.tree.nodes.new("ShaderNodeVectorMath")
        spot.operation = "MULTIPLY_ADD"
        V.tree.links.new(attribute("spot").s, spot.inputs[0])
        spot.inputs[1].default_value, spot.inputs[2].default_value = (0.5, 0.5, 0), (0.5, 0.5, 0)
        c = node("TexImage", 0, {"image": image}, Vector=V(spot.outputs[0]))
        return dict(colour=c, height=(V(c.s.node.outputs[1]) - 0.5) * 0.05, rough=0.95, edge=0.1, brush=0.02)

    make.__name__ = name
    return material(make)()
