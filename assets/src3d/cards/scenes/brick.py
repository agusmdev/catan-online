"""Brick: a pile of new bricks, a trowel with clay, and behind them the mouth of a kiln full of fire."""
import numpy as np
from kit import *


def clay(name, colour, dark, seed, top=0.25):
    m = Mat(name, rough=0.85)
    m.texture("clay_plaster", (0.6, 0.6, 0.6), "Object", 0.5, box=True)
    n = m.ramp(m.noise(2.6 + seed * 0.2, 5, 0.65), (0.30, dark), (0.62, colour), (0.85, "#f0a070"))
    c = m.mix(0.80, m.colour, n)
    c = m.mix(m.times(m.upward(0.55, 0.95), top), c, "#f59a68")  # dust and light on the tops
    m.to(m.mix(m.times(m.edges(0.502, 0.54), 0.7), c, "#fbc79c"))
    m.bump(m.noise(34, 4, 0.7), 0.35, 0.02)
    return m.finish(edge=0.7, reach=0.22, width=0.035).m


def brick(name, size, seed, mat, n=22):
    """A block with soft, chipped edges."""
    sx, sy, sz = (s / 2 for s in size)
    r, faces, verts = rng(seed), [], []
    k = np.linspace(-1, 1, n)
    a, b = np.meshgrid(k, k, indexing="ij")
    one = np.ones_like(a)
    for f in ((a, b, one), (b, a, -one), (one, a, b), (-one, b, a), (b, one, a), (a, -one, b)):
        p = np.stack(f, -1).reshape(-1, 3) * [sx, sy, sz]
        faces.append(grid_faces(n, n, start=len(verts) * n * n))
        verts.append(p)
    p = np.concatenate(verts)
    round_ = 0.028 * min(size) / 0.3 + 0.008
    core = np.clip(p, -np.array([sx, sy, sz]) + round_, np.array([sx, sy, sz]) - round_)
    out = p - core
    out /= np.linalg.norm(out, axis=1, keepdims=True) + 1e-9
    w = np.sin(p @ r.uniform(3, 9, (3, 5)) + r.uniform(0, 6, 5)).mean(1) + 0.5 * np.sin(p @ r.uniform(14, 30, (3, 5)) + r.uniform(0, 6, 5)).mean(1)
    p = core + out * (round_ + 0.018 * w[:, None])
    for _ in range(5):  # chips on the corners
        c = np.array([sx, sy, sz]) * r.choice([-1, 1], 3) * np.where(np.arange(3) == r.integers(3), r.uniform(0, 0.9), 1)
        d = np.linalg.norm(p - c, axis=1)
        p += (0 - p) * (0.13 * np.clip(1 - d / (0.35 * min(size)), 0, 1) ** 1.5)[:, None]
    ob = mesh(name, p, np.concatenate(faces), None, [mat])
    m = ob.modifiers.new("weld", "WELD")
    m.merge_threshold = 0.0005
    return ob


def flame(name, at, height, width, seed, mat):
    t = np.linspace(0, 1, 16)
    r = rng(seed)
    x = 0.16 * height * np.sin(t * 5 + r.uniform(0, 6)) * t
    w = width * np.sin(np.pi * np.clip(t, 0, 1) ** 0.62) * (1 - t * 0.35) + 0.002
    ob = lathe(name, np.stack([w, t * height], 1), 14, [mat])
    ps = np.array([v.co for v in ob.data.vertices])
    ps[:, 0] += np.interp(ps[:, 2], t * height, x)
    ob.data.vertices.foreach_set("co", ps.ravel())
    return put(ob, at)


def kiln(at, radius, tall, mats, soot):
    """A dome of real bricks with an arched mouth towards -Y."""
    x0, y0, z0 = at
    r, k = rng(3), 0
    stones = [brick(f"kb{i}", (0.44, 0.24, 0.20), 50 + i, mats[i % len(mats)], 9) for i in range(4)]
    mouth_w, mouth_h = 0.62, 1.32
    z, row = 0.11, 0
    while z < tall:
        q = z / tall
        ring = radius * np.sqrt(max(0.0, 1 - max(0, (q - 0.35) / 0.65) ** 2.2))
        count = max(3, int(2 * np.pi * ring / 0.47))
        for i in range(count):
            a = (i + 0.5 * (row % 2)) * 2 * np.pi / count
            x, y = ring * np.sin(a), -ring * np.cos(a)
            arch = mouth_h - mouth_w + np.sqrt(max(0, (mouth_w + 0.20) ** 2 - x * x)) if abs(x) < mouth_w + 0.20 else 0
            if y < 0 and z < arch:
                continue
            lean = max(0, q - 0.35) * 55
            c = copy(stones[r.integers(4)], (x0 + x, y0 + y, z0 + z), (-lean + r.uniform(-2, 2), r.uniform(-2, 2), np.degrees(a) + r.uniform(-3, 3)), r.uniform(0.94, 1.04))
            c.pass_index = 7
            k += 1
        z += 0.225 * (1 - 0.35 * max(0, q - 0.4))
        row += 1
    for i in range(13):  # the arch
        a = np.pi * (i + 0.5) / 13
        c = copy(stones[i % 4], (x0 - np.cos(a) * (mouth_w + 0.12), y0 - radius * 0.93, z0 + mouth_h - mouth_w + np.sin(a) * (mouth_w + 0.12)), (0, 0, 0), (0.42, 1.35, 1.35))
        c.rotation_euler = (0, a - np.pi / 2, 0)
        c.pass_index = 8
    for s in (-1, 1):
        for j in range(3):
            c = copy(stones[j], (x0 + s * (mouth_w + 0.12), y0 - radius * 0.93, z0 + 0.12 + 0.24 * j), (0, 0, 0), (0.62, 1.35, 1.05))
            c.pass_index = 8
    for s in stones:
        bpy.data.objects.remove(s)
    inside = lathe("inside", [(radius * 0.86, 0), (radius * 0.86, tall * 0.4), (radius * 0.6, tall * 0.8), (0.01, tall * 0.93)], 40, [soot])
    ps = np.array([v.co for v in inside.data.vertices])
    front = (ps[:, 1] < 0) & (np.abs(ps[:, 0]) < mouth_w + 0.1) & (ps[:, 2] < mouth_h + 0.2)
    ps[front, 1] *= 0.0
    inside.data.vertices.foreach_set("co", ps.ravel())
    put(inside, at).pass_index = 6


