"""Ore: a great lump split open, with silver that glints in the veins, a pick, and a miner's lamp in the dark."""
import numpy as np
from kit import *


def rock(name, radii, seed, mats, planes=18, detail=7, rough=1.0):
    """A stone broken by blows: a ball cut by flat planes, then worn."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=detail, radius=1)
    ob = bpy.context.object
    ob.name = name
    me = ob.data
    p = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", p)
    p = p.reshape(-1, 3)
    r = rng(seed)
    d = p / np.linalg.norm(p, axis=1, keepdims=True)
    n = r.normal(size=(planes, 3))
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    cut = r.uniform(0.62, 0.86, planes)
    reach = np.min(np.where(d @ n.T > 0.05, cut / np.maximum(d @ n.T, 0.05), 9), axis=1)
    reach = np.minimum(reach, 1.05)
    q = d * reach[:, None]
    for f, a in ((3, 0.030), (8, 0.018), (19, 0.010), (42, 0.005)):  # breaks and grain
        w = sum(np.abs(np.sin(q @ (r.normal(size=3) * f) + r.uniform(0, 6))) for _ in range(3)) / 3
        q = q * (1 - a * rough * w)[:, None]
    me.vertices.foreach_set("co", (q * radii).ravel())
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.update()
    return ob


def stone(name, seed, veins=True, gold=True, light="#6f8cc8", dark="#1f3066"):
    m = Mat(name, rough=0.75)
    m.texture("rock_face_03", (0.55, 0.55, 0.55), "Object", 0.8, box=True)
    grey = m.ramp(m.noise(1.6, 6, 0.65), (0.30, dark), (0.70, light))
    base = m.mix(0.80, m.adjust(m.colour, saturation=0.1, value=1.3), grey)
    base = m.mix(m.times(m.edges(0.51, 0.58), 0.6), base, "#aebfda" if veins else light)
    if not veins:
        m.to(base)
        m.bump(m.noise(9, 6, 0.7), 0.5, 0.05)
        return m.finish(edge=0.5, reach=0.4, width=0.05).m
    # a vein is where warped noise crosses its middle
    n = m.noise(1.15, 5, 0.55, distortion=0.9, stretch=(1, 1, 1.7))
    band = m.node("ShaderNodeMapRange")
    diff = m.node("ShaderNodeMath", operation="ABSOLUTE")
    sub = m.node("ShaderNodeMath", operation="SUBTRACT")
    sub.inputs[1].default_value = 0.5
    m.link(n, sub.inputs[0]).link(sub.outputs[0], diff.inputs[0]).link(diff.outputs[0], band.inputs["Value"])
    band.inputs["From Min"].default_value, band.inputs["From Max"].default_value = (0.022, 0.011) if gold else (0.046, 0.028)
    v = band.outputs["Result"]
    metal = m.ramp(m.noise(7, 3), *(((0.36, "#f4f8ff"), (0.50, "#f6cf74"), (0.68, "#cf7f4e")) if gold else ((0.35, "#f4f8ff"), (0.60, "#cfe2f6"), (0.72, "#f0b860"))))
    m.to(m.mix(v, base, metal)).to(v, "Metallic")
    m.to(metal, "Emission Color").to(m.times(v, 0.06 if gold else 0.0), "Emission Strength")  # a glint, also in the shadow
    m.to(m.ramp(v, (0.0, "#d0d0d0"), (1.0, "#303030")), "Roughness")
    m.bump(m.noise(9, 6, 0.7), 0.5, 0.05)
    m.bump(v, 0.5, 0.04)
    m.bump(m.noise(26, 2), 0.35, 0.03)
    return m.finish(edge=0.65, reach=0.25, width=0.05, uneven=0.4).m


def crystals(at, normal, count, size, seed, mat, index, on=None):
    """Six-sided crystals that grow out of the stone."""
    r = rng(seed)
    n = Vector(normal).normalized()
    if on:  # stand on the stone, wherever its skin is
        bpy.context.view_layer.update()
        back = on.matrix_world.inverted()
        far = back @ (Vector(at) + n * 5)
        hit, spot, _, _ = on.ray_cast(far, (back.to_3x3() @ -n).normalized())
        at = on.matrix_world @ spot - n * 0.10 if hit else at
    for i in range(count):
        d = (n + Vector(r.normal(0, 0.42, 3))).normalized()
        l, w = size * r.uniform(0.6, 1.5), size * r.uniform(0.13, 0.22)
        a = np.arange(6) * np.pi / 3
        rows = [(w, 0), (w * 0.96, l * 0.74), (0.001, l)]
        pts = np.array([[(q * np.cos(k), q * np.sin(k), z) for q, z in rows] for k in a])
        ob = surface("crystal", pts, wrap=True, mats=[mat], smooth=False)
        side = Vector(r.normal(0, size * 0.42, 3))
        ob.matrix_world = Matrix.Translation(Vector(at) + side - n * side.dot(n)) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        ob.pass_index = index


def build(icon):
    vein, plain = stone("vein", 1, gold=not icon), stone("plain", 2, False, False, "#3c4254", "#10131e")
    shine = Mat("crystal", "#b4d4f0", 0.14, 0.30, Emission_Strength=0.05)
    shine.b.inputs["Emission Color"].default_value = lin("#6fb4f0")
    big = rock("big", (1.32, 1.05, 1.0), 4, [vein], 16)  # this seed breaks into a light top, a middle and a dark side
    if icon:
        put(big, (0, 0, 0.95), (6, 0, 24))
        big.pass_index = 10
        crystals((-0.42, -0.18, 0.95), (-0.22, -0.30, 1.0), 6, 0.66, 3, shine.m, 11, big)
        put(rock("small", (0.55, 0.5, 0.42), 5, [vein], detail=6), (0.98, -0.75, 0.32)).pass_index = 12
        hall((0, 0, 0.9), 1.35)
        camera((0, -9.6, 3.2), (0.08, 0, 1.0), 92)
        return {"ratio": 1.0, "darks": "#101c38", "lights": "#f8faff", "contrast": 0.35, "saturation": 1.15, "exposure": 1.2}
    put(big, (-0.52, -0.1, 1.72), (6, 0, 24), 1.16)
    big.pass_index = 10
    crystals((-0.86, -0.28, 1.7), (-0.10, -0.35, 1.0), 8, 0.66, 3, shine.m, 11, big)
    put(rock("base", (1.25, 0.9, 0.62), 5, [vein], 16), (-0.85, -0.25, 0.42), (0, 0, 60)).pass_index = 15
    put(rock("base2", (0.9, 0.8, 0.55), 9, [plain], 16, 6), (0.35, 0.05, 0.36), (0, 0, 10)).pass_index = 16
    put(rock("mid", (0.62, 0.55, 0.50), 5, [vein], detail=6), (0.62, -1.15, 0.36), (0, 0, 40)).pass_index = 12
    put(rock("low", (0.42, 0.36, 0.30), 8, [vein], detail=6), (-0.62, -1.62, 0.24), (0, 20, 10)).pass_index = 13
    r = rng(4)
    bits = [rock(f"bit{k}", (0.12, 0.10, 0.08), 20 + k, [vein if k % 2 else plain], 14, 4) for k in range(4)]
    for i in range(34):
        copy(bits[i % 4], (r.uniform(-1.8, 1.7), r.uniform(-2.0, -0.6), 0.05), r.uniform(0, 360, 3), r.uniform(0.4, 1.5)).pass_index = 6
    n = 200
    ys, xs = np.mgrid[-3:3.6:n * 1j, -5:5:n * 1j]
    surface("floor", np.stack([xs, ys, 0.16 * noise((n, n), (12, 14), 5, 5) - 0.05], -1), mats=[plain]).pass_index = 1
    wall = np.stack([xs, 3.2 + 1.1 * noise((n, n), (7, 7), 15, 6) + 0.9 * np.abs(noise((n, n), (4, 3), 16, 3)), (ys + 3)], -1)
    surface("wall", wall, mats=[plain]).pass_index = 2
    pick = join(model("picke_dirty_01"), "pick")
    pick.pass_index = 20
    aim(pick, (0.0, 1, 0.1), (-0.22, 0.05, 0.97), (0, 0, 0.68), (0.52, 0.95, 3.35), 3.3)
    lamp = join(model("wooden_lantern_01"), "lamp")
    lamp.pass_index = 22
    for m in lamp.data.materials:
        if "glass" in m.name:  # clear, or the flame stays dark
            b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            for k, v in (("Alpha", 0.12), ("Transmission Weight", 0.0), ("Base Color", lin("#ffd9a0"))):
                for l in list(b.inputs[k].links):
                    m.node_tree.links.remove(l)
                b.inputs[k].default_value = v
    put(rock("step", (0.62, 0.55, 0.42), 31, [plain], detail=6), (1.10, 0.30, 0.50)).pass_index = 14
    put(lamp, (1.06, 0.15, 0.90), (0, 0, 24), 2.7)
    fire = lathe("fire", [(0.001, 0), (0.05, 0.05), (0.06, 0.11), (0.03, 0.22), (0.001, 0.32)], 14, [glow("fire", "#ffa040", 14)])
    put(fire, (1.03, 0.06, 1.14), scale=1.25).pass_index = 23
    chamber((-0.3, -0.4, 1.6), 3.4, key=1.2, rim=2.4, room=2.0, warm=(1.0, 0.94, 0.84))
    area((-3.6, 0.6, 4.6), (0.6, 3.0, 2.2), 260, "#6f94e8", 1.6)  # a little blue on the wall
    point((1.03, 0.0, 1.62), 45, "#ff9a44", 0.05)
    point((0.98, -0.45, 1.5), 24, "#ff9a44", 0.1)
    camera((-0.10, -9.8, 3.05), (0.04, 0, 1.70), 66)
    return {"back": {"at": (0.7, 0.4), "reach": 0.8, "light": "#4a5a80", "dark": "#0b1020"}, "canvas": "#232c44", "glaze": "#f0f0ff", "darks": "#0e1834", "lights": "#f8faff", "bloom": 0.35, "saturation": 1.35, "exposure": 1.3}
