"""Modelling kit of the development cards: materials from CC0 scans, masonry, roofs, people, light, render.

Metres, Z up, the camera looks towards +Y. Every random number comes from `rng`, seeded for each scene.
"""
import json
import math
import os
import pathlib
import random

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

CACHE = pathlib.Path.home() / ".cache/comarca-art3d"
PH = CACHE / "ph"
rng = random.Random(7)
_mats = {}


# ---- scene ----
CHUNK = [1.0]  # a scene may ask for larger stones, so that they still read on a small card


def reset(seed=7):
    CHUNK[0] = 1.0
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rng.seed(seed)
    _mats.clear()
    _lib.clear()
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True
    s.view_settings.view_transform = "Standard"
    return s


def link(o):
    bpy.context.scene.collection.objects.link(o)
    return o


def camera(at, to, lens=50, dof=None, fstop=2.8, shift=(0, 0)):
    c = bpy.data.cameras.new("cam")
    c.lens, c.sensor_fit, c.sensor_height, c.sensor_width = lens, "VERTICAL", 36, 24
    c.shift_x, c.shift_y = shift
    o = link(bpy.data.objects.new("cam", c))
    o.location = at
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    if dof:
        c.dof.use_dof, c.dof.focus_distance, c.dof.aperture_fstop = True, dof, fstop
    bpy.context.scene.camera = o
    return o


