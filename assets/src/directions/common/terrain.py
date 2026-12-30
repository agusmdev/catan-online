"""Sculpted terrain, shared by the two directions with volume.

land(terrain, variant, look) returns (height function, props function). `look` carries the palette and
whether shapes are carved (faceted) or thrown (round), so one landscape can be cut in wood or glazed.
"""
import math

import numpy as np

from .kit import edge_distance, fbm, lin, mix, smoothstep
from .layout import ROBBER_SPOT, TOKEN


def blend(a, b, t):
    a, b = (np.array(lin(c)) if isinstance(c, str) else c for c in (a, b))
    return a + (b - a) * np.asarray(t)[..., None]


def clear(x, y, inner=0.34, outer=0.50):
    """0 under the token and along the rim where roads lie, 1 where land may rise."""
    d = np.hypot(x - TOKEN[0], y - TOKEN[1])
    return smoothstep(inner, outer, d) * smoothstep(0.07, 0.24, edge_distance(x, y))


def scatter(rng, n, gap, keep=(), y_min=-0.62, inner=0.42, edge=0.17, region=None):
    """Random spots that avoid the token, corners, roads and the spots in keep (x, y, radius)."""
    out = []
    for _ in range(4000):
        if len(out) == n:
            break
        x, y = rng.uniform(-0.8, 0.8), rng.uniform(y_min, 0.86)
        if edge_distance(np.array(x), np.array(y)) < edge or math.hypot(x - TOKEN[0], y - TOKEN[1]) < inner:
            continue
        if y < TOKEN[1] + 0.12 and abs(x) < 0.56:  # nothing tall may stand in front of the number
            continue
        if any(math.hypot(x - math.cos(a), y - math.sin(a)) < 0.33 for a in np.radians(np.arange(30, 390, 60))):
            continue
        if any(math.hypot(x - a, y - b) < c for a, b, c in keep) or any(math.hypot(x - a, y - b) < gap for a, b in out):
            continue
        if region and not region(x, y):
            continue
        out.append((x, y))
    return sorted(out, key=lambda p: -p[1])


# ---- props ----
def conifer(b, h, look, rng):
    c = look["pines"][rng.integers(len(look["pines"]))]
    if look["round"]:
        prof = [(0.30, 0.0), (0.345, 0.05), (0.33, 0.14), (0.27, 0.34), (0.19, 0.58), (0.10, 0.80), (0.04, 0.94), (0, 1.0)]
        b.at(0, 0, 0.10 * h, s=h).lathe(prof, c, 20)
        b.lathe([(0.055 * h, -0.05), (0.05 * h, 0.14 * h)], look["trunk"], 10)
        return
    b.lathe([(0.06 * h, -0.05), (0.05 * h, 0.2 * h)], look["trunk"], 6, smooth=False)
    turn = rng.uniform(0, 6)
    for i, (r, z, t) in enumerate([(0.36, 0.13, 0.42), (0.285, 0.38, 0.34), (0.19, 0.62, 0.38)]):
        b.at(0, 0, z * h, turn + i * 0.4).lathe([(r * h * 0.86, 0), (r * h, 0.035 * h), (0, t * h)], mix(c, look["pine_tip"], i * 0.18), 7, smooth=False)


def oak(b, h, look, rng):
    c = look["oaks"][rng.integers(len(look["oaks"]))]
    b.lathe([(0.10 * h, -0.05), (0.06 * h, 0.25 * h), (0.08 * h, 0.5 * h)], look["trunk"], 8, smooth=look["round"])
    blobs = [(0, 0, 0.66, 0.33), (0.2, -0.06, 0.55, 0.22), (-0.2, 0.02, 0.57, 0.23), (0.02, -0.16, 0.52, 0.2)]
    for i, (x, y, z, r) in enumerate(blobs):
        seg = 20 if look["round"] else 9
        b.at(x * h, y * h, z * h, i).ball((r * h, r * h, r * h * 0.9), mix(c, look["pine_tip"], 0.12 * (i % 3)), seg, smooth=look["round"], jitter=0 if look["round"] else 0.12, seed=i)


