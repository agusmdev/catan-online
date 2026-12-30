"""The common back: the tooled leather of the resource cards in plum, with a tower inside a toothed wheel. What the tower and
the wheel stand for is what the cards bring: power and invention."""
import importlib.util
import math
import sys
from pathlib import Path

import numpy as np

CARDS = Path(__file__).resolve().parents[2] / "cards"


def frame_of_the_resource_cards():
    """Its script wants its own `kit`, not ours."""
    ours = sys.modules.pop("kit", None)
    path = [str(CARDS), str(CARDS / "scenes")]
    sys.path[:0] = path
    try:
        spec = importlib.util.spec_from_file_location("g9_frame", CARDS / "scenes/frame.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m
    finally:
        for p in path:
            sys.path.remove(p)
        sys.modules.pop("kit", None)
        if ours:
            sys.modules["kit"] = ours


F = frame_of_the_resource_cards()


def boxed(x, y, x0, x1, y0, y1, soft=0.004):
    d = np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y))
    return np.clip(d / soft, 0, 1)


def castle(x, y):
    """A gate with two towers and a keep, in relief. Returns height and where the stones (jewels) sit."""
    h = np.zeros(x.shape)
    gem = np.zeros(x.shape, bool)

    def add(m, top):
        nonlocal h
        h = np.maximum(h, m * top)

    ax = np.abs(x)
    joint = 0.88 + 0.12 * (np.abs(np.sin((y + 0.5) * 95)) ** 0.25) * (np.abs(np.sin((x + 0.013 * (np.floor((y + 0.5) * 95 / np.pi) % 2)) * 105)) ** 0.25)
    add(boxed(x, y, -0.105, 0.105, -0.105, 0.030) * joint, 0.55)               # wall
    for k in range(5):
        c = -0.084 + k * 0.042
        add(boxed(x, y, c - 0.012, c + 0.012, 0.022, 0.052), 0.60)
    for s in (0.112,):                                                         # side towers
        r = np.abs(ax - s) / 0.036
        body = np.sqrt(np.clip(1 - r * r, 0, 1)) * boxed(ax, y, s - 0.036, s + 0.036, -0.105, 0.080)
        add(body * joint, 1.0)
        add(np.sqrt(np.clip(1 - (np.abs(ax - s) / 0.044) ** 2, 0, 1)) * boxed(ax, y, s - 0.044, s + 0.044, 0.072, 0.092), 1.05)
        t = (y - 0.092) / 0.070
        add(np.where((t > 0) & (t < 1), np.clip(1 - np.abs(ax - s) / (0.046 * (1 - t) + 1e-6), 0, 1) ** 0.6, 0), 1.0)
    keep = np.sqrt(np.clip(1 - (ax / 0.066) ** 4, 0, 1)) * boxed(x, y, -0.052, 0.052, 0.030, 0.132)
    add(keep * joint, 0.80)
    for c in (-0.042, 0.0, 0.042):
        add(boxed(x, y, c - 0.011, c + 0.011, 0.128, 0.154), 0.86)
    t = (y - 0.150) / 0.060
    add(boxed(x, y, -0.0022, 0.0022, 0.13, 0.215), 0.5)                        # a banner
    wave = 0.006 * np.sin(x * 90)
    add(boxed(x, y + wave, 0.002, 0.062, 0.176, 0.212), 0.55)
    gate = (ax < 0.030) & ((y < -0.035) | (np.hypot(x, y + 0.035) < 0.030)) & (y > -0.105)
    h = np.where(gate, 0.03, h)
    ring = np.abs(np.where(y > -0.035, np.hypot(x, y + 0.035), ax) - 0.036)
    add(np.clip(1 - (ring / 0.007) ** 2, 0, 1) ** 0.5 * (y > -0.105), 0.8)
    for gx, gy in ((0, 0.080), (0.112, 0.020), (-0.112, 0.020)):
        g = np.hypot(x - gx, y - gy) / 0.013
        h = np.where(g < 1, 0.7 + 0.5 * np.sqrt(np.clip(1 - g * g, 0, 1)), h)
        gem |= g < 1
    return h, gem


def cover(x, y):
    h, kind = np.full(x.shape, 0.004), np.full(x.shape, 2)

    def add(height, k=1, over=0.10, most=1.0):
        nonlocal h, kind
        h = np.where(height > over, np.maximum(h, 0.004 + height * most), h)
        kind = np.where(height > over, k, kind)

    r, a = np.hypot(x, y), np.arctan2(y, x)
    n = 16
    tooth = np.clip((np.cos(a * n) + 0.25) * 3.2, 0, 1)
    rim = 0.300 + 0.036 * tooth
    add(np.clip((rim - r) / 0.007, 0, 1) * np.clip((r - 0.252) / 0.007, 0, 1), most=0.020)
    add(F.bump(r - 0.276, 0.010) * (0.55 + 0.45 * np.abs(np.sin(a * n / 2 + np.pi / 4 * 0))), most=0.028)
    add(F.bump(r - 0.236, 0.0075), most=0.014)
    for k in range(n):
        t = 2 * np.pi * (k + 0.5) / n
        q = np.hypot(x - 0.276 * np.cos(t), y - 0.276 * np.sin(t)) / 0.0085
        add(np.where(q < 1, np.sqrt(np.clip(1 - q * q, 0, 1)), 0), 3 if k % 2 else 1, most=0.030)
    # a sun behind the towers, then the castle
    ray = np.clip(np.cos(a * 24) * 2.2, 0, 1) * (r < 0.226) * (r > 0.05) * (y > -0.112)
    add(ray * (0.5 + 0.5 * r / 0.226), most=0.006)
    c, gem = castle(x * 0.98, (y + 0.030) * 0.98)
    add(c, most=0.030, over=0.02)
    kind = np.where(gem, 3, kind)
    for s in (-1, 1):  # laurel under the walls
        for k in range(6):
            t = np.radians(-90 + s * (9 + k * 11))
            u, w = F.turned(x, y, 0.196 * np.cos(t), 0.196 * np.sin(t), np.degrees(t) + s * 64)
            add(F.leaf(u + 0.012, w, 0.066, 0.015, 3) * (y < -0.13), most=0.018)
    ax, ay = np.abs(x), np.abs(y)
    for turn, l, w0 in ((52, 0.215, 0.038), (14, 0.17, 0.030), (90, 0.17, 0.030), (33, 0.13, 0.022), (71, 0.13, 0.022)):  # a spray in each corner
        u, w = F.turned(0.395 - ax, 0.645 - ay, 0, 0, turn)
        add(F.leaf(u, w, l, w0, 5), most=0.016)
    add(F.bump(np.maximum(ax - 0.405, ay - 0.655), 0.006), most=0.010)
    for s in (-1, 1):  # above and below the wheel
        for turn, l, w0 in ((90, 0.19, 0.046), (40, 0.15, 0.030), (140, 0.15, 0.030), (8, 0.13, 0.022), (172, 0.13, 0.022)):
            u, w = F.turned(x, y, 0, s * 0.392, turn * s)
            add(F.leaf(u, w, l, w0, 5), most=0.018)
        q = np.hypot(x, y - s * 0.392) / 0.024
        add(np.where(q < 1, np.sqrt(np.clip(1 - q * q, 0, 1)), 0), 3, most=0.028)
    return h, kind


def build(part=""):
    if part == "frame":
        return F.build(False)
    F.cover = cover
    return F.build(False, back=True)
