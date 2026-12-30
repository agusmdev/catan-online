"""Wool: a sheep that looks at you over its own fleece, balls of yarn, and a pale morning."""
import numpy as np
from kit import *


def curl(name, seed, mat, turns=1.6):
    """One lock: a tapered tube that winds up like a snail, standing on the skin."""
    t = np.linspace(0, 1, 30)
    a = t * turns * 2 * np.pi + seed
    w = 0.42 * (1 - t) ** 0.8 + 0.03
    path = np.stack([w * np.cos(a), w * np.sin(a), 0.08 + 0.50 * t**0.8], 1)
    return tube(name, path, 0.21 * (1 - 0.55 * t) + 0.02, 7, [mat])


def fleece(centre, radii, count, size, seed, mats, keep=lambda p: True, index=10):
    r = rng(seed)
    kinds = [curl(f"curl{seed}{k}", k * 1.7, mats[k % 3], 1.2 + 0.25 * k) for k in range(4)]
    gold = np.pi * (3 - np.sqrt(5))
    for i in range(count):
        z = 1 - 2 * (i + 0.5) / count
        q = np.sqrt(1 - z * z)
        d = np.array([q * np.cos(i * gold), q * np.sin(i * gold), z]) + r.normal(0, 0.025, 3)
        p = d * radii
        lump = 1 + 0.05 * np.sin(d[0] * 7 + seed) * np.sin(d[1] * 8) + 0.05 * np.sin(d[2] * 9 + 1)
        n = Vector(d / np.asarray(radii)).normalized()
        at = Vector(p * lump) + Vector(centre)
        if not keep(at):
            continue
        n = (n + Vector((0, 0, -0.28)) + Vector(r.normal(0, 0.14, 3))).normalized()  # wool hangs
        turn = n.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(r.uniform(0, 6.28), 4, "Z")
        ob = kinds[r.integers(4)].copy()
        bpy.context.scene.collection.objects.link(ob)
        ob.matrix_world = Matrix.Translation(at) @ turn @ Matrix.Scale(size * r.uniform(0.8, 1.3), 4)
        ob.pass_index = index
    for k in kinds:
        bpy.data.objects.remove(k)
    y, x = np.meshgrid(np.linspace(0, np.pi, 24), np.linspace(0, 2 * np.pi, 48, endpoint=False), indexing="xy")
    core = np.stack([np.sin(y) * np.cos(x), np.sin(y) * np.sin(x), np.cos(y)], -1) * np.asarray(radii) * 0.99 + np.asarray(centre)
    surface("core", core, wrap=True, mats=[mats[-1]]).pass_index = index


