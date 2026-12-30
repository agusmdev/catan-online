"""Wood: an axe that stands in the front log, a pile with its rings towards you, and a forest that goes away in the mist."""
import numpy as np
from kit import *


def rings(seed, size=1024):
    """The sawn end of a log. Returns colour and height."""
    r = rng(seed)
    y, x = np.mgrid[-1:1:size * 1j, -1:1:size * 1j]
    cx, cy = r.uniform(-0.09, 0.09, 2)
    a, d = np.arctan2(y - cy, x - cx), np.hypot(x - cx, y - cy)
    d = d * (1 + sum(r.uniform(0.004, 0.022) * np.cos(k * a + r.uniform(0, 6.3)) for k in (1, 2, 3, 5, 8)) * (0.4 + d))
    d += 0.012 * noise(x.shape, (9, 9), seed + 1, 3)
    widths = r.uniform(0.5, 1.6, 13)
    edges = np.concatenate([[0], np.cumsum(widths)])
    edges = edges / edges[-1] * 1.02
    k = np.clip(np.searchsorted(edges, d) - 1, 0, 12)
    inside = np.clip((d - edges[k]) / (edges[k + 1] - edges[k]), 0, 1)  # 0 spring wood, 1 autumn wood
    dark = inside**2.6
    heart = np.clip((0.44 + 0.07 * noise(x.shape, (6, 6), seed + 2, 2) - d) / 0.14, 0, 1)[..., None]
    c = np.array([0.97, 0.89, 0.72]) * (1 - heart) + np.array([0.66, 0.43, 0.25]) * heart
    c = c * (1 - 0.55 * dark[..., None] * np.array([0.7, 1.0, 1.25]))
    c *= (1 + 0.07 * noise(x.shape, (60, 5), seed + 3, 3) + 0.05 * noise(x.shape, (6, 6), seed + 4, 3))[..., None]
    h = 0.5 - 0.25 * dark + 0.12 * noise(x.shape, (90, 4), seed + 5, 2)
    for _ in range(3):  # cracks from the heart
        at, reach, wide = r.uniform(-np.pi, np.pi), r.uniform(0.45, 1.0), r.uniform(0.014, 0.030)
        off = np.abs((a - at - 0.10 * np.sin(d * 9 + at) + np.pi) % (2 * np.pi) - np.pi) * d
        crack = np.clip(1 - off / (wide * np.clip(1.15 - d / reach, 0, 1) + 1e-6), 0, 1) * (d < reach)
        c *= 1 - 0.80 * crack[..., None]
        h -= 0.4 * crack
    rim = np.clip((d - 0.955) / 0.03, 0, 1)[..., None]
    c = c * (1 - rim) + np.array([0.27, 0.15, 0.08]) * rim
    return np.clip(c, 0, 1), np.clip(h, 0, 1)


def bark(name, mossy=False):
    """Warm brown: dark in the furrows, light on the ridges. Moss on one log only: green is the forest's colour."""
    m = Mat(name)
    m.texture("bark_brown_02", (2.0, 1.0, 1), strength=1.6)
    deep = m.picture(bpy.data.images.load(str(CACHE / "bark_brown_02/disp.jpg"), check_existing=True), m.coords((2.0, 1.0, 1)), False)
    brown = m.ramp(deep, (0.18, "#2e180c"), (0.42, "#80502c"), (0.72, "#d09c68"))
    c = m.mix(0.82, m.adjust(m.colour, saturation=0.35, value=1.2), brown)
    if mossy:
        patch = m.times(m.upward(0.35, 0.9), m.ramp(m.noise(1.3, 5, 0.6), (0.52, "#000000"), (0.60, "#ffffff")))
        c = m.mix(patch, c, m.ramp(m.noise(26, 4), (0.3, "#4a5a1c"), (0.7, "#8f9c3c")))
    m.to(c)
    m.bump(m.noise(40, 3), 0.25, 0.02)
    return m.finish(wash=1.0, edge=0.45, reach=0.16, width=0.03).m