def sheep(b, s, look, rng, black=False):
    wool, skin = (look["skin"], look["skin"]) if black else (look["wool"], look["skin"])
    rnd = look["round"]
    for x in (-0.24, 0.22):
        for y in (-0.14, 0.14):
            b.at(x * s, y * s, 0).lathe([(0.055 * s, -0.04), (0.05 * s, 0.3 * s)], skin, 6, smooth=rnd)
    if rnd:
        b.at(0, 0, 0.44 * s).ball((0.44 * s, 0.32 * s, 0.31 * s), wool, 20)
    else:
        for i, (x, y, z, r) in enumerate([(-0.2, 0, 0.45, 0.29), (0.14, 0, 0.47, 0.29), (-0.03, -0.1, 0.5, 0.27), (-0.03, 0.1, 0.5, 0.27)]):
            b.at(x * s, y * s, z * s, i).ball(r * s, wool, 8, smooth=False, jitter=0.08, seed=i)
    b.at(0.47 * s, 0, 0.56 * s, ry=0.5).ball((0.17 * s, 0.115 * s, 0.12 * s), skin, 12 if rnd else 7, smooth=rnd)
    for y in (-0.13, 0.13):
        b.at(0.40 * s, y * s, 0.62 * s, rx=0.4 if y > 0 else -0.4).ball((0.05 * s, 0.09 * s, 0.03 * s), skin, 8, smooth=rnd)


def sheaf(b, h, look, rng):
    """Tied bundle: stalks splay out and every one ends in a plump ear."""
    rnd = look["round"]
    b.lathe([(0.15 * h, -0.02), (0.085 * h, 0.40 * h), (0.15 * h, 0.72 * h)], mix(look["sheaf"], look["furrow"] if "furrow" in look else look["sheaf"], 0.35), 12 if rnd else 8, smooth=rnd)
    b.at(0, 0, 0.36 * h, s=h).lathe([(0.10, 0), (0.125, 0.03), (0.125, 0.09), (0.10, 0.12)], look["band"], 16 if rnd else 9, smooth=rnd)
    turn = rng.uniform(0, 1)
    for k in range(13):
        ring, n = (0.0, 1) if k == 0 else (0.135, 4) if k < 5 else (0.27, 8)
        a = turn + 2 * math.pi * k / n + ring * 3
        x, y, z = ring * math.cos(a) * h, ring * math.sin(a) * h, (0.98 - ring * 0.55) * h
        ear = b.at(x, y, z, a, ry=ring * 3.0)
        ear.ball((0.050 * h, 0.050 * h, 0.15 * h), mix(look["sheaf"], "#ffffff", 0.12 * (k % 2)), 10 if rnd else 6, smooth=rnd)


def bricks(b, look, rng, rows=(4, 3, 2)):
    w, d, h = 0.115, 0.075, 0.052
    for k, n in enumerate(rows):
        for i in range(n):
            for j in range(2):
                c = look["bricks"][rng.integers(len(look["bricks"]))]
                b.at((i - (n - 1) / 2) * (w + 0.008), (j - 0.5) * (d + 0.008), k * (h + 0.003)).box(w, d, h, c)


def kiln(b, look, rng):
    c = look["bricks"][0]
    seg, rnd = (24, True) if look["round"] else (10, False)
    b.lathe([(0.21, -0.05), (0.205, 0.10), (0.17, 0.22), (0.10, 0.31), (0.075, 0.40), (0.09, 0.42), (0.055, 0.42), (0.05, 0.36)], c, seg, smooth=rnd)
    b.at(0, -0.17, 0.0, rx=-0.10).prism(arch(0.075, 0.09), -0.0, 0.05, look["dark"])
    b.at(0, -0.20, 0.0, rx=math.pi / 2).prism(arch(0.075, 0.10), -0.03, 0.03, look["dark"], "dark")


def arch(w, h, n=8):
    """Doorway outline: straight sides with a round top."""
    return [(-w, 0), (w, 0)] + [(w * math.cos(math.pi * i / n), h + w * math.sin(math.pi * i / n)) for i in range(n + 1)]


def logs(b, look, rng):
    for x, z in ((-0.075, 0.035), (0, 0.035), (0.075, 0.035), (-0.038, 0.10), (0.038, 0.10), (0, 0.165)):
        p = b.at(x, 0, z, rx=math.pi / 2)
        p.lathe([(0.036, -0.13), (0.036, 0.13)], look["trunk"], 9, smooth=look["round"])
        p.lathe([(0.028, 0.1302), (0.0, 0.1312)], look["cut"], 9)


def fence(b, pts, look):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        a, n = math.atan2(y1 - y0, x1 - x0), math.hypot(x1 - x0, y1 - y0)
        p = b.at((x0 + x1) / 2, (y0 + y1) / 2, 0, a)
        p.box(0.03, 0.035, 0.15, look["cut"], base=-0.04)
        for z in (0.045, 0.085):
            p.box(n, 0.016, 0.022, look["cut"], base=z)


