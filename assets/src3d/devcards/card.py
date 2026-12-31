# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.3.5", "numba==0.63.1", "scipy==1.16.3", "pillow==12.0.0"]
# ///
"""Paints the renders with the hand of the resource cards, puts them in the plum frame and writes the WebP files.

    uv run --script card.py RAW_FOLDER OUT_FOLDER [--only knight,belfry] [--png]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cards"))
import card as g9  # noqa: E402  (the resource cards: same frame, same sizes, same limits)
import paint as brush  # noqa: E402

g9.ENAMEL["dev"] = ("#5c2a72", "#d0a8ff")
# Its ground is made for upright pictures. A wide one is the top of a square.
_ground = brush.ground
brush.ground = lambda shape, s: _ground((max(shape), shape[1]), s)[:shape[0]]
HAND = "master"
# How much of the brush shows on each thing, by its pass_index: 1 is all strokes, 0 the calm surface. The hand "master" of the
# resource cards gives the hero 0.4, what is near 0.7 and the distance 1. Here is what a card wants otherwise.
SHARE = {
    "knight": {5: 0.45, 6: 0.40, 7: 0.45, 8: 0.30, 9: 0.15},  # one reads the gate, the wet stones and the torch
    "invention": {3: 0.7, 4: 0.6, 5: 0.5, 11: 0.35, 13: 0.4, 14: 0.4},  # the wheel outside
    "fountain": {4: 0.35, 5: 0.5, 6: 0.5, 7: 0.45},  # the paving and the houses round the square
    "roads": {3: 0.7, 4: 0.5, 5: 0.5, 6: 0.4},
    "inn": {5: 0.5}, "dovecote": {5: 0.5}, "belfry": {4: 0.7, 6: 0.5},
    "monopoly": {k: 0.85 for k in range(5, 20)},  # approved with the brush on everything
}
FILES = {"knight": "knight", "roads": "road-building", "invention": "year-of-plenty", "monopoly": "monopoly",
         **{b: f"victory-point-{b}" for b in ("fountain", "belfry", "bridge", "inn", "dovecote")}}
# Each award: its render and its file.
AWARDS = {"road": ("awards-road", "longest-road"), "army": ("awards-army", "largest-army"), "laurel": ("landmarks-laurel", "laurel"),
          **{b: (f"landmarks-{b}", f"landmark-{b}") for b in ("works", "fair", "watch")}}
RAW = {b: f"buildings-{b}" for b in ("fountain", "belfry", "bridge", "inn", "dovecote")}


def rain(im, raw, amount, seed=4):
    """Thin light strokes at one slant, more in front of dark places, and spray where they meet steel and stone."""
    h, w = im.shape[:2]
    r = np.random.default_rng(seed)
    fall = np.zeros((h, w))
    slant = 0.16
    for size, n, light in ((0.05, 340, 0.20), (0.10, 190, 0.32), (0.17, 60, 0.42)):
        for _ in range(n):
            x, y, l = r.uniform(-0.1, 1.1) * w, r.uniform(-0.1, 1) * h, size * r.uniform(0.6, 1.4) * h
            t = np.arange(0, l, 0.5)
            px, py = (x - slant * t).astype(int), (y + t).astype(int)
            k = (px >= 0) & (px < w) & (py >= 0) & (py < h)
            fall[py[k], px[k]] = np.maximum(fall[py[k], px[k]], light * np.sin(np.pi * t[k] / l))
    fall = nd.gaussian_filter(fall, 0.75 * w / 840) * 1.5
    n = raw["normal"].astype(float)
    n[~np.isfinite(n)] = 0
    ids = raw["index"]
    up = (n[..., 1] > 0.45) & (ids >= 10)
    spots = np.zeros((h, w))
    ys, xs = np.nonzero(up)
    for i in r.integers(0, len(ys), min(len(ys), 170)):
        for _ in range(3):
            y, x = int(ys[i] - abs(r.normal(0, 0.006 * h))), int(xs[i] + r.normal(0, 0.006 * h))
            if 0 <= y < h and 0 <= x < w:
                spots[y, x] = r.uniform(0.5, 1)
    spots = nd.gaussian_filter(spots, 0.9 * w / 840) * 2.2
    lum = im @ [0.3, 0.59, 0.11]
    k = np.clip((fall * (1 - 0.6 * lum) + spots * 0.8) * amount, 0, 0.8)[..., None]
    return im * (1 - k) + np.array([0.80, 0.88, 1.0]) * k


def calm(im):
    """The lower edge a little darker and quieter: names and counts stand there."""
    h = im.shape[0]
    t = np.clip((np.linspace(0, 1, h) - 0.80) / 0.17, 0, 1)[:, None, None]
    return im * (1 - 0.40 * t * t)


def picture(raw, name):
    s = json.loads(str(raw["settings"]))
    raw = dict(raw) | {"settings": json.dumps(s | {"brush": SHARE.get(name, {})})}
    im, _ = brush.paint(raw, HAND)
    if s.get("rain"):
        im = rain(im, raw, s["rain"])
    return calm(im)


def disc(r):
    k = int(np.ceil(r))
    y, x = np.mgrid[-k:k + 1, -k:k + 1]
    return x * x + y * y <= r * r


def square(im):
    """Cut to the object, on a square with a little air."""
    ys, xs = np.nonzero(im[..., 3] > 0.05)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    side = int(np.ceil(max(y1 - y0, x1 - x0) * 1.03))
    out = np.zeros((side, side, 4))
    out[..., :3] = brush.hexed("#20130c")
    oy, ox = (side - (y1 - y0)) // 2, (side - (x1 - x0)) // 2
    out[oy:oy + y1 - y0, ox:ox + x1 - x0] = im[y0:y1, x0:x1]
    return out


def award(raw, small=False):
    """Painted like the cards, then cut out with a dark edge that holds it on oak and on vellum."""
    im, a = brush.paint(raw, HAND)
    solid = np.clip((a - 0.35) / 0.4, 0, 1)
    k = a.shape[0]
    fat = np.clip(nd.gaussian_filter(nd.grey_dilation(solid, footprint=disc(k * (0.0035 if not small else 0.011))), k * 0.0014), 0, 1)
    ink = brush.hexed("#20130c")
    return square(np.dstack([im * solid[..., None] + ink * (1 - solid[..., None]), fat]))


BOARD = (1048, 1280)  # painted at twice the size of the 2x file
BAND = 372


def parchment(w, h, seed=9):
    """Old calf skin: warm, cloudy, darker to the edges, with fine hair lines. Calm enough for text everywhere."""
    y, x = np.mgrid[0:h, 0:w]
    c = brush.cloud((h, w), 420, seed) * 0.55 + brush.cloud((h, w), 110, seed + 1) * 0.30 + brush.cloud((h, w), 26, seed + 2) * 0.15
    r = np.random.default_rng(seed)
    fibre = nd.gaussian_filter(r.normal(size=(h, w)), (0.7, 7)) * 0.9 + nd.gaussian_filter(r.normal(size=(h, w)), (5, 0.7)) * 0.5
    d = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) / w
    edge = np.exp(-d / 0.055)
    light, deep = brush.hexed("#f0deb4"), brush.hexed("#c79c5e")
    t = np.clip(0.30 + (0.5 - c) * 0.75 + edge * 0.75, 0, 1)[..., None]
    out = light * (1 - t) + deep * t
    return np.clip(out * (1 + 0.035 * fibre)[..., None], 0, 1)


def board(raw, border):
    """The board of costs: carved gilded frame, a painted strip on top, parchment below for the game's own text."""
    w, h = BOARD
    im = parchment(w, h)
    strip, _ = brush.paint(raw, HAND)
    s = np.asarray(Image.fromarray((strip.clip(0, 1) * 255).astype(np.uint8)).resize((w, round(w * strip.shape[0] / strip.shape[1])), Image.LANCZOS)) / 255.0
    top = np.zeros((h, w, 3))
    n = min(BAND + 60, s.shape[0])
    top[:n] = s[:n]
    # the paint ends in a loose edge of strokes on the skin
    y, x = np.mgrid[0:h, 0:w]
    ragged = BAND + 26 * (brush.cloud((h, w), 70, 5) - 0.5) + 12 * (brush.cloud((h, w), 16, 6) - 0.5)
    k = np.clip((ragged - y) / 5, 0, 1)[..., None]
    im = im * (1 - k) + top * k
    line = np.exp(-((y - ragged) / 5.0) ** 2)[..., None] * 0.55
    im = im * (1 - line) + brush.hexed("#6b3d17") * line
    # the frame in nine parts, so that its carving keeps its shape
    fw, fh = border.shape[1], border.shape[0]
    c = 150
    out = np.zeros((h, w, 4))
    ys, xs = fold(h, fh, c), fold(w, fw, c)
    out = border[ys[:, None], xs[None, :]]
    a = out[..., 3]
    shade = nd.shift(nd.gaussian_filter(a, 12), (10, 7), mode="nearest")
    im = im * (1 - 0.50 * shade)[..., None]
    im = im * (1 - a[..., None]) + out[..., :3] * a[..., None]
    r = 0.048 * fw
    qx, qy = np.abs(x - w / 2 + 0.5) - (w / 2 - r), np.abs(y - h / 2 + 0.5) - (h / 2 - r)
    d = np.hypot(np.clip(qx, 0, None), np.clip(qy, 0, None)) + np.minimum(np.maximum(qx, qy), 0) - r
    return np.dstack([im, np.clip(0.5 - d, 0, 1)])