def pile(radii, start, gap=0.03):
    """Round things that rest on each other: `radii` is (row below, row above). Returns x, z, radius."""
    out, x = [], start
    low = []
    for k, r in enumerate(radii[0]):
        if k:
            x += 2 * np.sqrt(r * radii[0][k - 1]) + gap
        low.append((x, r, r))
    for (x0, z0, r0), (x1, z1, r1), r in zip(low, low[1:], radii[1]):
        a, b = r0 + r, r1 + r
        dx, dz = x1 - x0, z1 - z0
        d = np.hypot(dx, dz)
        t = (a * a - b * b + d * d) / (2 * d)
        h = np.sqrt(a * a - t * t)
        out.append((x0 + (t * dx - h * dz) / d, z0 + (t * dz + h * dx) / d - 0.03, r))
    return low + out


def log(name, length, radius, seed, skin):
    """Along Y. The end that you see is at y = 0."""
    rows, cols = 320, 220
    tall = height_of("bark_brown_02", rows, cols)
    r = radius * (1 + 0.085 * noise((rows, cols), (4, 1), seed, 2, True) + 0.13 * (np.roll(tall, seed * 37, 0) - 0.6))
    a = np.linspace(0, 2 * np.pi, rows, endpoint=False)
    y = np.linspace(0, length, cols)
    r[:, 0] *= 0.955
    r[:, 1] *= 0.985
    pts = np.stack([np.cos(a)[:, None] * r, np.broadcast_to(y, r.shape), np.sin(a)[:, None] * r], -1)
    side = surface(name, pts, (length / (2 * np.pi * radius) * 2, 1), True, [skin])
    c, h = rings(seed)
    end = Mat(f"end{seed}", rough=0.62)
    end.to(end.picture(image(f"rings{seed}", c)))
    end.bump(end.picture(image(f"ringsh{seed}", h, False), colour=False), 0.5, 0.03 * radius)
    end.finish(wash=0.8, edge=0.5, reach=0.12, width=0.03, uneven=0.35)
    ks = np.linspace(0, 1, 24)
    disc = pts[:, 0][:, None] * ks[None, :, None]
    disc[..., 1] = -0.004 * radius + 0.018 * radius * noise(disc.shape[:2], (3, 2), seed + 9, 2, True) * (1 - ks**6)
    back = disc.copy()
    back[..., 1] = length
    uv = np.stack([0.5 + 0.5 * np.cos(a)[:, None] * ks, 0.5 + 0.5 * np.sin(a)[:, None] * ks], -1)
    face = mesh(f"{name}end", disc.reshape(-1, 3), grid_faces(rows, 24, True), uv.reshape(-1, 2), [end.m])
    return join([side, face], name)


def split(name, length, radius, seed, skin):
    """Half a log, as the axe leaves it: bark on the round side, pale torn wood on the flat one. Along Y, flat side up."""
    rows, cols = 130, 120
    a = np.linspace(np.pi, 2 * np.pi, rows)
    tall = height_of("bark_brown_02", 260, cols)[:rows]
    r = radius * (1 + 0.05 * noise((rows, cols), (3, 1), seed, 2) + 0.11 * (tall - 0.6))
    y = np.broadcast_to(np.linspace(0, length, cols), r.shape)
    round_ = np.stack([np.cos(a)[:, None] * r, y, np.sin(a)[:, None] * r], -1)
    side = surface(name, round_, (length / (np.pi * radius), 0.5), mats=[skin])
    k = np.linspace(0, 1, 60)[:, None, None]
    flat = round_[:1] * (1 - k) + round_[-1:] * k
    torn = noise((60, cols), (16, 1.5), seed + 1, 4)
    flat[..., 2] += 0.05 * radius * torn * np.sin(np.pi * k[..., 0]) + 0.03 * radius * np.sin(np.pi * k[..., 0])
    pale = Mat("pale", rough=0.6)
    grain = pale.noise(3.0, 5, 0.6, stretch=(5.5, 0.45, 1), distortion=0.8)
    pale.to(pale.ramp(grain, (0.34, "#c08a4c"), (0.52, "#ecc88a"), (0.70, "#f9e4b8")))
    pale.bump(grain, 0.6, 0.04)
    top = surface(name + "flat", flat, mats=[pale.finish(edge=0.6, reach=0.12, width=0.03).m])
    c, h = rings(seed)
    end = Mat("splitend", rough=0.62)
    end.to(end.picture(image("splitrings", c)))
    end.finish(wash=0.6, reach=0.12, width=0.03, uneven=0.3)
    ks = np.linspace(0, 1, 16)
    disc = round_[:, 0][:, None] * ks[None, :, None]
    uv = np.stack([0.5 + 0.5 * np.cos(a)[:, None] * ks, 0.5 + 0.5 * np.sin(a)[:, None] * ks], -1)
    face = mesh(name + "end", disc.reshape(-1, 3), grid_faces(rows, 16), uv.reshape(-1, 2), [end.m])
    return join([side, top, face], name)