def windmill(b, look, rng):
    rnd = look["round"]
    b.lathe([(0.14, -0.05), (0.10, 0.30)], look["wall"], 20 if rnd else 8, smooth=rnd)
    b.at(0, 0, 0.30).lathe([(0.125, 0), (0, 0.13)], look["mill_roof"], 20 if rnd else 8, smooth=rnd)
    hub = b.at(0, -0.125, 0.29, rx=math.pi / 2 - 0.12)
    hub.lathe([(0.022, -0.03), (0.022, 0.03)], look["trunk"], 8)
    for i in range(4):
        v = hub.at(0, 0, 0.012, math.radians(28 + 90 * i))
        v.at(0.11, 0, 0).box(0.22, 0.014, 0.012, look["trunk"])
        v.at(0.13, 0.028, 0).box(0.16, 0.05, 0.008, look["sail"])


def boulder(b, r, look, rng, col=None):
    b.at(0, 0, r * 0.35, rng.uniform(0, 6)).ball((r, r * 0.8, r * 0.7), col or look["rock"][1], 16 if look["round"] else 7, smooth=look["round"], jitter=0 if look["round"] else 0.2, seed=int(r * 1e4))


def ruin(b, look):
    for x, h, y in ((-0.2, 0.36, 0.02), (0.02, 0.42, 0.05), (0.24, 0.2, 0.0)):
        p = b.at(x, y, 0)
        p.box(0.13, 0.13, 0.05, look["stone"], base=-0.02)
        p.lathe([(0.05, 0.03), (0.043, h)], look["stone"], 18 if look["round"] else 8, smooth=look["round"])
        if h > 0.3:
            p.box(0.125, 0.125, 0.045, look["stone"], base=h)
    b.at(-0.09, 0.035, 0.42 - 0.01, ry=-0.24).box(0.36, 0.10, 0.05, look["stone"])


# ---- landscapes ----
def land(terrain, v, look):
    return dict(forest=forest, pasture=pasture, fields=fields, hills=hills, mountains=mountains, desert=desert)[terrain](v, look, np.random.default_rng(100 + v * 7 + len(terrain)))


def forest(v, look, rng):
    def h(x, y):
        n = fbm(x * 3 + v * 9, y * 3, 3)
        return (0.035 * n + 0.03) * clear(x, y), blend(look["forest"][0], look["forest"][1], smoothstep(-0.5, 0.6, n))

    def props(b):
        spot = [(-0.33, 0.30, 0.30), (0.34, 0.36, 0.30), (0.0, 0.42, 0.34), (-0.3, 0.2, 0.0)][v]
        keep = [spot]
        n = (15, 10, 13, 12)[v]
        for i, (x, y) in enumerate(scatter(rng, n, (0.19, 0.24, 0.2, 0.215)[v], keep, y_min=-0.45)):
            size = rng.uniform(0.42, 0.58) * (0.72 if y < -0.1 else 1)
            (oak if v == 1 and i % 4 != 3 or v == 3 and i % 3 == 0 else conifer)(b.at(x, y, 0.02), size * (1.05 if v != 1 else 0.95), look, rng)
        if v == 0:
            logs(b.at(spot[0], spot[1] - 0.05, 0.01, 1.0, 1.05), look, rng)
        if v == 1:
            logs(b.at(spot[0], spot[1] - 0.06, 0.01, -0.9, 0.9), look, rng)
        if v == 2:  # a standing stone in a glade
            b.at(0, 0.36, 0, 0.2).box(0.17, 0.11, 0.46, look["stone"], top=0.62, base=-0.03)
            boulder(b.at(0.16, 0.28), 0.06, look, rng)

    return h, props


