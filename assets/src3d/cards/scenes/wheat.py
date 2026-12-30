"""Wheat: a bound sheaf in the last light, the blade of a scythe over it, and a loaf."""
import numpy as np
from kit import *


def ear(name, seed, mats, awns=True, length=1.0):
    """An ear of wheat 1 long, from 0 up: grains in four rows, each with its beard."""
    r, obs, lines = rng(seed), [], []
    prof = [(0.001, 0), (0.054, 0.035), (0.075, 0.095), (0.055, 0.17), (0.014, 0.235), (0.001, 0.25)]
    for k in range(11):
        z = 0.03 + 0.075 * k
        s = 1.12 - 0.5 * (k / 10) ** 2
        for q in range(2):
            a = q * np.pi + (k % 2) * np.pi / 2
            g = lathe("g", prof, 9, [mats[k % 2]])
            out = 0.066 * s
            put(g, (out * np.cos(a), out * np.sin(a), z), (0, 0, 0), (s, s, s))
            g.rotation_euler = (Matrix.Rotation(a, 3, "Z") @ Matrix.Rotation(np.radians(24), 3, "Y")).to_euler()
            obs.append(g)
            if awns:
                base = np.array([out * np.cos(a) * 1.9, out * np.sin(a) * 1.9, z + 0.20 * s])
                d = np.array([0.42 * np.cos(a), 0.42 * np.sin(a), 1.0]) + r.normal(0, 0.07, 3)
                l = r.uniform(0.35, 0.55)
                lines.append(tube("awn", [base, base + d * l * 0.5, base + d * l + [0, 0, 0.02]], [0.0075, 0.005, 0.002], 4, [mats[2]], cap=False))
    top = put(lathe("g", prof, 9, [mats[0]]), (0, 0, 0.84), scale=0.75)
    ob = join([top, *obs, *lines], name)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return ob


def sheaf(at, count, seed, mats, spread=1.0, tall=2.9, size=0.62, index=10, thick=1.0, awns=True):
    """Stalks through a narrow waist. Ears bend outwards with their weight."""
    x0, y0, z0 = at
    r, stalks = rng(seed), []
    ears = [ear(f"ear{k}", seed + k, mats, awns) for k in range(4)]
    gold = np.pi * (3 - np.sqrt(5))
    waist = 0.42 * tall
    for i in range(count):
        q = np.sqrt((i + 0.5) / count)
        a = i * gold
        c, s = np.cos(a), np.sin(a)
        low = q * 0.60 * spread
        up = q * 1.12 * spread
        h = tall * (1 - 0.30 * q**2) + r.uniform(-0.16, 0.14)
        n = r.uniform(0.02, 0.06)
        pts = [(low * c, low * s, 0), (0.27 * q * c, 0.27 * q * s, waist), (up * 0.55 * c, up * 0.42 * s, waist + (h - waist) * 0.62), (up * c + n, 0.55 * up * s, h)]
        p = smooth_path(pts, 16)
        stalks.append(tube("stalk", p, thick * np.linspace(0.024, 0.015, 16), 5, [mats[3 + i % 2]], cap=False))
        d = Vector(p[-1] - p[-3]).normalized()
        d = (d + Vector((c, 0.25 * s, 0)) * 0.42 * q + Vector((0, 0, 0.25 - 0.40 * q * abs(c)))).normalized()
        e = ears[i % 4].copy()
        bpy.context.scene.collection.objects.link(e)
        e.matrix_world = Matrix.Translation(Vector(p[-1]) + Vector(at)) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(r.uniform(0, 6.28), 4, "Z") @ Matrix.Scale(size * r.uniform(0.9, 1.15), 4)
        e.pass_index = index + 1 + i % 3
    for e in ears:
        bpy.data.objects.remove(e)
    put(join(stalks, "stalks"), at).pass_index = index
    return waist


def rope(at, radius, mat, turns=4, thick=0.045, index=14):
    a = np.linspace(0, 2 * np.pi * turns, 90 * turns)
    for strand in range(2):  # two strands twisted
        t = a * 11 + strand * np.pi
        rr = radius + thick * 0.55 * np.cos(t)
        z = (a / (2 * np.pi) - turns / 2) * thick * 1.75 + thick * 0.55 * np.sin(t)
        p = np.stack([rr * np.cos(a), rr * np.sin(a), z], 1) + np.asarray(at)
        tube("rope", p, thick * 0.62, 7, [mat]).pass_index = index


def loaf(at, radius, index=20):
    m = Mat("crust", rough=0.6)
    m.to(m.mix(m.times(m.upward(0.2, 1.0), m.noise(9, 5, 0.7)), m.ramp(m.noise(3, 4), (0.3, "#9a5a1e"), (0.7, "#d89440")), "#f3dcae"))
    m.bump(m.noise(14, 5, 0.65), 0.5, 0.04)
    m.finish(reach=0.15)
    a, t = np.meshgrid(np.linspace(0, 2 * np.pi, 120, endpoint=False), np.linspace(0, 1, 60), indexing="ij")
    rr = radius * np.sin(np.pi / 2 * np.clip(t * 1.25, 0, 1)) ** 0.8 * np.where(t > 0.8, 1 - (t - 0.8) * 1.2, 1)
    z = radius * 0.62 * np.cos(np.pi / 2 * np.clip(t / 0.85, 0, 1)) ** 0.75
    x, y = rr * np.cos(a), rr * np.sin(a)
    cut = np.zeros_like(x)
    for off in (-0.42, 0.0, 0.42):  # the baker's cuts
        d = np.abs(x * 0.94 + y * 0.34 - off * radius) / (0.065 * radius)
        cut = np.maximum(cut, np.clip(1.2 - d, 0, 1) * np.clip(1.5 - t * 1.75, 0, 1))
    z = z - 0.10 * radius * cut + 0.012 * noise(x.shape, (9, 6), 5, 3, True)
    ob = put(surface("loaf", np.stack([x, y, z], -1), (2, 1), True, [m.m]), at)
    ob.pass_index = index
    return ob