def fold(n, size, corner):
    """Which pixel of the card's frame stands at each pixel of a side of n: corners as they are, the vine repeated between."""
    wave = 0.115 * g9.W
    middle, room = np.arange(n - 2 * corner), size - 2 * corner
    span = max(1, int((room // 2) // wave) * wave)
    a = corner + middle % span
    b = size - 1 - corner - (len(middle) - 1 - middle) % span
    q = np.where(middle < len(middle) // 2, a, b).astype(int)
    return np.concatenate([np.arange(corner), q, np.arange(size - corner, size)])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--only", default=",".join([*FILES, "back", *(f"award-{k}" for k in AWARDS), "costs"]))
    p.add_argument("--png", action="store_true", help="also the large picture")
    a = p.parse_args()
    f = a.raw / "back-frame.npz"
    border = g9.frame(np.load(f), "dev") if f.exists() else np.zeros((g9.H, g9.W, 4))

    def png(im, name):
        if a.png:
            a.out.mkdir(parents=True, exist_ok=True)
            Image.fromarray((im.clip(0, 1) * 255).round().astype(np.uint8), "RGBA").save(a.out / f"{name}.png")

    for name in a.only.split(","):
        if name.startswith("award-"):
            kind = name[6:]
            source, file = AWARDS[kind]
            for part, sizes in (("", ((512, "2x", 60), (256, "1x", 26))), ("_small", ((128, "2x", 9), (64, "1x", 4)))):
                im = award(np.load(a.raw / f"{source}{part}.npz"), bool(part))
                png(im, name + part)
                for size, tag, limit in sizes:
                    g9.save(g9.shrink(im, size, size, 0.35), a.out / f"awards/{file}{part.replace('_', '-')}@{tag}.webp", limit)
        elif name == "costs":
            im = board(np.load(a.raw / "panel.npz"), border)
            png(im, name)
            for w, tag, limit in ((524, "2x", 60), (262, "1x", 24)):
                g9.save(g9.shrink(im, w, w * BOARD[1] // BOARD[0], 0.2), a.out / f"panels/costs@{tag}.webp", limit)
        else:
            if name == "back":
                im, file = g9.compose(np.zeros((g9.H, g9.W, 3)), g9.frame(np.load(a.raw / "back-x.npz"), "dev")), "back-development"
            else:
                im, file = g9.compose(picture(np.load(a.raw / f"{RAW.get(name, name)}.npz"), name), border), FILES[name]
            png(im, name)
            for w, tag, limit in ((420, "2x", 0), (210, "1x", 1)):
                g9.save(g9.shrink(im, w, w * 3 // 2, 0.25), a.out / f"cards/{file}@{tag}.webp", g9.LIMIT["card"][limit])