def pasture(v, look, rng):
    pond = [None, (-0.34, 0.33), None, (0.33, 0.36)][v]

    def h(x, y):
        z = (0.085 + 0.10 * fbm(x * 1.7 + v * 5, y * 1.7, 11 + v, 2)) * clear(x, y)
        n = fbm(x * 5, y * 5, 21 + v)
        col = blend(look["pasture"][0], look["pasture"][1], smoothstep(-0.5, 0.5, n))
        if pond:
            d = np.hypot((x - pond[0]) / 1.35, y - pond[1]) + 0.02 * n
            z = np.where(d < 0.16, 0.012, z * smoothstep(0.15, 0.30, d) + 0.012)
            col = blend(col, look["bank"], smoothstep(0.205, 0.175, d))
            col = blend(col, look["water"], smoothstep(0.165, 0.15, d))
        return z, col

    def props(b):
        keep = [(*pond, 0.36)] if pond else []
        flock = [
            [(-0.36, 0.34, 0.4), (0.06, 0.50, 2.9), (0.40, 0.33, 3.5), (0.03, 0.17, 0.2)],
            [(0.18, 0.46, 2.8), (0.44, 0.22, 3.6), (0.08, 0.17, 0.3)],
            [(-0.28, 0.17, 0.3), (0.05, 0.36, 3.3), (0.36, 0.17, 2.6), (0.12, 0.62, 0.1), (-0.17, 0.5, 5.9)],
            [(-0.36, 0.30, 0.2), (-0.03, 0.22, 3.0), (-0.12, 0.54, 0.5)],
        ][v]
        for i, (x, y, a) in enumerate(flock):
            sheep(b.at(x, y, 0.07, a), 0.30, look, rng, black=(i == 2 and v in (0, 2)))
        if v == 0:
            fence(b, [(-0.62, 0.12), (-0.56, 0.30), (-0.46, 0.50), (-0.28, 0.63), (-0.08, 0.70)], look)
        if v == 2:
            fence(b, [(0.62, -0.05), (0.61, 0.14), (0.56, 0.32), (0.42, 0.47)], look)
        if v == 1:
            oak(b.at(-0.50, 0.02, 0.03), 0.34, look, rng)
        if v == 3:
            oak(b.at(0.55, 0.04, 0.02), 0.32, look, rng)
        for x, y in scatter(rng, 9, 0.16, keep + [(a, c, 0.2) for a, c, _ in flock]):
            b.at(x, y, 0.02).ball((0.035, 0.035, 0.03), look["bush"], 7, smooth=look["round"])

    return h, props


def fields(v, look, rng):
    a = math.radians((18, -32, 62, -8)[v])

    def h(x, y):
        u, w = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)
        plot = np.floor((u + 0.13) / 0.46).astype(int) + 2 * (w > (0.12, 0.2, 0.0, 0.25)[v])
        cross = plot % 2 == 0
        t = np.where(cross, w, u) * (2 * math.pi / 0.105)
        ridge = 0.5 + 0.5 * np.cos(t)
        tall = np.array([0.075, 0.045, 0.10, 0.06, 0.085])[(plot + v) % 5]
        gap = np.minimum(np.abs((u + 0.13) / 0.46 % 1 - 0.5), 9)
        path = smoothstep(0.5, 0.455, gap) * smoothstep(0.0, 0.025, np.abs(w - (0.12, 0.2, 0.0, 0.25)[v]))
        m = clear(x, y, 0.33, 0.40) * path
        z = tall * (0.45 + 0.55 * ridge**0.7) * m
        base = np.array([lin(c) for c in look["fields"]])[(plot + v) % len(look["fields"])]
        col = blend(blend(base, look["furrow"], (1 - ridge) * 0.62), look["track"], 1 - m)
        return z, col

    def props(b):
        if v == 1:
            windmill(b.at(-0.30, 0.34, 0.03, 0.25, 1.25), look, rng)
        spots = [
            [(-0.36, 0.30), (0.0, 0.47), (0.36, 0.28), (0.02, 0.14)],
            [(0.18, 0.50), (0.42, 0.28), (0.14, 0.17)],
            [(-0.42, 0.16), (-0.2, 0.42), (0.12, 0.56), (0.42, 0.34), (0.14, 0.17)],
            [(-0.28, 0.44), (0.32, 0.45), (0.0, 0.2)],
        ][v]
        for x, y in sorted(spots, key=lambda p: -p[1]):
            sheaf(b.at(x, y, 0.03), rng.uniform(0.38, 0.44), look, rng)
            if v == 3:
                sheaf(b.at(x + 0.13, y - 0.05, 0.03), 0.34, look, rng)

    return h, props