def head(at, scale, turn, skin, horn=None):
    """Faces -Y before `turn`. Built from rings from the crown to the muzzle."""
    t = np.linspace(0, 1, 60)
    # down the face: half width, half depth, and the way of the middle line
    w = np.interp(t, [0, 0.10, 0.30, 0.42, 0.62, 0.82, 0.93, 1.0], [0.02, 0.27, 0.36, 0.345, 0.235, 0.185, 0.165, 0.03])
    d = np.interp(t, [0, 0.10, 0.30, 0.45, 0.65, 0.85, 0.94, 1.0], [0.02, 0.28, 0.40, 0.42, 0.33, 0.25, 0.20, 0.02])
    for _ in range(3):
        w[1:-1], d[1:-1] = (w[:-2] + 2 * w[1:-1] + w[2:]) / 4, (d[:-2] + 2 * d[1:-1] + d[2:]) / 4
    z = 0.62 - 1.24 * t
    y = -0.10 - 0.42 * t - 0.10 * np.sin(np.pi * t)
    a = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    ca, sa = np.cos(a)[:, None], np.sin(a)[:, None]
    p = np.stack([np.sign(ca) * np.abs(ca) ** 0.92 * w, y + sa * d, np.broadcast_to(z, (96, 60))], -1)
    front = np.clip(-sa, 0, 1)
    for sx in (-1, 1):
        for (cx, cz, s, h) in ((0.212, 0.17, 0.115, -0.075), (0.26, 0.34, 0.12, 0.05), (0.080, -0.47, 0.050, -0.045), (0.15, -0.20, 0.13, -0.03)):
            g = np.exp(-(((p[..., 0] - sx * cx) ** 2 + (p[..., 2] - cz) ** 2) / (2 * (s * 0.6) ** 2))) * front
            p[..., 1] -= h * g  # sockets, brows, nostrils, cheeks
    slot = np.exp(-(((p[..., 2] + 0.575) / 0.016) ** 2)) * np.clip(1 - np.abs(p[..., 0]) / 0.16, 0, 1) * front
    p[..., 1] += 0.045 * slot
    split = np.exp(-((p[..., 0] / 0.012) ** 2)) * np.exp(-(((p[..., 2] + 0.52) / 0.05) ** 2)) * front
    p[..., 1] += 0.03 * split
    parts = [surface("face", p, (1, 1), True, [skin])]
    dark = Mat("inside", "#0c0706", 0.5).m
    def front_at(x, z):  # the skin at a place on the face, from in front
        q = np.where(-sa > 0.1, (p[..., 0] - x) ** 2 + (p[..., 2] - z) ** 2, 9)
        return p.reshape(-1, 3)[np.argmin(q)]
    for sx in (-1, 1):
        hole = lathe("nostril", [(0.036 * np.sin(q), 0.036 * np.cos(q)) for q in np.linspace(0.01, 3.13, 12)], 16, [dark])
        put(hole, front_at(sx * 0.080, -0.47) + [0, 0.004, 0], (0, sx * 38, 0), (0.62, 0.5, 1.25))
        parts.append(hole)
    lips = [front_at(x, z) + [0, -0.004, 0] for x, z in ((-0.125, -0.535), (-0.07, -0.565), (0, -0.545), (0.07, -0.565), (0.125, -0.535))]
    parts += [tube("mouth", smooth_path(lips, 24), 0.0105, 6, [dark]), tube("lip", [front_at(0, z) + [0, -0.002, 0] for z in (-0.49, -0.515, -0.545)], 0.008, 6, [dark])]
    bead, white = Mat("eye", "#241208", 0.10), glow("spark", "#ffffff", 3)
    for sx in (-1, 1):  # calm dark beads, deep in the head, both looking at you under a straight lid
        c = Vector((sx * 0.215, -0.560, 0.17))
        ball = put(lathe("eye", [(0.001, -0.098)] + [(0.098 * np.sin(q), -0.098 * np.cos(q)) for q in np.linspace(0.1, 3.04, 24)] + [(0.001, 0.098)], 32, [bead.m]), c)
        n = Vector((-0.30, -1, 0.34)).normalized()
        spark = put(lathe("spark", [(0.001, 0.0), (0.012, 0.0)], 10, [white]), c + n * 0.0995)
        spark.rotation_euler = n.to_track_quat("Z", "Y").to_euler()
        lid = put(lathe("lid", [(0.108 * np.sin(q), 0.108 * np.cos(q)) for q in np.linspace(0.02, 1.08, 16)], 32, [skin]), c, (9, sx * 7, 0))
        under = put(lathe("under", [(0.106 * np.sin(q), 0.106 * np.cos(q)) for q in np.linspace(2.25, 3.12, 14)], 32, [skin]), c)
        u, v = np.meshgrid(np.linspace(0, 1, 26), np.linspace(-1, 1, 13), indexing="ij")
        wide = 0.155 * np.sin(np.pi * u**0.75) ** 0.8
        ear = np.stack([sx * (0.27 + 0.60 * u), -0.10 - 0.10 * u + 0.09 * v * v * np.sin(np.pi * u), 0.40 - 0.20 * u**1.6 + v * wide], -1)
        e = surface("ear", ear, mats=[skin])
        m = e.modifiers.new("thick", "SOLIDIFY")
        m.thickness = 0.035
        parts.append(e)
        parts += [ball, spark, lid, under]
    rot = Matrix.Translation(at) @ Matrix.Rotation(np.radians(turn[2]), 4, "Z") @ Matrix.Rotation(np.radians(turn[0]), 4, "X") @ Matrix.Rotation(np.radians(turn[1]), 4, "Y") @ Matrix.Scale(scale, 4)
    bpy.context.view_layer.update()
    for o in parts:
        o.matrix_world = rot @ o.matrix_world
        o.pass_index = 12
    return rot