def sky(hdri=None, strength=1.0, turn=0.0, colour=(0.05, 0.06, 0.09), seen=None):
    """Light from a real sky. `seen` is the strength of what the camera itself sees of it."""
    nt = bpy.context.scene.world.node_tree
    nt.nodes.clear()
    out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (*colour, 1), strength
    if hdri:
        env, mp, tc = nt.nodes.new("ShaderNodeTexEnvironment"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexCoord")
        env.image = bpy.data.images.load(str(PH / hdri / f"{hdri}.hdr"), check_existing=True)
        mp.inputs["Rotation"].default_value[2] = math.radians(turn)
        nt.links.new(tc.outputs["Generated"], mp.inputs[0])
        nt.links.new(mp.outputs[0], env.inputs[0])
        nt.links.new(env.outputs[0], bg.inputs[0])
    if seen is not None:
        lp, m = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMix")
        m.inputs[2].default_value, m.inputs[3].default_value = strength, seen
        nt.links.new(lp.outputs["Is Camera Ray"], m.inputs[0])
        nt.links.new(m.outputs[0], bg.inputs[1])
    nt.links.new(bg.outputs[0], out.inputs[0])


def light(kind, at, to=None, power=100, colour=(1, 0.8, 0.55), size=0.5, angle=60, blend=0.5, hidden=True):
    d = bpy.data.lights.new("l", kind)
    d.energy, d.color = power, colour
    if kind == "SUN":
        d.angle = math.radians(size)
    elif kind == "AREA":
        d.size = size
    else:
        d.shadow_soft_size = size
    if kind == "SPOT":
        d.spot_size, d.spot_blend = math.radians(angle), blend
    o = link(bpy.data.objects.new("l", d))
    o.location = at
    if to is not None:
        o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = not hidden
    return o


def only(lamp, objs):
    """This light reaches these things and nothing else."""
    c = bpy.data.collections.new("lit")
    for o in objs:
        c.objects.link(o)
    lamp.light_linking.receiver_collection = c


# ---- materials ----
def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def _new(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes["Principled BSDF"]


def flat(colour, rough=0.6, metal=0.0, bump=0.0, bump_scale=20, glow=0.0, coat=0.0, vary=0.0, sheen=0.0, alpha=1.0, trans=0.0):
    """A plain material, with a little noise in its colour, sheen and relief so that nothing looks like plastic."""
    key = ("flat", str(colour), rough, metal, bump, bump_scale, glow, coat, vary, sheen, alpha, trans)
    if key in _mats:
        return _mats[key]
    m, nt, b = _new("flat")
    n, l = nt.nodes, nt.links
    col = srgb(colour) if isinstance(colour, str) else colour
    tc = n.new("ShaderNodeTexCoord")
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = bump_scale, 6
    l.new(tc.outputs["Object"], noise.inputs["Vector"])
    ramp = n.new("ShaderNodeMapRange")
    ramp.inputs[1].default_value, ramp.inputs[2].default_value = 0.3, 0.7
    ramp.inputs[3].default_value, ramp.inputs[4].default_value = 0.72, 1.18
    l.new(noise.outputs[0], ramp.inputs[0])
    mix = n.new("ShaderNodeVectorMath")
    mix.operation = "SCALE"
    mix.inputs[0].default_value = col
    l.new(ramp.outputs[0], mix.inputs["Scale"])
    last = mix.outputs[0]
    if vary:
        last = _vary(nt, last, vary)
    l.new(last, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    b.inputs["Coat Weight"].default_value, b.inputs["Sheen Weight"].default_value = coat, sheen
    b.inputs["Alpha"].default_value, b.inputs["Transmission Weight"].default_value = alpha, trans
    if glow:
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*col, 1), glow
    if bump:
        bm = n.new("ShaderNodeBump")
        bm.inputs["Strength"].default_value, bm.inputs["Distance"].default_value = bump, 0.02
        l.new(noise.outputs[0], bm.inputs["Height"])
        l.new(bm.outputs[0], b.inputs["Normal"])
    _mats[key] = m
    return m


def _vary(nt, sock, amount):
    """Each loose piece of a mesh gets its own lightness."""
    n, l = nt.nodes, nt.links
    geo, mr, hs = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeMapRange"), n.new("ShaderNodeHueSaturation")
    mr.inputs[3].default_value, mr.inputs[4].default_value = 1 - amount, 1 + amount
    l.new(geo.outputs["Random Per Island"], mr.inputs[0])
    l.new(mr.outputs[0], hs.inputs["Value"])
    l.new(sock, hs.inputs["Color"])
    return hs.outputs[0]


def scan(name, size=1.0, tint=None, mix=0.0, bright=1.0, sat=1.0, bump=0.6, rough=None, wet=0.0, vary=0.0, metal=0.0,
         moss=0.0, sheen=0.0, turn=0.0, dirt=0.0):
    """A scanned CC0 surface laid on from six sides. `size` is the width of one repeat in metres."""
    key = ("scan", name, size, tint, mix, bright, sat, bump, rough, wet, vary, metal, moss, sheen, turn, dirt)
    if key in _mats:
        return _mats[key]
    m, nt, b = _new(name)
    n, l = nt.nodes, nt.links
    tc, mp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / size,) * 3
    mp.inputs["Rotation"].default_value = (0, math.radians(turn), math.radians(turn))
    l.new(tc.outputs["Object"], mp.inputs[0])

    def image(part, colour):
        p = PH / name / f"{part}.jpg"
        if not p.exists():
            return None
        t = n.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(p), check_existing=True)
        t.image.colorspace_settings.name = "sRGB" if colour else "Non-Color"
        t.projection, t.projection_blend = "BOX", 0.25
        l.new(mp.outputs[0], t.inputs[0])
        return t.outputs[0]

    col = image("diff", True)
    hs = n.new("ShaderNodeHueSaturation")
    hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = sat, bright
    l.new(col, hs.inputs["Color"])
    col = hs.outputs[0]
    if tint:
        mx = n.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "COLOR"  # its hue, with the light and dark of the scan
        mx.inputs[0].default_value = mix
        mx.inputs[7].default_value = (*srgb(tint), 1)
        l.new(col, mx.inputs[6])
        col = mx.outputs[2]
    # large soft patches, so that one repeat does not look like the next
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 0.9, 5
    l.new(tc.outputs["Object"], noise.inputs["Vector"])
    mr = n.new("ShaderNodeMapRange")
    mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = 0.3, 0.7, 0.75 - dirt, 1.15
    l.new(noise.outputs[0], mr.inputs[0])
    sc = n.new("ShaderNodeVectorMath")
    sc.operation = "SCALE"
    l.new(col, sc.inputs[0])
    l.new(mr.outputs[0], sc.inputs["Scale"])
    col = sc.outputs[0]
    if vary:
        col = _vary(nt, col, vary)
    if moss:
        geo, sep, ms = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeTexNoise")
        ms.inputs["Scale"].default_value, ms.inputs["Detail"].default_value = 3.5, 8
        l.new(tc.outputs["Object"], ms.inputs["Vector"])
        l.new(geo.outputs["Normal"], sep.inputs[0])
        ad, rmp, mx = n.new("ShaderNodeMath"), n.new("ShaderNodeMapRange"), n.new("ShaderNodeMix")
        ad.operation = "MULTIPLY_ADD"
        ad.inputs[1].default_value = 0.35
        l.new(sep.outputs[2], ad.inputs[0])
        l.new(ms.outputs[0], ad.inputs[2])
        rmp.inputs[1].default_value, rmp.inputs[2].default_value = 0.95 - moss * 0.5, 1.1 - moss * 0.5
        l.new(ad.outputs[0], rmp.inputs[0])
        mx.data_type = "RGBA"
        mx.inputs[7].default_value = (*srgb("#4d5a26"), 1)
        l.new(rmp.outputs[0], mx.inputs[0])
        l.new(col, mx.inputs[6])
        col = mx.outputs[2]
    l.new(col, b.inputs["Base Color"])
    b.inputs["Metallic"].default_value, b.inputs["Sheen Weight"].default_value = metal, sheen
    r = image("rough", False)
    if rough is not None or r is None:
        b.inputs["Roughness"].default_value = 0.6 if rough is None else rough
    elif wet:
        mt = n.new("ShaderNodeMath")
        mt.operation = "MULTIPLY"
        mt.inputs[1].default_value = 1 - wet
        l.new(r, mt.inputs[0])
        l.new(mt.outputs[0], b.inputs["Roughness"])
    else:
        l.new(r, b.inputs["Roughness"])
    if wet:
        b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = wet * 0.8, 0.12
    h = image("disp", False)
    if h is not None and bump:
        bm = n.new("ShaderNodeBump")
        bm.inputs["Strength"].default_value, bm.inputs["Distance"].default_value = bump, 0.05 * size
        l.new(h, bm.inputs["Height"])
        l.new(bm.outputs[0], b.inputs["Normal"])
    _mats[key] = m
    return m