def hills(v, look, rng):
    mounds = [
        [(-0.30, 0.34, 0.36, 0.34), (0.26, 0.47, 0.33, 0.30), (0.52, 0.10, 0.2, 0.12)],
        [(0.28, 0.33, 0.40, 0.38), (-0.22, 0.56, 0.24, 0.22)],
        [(0.0, 0.44, 0.44, 0.36), (-0.52, 0.10, 0.22, 0.15), (0.54, 0.12, 0.2, 0.13)],
    ][v]

    def h(x, y):
        n = fbm(x * 4, y * 4, 31 + v)
        z = 0 * x
        for mx, my, r, k in mounds:
            d = np.hypot(x - mx, (y - my) * 1.1) / r + 0.10 * n
            z = np.maximum(z, k * smoothstep(1.0, 0.12, d))
        steps = 0.075
        q = z / steps
        z = steps * (np.floor(q) + smoothstep(0.62, 0.98, q - np.floor(q)))  # cut terraces
        z *= clear(x, y, 0.33, 0.42)
        bands = np.array([lin(c) for c in look["hills"]])[np.clip(np.floor(z / steps + 0.35).astype(int), 0, len(look["hills"]) - 1)]
        return z + 0.008 * n, blend(bands, look["hills"][0], 0.25 * smoothstep(0, 0.6, n))

    def props(b):
        if v == 0:
            bricks(b.at(0.10, 0.12, 0.015, 0.12, 1.1), look, rng)
        if v == 1:
            kiln(b.at(-0.30, 0.20, 0.01, 0, 1.12), look, rng)
            bricks(b.at(0.05, 0.11, 0.01, -0.3), look, rng, (2, 1))
        if v == 2:
            bricks(b.at(-0.27, 0.12, 0.01, -0.2, 1.05), look, rng, (3, 2))
            bricks(b.at(0.26, 0.12, 0.01, 0.25, 1.05), look, rng, (2, 2, 1))
        for x, y in scatter(rng, 5, 0.22, [(m[0], m[1], m[2] * 0.9) for m in mounds] + [(0, 0.12, 0.3), (-0.3, 0.2, 0.3)]):
            b.at(x, y, 0.01).ball(0.05, look["bush"], 8, smooth=look["round"])

    return h, props


def mountains(v, look, rng):
    peaks = [
        [(0.02, 0.40, 0.56, 0.86), (-0.44, 0.24, 0.32, 0.42), (0.46, 0.24, 0.34, 0.46)],
        [(-0.27, 0.36, 0.46, 0.76), (0.29, 0.40, 0.44, 0.64), (0.55, 0.08, 0.2, 0.2)],
        [(0.28, 0.36, 0.48, 0.80), (-0.20, 0.50, 0.36, 0.54), (-0.50, 0.18, 0.28, 0.34)],
    ][v]

    def h(x, y):
        n, z = fbm(x * 5 + v, y * 5, 41 + v), 0 * x
        for i, (px, py, r, k) in enumerate(peaks):
            an = np.arctan2(y - py, x - px)
            d = np.hypot(x - px, y - py) / r
            ridges = 1 + (0.17 if not look["round"] else 0.10) * np.cos(an * (5 + i) + i * 2 + v) + 0.12 * n
            s = np.clip(1 - d * ridges, 0, 1)
            z = np.maximum(z, k * (s**1.12 if not look["round"] else smoothstep(0, 1, s * 0.93) ** 0.86))
        z = z * clear(x, y, 0.33, 0.44)
        rock = blend(look["rock"][0], look["rock"][1], smoothstep(0.0, 0.42, z + 0.07 * n))
        return z, blend(rock, look["snow"], smoothstep(0.33, 0.37, z + 0.10 * n))

    def props(b):
        if v == 1:  # mine entrance
            p = b.at(0.02, 0.10, 0.0)
            p.at(0, 0.03, 0, rx=math.pi / 2).prism(arch(0.075, 0.09), -0.10, 0.02, look["dark"], "dark")
            for x in (-0.09, 0.09):
                p.at(x, -0.01, 0).box(0.035, 0.05, 0.19, look["trunk"])
            p.at(0, -0.01, 0.17).box(0.26, 0.055, 0.04, look["trunk"])
        spots = scatter(rng, 7, 0.14, [(p[0], p[1], p[2] * 0.85) for p in peaks])
        for x, y in spots:
            boulder(b.at(x, y), rng.uniform(0.045, 0.075), look, rng)

    return h, props


def desert(v, look, rng):
    def h(x, y):
        n = fbm(x * 1.6, y * 1.6, 51, 2)
        t = (y + 0.35 * x + 0.22 * n) / 0.30
        f = t - np.floor(t)
        dune = np.where(f < 0.72, smoothstep(0, 0.72, f), smoothstep(1.0, 0.72, f))
        rip = 0.006 * np.sin((x * 0.5 - y + 0.12 * n) * 75)
        e = smoothstep(0.07, 0.26, edge_distance(x, y))
        return (0.02 + 0.13 * dune + rip) * e, blend(look["desert"][0], look["desert"][1], dune * 0.9)

    def props(b):
        ruin(b.at(0.02, 0.22, 0.08, -0.12, 1.12), look)
        for x, y, r in ((-0.42, -0.12, 0.08), (0.38, -0.32, 0.06), (0.46, -0.24, 0.045)):
            boulder(b.at(x, y, 0.05), r, look, rng, look["stone"])
        b.at(-0.22, -0.42, 0.07, 0.6, rx=math.pi / 2).lathe([(0.05, -0.13), (0.045, 0.12)], look["stone"], 14 if look["round"] else 8, smooth=look["round"])

    return h, props
