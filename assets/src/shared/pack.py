# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow==12.0.0", "numpy==2.3.5"]
# ///
"""Raw render -> outline, shadow, 1x and 2x WebP, and one small JSON file per sprite."""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shared import spec

raw, out = sys.argv[1:3]
rgb = lambda h: np.array([int(h[i : i + 2], 16) for i in (1, 3, 5)], float) / 255


def shift(a, dx, dy):
    b = np.zeros_like(a)
    h, w = a.shape
    b[max(0, dy) : h + min(0, dy), max(0, dx) : w + min(0, dx)] = a[max(0, -dy) : h + min(0, -dy), max(0, -dx) : w + min(0, -dx)]
    return b


def grow(alpha, r):
    """Widen a silhouette by r pixels with a soft edge."""
    n, best = math.ceil(r + 1), alpha.copy()
    for dy in range(-n, n + 1):
        for dx in range(-n, n + 1):
            k = min(1.0, max(0.0, r + 0.5 - math.hypot(dx, dy)))
            if k > 0:
                best = np.maximum(best, shift(alpha, dx, dy) * k)
    return best


def over(rgba, col, alpha):
    """Put a flat colour with this alpha under the image."""
    a = rgba[..., 3:]
    o = a + alpha[..., None] * (1 - a)
    c = (rgba[..., :3] * a + rgb(col) * alpha[..., None] * (1 - a)) / np.maximum(o, 1e-6)
    return np.dstack([c, o])


def save(rgba, meta, name, suffix=""):
    layer = meta["layer"]
    path = os.path.join(out, name + suffix)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im = Image.fromarray((np.clip(rgba, 0, 1) * 255 + 0.5).astype("uint8"), "RGBA")
    if layer == "table":
        im = im.convert("RGB")
    sizes = {}
    scales = {"1x": 1} if meta["preview"] else {"1x": 2, "2x": 1}
    for i, (tag, k) in enumerate(scales.items()):
        limit = spec.LIMIT_KB[layer][i]
        q = meta["quality"]
        small = im if k == 1 else im.resize((im.width // k, im.height // k), Image.Resampling.BOX, reducing_gap=None)
        while True:
            small.save(f"{path}@{tag}.webp", quality=q, method=6, alpha_quality=90)
            sizes[tag] = round(os.path.getsize(f"{path}@{tag}.webp") / 1024, 1)
            if sizes[tag] <= limit or q <= 62:
                break
            q -= 4
        if sizes[tag] > limit:
            sys.exit(f"pack: {name}{suffix}@{tag} is {sizes[tag]} KB, the limit for {layer} is {limit} KB")
    json.dump({"layer": layer, "box": [round(v, 5) for v in meta["box"]], "kb": sizes}, open(path + ".json", "w"))
    print(f"{name + suffix:28} {'  '.join(f'{t} {s:6.1f} KB' for t, s in sizes.items())}")


for f in sorted(os.listdir(raw)):
    if not f.endswith(".json"):
        continue
    meta = json.load(open(os.path.join(raw, f)))
    im = np.asarray(Image.open(os.path.join(raw, f[:-5] + ".png")).convert("RGBA"), float) / 255
    W = meta["px"]
    if meta["clip"]:  # exact hexagon, so neighbours meet without a gap or an overlap
        h, w = im.shape[:2]
        ss = 4
        y, x = np.mgrid[0 : h * ss, 0 : w * ss]
        x, y = (x + 0.5) / ss / W + meta["box"][0], (y + 0.5) / ss / W + meta["box"][1]
        inside = (np.abs(x) <= 0.5) & (np.abs(y) <= spec.HALF_H * (1 - np.abs(x)))
        im = im.copy()
        im[..., 3] = inside.reshape(h, ss, w, ss).mean((1, 3))
    if meta["outline"]:
        k, body = meta["outline"], im[..., 3].copy()
        im = over(im, spec.INK, grow(body, spec.INK_LINE * k * W))
        im = over(im, spec.VELLUM, grow(body, (spec.INK_LINE + spec.VELLUM_LINE) * k * W))
    save(im, meta, meta["name"])
    if meta["halo"]:
        pad = math.ceil(0.07 * W / 2) * 2
        a = np.pad(im[..., 3], pad)
        glow = over(np.zeros((*a.shape, 4)), spec.SELECTED, grow(a, 0.040 * W))
        glow = over(glow, spec.INK, grow(a, 0.052 * W))
        b, d = meta["box"], pad / W
        save(glow, dict(meta, box=[b[0] - d, b[1] - d, b[2] + d, b[3] + d]), meta["halo"])
    if meta["shadow"]:
        pad = math.ceil((spec.SHADOW_LENGTH + 0.03) * W / 2) * 2
        a = np.pad(im[..., 3], pad)
        cast, n = np.zeros_like(a), math.ceil(spec.SHADOW_LENGTH * W)
        for i in range(n + 1):  # falls to the lower right, away from the key light
            cast = np.maximum(cast, shift(a, round(i * 0.78), round(i * 0.62)) * (1 - 0.35 * i / n))
        for _ in range(3):  # slightly soft edge
            for ax in (0, 1):
                cast = (np.roll(cast, 1, ax) + 2 * cast + np.roll(cast, -1, ax)) / 4
        dark = np.dstack([np.broadcast_to(rgb(spec.INK), (*cast.shape, 3)), cast * spec.SHADOW_ALPHA])
        b, d = meta["box"], pad / W
        save(dark, dict(meta, box=[b[0] - d, b[1] - d, b[2] + d, b[3] + d]), meta["name"], "-shadow")
