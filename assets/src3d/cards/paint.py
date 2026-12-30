# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.3.5", "numba==0.63.1", "scipy==1.16.3", "pillow==12.0.0"]
# ///
"""Paints a render by hand: strokes of a brush that follow the forms, from wide to fine, then relief and glaze.

    uv run --script paint.py RAW.npz OUT.png [--hand oil]

Every stroke takes its colour from the render, starts where the canvas is most wrong, runs along the form and
stops where the colour or the object changes. That is how it stays a drawing and does not become a filter.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from numba import njit
from PIL import Image
from scipy import ndimage as nd

HANDS = {
    # the hand of the approved Monopolio: the same brush, finer on the hero
    "fine": dict(radii=(26, 13, 6.5, 3.6, 2.1), wrong=(0.0, 0.03, 0.045, 0.045, 0.042), long=(5, 8, 9, 9, 9), jitter=0.028, relief=0.42, load=0.93, hatch=0, line=0.0, steps=0),
    # the cards: an old master. The brush shows on the ground, on walls and cloth; the hero stays crisp
    "master": dict(like="fine", hero=0.40, near=0.70, far=1.0),
    # the icons: a carved and painted miniature. The brush is only in the surface
    "miniature": dict(like="oil", hero=0.12, near=0.12, far=0.12),
    # the same brush everywhere: wide transparent darks, thick lights, bristles that you can see
    "oil": dict(radii=(30, 15, 8, 4.5, 2.6, 1.6), wrong=(0.0, 0.03, 0.055, 0.06, 0.06, 0.07), long=(5, 8, 9, 9, 8, 7), jitter=0.035, relief=0.55, load=0.93, hatch=0, line=0.0, steps=0),
    # panel painter: smooth ground, forms built from thousands of thin hatches, gold on the lights
    "tempera": dict(radii=(24, 11, 5, 2.4), wrong=(0.04, 0.05, 0.05, 0.05), long=(4, 6, 9, 12), jitter=0.02, relief=0.18, load=0.96, hatch=1, line=0.35, steps=0),
    # book painter: few flat tones with clean borders and a dark broken line
    "gouache": dict(radii=(28, 13, 6, 3), wrong=(0.05, 0.06, 0.06, 0.06), long=(4, 5, 6, 6), jitter=0.015, relief=0.12, load=1.0, hatch=0, line=0.75, steps=7),
}


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def hexed(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def linear(h):
    c = hexed(h)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def blur(a, s):
    return nd.gaussian_filter(a, (s, s, 0) if a.ndim == 3 else s, mode="nearest")


def cloud(shape, wave, seed):
    """Soft noise, 0 to 1."""
    r = np.random.default_rng(seed)
    out = 0
    for k, amp in ((1, 1.0), (2, 0.5), (4, 0.25)):
        g = r.normal(size=(int(shape[0] * k / wave) + 4, int(shape[1] * k / wave) + 4))
        out = out + amp * nd.zoom(g, (shape[0] / (g.shape[0] - 3), shape[1] / (g.shape[1] - 3)), order=3)[:shape[0], :shape[1]]
    return np.clip(0.5 + out / 4, 0, 1)


def ground(shape, s):
    """What is behind everything: a light in the dark, low or high as the scene asks."""
    h, w = shape
    y, x = np.mgrid[0:h, 0:w] / w
    b = {"at": (0.5, 0.45), "reach": 0.8, "light": "#8a7a50", "dark": "#1a1712"} | s.get("back", {})
    d = np.hypot((x - b["at"][0]) / 1.0, (y - b["at"][1]) / 1.15) / b["reach"]
    k = np.clip(1 - d, 0, 1) ** 1.4 * (0.75 + 0.5 * cloud(shape, w * 0.42, 3))
    r = np.random.default_rng(4)  # broad strokes, as behind a portrait on a panel
    f = nd.gaussian_filter(r.standard_normal((h, 2 * h)), (h / 200, h / 26))
    f = nd.rotate(f, 28, reshape=False)[:, h // 2 : h // 2 + w]
    k = np.clip(k + b.get("strokes", 0.09) * f / f.std() * (0.4 + k), 0, 1)[..., None]
    return linear(b["dark"]) * (1 - k) + linear(b["light"]) * k


def graded(raw, s):
    """The render as light on film: mist by distance, glow around lamps, tone curve, warm lights, coloured darks."""
    c, a = raw["colour"].astype(np.float64), np.clip(raw["alpha"].astype(np.float64), 0, 1)[..., None]
    back = ground(c.shape[:2], s) if s.get("back") is not None else np.zeros_like(c)
    if "mist" in s:
        m = s["mist"]
        z = np.clip((raw["depth"] - m["from"]) / (m["to"] - m["from"]), 0, 1) ** m.get("curve", 0.6)
        z = np.clip(z * (0.85 + 0.3 * cloud(z.shape, z.shape[1] * 0.5, 8)), 0, 1)[..., None] * m.get("most", 1)
        c = c * (1 - z) + back * a * z  # colour is multiplied by alpha already
    c = c + back * (1 - a)
    for at, reach, turn, power, colour in s.get("rays", ()):  # light between trees or through a door
        h, w = c.shape[:2]
        y, x = np.mgrid[0:h, 0:w] / w
        dx, dy = x - at[0], y - at[1]
        ang = np.arctan2(dy, dx) - np.radians(turn)
        beams = np.clip(np.cos(np.clip(ang * 2.2, -np.pi / 2, np.pi / 2)), 0, 1) * (0.45 + 0.55 * np.sin(ang * 34 + 2 * np.sin(ang * 13)) ** 2)
        k = beams * np.clip(1 - np.hypot(dx, dy) / reach, 0, 1) ** 1.2 * power
        far = np.clip((raw["depth"] - s["mist"]["from"] * 0.9) / 4, 0.12, 1) if "mist" in s else 1
        c = c + (k * far)[..., None] * linear(colour)
    c *= s.get("exposure", 1.0)
    w = c.shape[1]
    bright = np.clip(c - 1.0, 0, 6)
    c = c + s.get("bloom", 0.25) * (blur(bright, w * 0.012) + 0.6 * blur(bright, w * 0.045))
    l = c @ [0.2126, 0.7152, 0.0722]
    curve = lambda v: 1 - np.exp(-1.25 * v)
    each = curve(c)
    whole = c * (curve(l) / (l + 1e-6))[..., None]
    c = srgb(0.55 * each + 0.45 * np.clip(whole, 0, 1))
    k = s.get("contrast", 0.35)
    c = c * (1 - k) + k * c * c * (3 - 2 * c)
    l = (c @ [0.3, 0.59, 0.11])[..., None]
    c = l + (c - l) * s.get("saturation", 1.12)
    dark, light = hexed(s.get("darks", "#2a1c10")), hexed(s.get("lights", "#fff0cf"))
    c = c + (1 - np.clip(l, 0, 1)) ** 3 * dark * 0.30
    c = c * (1 - 0.35 * np.clip(l, 0, 1) ** 2 * (1 - light))
    return np.clip(c, 0, 1)


def directions(ref, raw):
    """The angle of the brush in each place: along edges and around round forms."""
    n = raw["normal"].astype(np.float64)
    n[~np.isfinite(n)] = 0
    xx = yy = xy = 0
    for f, k in ((ref @ [0.3, 0.59, 0.11], 1.0), (n[..., 0], 0.45), (n[..., 1], 0.45), (n[..., 2], 0.45)):
        f = nd.gaussian_filter(f, 1.6)
        gx, gy = nd.sobel(f, 1) * k, nd.sobel(f, 0) * k
        xx, yy, xy = xx + gx * gx, yy + gy * gy, xy + gx * gy
    out = 0
    for s in (3, 9, 27):  # near edges the fine one wins, in calm places the wide one
        a, b, c = (nd.gaussian_filter(v, s) for v in (xx, yy, xy))
        m = np.sqrt((a - b) ** 2 + 4 * c * c) + 1e-9
        out = out + np.stack([(a - b) / m, 2 * c / m]) * np.clip(m / (m + 0.004), 0, 1) * (1 if s > 3 else 2)
    slope = np.radians(-62)  # where nothing tells: the hand's own slope
    out = out + 0.25 * np.array([-np.cos(2 * slope), -np.sin(2 * slope)])[:, None, None]
    return (0.5 * np.arctan2(out[1], out[0]) + np.pi / 2).astype(np.float32)


@njit(cache=True, fastmath=True)
def stroke(canvas, relief, px, py, n, r, colour, load, bristle, bu, bv, dry):
    h, w = relief.shape
    x0, x1 = max(0, int(px[:n].min() - r - 1)), min(w - 1, int(px[:n].max() + r + 2))
    y0, y1 = max(0, int(py[:n].min() - r - 1)), min(h - 1, int(py[:n].max() + r + 2))
    bh, bw = bristle.shape
    total = 0.0
    for i in range(n - 1):
        total += np.hypot(px[i + 1] - px[i], py[i + 1] - py[i])
    total = max(total, 1e-3)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            best, bu_, bv_ = 1e9, 0.0, 0.0
            run = 0.0
            for i in range(n - 1):
                dx, dy = px[i + 1] - px[i], py[i + 1] - py[i]
                l2 = dx * dx + dy * dy + 1e-9
                t = min(1.0, max(0.0, ((x - px[i]) * dx + (y - py[i]) * dy) / l2))
                ex, ey = x - px[i] - t * dx, y - py[i] - t * dy
                d = ex * ex + ey * ey
                if d < best:
                    best, l = d, np.sqrt(l2)
                    bu_, bv_ = run + t * l, (ex * dy - ey * dx) / l
                run += np.sqrt(l2)
            d = np.sqrt(best) / r
            if d >= 1:
                continue
            u = bu_ / total
            hair = bristle[int(bv + (bv_ / r) * 14 + bh) % bh, int(bu + bu_ * 0.35) % bw]
            edge = min(1.0, (1 - d) * (2.2 + min(r, 8) * 0.35)) * (1 if d < 0.7 else 0.55 + 0.45 * hair)
            tail = min(1.0, max(0.0, (1.12 - u - dry * (1 - hair)) * 5))
            head = min(1.0, max(0.0, (u + 0.04 - 0.16 * dry * (1 - hair)) * 14 + 0.15))
            k = load * edge * tail * head * (0.80 + 0.20 * hair)
            shade = 1 + (hair - 0.5) * 0.09
            for c in range(3):
                canvas[y, x, c] += k * (min(1.0, colour[c] * shade) - canvas[y, x, c])
            relief[y, x] += k * (0.35 + 0.65 * hair - relief[y, x])


@njit(cache=True, fastmath=True)
def layer(canvas, relief, ref, angle, ids, finest, r, wrong, longest, load, jitter, bristle, seed):
    np.random.seed(seed)
    h, w = angle.shape
    step = max(2, int(r * 0.85))
    gy, gx = h // step + 1, w // step + 1
    order = np.random.permutation(gy * gx)
    px, py = np.zeros(longest + 2, np.float64), np.zeros(longest + 2, np.float64)
    count = 0
    for o in order:
        y0, x0 = (o // gx) * step, (o % gx) * step
        if y0 >= h or x0 >= w or finest[y0, x0] > r:
            continue
        err, worst, sx, sy, m = 0.0, -1.0, x0, y0, 0
        for y in range(y0, min(h, y0 + step)):
            for x in range(x0, min(w, x0 + step)):
                e = abs(canvas[y, x, 0] - ref[y, x, 0]) * 0.9 + abs(canvas[y, x, 1] - ref[y, x, 1]) * 1.3 + abs(canvas[y, x, 2] - ref[y, x, 2]) * 0.8
                e /= 3
                err += e
                m += 1
                if e > worst:
                    worst, sx, sy = e, x, y
        if err / m < wrong:
            continue
        colour = ref[sy, sx].copy()
        tint, light = np.random.normal(0, jitter), np.random.normal(0, jitter)
        shown = colour.copy()
        for c in range(3):
            shown[c] = min(1.0, max(0.0, colour[c] * (1 + light + tint * (1 - c))))
        # both ways from the start, so that the start is the middle of the stroke
        n, x, y = 0, float(sx), float(sy)
        t = angle[sy, sx] + np.random.normal(0, 0.10)
        lx, ly = np.cos(t), np.sin(t)
        if np.random.random() < 0.5:
            lx, ly = -lx, -ly
        px[0], py[0] = x - lx * r * 0.7, y - ly * r * 0.7
        px[1], py[1] = x, y
        n = 2
        for i in range(longest):
            x, y = x + lx * r * 0.9, y + ly * r * 0.9
            ix, iy = int(x), int(y)
            if ix < 0 or iy < 0 or ix >= w or iy >= h or ids[iy, ix] != ids[sy, sx]:
                break
            a = b = 0.0
            for c in range(3):
                a += abs(ref[iy, ix, c] - colour[c])
                b += abs(ref[iy, ix, c] - canvas[iy, ix, c])
            if i > 1 and a > b + 0.02:
                break
            px[n], py[n] = x, y
            n += 1
            if n >= longest + 1:
                break
            t = angle[iy, ix]
            dx, dy = np.cos(t), np.sin(t)
            if dx * lx + dy * ly < 0:
                dx, dy = -dx, -dy
            lx, ly = 0.45 * lx + 0.55 * dx, 0.45 * ly + 0.55 * dy
            l = np.sqrt(lx * lx + ly * ly) + 1e-9
            lx, ly = lx / l, ly / l
        stroke(canvas, relief, px, py, n, r * (0.8 + 0.4 * np.random.random()), shown, load, bristle, np.random.random() * 400, np.random.random() * 200, 0.45)
        count += 1
    return count


def bristles():
    r = np.random.default_rng(5)
    a = nd.gaussian_filter(r.normal(size=(256, 512)), (0.8, 22), mode="wrap") * 5.5 + nd.gaussian_filter(r.normal(size=(256, 512)), (3, 50), mode="wrap") * 12
    return np.clip(0.55 + 0.30 * a / a.std(), 0, 1).astype(np.float64)


def edges(raw, ref):
    """Where one thing ends and the next begins, 0 to 1."""
    ids = raw["index"].astype(np.float64)
    d = nd.morphological_gradient(ids, size=3) > 0
    n = raw["normal"].astype(np.float64)
    n[~np.isfinite(n)] = 0
    turn = sum(nd.gaussian_gradient_magnitude(n[..., k], 1.4) for k in range(3))
    subject = nd.gaussian_filter((ids >= 10).astype(float), 1)
    return np.clip(nd.gaussian_filter(d.astype(float), 0.9) * 2.0 + np.clip(turn * 1.4 - 0.25, 0, 1), 0, 1) * np.clip(subject * 1.6, 0, 1)


def calm(a, r):
    """Every point takes the calmest of eight pieces of the disc around it (Kuwahara): small marks, firm edges."""
    y, x = np.mgrid[-r : r + 1, -r : r + 1]
    ang, rad = np.arctan2(y, x), np.hypot(x, y)
    lum, num, den = a.sum(-1), 0, 0
    for i in range(8):
        d = np.abs((ang - i * np.pi / 4 + np.pi) % (2 * np.pi) - np.pi)
        k = np.exp(-(rad**2) / (2 * (r * 0.55) ** 2)) * np.clip(1 - d / (np.pi / 4), 0, 1) * (rad <= r)
        k[r, r] = 0.5
        k /= k.sum()
        m = np.stack([nd.convolve(a[..., c], k, mode="nearest") for c in range(3)], -1)
        l1, l2 = nd.convolve(lum, k, mode="nearest"), nd.convolve(lum * lum, k, mode="nearest")
        w = 1 / (1 + (255 * np.sqrt(np.maximum(l2 - l1 * l1, 0)) / 4) ** 4)
        num, den = num + m * w[..., None], den + w[..., None]
    return num / den


def crisp(raw, like, hero, near, far, seed):
    """The render with a calm surface, and over it the strokes: more of them the farther a thing is from the hero.
    A scene can give one object its own share: settings["brush"] = {index: share}."""
    s = json.loads(str(raw["settings"]))
    ref = graded(raw, s)
    scale = ref.shape[1] / 840
    c = 0.45 * ref + 0.55 * calm(ref, max(2, round(3 * scale)))
    strokes, alpha = paint(raw, like, seed)
    ids = raw["index"].astype(np.float64)
    share = np.where(ids >= 10, hero, np.where(ids >= 5, near, far))
    for k, v in s.get("brush", {}).items():
        share = np.where(ids == int(k), v, share)
    share = nd.gaussian_filter(share, 2.0 * scale)[..., None]
    c = c * (1 - share) + strokes * share + 0.6 * share * (1 - share) * (strokes - blur(strokes, 5 * scale))
    step = nd.gaussian_filter((nd.morphological_gradient(ids, size=3) > 0).astype(float), 0.8 * scale) * nd.gaussian_filter((ids >= 5).astype(float), 1)
    dark = 1 - np.clip(blur(ref @ [0.3, 0.59, 0.11], 5 * scale) * 1.5, 0, 0.8)  # the contour is lost in the light
    c = c * (1 - 0.55 * np.clip(step * 1.6, 0, 1) * dark)[..., None]
    c = c + 0.45 * (1 - share) * (c - blur(c, 1.3 * scale))
    return np.clip(c, 0, 1), alpha


def paint(raw, hand="oil", seed=1):
    """Returns the picture, 0 to 1, and its opacity."""
    if "hero" in HANDS[hand]:
        return crisp(raw, seed=seed, **HANDS[hand])
    s, p = json.loads(str(raw["settings"])), HANDS[hand]
    ref = graded(raw, s)
    h, w = ref.shape[:2]
    scale = w / 840
    ids = raw["index"].astype(np.int64)
    angle = directions(ref, raw)
    light = ref @ [0.3, 0.59, 0.11]
    if p["steps"]:
        l = np.clip(blur(light, 2 * scale), 0.01, 1)
        q = l * p["steps"]
        q = (np.floor(q) + np.clip((q - np.floor(q) - 0.5) * 5 + 0.5, 0, 1)) / p["steps"]
        ref = np.clip(nd.median_filter(ref, (int(7 * scale) | 1, int(7 * scale) | 1, 1)) * ((0.3 * light + 0.7 * q) / np.clip(light, 0.05, 1))[..., None], 0, 1)
    # fine brushes only where somebody looks: on the subject and in the light
    near = nd.gaussian_filter(((ids >= 5)).astype(float), 5 * scale)
    finest = np.where(near > 0.25, 0.0, np.where(ids > 0, 7.0, 12.0)) * scale
    toned = hexed(s.get("canvas", "#4a3018"))
    canvas = np.ones_like(ref) * toned * (0.85 + 0.3 * cloud((h, w), 60 * scale, 2))[..., None]
    canvas = 0.55 * canvas + 0.45 * blur(ref, 24 * scale)
    relief, hair = np.zeros((h, w)), bristles()
    for k, (r, wrong, longest) in enumerate(zip(p["radii"], p["wrong"], p["long"])):
        r = r * scale
        if r < 1.2:
            break
        aim = blur(ref, r * 0.35)
        passes = 2 if k == len(p["radii"]) - 1 else 1
        for q in range(passes):
            layer(canvas, relief, aim, angle, ids, finest, r, wrong * (0.75 if q else 1), longest, p["load"], p["jitter"], hair, seed * 100 + 10 * k + q)
    line = edges(raw, ref)
    if p["line"]:
        broken = np.clip(cloud((h, w), 34 * scale, 6) * 2.4 - 0.55, 0, 1)
        canvas *= 1 - (p["line"] * line * broken)[..., None] * (1 - np.array([0.22, 0.13, 0.10]))
    if p["hatch"]:
        hatch(canvas, ref, light, angle, ids, scale, seed)
    # relief: light from the upper left over the thickness of the paint, more in the lights than in the darks
    thick = relief * (0.25 + 0.75 * light)
    gx, gy = nd.sobel(nd.gaussian_filter(thick, 0.7), 1), nd.sobel(nd.gaussian_filter(thick, 0.7), 0)
    canvas *= 1 + p["relief"] * np.clip(-(gx + gy) * 0.16, -0.22, 0.30)[..., None]
    # glaze: a thin warm varnish that pools in the darks
    l = (canvas @ [0.3, 0.59, 0.11])[..., None]
    canvas = canvas * (1 - 0.10 * (1 - l) * (1 - hexed(s.get("glaze", "#ffdca0"))))
    return np.clip(canvas, 0, 1), np.clip(raw["alpha"].astype(np.float64), 0, 1)


def hatch(canvas, ref, light, angle, ids, scale, seed):
    """Thin parallel strokes: light on the lit side, gold on the brightest edges."""
    h, w = light.shape
    rng = np.random.default_rng(seed)
    hair = bristles()
    relief = np.zeros((h, w))
    n = int(h * w / (95 * scale * scale))
    ys, xs = rng.integers(0, h, n), rng.integers(0, w, n)
    soft = nd.gaussian_filter(light, 8 * scale)
    for y, x in zip(ys, xs):
        if ids[y, x] < 5:
            continue
        up = light[y, x] - soft[y, x]
        if abs(up) < 0.02:
            continue
        t = angle[y, x]
        l = rng.uniform(6, 15) * scale
        px, py = x + np.cos(t) * np.linspace(-l, l, 4), y + np.sin(t) * np.linspace(-l, l, 4)
        c = np.clip(ref[y, x] * (1.22 if up > 0 else 0.72) + (np.array([0.10, 0.07, 0.0]) if up > 0.09 else 0), 0, 1)
        stroke(canvas, relief, px, py, 4, 1.35 * scale, c, 0.55, hair, rng.uniform(0, 400), rng.uniform(0, 200), 0.3)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("raw", type=Path)
    a.add_argument("out", type=Path)
    a.add_argument("--hand", default="master", choices=HANDS)
    a = a.parse_args()
    picture, _ = paint(np.load(a.raw), a.hand)
    Image.fromarray((picture * 255).round().astype(np.uint8)).save(a.out)