def build(icon):
    reds = [clay("clay0", "#d2502a", "#8f2a14", 0), clay("clay1", "#c23f22", "#7a2212", 1), clay("clay2", "#e06a38", "#9c3417", 2)]
    old = [clay("old0", "#8a3d26", "#54200f", 3), clay("old1", "#7a321e", "#451a0c", 4), clay("old2", "#9c4a2c", "#5e2812", 5)]
    size = (1.30, 0.66, 0.46)
    # x, y, course, turn. The hero is the tall end of the pile at the left: it shows in the left third
    plan = [(-1.02, -0.6, 0, 3), (0.34, -0.55, 0, -3), (-0.58, -0.62, 1, -4), (0.80, -0.5, 1, 6), (-1.06, -0.58, 2, 5), (0.22, -0.56, 2, -7), (-0.72, -0.60, 3, -3), (-0.92, -0.62, 4, 13)]
    if icon:
        reds = [clay(f"face{k}", a, b, k, 0.75) for k, (a, b) in enumerate((("#c8431f", "#8a2811"), ("#b8391a", "#7a200e"), ("#d5532a", "#96300f")))]
        size = (1.15, 0.72, 0.56)
        plan = [(-0.61, 0.10, 0, 27), (0.52, -0.42, 0, 31), (-0.02, -0.16, 1, 24)]
    for k, (x, y, level, turn) in enumerate(plan):
        ob = brick(f"brick{k}", size, 10 + k, reds[k % 3], 40)
        put(ob, (x, y, size[2] * (level + 0.5) + 0.012 * level), (0, 0, turn))
        ob.pass_index = 10 + k
    if icon:
        hall((0, -0.1, 0.5), 1.25)
        camera((0.0, -8.4, 4.4), (0.02, -0.1, 0.5), 92)
        return {"ratio": 1.0, "contrast": 0.35, "saturation": 1.12, "exposure": 1.15}
    floor = Mat("floor", rough=0.95)
    floor.texture("clay_plaster", (5, 5, 1), strength=1.2, tint="#5a2f1c", amount=0.75)
    n = 90
    ys, xs = np.mgrid[-4:9:n * 1j, -7:7:n * 1j]
    surface("floor", np.stack([xs, ys, 0.07 * noise((n, n), (9, 9), 5, 4) - 0.05], -1), mats=[floor.m]).pass_index = 1
    soot = Mat("soot", "#2a0f07", 0.95)
    kiln((0.62, 3.9, 0.35), 2.05, 3.75, old, soot.m)
    hot, core = glow("hot", "#ff6a14", 9), glow("core", "#ffc04a", 22)
    r = rng(2)
    for i in range(11):
        x = r.uniform(-0.45, 0.45)
        o = flame(f"f{i}", (0.86 + x * 0.9, 2.3 + r.uniform(0, 0.5), 0.75), r.uniform(0.45, 1.05) * (1 - abs(x)), r.uniform(0.07, 0.15), i, core if i % 3 == 0 else hot)
        o.pass_index = 9
    point((0.95, 2.2, 1.35), 330, "#ff7a28", 0.25)
    point((0.95, 0.9, 1.6), 80, "#ff8a38", 0.3)
    wet = Mat("wet", "#a08672", 0.30)
    wet.bump(wet.noise(12, 4), 0.6, 0.05)
    lump = lathe("lump", [(0.02, 0), (0.36, 0.0), (0.40, 0.09), (0.30, 0.22), (0.13, 0.31), (0.01, 0.34)], 40, [wet.m], wobble=0.28, seed=4)
    put(lump, (0.92, -1.62, 0), scale=1.05).pass_index = 21
    t = join(model("trowel_01"), "trowel")
    t.pass_index = 20
    aim(t, (0.80, 0.10, 0.52), (-0.10, -0.86, 0.50), (0, -0.05, 0), (0.30, -1.72, 0.30), 4.4)
    chamber((-0.3, -0.6, 1.4), 3.4, warm=(1.0, 0.84, 0.62))
    camera((-0.10, -9.6, 3.15), (0.04, 0.0, 1.66), 66)
    return {"back": {"at": (0.30, 0.22), "reach": 0.95, "light": "#5c4a4c", "dark": "#15101a"}, "canvas": "#42231a", "bloom": 0.30, "glaze": "#ffe4c0", "saturation": 1.10, "darks": "#2a1420", "exposure": 1.05}
