# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.3.5", "numba==0.63.1", "scipy==1.16.3", "pillow==12.0.0"]
# ///
"""Paints the renders, puts the cards in their frame and writes the WebP files.

    uv run --script card.py RAW_FOLDER OUT_FOLDER [--only wood,back] [--hand oil] [--png]
"""
import argparse
import io
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

from paint import cloud, hexed, linear, paint, srgb

RESOURCES = ("wood", "brick", "wool", "wheat", "ore")
# the enamel under the gold is green for the whole deck; the stones in the corners have the colour of the resource
GREEN = "#1d5a34"
ENAMEL = {
    "wood": (GREEN, "#3f9a52"),
    "brick": (GREEN, "#e8542a"),
    "wool": (GREEN, "#f4f0e2"),
    "wheat": (GREEN, "#ffc233"),
    "ore": (GREEN, "#8fc4f2"),
    "back": ("#22693d", "#e0482c"),
}
W, H = 840, 1260
LIMIT = {"card": (60, 22), "icon": (24, 9)}  # KB at 2x and 1x


def sized(a, w, h):
    if a.shape[:2] == (h, w):
        return a
    bands = [np.asarray(Image.fromarray(a[..., k].astype(np.float32)).resize((w, h), Image.LANCZOS)) for k in range(a.shape[2])]
    return np.stack(bands, -1)


def frame(raw, name):
    """The gilded frame in the colours of this card: picture and opacity."""
    c, a, kind = raw["colour"].astype(np.float64), np.clip(raw["alpha"].astype(np.float64), 0, 1), raw["index"]
    a[a < 0.02] = 0
    c = c / np.maximum(a, 0.05)[..., None]
    gold = nd.gaussian_filter((kind == 1).astype(float), 0.6)[..., None]
    c = c * (1 + 1.9 * gold) + linear("#b9852c") * 0.10 * gold  # gold leaf: bright even where it mirrors the dark
    base = linear("#c8c8c8")
    for k, colour in ((2, ENAMEL[name][0]), (3, ENAMEL[name][1])):
        m = nd.gaussian_filter((kind == k).astype(float), 0.6)[..., None]
        shine = np.clip(c - 0.9, 0, 4)
        c = c * (1 - m) + (c / base * linear(colour) * 1.25 + shine * 0.5) * m
    c = srgb(1 - np.exp(-1.35 * c))
    c = c * 0.7 + 0.3 * c * c * (3 - 2 * c)
    c = c * (0.93 + 0.14 * cloud(c.shape[:2], c.shape[1] * 0.2, 11))[..., None]
    return sized(np.dstack([np.clip(c, 0, 1), a]), W, H).clip(0, 1)


def compose(picture, border):
    """The painting lies deeper than its frame, so the frame throws a shadow on it."""
    a = border[..., 3]
    out = sized(picture, W, H)
    shade = nd.shift(nd.gaussian_filter(a, 11), (9, 7), mode="nearest")
    near = nd.gaussian_filter(a, 3)
    out = out * (1 - 0.62 * shade - 0.25 * near * (1 - shade))[..., None]
    out = out * (1 - a[..., None]) + border[..., :3] * a[..., None]
    y, x = np.mgrid[0:H, 0:W]
    r = 0.048 * W
    qx, qy = np.abs(x - W / 2 + 0.5) - (W / 2 - r), np.abs(y - H / 2 + 0.5) - (H / 2 - r)
    d = np.hypot(np.clip(qx, 0, None), np.clip(qy, 0, None)) + np.minimum(np.maximum(qx, qy), 0) - r
    return np.dstack([out, np.clip(0.5 - d, 0, 1)])


def cutout(raw, hand):
    """The object alone, as light on film: picture and opacity."""
    picture, a = paint(raw, hand)
    return np.dstack([picture, np.clip((a - 0.1) / 0.8, 0, 1)])


def contour(im, px, line=None, margin=0.5):
    """Fits the object into a square of px, with a fine line of ink and a pale thread outside it, which keeps dark
    things off dark oak. The same contour as assets/src3d/icons/pack.py: 2 px on 96."""
    line = line or px / 48
    ys, xs = np.nonzero(im[..., 3] > 0.05)
    im = im[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    k = 4 if px < 200 else 2
    f = (px - 2 * margin - 2 * line - 2.2) * k / max(im.shape[:2])
    h, w = max(1, round(im.shape[0] * f)), max(1, round(im.shape[1] * f))
    small = sized(np.dstack([im[..., :3] * im[..., 3:], im[..., 3]]), w, h).clip(0, 1)
    big = np.zeros((px * k, px * k, 4))
    y, x = (px * k - h) // 2, (px * k - w) // 2
    big[y : y + h, x : x + w] = small
    away = nd.distance_transform_edt(big[..., 3] < 0.5)
    for colour, reach, most in ((hexed("#1d1014"), line, 0.92), (hexed("#f4e2b8"), line + 1.1 * px / 96, 0.50)):
        a = np.clip(reach * k + 0.5 - away, 0, 1)[..., None] * most
        big = big + np.dstack([a * colour, a]) * (1 - big[..., 3:])
    return np.dstack([big[..., :3] / np.maximum(big[..., 3:], 1 / 255), big[..., 3]])


def shrink(im, w, h, sharp=0.0):
    a = im[..., 3:]
    small = sized(np.dstack([im[..., :3] * a, a]), w, h).clip(0, 1)
    c = small[..., :3] / np.maximum(small[..., 3:], 1 / 255)
    if sharp:
        c = c + sharp * (c - nd.gaussian_filter(c, (0.9, 0.9, 0)))
    return Image.fromarray((np.dstack([c, small[..., 3]]).clip(0, 1) * 255).round().astype(np.uint8), "RGBA")


def save(im, path, limit):
    path.parent.mkdir(parents=True, exist_ok=True)
    for quality in (90, 86, 82, 78, 74, 70, 66, 62, 58, 54, 50):
        f = io.BytesIO()
        im.save(f, "WEBP", quality=quality, method=6, alpha_quality=90)
        if f.tell() <= limit * 1024:
            path.write_bytes(f.getvalue())
            print(f"{path.name:28} {im.width}x{im.height} {f.tell() / 1024:5.1f} KB, quality {quality}")
            return
    raise SystemExit(f"{path.name}: over {limit} KB")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--only", default=",".join([*RESOURCES, *(f"{r}-icon" for r in RESOURCES), "back"]))
    p.add_argument("--hand", default="master")
    a = p.parse_args()
    border = np.load(a.raw / "frame.npz") if (a.raw / "frame.npz").exists() else None
    for name in a.only.split(","):
        if name.endswith("-icon"):
            im = cutout(np.load(a.raw / f"{name}.npz"), "miniature")
            for size, tag, limit in ((256, "2x", 0), (128, "1x", 1)):
                save(shrink(contour(im, size), size, size, 0.30), a.out / f"resources/{name[:-5]}@{tag}.webp", LIMIT["icon"][limit])
            continue
        if name == "back":
            im = compose(np.zeros((H, W, 3)), frame(np.load(a.raw / "back.npz"), "back"))
        else:
            picture, _ = paint(np.load(a.raw / f"{name}.npz"), a.hand)
            im = compose(picture, frame(border, name) if border is not None else np.zeros((H, W, 4)))
        file = "back-resource" if name == "back" else name
        for w, tag, limit in ((420, "2x", 0), (210, "1x", 1)):
            save(shrink(im, w, w * 3 // 2, 0.25), a.out / f"cards/{file}@{tag}.webp", LIMIT["card"][limit])