def scythe(index=25):
    """A long blade with its back rib, and the pole."""
    steel = Mat("steel", "#c4ccd2", 0.42, 0.85)
    steel.bump(steel.noise(30, 3, stretch=(1, 1, 1)), 0.15, 0.01)
    wood = Mat("pole", rough=0.6)
    wood.to(wood.ramp(wood.noise(5, 5, stretch=(1, 1, 0.15)), (0.3, "#4c2c14"), (0.7, "#8a5a2c"))).finish()
    t = np.linspace(0, 1, 60)
    a = np.radians(170 - 118 * t)
    back = np.stack([1.65 * np.cos(a), np.zeros(60), 1.25 * np.sin(a)], 1)
    wide = 0.27 * (1 - t**2.2) ** 0.8 * np.clip(t * 9 + 0.35, 0, 1)
    inner = back - np.stack([np.cos(a), np.zeros(60), np.sin(a)], 1) * wide[:, None]
    mid = (back * 0.25 + inner * 0.75) + [0, -0.03, 0]
    blade = surface("blade", np.stack([back + [0, -0.03, 0], back, mid, inner], 1), mats=[steel.m])
    rib = tube("rib", back, np.interp(t, [0, 1], [0.035, 0.012]), 8, [steel.m])
    pole = tube("pole", smooth_path([(-1.62, 0.02, 0.32), (-1.70, 0.05, -0.6), (-1.52, 0.1, -1.8), (-1.70, 0.15, -3.4)], 40), 0.062, 12, [wood.m])
    for o in (blade, rib, pole):
        o.pass_index = index
    return [blade, rib, pole]


def build(icon):
    gold = [Mat(f"gold{k}", c, 0.45, Subsurface_Weight=0.0) for k, c in enumerate(("#eab240", "#d8962a", "#f3cd6c", "#cf9a3a", "#b98228"))]
    for m, (a, b) in zip(gold, (("#fbd568", "#d79a2c"), ("#f0bd48", "#bd7f20"), ("#ffeaa4", "#ecc264"), ("#ecc870", "#b58a3a"), ("#d8ae54", "#9c7028"))):
        m.to(m.ramp(m.noise(5, 3), (0.3, b), (0.7, a)))
        m.finish(wash=0.85, edge=0.45, reach=0.14, width=0.02, uneven=0.4)
    mats = [m.m for m in gold]
    cord = Mat("cord", "#8a4a22" if not icon else "#a8341e", 0.85)
    cord.finish(reach=0.08, width=0.015)
    if icon:
        waist = sheaf((0, 0, 0), 11, 3, mats, 0.92, 2.05, 1.60, thick=2.2, awns=False)
        rope((0, 0, waist), 0.31, cord.m, 4, 0.065)
        hall((0, 0, 1.5), 1.6)
        camera((0, -11.0, 3.4), (0, 0, 1.55), 78)
        return {"ratio": 1.0, "contrast": 0.35, "saturation": 1.12, "exposure": 1.45}
    waist = sheaf((-0.30, 0, 0), 64, 3, mats, 1.14, 2.85, 1.24, thick=1.4)
    rope((-0.30, 0, waist), 0.335, cord.m, 5, 0.045)
    loaf((0.72, -1.15, 0.02), 0.62)
    for o in scythe():
        o.location = (0.42, 1.0, 3.10)
    straw = [tube("straw", np.array([(0, 0, 0), (0.3 * l, 0.04, 0.02), (0.6 * l, 0, 0.0)]) , 0.014, 5, [mats[3 + k % 2]]) for k, l in enumerate((1.0, 1.4, 0.8, 1.2))]
    r = rng(6)
    for i in range(46):
        copy(straw[i % 4], (r.uniform(-1.9, 1.5), r.uniform(-1.9, 0.6), 0.03 + r.uniform(0, 0.03)), (0, r.uniform(-4, 4), r.uniform(0, 360))).pass_index = 5
    e = ear("fallen", 9, mats)
    put(e, (-1.35, -1.35, 0.09), (84, 8, -62), 0.72).pass_index = 11
    table = Mat("table")
    table.texture("weathered_planks", (2.2, 2.2, 1), strength=1.2, tint="#8a5a26", amount=0.5, turn=90)
    table.finish(reach=0.25)
    n = 40
    ys, xs = np.mgrid[-4:2.6:n * 1j, -6:6:n * 1j]
    surface("table", np.stack([xs, ys, np.zeros((n, n))], -1), mats=[table.m]).pass_index = 1
    chamber((-0.2, -0.3, 1.9), 3.4, key=1.25, warm=(1.0, 0.86, 0.62))
    area((-2.0, -1.5, 5.8), (0.6, 1.3, 3.8), 300, "#eef2ff", 0.9)  # for the blade
    camera((-0.10, -10.0, 3.1), (0.02, 0, 1.88), 64)
    return {"back": {"at": (0.42, 0.34), "reach": 1.0, "light": "#9a642c", "dark": "#20130c"}, "canvas": "#5e3a14", "glaze": "#ffecc8", "darks": "#3a1c08", "bloom": 0.3, "saturation": 1.10, "exposure": 1.25}