# ---- meshes ----
def mesh(name, verts, faces, mat=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    o = link(bpy.data.objects.new(name, me))
    if mat:
        me.materials.append(mat)
    if smooth:
        me.shade_smooth()
    return o


def mod(o, kind, **kw):
    m = o.modifiers.new(kind, kind)
    for k, v in kw.items():
        setattr(m, k, v)
    return m


def bevel(o, w=0.01, seg=2):
    mod(o, "BEVEL", width=w, segments=seg, limit_method="ANGLE", angle_limit=math.radians(35))
    o.data.shade_smooth()
    mod(o, "WEIGHTED_NORMAL", keep_sharp=True)
    return o


def rough_up(o, amount=0.01, scale=3.0, cuts=0):
    """Push the surface about a little: nothing a mason or a carpenter made is perfectly straight."""
    if cuts:
        mod(o, "SUBSURF", subdivision_type="SIMPLE", levels=cuts, render_levels=cuts)
    t = bpy.data.textures.new("n", "CLOUDS")
    t.noise_scale, t.noise_depth = 1 / scale, 3
    mod(o, "DISPLACE", texture=t, strength=amount, mid_level=0.5, texture_coords="GLOBAL")
    return o


CUBE = [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]
CUBE_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def pieces(name, items, mat, bev=0.012, jitter=0.0):
    """Many boxes as one mesh. An item is (centre, half sizes, rotation matrix or None) or 8 corners."""
    v, f = [], []
    for it in items:
        if len(it) == 8:
            pts = [Vector(p) for p in it]
        else:
            c, h, rot = it
            pts = [Vector((x * h[0], y * h[1], z * h[2])) for x, y, z in CUBE]
            pts = [(rot @ p if rot else p) + Vector(c) for p in pts]
        if jitter:
            pts = [p + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * jitter for p in pts]
        k = len(v)
        v += pts
        f += [tuple(i + k for i in q) for q in CUBE_F]
    o = mesh(name, v, f, mat)
    return bevel(o, bev) if bev else o


def box(c, size, mat, rot=(0, 0, 0), bev=0.01):
    o = pieces("box", [((0, 0, 0), [s / 2 for s in size], None)], mat, bev)
    o.location, o.rotation_euler = c, [math.radians(a) for a in rot]
    return o


def lathe(profile, mat, at=(0, 0, 0), seg=48, sub=0, rot=(0, 0, 0), sx=1.0, sy=1.0):
    """Turn a profile [(radius, height), ...] around Z."""
    v, f = [], []
    for r, z in profile:
        v += [(r * sx * math.cos(2 * math.pi * i / seg), r * sy * math.sin(2 * math.pi * i / seg), z) for i in range(seg)]
    for k in range(len(profile) - 1):
        for i in range(seg):
            j = (i + 1) % seg
            f.append((k * seg + i, k * seg + j, (k + 1) * seg + j, (k + 1) * seg + i))
    o = mesh("lathe", v, f, mat, True)
    mod(o, "EDGE_SPLIT", split_angle=math.radians(40))
    if sub:
        mod(o, "SUBSURF", levels=sub, render_levels=sub)
    o.location, o.rotation_euler = at, [math.radians(a) for a in rot]
    return o


def ball(at, r, mat, seg=16, squash=1.0):
    prof = [(max(1e-4, r * math.sin(math.pi * k / (seg // 2))), -r * squash * math.cos(math.pi * k / (seg // 2))) for k in range(seg // 2 + 1)]
    o = lathe(prof, mat, at, seg)
    o.modifiers.clear()
    return o


def tube(points, r, mat, closed=False, res=6, taper=None, curve="POLY", flatten=1.0):
    c = bpy.data.curves.new("tube", "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = "3D", r, res // 2, True
    s = c.splines.new(curve)
    s.points.add(len(points) - 1)
    for i, p in enumerate(points):
        s.points[i].co = (*p, 1)
        s.points[i].radius = taper[i] if taper else 1
    s.use_cyclic_u = closed
    if curve == "NURBS":
        s.order_u, s.use_endpoint_u = 4, True
    s.use_smooth = True
    c.materials.append(mat)
    return link(bpy.data.objects.new("tube", c))


def smooth_path(pts, n=8):
    """Catmull-Rom through the points."""
    p = [Vector(pts[0])] + [Vector(q) for q in pts] + [Vector(pts[-1])]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for k in range(n):
            t = k / n
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [p[-2]]


def join(objs):
    objs = [o for o in objs if o]
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    mats = []
    for o in objs:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        me = me.copy()
        me.transform(o.matrix_world)
        base = len(mats)
        mats += [s.material for s in o.material_slots] or [None]
        k = len(bm.faces)
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        for f in bm.faces[k:]:
            f.material_index += base
        bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new("joined")
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    for o in objs:
        bpy.data.objects.remove(o)
    return link(bpy.data.objects.new("joined", me))


def group(objs, at=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    e = link(bpy.data.objects.new("group", None))
    for o in objs:
        if o.parent is None:
            o.parent = e
    e.location, e.rotation_euler, e.scale = at, [math.radians(a) for a in rot], (scale,) * 3
    return e


def made(fn, *a, **k):
    """The objects that a function makes."""
    old = set(bpy.data.objects)
    fn(*a, **k)
    return [o for o in bpy.data.objects if o not in old]


# ---- scanned things ----
_lib = {}


def _place(o):
    """Where a part stands in its own file: parts can hang from other parts."""
    return (_place(o.parent) @ o.matrix_parent_inverse if o.parent else Matrix()) @ o.matrix_basis


def prop(name, at=(0, 0, 0), rot=(0, 0, 0), scale=1.0, pick=None, centre=False, index=None):
    """A CC0 model of Poly Haven, or the parts of a set whose name holds `pick`. Copies share their mesh. `centre` moves its foot
    to the origin."""
    key = (name, pick)
    if key not in _lib:
        with bpy.data.libraries.load(str(PH / name / f"{name}.blend")) as (src, dst):
            dst.objects = [n for n in src.objects if pick is None or pick in n]
        _lib[key] = [o for o in dst.objects if o and o.type == "MESH"]
    objs = _lib[key]
    if not objs:
        raise KeyError(f"{name}: nothing called {pick}")
    e = link(bpy.data.objects.new(name, None))
    lo = Vector((1e9,) * 3)
    hi = -lo
    for o in objs:
        for c in o.bound_box:
            p = _place(o) @ Vector(c)
            lo, hi = Vector(map(min, lo, p)), Vector(map(max, hi, p))
    off = Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)) if centre else Vector()
    for o in objs:
        c = link(o.copy())
        c.parent = e
        c.matrix_parent_inverse = Matrix()
        c.matrix_basis = Matrix.Translation(off) @ _place(o)
        if index is not None:
            c.pass_index = index
    e.location, e.rotation_euler, e.scale = at, [math.radians(a) for a in rot], (scale,) * 3
    return e


def mark(index, *things):
    """What the painter may give fine strokes to: 10 and more is the subject, 5 to 9 is near it, 1 to 4 is far."""
    for t in things:
        for o in t if isinstance(t, (list, tuple)) else [t]:
            o.pass_index = index
            for c in o.children_recursive:
                c.pass_index = index


# ---- masonry and roofs ----
def wall(w, h, mat, course=0.3, block=0.55, deep=0.35, gap=0.012, hole=None, bev=0.018, rough=0.012, relief=0.03):
    """A wall of single stones in the XZ plane, foot at the origin, face towards -Y. `hole(x, z)` leaves stones out."""
    q = CHUNK[0]
    course, block, gap, bev = course * q, block * q, gap * q, bev * q
    items, z, row = [], 0.0, 0
    while z < h - 0.05:
        ch = min(course * rng.uniform(0.85, 1.15), h - z)
        x = -w / 2 - (block * 0.5 if row % 2 else 0) * rng.uniform(0.7, 1.2)
        while x < w / 2:
            bw = block * rng.uniform(0.6, 1.35)
            a, b = max(x, -w / 2), min(x + bw, w / 2)
            if b - a > 0.05 and not (hole and hole((a + b) / 2, z + ch / 2, (b - a) / 2, ch / 2)):
                d = deep / 2 + rng.uniform(-relief, relief) / 2
                items.append((((a + b) / 2, deep / 2 - d, z + ch / 2), ((b - a - gap) / 2, d, (ch - gap) / 2), None))
            x += bw
        z += ch
        row += 1
    o = pieces("wall", items, mat, bev)
    if rough:
        rough_up(o, rough, 6, 0)
    if hole:  # mortar behind, so that no gap is left where the stones meet an arch
        s = 0.05
        v, f = [], []
        for i in range(int(w / s)):
            for j in range(int(h / s)):
                x, z = -w / 2 + (i + 0.5) * s, (j + 0.5) * s
                if not hole(x, z, 0, 0):
                    b = len(v)
                    v += [(x + a * s / 2, relief, z + c * s / 2) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                    f.append((b, b + 1, b + 2, b + 3))
        m = mesh("mortar", v, f, mat)
        m.parent = o
    return o


def arch_curve(half, spring, pointed=0.0, n=24):
    """The inner line of an arch from left to right. `pointed` 0 is round, 1 is steep gothic."""
    if pointed <= 0:
        return [(-half * math.cos(math.pi * i / n), spring + half * math.sin(math.pi * i / n)) for i in range(n + 1)]
    r = half * (1 + pointed)
    top = math.acos((r - half) / r)
    left = [(r - half - r * math.cos(top * i / (n // 2)), spring + r * math.sin(top * i / (n // 2))) for i in range(n // 2 + 1)]
    return left + [(-x, z) for x, z in reversed(left[:-1])]


def inside_arch(half, spring, pointed=0.0, grow=0.0):
    pts = arch_curve(half + grow, spring, pointed)

    def test(x, z, hw=0, hh=0):
        def at(px, pz):
            if abs(px) >= half + grow:
                return False
            if pz <= spring:
                return True
            for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
                if x0 <= px <= x1:
                    return pz < z0 + (z1 - z0) * (px - x0) / max(x1 - x0, 1e-6)
            return False
        return at(x, z) or at(x - hw * 0.8, z - hh * 0.8) or at(x + hw * 0.8, z - hh * 0.8)
    return test


def voussoirs(half, spring, mat, pointed=0.0, thick=0.3, deep=0.4, y=0.0, n=15, gap=0.012, bev=0.018, jamb=0.32, foot=0.0):
    """The dressed stones around an arch, with the jambs below it."""
    q = CHUNK[0]
    n, gap, bev, jamb = (n if q == 1 else max(7, round(n / q) | 1)), gap * q, bev * q, jamb * q
    inner, outer = arch_curve(half, spring, pointed, n * 2), arch_curve(half + thick, spring, pointed, n * 2)
    items = []
    for i in range(0, len(inner) - 2, 2):
        a, b, c, d = inner[i], inner[i + 2], outer[i + 2], outer[i]
        q = [Vector((p[0], 0, p[1])) for p in (a, b, c, d)]
        m = sum(q, Vector()) / 4
        q = [p + (m - p).normalized() * gap for p in q]
        e = rng.uniform(0, 0.02)
        items.append([q[0] + Vector((0, y - e, 0)), q[1] + Vector((0, y - e, 0)), q[1] + Vector((0, y + deep, 0)), q[0] + Vector((0, y + deep, 0)),
                      q[3] + Vector((0, y - e, 0)), q[2] + Vector((0, y - e, 0)), q[2] + Vector((0, y + deep, 0)), q[3] + Vector((0, y + deep, 0))])
    for s in (-1, 1):
        z = foot
        while z < spring - 0.02:
            h = min(jamb * rng.uniform(0.85, 1.15), spring - z)
            t = thick * rng.uniform(0.9, 1.35)
            items.append(((s * (half + t / 2), y + deep / 2, z + h / 2), (t / 2 - gap / 2, deep / 2, h / 2 - gap / 2), None))
            z += h
    o = pieces("arch", items, mat, bev)
    return rough_up(o, 0.01, 6)


def tiled(a, b, c, d, mat, across=0.17, down=0.24, r=0.085, lift=0.012, wobble=0.012):
    """Curved roof tiles on the slope a-b (eaves) to d-c (ridge): real half pipes, so that the edge has teeth."""
    a, b, c, d = map(Vector, (a, b, c, d))
    normal = (b - a).cross(d - a).normalized()
    rows = max(1, round((d - a).length / down))
    v, f = [], []
    seg = 6
    for k in range(rows):
        t0, t1 = k / rows, min(1.0, (k + 1.25) / rows)
        lo0, lo1, hi0, hi1 = a.lerp(d, t0), b.lerp(c, t0), a.lerp(d, t1), b.lerp(c, t1)
        n = max(1, round((lo1 - lo0).length / across))
        for i in range(n):
            for kind in (0, 1):
                u = (i + (0.5 if kind else 0.0) + 0.25) / n
                if u > 1:
                    continue
                p0, p1 = lo0.lerp(lo1, u), hi0.lerp(hi1, u)
                axis = (p1 - p0).normalized()
                side = axis.cross(normal).normalized()
                w = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * wobble
                base = len(v)
                for p, rad, up in ((p0 + w, r, lift * 2.6), (p1 + w, r * 0.82, lift)):
                    for s in range(seg + 1):
                        th = math.pi * s / seg
                        z = math.sin(th) * rad * (0.75 if not kind else -0.45)
                        v.append(p + side * math.cos(th) * rad * 0.95 + normal * (z + up + (0.02 if kind else 0.0)))
                for s in range(seg):
                    f.append((base + s, base + s + 1, base + seg + 2 + s, base + seg + 1 + s))
    o = mesh("tiles", v, f, mat, True)
    mod(o, "SOLIDIFY", thickness=0.014, offset=0)
    return o


def thatch(a, b, c, d, mat, deep=0.22):
    a, b, c, d = map(Vector, (a, b, c, d))
    n = (b - a).cross(d - a).normalized() * deep
    o = mesh("thatch", [a, b, c, d, a + n, b + n, c + n, d + n], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat)
    mod(o, "BEVEL", width=deep * 0.4, segments=4)
    return rough_up(o, 0.1, 5, 5)


def beam(p, q, w, mat, d=None, bev=0.012):
    """A timber from p to q."""
    p, q = Vector(p), Vector(q)
    o = pieces("beam", [((0, 0, 0), (w / 2, (d or w) / 2, (q - p).length / 2), None)], mat, bev)
    o.location, o.rotation_euler = (p + q) / 2, (q - p).to_track_quat("Z", "Y").to_euler()
    return o


def ground(size, mat, at=(0, 0, 0), bumps=0.08, scale=0.5, cuts=7, shape=None):
    n = 2 ** cuts
    v = []
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = (i / n - 0.5) * size[0], (j / n - 0.5) * size[1]
            v.append((x, y, shape(x + at[0], y + at[1]) if shape else 0))
    f = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]
    o = mesh("ground", v, f, mat, True)
    o.location = at
    return rough_up(o, bumps, scale)


def water(size, at, colour="#1d3236", ripples=0.25, scale=3.0, rough=0.05, round_=0):
    m, nt, b = _new("water")
    n, l = nt.nodes, nt.links
    b.inputs["Base Color"].default_value = (*srgb(colour), 1)
    b.inputs["Roughness"].default_value, b.inputs["IOR"].default_value = rough, 1.33
    b.inputs["Specular IOR Level"].default_value = 0.9
    tc, mp, ns, bm = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeMapping"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeBump")
    mp.inputs["Scale"].default_value = (1, 2.2, 1)
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = scale, 5
    bm.inputs["Strength"].default_value, bm.inputs["Distance"].default_value = ripples, 0.06
    l.new(tc.outputs["Object"], mp.inputs[0]); l.new(mp.outputs[0], ns.inputs["Vector"])
    l.new(ns.outputs[0], bm.inputs["Height"]); l.new(bm.outputs[0], b.inputs["Normal"])
    if round_:
        pts = [(size[0] / 2 * math.cos(a), size[1] / 2 * math.sin(a), 0) for a in np.linspace(0, 2 * math.pi, round_, endpoint=False) + math.pi / round_]
    else:
        pts = [(-size[0] / 2, -size[1] / 2, 0), (size[0] / 2, -size[1] / 2, 0), (size[0] / 2, size[1] / 2, 0), (-size[0] / 2, size[1] / 2, 0)]
    o = mesh("water", pts, [tuple(range(len(pts)))], m)
    o.location = at
    return o


def scatter(names, spots, scale=(0.8, 1.2), pick=None):
    for x, y, z in spots:
        nm = rng.choice(names)
        nm, pk = nm if isinstance(nm, tuple) else (nm, pick)
        prop(nm, (x, y, z), (0, 0, rng.uniform(0, 360)), rng.uniform(*scale), pk, centre=True)


# ---- slow parts once ----
def kept(name, fn, *a, **k):
    """Run `fn` once and keep what it made in the cache: cloth takes a minute to fall. A change of the code makes it anew."""
    import hashlib
    here = pathlib.Path(__file__).parent
    code = fn.__code__
    mark = hashlib.sha1(repr((name, a, k, code.co_code, code.co_consts, code.co_names)).encode() + (here / "people.py").read_bytes()).hexdigest()[:12]
    path = CACHE / "devcards/cloth" / f"{name}-{mark}.blend"
    if not path.exists():
        got = made(fn, *a, **k)
        path.parent.mkdir(parents=True, exist_ok=True)
        dg = bpy.context.evaluated_depsgraph_get()
        bpy.data.libraries.write(str(path), set(got), fake_user=True)
        return got
    with bpy.data.libraries.load(str(path)) as (src, dst):
        dst.objects = list(src.objects)
    return [link(o) for o in dst.objects if o]