def ball_of_yarn(at, radius, mat, seed, index):
    """Thread wound in bundles that cross."""
    r, obs = rng(seed), []
    for b in range(9):
        axis = Matrix(Vector(r.normal(0, 1, 3)).to_track_quat("Z", "Y").to_matrix())
        for k in range(9):
            lat = (k - 4) * 0.105
            a = np.linspace(0, 2 * np.pi, 44)
            rad = radius * (0.96 + 0.010 * b)
            c = np.stack([np.cos(lat) * np.cos(a), np.cos(lat) * np.sin(a), np.sin(lat) + 0.04 * np.sin(3 * a)], 1) * rad
            obs.append(tube("thread", c @ np.array(axis).T, radius * 0.062, 6, [mat], (30, 1), cap=False))
    ob = join(obs, "yarn")
    ob.pass_index = index
    return put(ob, at)


def build(icon):
    wools = []
    for k, (a, b) in enumerate((("#fff8e2", "#f0dcb4"), ("#fffbee", "#f4e4c4"), ("#fcefd2", "#e4cda0"), ("#ecd8b0", "#cdb286"))):
        m = Mat(f"wool{k}", rough=0.95, Sheen_Weight=0.4)
        m.to(m.ramp(m.noise(3, 3), (0.3, b), (0.65, a)))
        m.bump(m.noise(9, 3, kind="Generated"), 0.5, 0.1)
        wools.append(m.finish(wash=0.38, edge=0.35, reach=0.12, width=0.03, uneven=0.12).m)
    face = Mat("face", "#2b211f", 0.45, Sheen_Weight=0.3)
    face.to(face.ramp(face.noise(4, 4), (0.3, "#241814"), (0.7, "#40302a")))
    hairs = face.noise(26, 4, 0.62, stretch=(1, 1, 0.16), distortion=0.4)
    face.to(face.mix(face.ramp(hairs, (0.36, "#000000"), (0.62, "#ffffff")), face.b.inputs["Base Color"].links[0].from_socket, "#55392e"))
    face.bump(hairs, 0.35, 0.02)
    face.finish(edge=0.35, reach=0.2)
    hx, hy, hz = (-0.46, -1.10, 2.36) if not icon else (0.42, -0.95, 1.62)
    clear = lambda p: not ((p[0] - hx) ** 2 / (0.27 if p[2] > hz - 0.2 else 0.13) + (p[2] - (hz - 0.25)) ** 2 / 0.44 < 1 and p[1] < hy + 0.95)
    if icon:
        fleece((-0.12, 0.35, 1.12), (1.32, 1.05, 0.98), 520, 0.30, 3, wools, clear)
        head((hx, hy + 0.35, hz), 1.18, (0, 0, 12), face.m)
        fleece((hx - 0.02, hy + 0.52, hz + 0.64), (0.40, 0.32, 0.22), 60, 0.20, 5, wools, index=13)
        leg = Mat("leg", "#2b211f", 0.6)
        for x, y in ((-0.85, -0.1), (-0.35, -0.35), (0.40, -0.3), (0.75, 0.2)):
            put(lathe("leg", [(0.13, 0), (0.15, 0.10), (0.10, 0.2), (0.14, 0.7)], 20, [leg.m]), (x, y, -0.38)).pass_index = 11
        hall((0, 0, 0.9), 1.35)
        camera((0.0, -9.6, 2.6), (0.02, 0, 0.98), 88)
        return {"ratio": 1.0, "contrast": 0.35, "saturation": 1.12, "exposure": 1.4}
    fleece((0.52, 0.75, 1.48), (1.62, 1.45, 1.36), 900, 0.29, 3, wools, clear)  # the body
    fleece((-0.40, -0.30, 1.80), (1.00, 0.76, 1.22), 560, 0.24, 4, wools, clear)  # the neck
    head((hx, hy, hz), 1.34, (-2, -5, -4), face.m)
    fleece((hx + 0.05, hy + 0.18, hz + 0.73), (0.47, 0.38, 0.26), 90, 0.22, 5, wools, index=13)
    grass = Mat("grass")
    grass.texture("leafy_grass", (6, 6, 1), strength=1.4, gain=1.5)
    n = 120
    ys, xs = np.mgrid[-4:40:n * 1j, -16:16:n * 1j]
    z = 0.07 * noise((n, n), (24, 16), 5, 3) + 1.6 * np.clip((ys - 9) / 20, 0, 1) ** 1.3 * (1 + 0.8 * noise((n, n), (3, 3), 9, 2))
    surface("grass", np.stack([xs, ys, z], -1), mats=[grass.m]).pass_index = 1
    blade = Mat("blade", rough=0.7)
    blade.to(blade.ramp(blade.noise(3, 2), (0.3, "#5d7a2c"), (0.7, "#a8b85a")))
    r, verts, faces = rng(8), [], []
    for _ in range(2600):
        x, y = r.uniform(-2.8, 2.8), r.uniform(-4.6, 0.6)
        h, a, l = r.uniform(0.10, 0.34), r.uniform(0, 6.28), r.uniform(0.03, 0.16)
        c, s, k = np.cos(a), np.sin(a), len(verts)
        verts += [(x - 0.014 * s, y + 0.014 * c, 0), (x + 0.014 * s, y - 0.014 * c, 0), (x + c * l * 0.4, y + s * l * 0.4, h * 0.65), (x + c * l, y + s * l, h)]
        faces += [(k, k + 1, k + 2), (k + 1, k + 3, k + 2)]
    mesh("blades", verts, faces, None, [blade.m]).pass_index = 5
    yarn = [Mat("yarn0", "#f3e6cc", 0.9), Mat("yarn1", "#7d9cc4", 0.9)]
    for m in yarn:
        m.bump(m.noise(30, 2), 0.4, 0.02)
    ball_of_yarn((0.66, -1.85, 0.44), 0.44, yarn[1].m, 3, 20)
    ball_of_yarn((-0.20, -2.15, 0.34), 0.34, yarn[0].m, 5, 21)
    end = smooth_path([(-0.40, -2.2, 0.12), (-0.62, -2.32, 0.03), (-0.98, -2.2, 0.03), (-1.12, -1.95, 0.05), (-1.5, -2.0, 0.03)], 50)
    tube("end", end, 0.021, 8, [yarn[0].m]).pass_index = 21
    needles, trunk = Mat("needles", "#4f8a4a", 0.65), Mat("trunk", "#5b3f2a", 0.8)
    needles.finish(reach=0.12, width=0.02, edge=0.7)
    fir = carved_fir("fir", 41, [trunk.m, needles.m])
    for x, y, s in ((-2.5, 13, 2.6), (-3.1, 15, 3.2), (-1.7, 17, 2.6), (3.0, 15, 3.0), (2.2, 19, 2.8)):
        copy(fir, (x, y, 0.15 + 1.6 * max(0, (y - 9) / 20) ** 1.3), (0, 0, 60 * x), s).pass_index = 3
    bpy.data.objects.remove(fir)
    chamber((-0.2, -0.7, 1.7), 3.6, key=0.9, fill=1.5, room=4, warm=(1.0, 0.86, 0.64))
    area((-6, 4, 10), (0, 14, 0.5), 1500, "#ffe6b8", 5)
    camera((-0.10, -9.8, 2.75), (0.03, 0, 1.70), 66)
    return {"back": {"at": (0.75, 0.30), "reach": 1.1, "light": "#f6dfae", "dark": "#4a708f"}, "mist": {"from": 16, "to": 46, "most": 0.8}, "canvas": "#8a7a5c", "glaze": "#fff4e0", "darks": "#26304a", "saturation": 1.12, "contrast": 0.32, "exposure": 1.3}