def chips(n, seed, area_, mat):
    r, obs = rng(seed), []
    for k in range(n):
        w, l, t = r.uniform(0.03, 0.09), r.uniform(0.08, 0.22), 0.012
        u = np.linspace(-1, 1, 7)
        top = np.array([[(x * w * (1 - 0.5 * abs(v))), v * l, t + 0.05 * (v * v) * r.uniform(0.2, 1)] for v in u for x in (-1, 0, 1)]).reshape(7, 3, 3)
        ob = surface("chip", top, mats=[mat])
        x0, x1, y0, y1 = area_
        put(ob, (r.uniform(x0, x1), r.uniform(y0, y1), 0.03), (r.uniform(-25, 25), r.uniform(-25, 25), r.uniform(0, 360)))
        obs.append(ob)
    return obs


def axe(foot, scale):
    """The blade bites at `foot`, the handle stands up to the right."""
    a = join(model("wooden_axe_02"), "axe")
    a.pass_index = 20
    for m in a.data.materials:
        m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.8
    aim(a, (-0.71, 0.10, 0.70), (-0.70, -0.10, -0.71), (0, -0.186, 0.37), foot, scale)
    return a


def build(icon):
    skin, mossy = bark("bark"), bark("mossy", True)
    turn = Matrix.Rotation(np.radians(-24), 4, "Z")
    if icon:  # no two alike: radius, how far the end stands out, ring pattern
        for k, ((x, z, r), out, seed) in enumerate(zip(pile(((0.70, 0.55), (0.60,)), -0.62), (0.0, 0.22, 0.06), (3, 8, 21))):
            ob = log(f"log{k}", 1.7, r, seed, mossy if k == 2 else skin)
            ob.matrix_world = turn @ Matrix.Translation((x, -out, z)) @ Matrix.Rotation(np.radians(97 * k), 4, "Y")
            ob.pass_index = 10 + k
            if k == 2:
                branch(x, z, r, out, 0.19, turn, skin)
        hall((0.1, 0, 0.9), 1.25)
        camera((-0.6, -9.4, 3.1), (0.30, 0.3, 1.06), 92)
        return {"ratio": 1.0, "contrast": 0.35, "saturation": 1.18, "exposure": 1.15}
    # the hero: one great log at the left with the axe in it
    ob = log("front", 2.7, 0.80, 3, skin)
    ob.matrix_world = Matrix.Translation((-0.62, -1.05, 0.79)) @ Matrix.Rotation(np.radians(-30), 4, "Z") @ Matrix.Rotation(np.radians(20), 4, "Y")
    ob.pass_index = 10
    axe((-0.50, -0.70, 1.46), 3.35)
    # behind it the pile, which runs to the right and away
    for k, ((x, z, r), out, seed) in enumerate(zip(pile(((0.52, 0.44, 0.55), (0.50, 0.43)), -0.98), (0.0, 0.16, -0.08, 0.1, 0.22), (8, 21, 34, 55, 89))):
        ob = log(f"log{k}", 3.0, r, seed, mossy if k == 3 else skin)
        ob.matrix_world = turn @ Matrix.Translation((x + 0.10, 1.55 - out, z)) @ Matrix.Rotation(np.radians(97 * k), 4, "Y") @ Matrix.Rotation(np.radians((0, 3, -2, 2, -3)[k]), 4, "Z")
        ob.pass_index = 11 + k
        if k == 3:
            branch(x + 0.10, z, r, out - 1.55, 0.15, turn, skin)
    half = split("half", 1.45, 0.44, 13, skin)
    half.matrix_world = Matrix.Translation((0.62, -1.50, 0.40)) @ Matrix.Rotation(np.radians(38), 4, "Z") @ Matrix.Rotation(np.radians(-28), 4, "Y")
    half.pass_index = 17
    ground = Mat("ground")
    ground.texture("forest_leaves_02", (7, 7, 1), strength=1.5, gain=0.9)
    ground.finish(reach=0.3)
    n = 160
    ys, xs = np.mgrid[-5:34:n * 1j, -15:15:n * 1j]
    z = 0.09 * noise((n, n), (20, 16), 5, 4) - 0.03 + np.clip(ys - 6, 0, 99) * 0.03
    surface("ground", np.stack([xs, ys, z], -1), mats=[ground.m]).pass_index = 1
    chip = Mat("chip", "#ecc88a", 0.6)
    chip.finish(reach=0.08, width=0.015)
    for c in chips(30, 4, (-1.5, 1.6, -2.9, -1.5), chip.m):
        c.pass_index = 5
    needles = Mat("needles", rough=0.65)
    needles.to(needles.ramp(needles.noise(9, 3), (0.35, "#24522f"), (0.7, "#4f8a4a")))
    needles.finish(reach=0.12, width=0.02, edge=0.7)
    trunk = Mat("trunk", "#5b3f2a", 0.8)
    r = rng(12)
    kinds = [carved_fir(f"fir{k}", 40 + k, [trunk.m, needles.m], 6 + k % 2) for k in range(3)]
    for k, (x, y, s) in enumerate(((-2.35, 5.0, 4.3), (2.35, 6.0, 4.6), (-1.25, 8.0, 4.4), (1.35, 9.5, 4.9), (-3.4, 9, 5.6), (3.7, 11, 6), (0.05, 13, 5.2), (-2.3, 14, 6.2), (2.6, 16, 6.6), (-1.0, 19, 6.8), (1.0, 22, 7.4), (-3.6, 21, 8), (3.8, 23, 8))):
        copy(kinds[k % 3], (x, y, np.clip(y - 6, 0, 99) * 0.03 - 0.05), (r.uniform(-2, 2), r.uniform(-2, 2), r.uniform(0, 360)), s).pass_index = 3
    for t in kinds:
        bpy.data.objects.remove(t)
    chamber((-0.3, -0.5, 1.3), 3.4, room=1.6)
    area((5, 15, 11), (0, 10, 1.5), 2200, "#ffe2a8", 4)
    camera((-0.10, -9.6, 3.05), (0.04, 0.0, 1.72), 66)
    return {"back": {"at": (0.60, 0.16), "reach": 0.85, "light": "#e8cf84", "dark": "#1c2c1e"}, "mist": {"from": 14, "to": 34, "curve": 0.8, "most": 0.85}, "rays": [((0.86, -0.05), 1.1, 114, 0.26, "#ffe6a8")], "canvas": "#3a2a14", "darks": "#1c1a0c", "bloom": 0.35, "saturation": 1.12, "exposure": 1.1, "brush": {3: 0.75}}


def branch(x, z, r, out, thick, turn, skin):
    """A branch was cut off here."""
    a = np.radians(118)
    d = Vector((np.cos(a), -0.45, np.sin(a))).normalized()
    stub = log("stub", 0.55, thick, 77, skin)
    foot = Vector((x + 0.7 * r * np.cos(a), 0.50 - out, z + 0.7 * r * np.sin(a)))
    stub.matrix_world = turn @ Matrix.Translation(foot + d * 0.50) @ d.to_track_quat("-Y", "Z").to_matrix().to_4x4()
    stub.pass_index = 16
