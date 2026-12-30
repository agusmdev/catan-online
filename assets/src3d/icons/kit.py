"""Sculpting, paint, light and render for the small painted objects. Runs inside Blender.

Axes while you model: x right, y up, z towards the viewer; an icon fills about -1..1.
Two ways to make a form:
  * `box`, `lathe`, `tube`, `slab`, `ball`: crisp things made at a bench (wood, iron, vellum).
  * `Clay`: soft forms that melt into each other (animals, cloth), each piece with its own colour.
`at(...)` moves and turns everything made inside its `with` block.
"""

import math
import random
from contextlib import contextmanager

import bmesh
import bpy
import numpy as np
import openvdb
from mathutils import Euler, Matrix, Vector

TO_BLENDER = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
_stack = [Matrix.Identity(4)]

# ---- the colours of the world: the same pigments as frontend/src/styles/tokens.css, as real things ----
OAK, OAK_DARK, OAK_PALE = "#8f5a2c", "#5b3517", "#c08a4c"
IRON, STEEL, GOLD, BRASS, BONE = "#59606b", "#b9c2cc", "#e8a92f", "#c98f35", "#f0e2c0"
VELLUM, INK, WAX = "#f3e3ba", "#241a24", "#b3271b"
RED, BLUE, GREEN, OCHRE, PLUM = "#b4282d", "#2f62b4", "#3f7a4a", "#d8902c", "#6b3d63"
LEATHER, STONE, CREAM = "#8a4d26", "#b3aa98", "#fbf2dc"


def lin(c):
    if not isinstance(c, str):
        return tuple(c)
    v = [int(c[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v)


@contextmanager
def at(x=0, y=0, z=0, rx=0, ry=0, rz=0, s=1):
    s = (s, s, s) if isinstance(s, (int, float)) else s
    m = Matrix.Translation((x, y, z)) @ Euler([math.radians(a) for a in (rx, ry, rz)]).to_matrix().to_4x4() @ Matrix.Diagonal((*s, 1))
    _stack.append(_stack[-1] @ m)
    yield
    _stack.pop()


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _stack[:] = [Matrix.Identity(4)]
    _mats.clear()
    random.seed(7)


# ---- paint ----
_mats = {}


def paint(colour=None, kind="matte", **o):
    """A painted surface. `colour=None` takes the colours of the clay.

    Every kind has what a miniature painter does: uneven pigment, a dark wash in the hollows and
    a dry brush of light on the edges. kinds: matte, wood, metal, fur, cloth, stone, gloss, glow.
    """
    key = (colour, kind, tuple(sorted(o.items())))
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(kind)
    m.use_nodes = True
    nt = m.node_tree
    n, bsdf = nt.nodes, nt.nodes["Principled BSDF"]

    def node(kind_, **inputs):
        x = n.new(kind_)
        for k, v in inputs.items():
            sock = x.inputs[int(k[1:])] if k[0] == "_" else x.inputs[k]
            if isinstance(v, bpy.types.NodeSocket):
                nt.links.new(v, sock)
            else:
                sock.default_value = v
        return x

    def math_(op, a, b=0.0, c=0.0, clamp=False):
        x = node("ShaderNodeMath", _0=a, _1=b, _2=c)
        x.operation, x.use_clamp = op, clamp
        return x.outputs[0]

    def mix(a, b, f, mode="MIX"):
        x = n.new("ShaderNodeMix")
        x.data_type, x.blend_type, x.clamp_factor = "RGBA", mode, True
        for sock, v in ((x.inputs[0], f), (x.inputs[6], a), (x.inputs[7], b)):
            if isinstance(v, bpy.types.NodeSocket):
                nt.links.new(v, sock)
            else:
                sock.default_value = v if isinstance(v, (int, float)) else (*lin(v), 1)
        return x.outputs[2]

    def ramp(v, lo, hi):
        x = node("ShaderNodeMapRange", _0=v, _1=lo, _2=hi, _3=0.0, _4=1.0)
        x.interpolation_type = "SMOOTHSTEP"
        return x.outputs[0]

    def noise(vec, scale, detail=3.0, rough=0.55, dist=0.0):
        return node("ShaderNodeTexNoise", Vector=vec, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist).outputs[0]

    pos = node("ShaderNodeTexCoord").outputs["Object"]
    if colour is None:
        a = n.new("ShaderNodeVertexColor")
        a.layer_name = "paint"
        base = a.outputs[0]
    else:
        base = node("ShaderNodeRGB").outputs[0]
        base.default_value = (*lin(colour), 1)

    # Uneven pigment: broad brush marks, darker and lighter.
    broad = noise(pos, o.get("grain", 3.0), 4.0, 0.6, 0.6)
    base = mix(base, mix(base, "#201030", 0.42), math_("MULTIPLY", ramp(broad, 0.60, 0.32), o.get("uneven", 0.55)))
    base = mix(base, mix(base, "#fff2c8", 0.30, "MIX"), math_("MULTIPLY", ramp(broad, 0.50, 0.75), o.get("uneven", 0.55)))
    height = None
    if kind == "wood":
        axis = o.get("axis", "y")  # along which the fibres run, in the axes of the modeller
        k = {"x": (0.8, 9, 9), "y": (9, 9, 0.8), "z": (9, 0.8, 9)}[axis]
        stretch = node("ShaderNodeVectorMath", _0=pos, _1=k)
        stretch.operation = "MULTIPLY"
        fibre = noise(stretch.outputs[0], 1.0, 5.0, 0.6, 1.2)
        base = mix(base, mix(base, "#1a0c06", 0.62), ramp(fibre, 0.52, 0.34))
        base = mix(base, mix(base, "#ffdc9a", 0.35), ramp(fibre, 0.55, 0.72))
        height = math_("MULTIPLY", fibre, 0.5)
    elif kind == "fur":
        # Hairs run away from a centre (the nose): strokes follow the form as a painter would lay them.
        cx, cy = o.get("centre", (0, 0))
        p = node("ShaderNodeSeparateXYZ", _0=pos).outputs
        dx, dy = math_("SUBTRACT", p[0], cx), math_("SUBTRACT", p[2], cy)
        ang = math_("ARCTAN2", dx, dy)
        r = math_("SQRT", math_("ADD", math_("MULTIPLY", dx, dx), math_("MULTIPLY", dy, dy)))
        v = node("ShaderNodeCombineXYZ", _0=math_("MULTIPLY", ang, o.get("hairs", 9.0)), _1=math_("MULTIPLY", r, 3.2), _2=math_("MULTIPLY", p[1], 3.0)).outputs[0]
        hair = noise(v, 1.6, 4.0, 0.62, 0.5)
        base = mix(base, mix(base, "#1c0d10", 0.60), ramp(hair, 0.50, 0.33))
        base = mix(base, mix(base, "#fff3d4", 0.45), ramp(hair, 0.54, 0.72))
        height = math_("MULTIPLY", hair, 1.1)
    elif kind == "cloth":
        weave = noise(pos, 26.0, 2.0)
        height = math_("MULTIPLY", weave, 0.25)
    elif kind == "stone":
        grit = noise(pos, 9.0, 6.0, 0.7)
        base = mix(base, mix(base, "#2a2230", 0.45), ramp(grit, 0.48, 0.32))
        height = math_("MULTIPLY", grit, 0.8)
    elif kind == "metal":
        height = math_("MULTIPLY", noise(pos, 7.0, 3.0), 0.25)  # hammer marks

    # Wash and dry brush.
    if kind != "glow":
        ao = node("ShaderNodeAmbientOcclusion", Distance=o.get("reach", 0.30))
        ao.samples = 6
        base = mix(base, mix(base, "#1a0b14", 0.80), math_("MULTIPLY", ramp(ao.outputs["AO"], 0.80, 0.25), o.get("wash", 0.9)))
        geo = node("ShaderNodeNewGeometry")
        if colour is None:
            edge = ramp(geo.outputs["Pointiness"], 0.515, 0.60)
        else:
            bev = node("ShaderNodeBevel", Radius=o.get("edge_width", 0.045))
            bev.samples = 6
            dot = node("ShaderNodeVectorMath", _0=bev.outputs[0], _1=geo.outputs["Normal"])
            dot.operation = "DOT_PRODUCT"
            edge = math_("MULTIPLY", ramp(dot.outputs["Value"], 0.985, 0.88), ramp(ao.outputs["AO"], 0.45, 0.85))
        base = mix(base, mix(base, "#fff6dc", 0.75), math_("MULTIPLY", edge, o.get("edge", 0.55)))

    nt.links.new(base, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = o.get("metallic", 0.85 if kind == "metal" else 0.0)
    bsdf.inputs["Roughness"].default_value = o.get("rough", {"metal": 0.34, "gloss": 0.12, "wood": 0.5, "fur": 0.62, "cloth": 0.75}.get(kind, 0.55))
    bsdf.inputs["Specular IOR Level"].default_value = 0.5
    bsdf.inputs["Alpha"].default_value = o.get("alpha", 1.0)
    if height is not None:
        b = node("ShaderNodeBump", Height=height, Strength=o.get("bump", 0.5), Distance=0.06)
        nt.links.new(b.outputs[0], bsdf.inputs["Normal"])
    if kind == "glow":
        nt.links.new(base, bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = o.get("power", 2.5)
    _mats[key] = m
    return m


# ---- things made at a bench ----
def _link(name, me, mat, smooth=40, bevel=0.0, segments=3):
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    # The place goes into the points, so that the grain and the brush marks have one size.
    me.transform(TO_BLENDER @ _stack[-1])
    if (_stack[-1].to_3x3()).determinant() < 0:
        me.flip_normals()
    me.materials.append(mat)
    if bevel:
        mod = ob.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments, mod.limit_method, mod.angle_limit = bevel, segments, "ANGLE", math.radians(35)
        mod.use_clamp_overlap = True
    me.shade_smooth()
    if smooth < 180:
        with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
            bpy.ops.object.shade_auto_smooth(angle=math.radians(smooth))
    return ob


def _mesh(verts, faces, mat, **k):
    me = bpy.data.meshes.new("m")
    me.from_pydata([tuple(v) for v in verts], [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    return _link("m", me, mat, **k)


def box(w, h, d, mat, bevel=0.03):
    x, y, z = w / 2, h / 2, d / 2
    v = [(a, b, c) for a in (-x, x) for b in (-y, y) for c in (-z, z)]
    return _mesh(v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat, bevel=bevel)


def lathe(profile, mat, n=48, bevel=0.0, **k):
    """Turned on a lathe around y. profile: (radius, y) from the bottom to the top."""
    v, f = [], []
    for r, y in profile:
        v += [(r * math.cos(2 * math.pi * i / n), y, r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    for j in range(len(profile) - 1):
        f += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
    f += [tuple(range(n)), tuple(range((len(profile) - 1) * n, len(profile) * n))]
    f = [q for q in f if len(set(q)) > 2]
    return _mesh(v, f, mat, bevel=bevel, **k)


def rod(a, b, r, mat, r2=None, n=20, bevel=0.0):
    """A round bar from a to b."""
    a, b = Vector(a), Vector(b)
    q = Vector((0, 1, 0)).rotation_difference(b - a).to_matrix().to_4x4()
    _stack.append(_stack[-1] @ Matrix.Translation(a) @ q)
    ob = lathe([(r, 0), (r if r2 is None else r2, (b - a).length)], mat, n, bevel)
    _stack.pop()
    return ob


def ball(r, mat, x=0, y=0, z=0, s=(1, 1, 1), n=24):
    pr = [(max(1e-6, r * math.sin(math.pi * i / n)), -r * math.cos(math.pi * i / n)) for i in range(n + 1)]
    with at(x, y, z, s=s):
        return lathe(pr, mat, n * 2, smooth=180)


def smooth_path(pts, steps=10, closed=False):
    """Catmull-Rom through the points."""
    p = [np.array(q, float) for q in pts]
    m = len(p)
    out = []
    for i in range(m if closed else m - 1):
        a, b, c, d = (p[(i + k) % m] if closed else p[min(max(i + k, 0), m - 1)] for k in (-1, 0, 1, 2))
        for t in np.linspace(0, 1, steps, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3))
    return out if closed else [*out, p[-1]]


def tube(pts, r, mat, n=14, closed=False, steps=10, flat=1.0):
    """A bent bar along points. r: one radius or one for each point. flat: thickness towards the viewer."""
    path = smooth_path([(*q, 0) if len(q) == 2 else q for q in pts], steps, closed)
    m = len(path)
    rs = np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(pts)), r) if hasattr(r, "__len__") else [r] * m
    v, f = [], []
    up = None
    for i, c in enumerate(path):
        a, b = path[(i - 1) % m if closed else max(i - 1, 0)], path[(i + 1) % m if closed else min(i + 1, m - 1)]
        t = Vector(b - a).normalized()
        if up is None:
            up = t.orthogonal().normalized() if abs(t.z) > 0.9 else Vector((0, 0, 1))
        up = (up - t * up.dot(t)).normalized()
        side = t.cross(up)
        for j in range(n):
            w = 2 * math.pi * j / n
            v.append(Vector(c) + side * math.cos(w) * rs[i] + up * math.sin(w) * rs[i] * flat)
    for i in range(m if closed else m - 1):
        f += [(i * n + j, i * n + (j + 1) % n, (i + 1) % m * n + (j + 1) % n, (i + 1) % m * n + j) for j in range(n)]
    if not closed:
        f += [tuple(range(n)), tuple(range((m - 1) * n, m * n))]
    return _mesh(v, f, mat, smooth=60)


def slab(outline, depth, mat, bevel=0.03, dome=None, holes=(), segments=3):
    """A flat shape of some thickness, its middle at z = 0. dome(x, y) lifts the front, as in a shield."""
    loops = [list(outline), *[list(h) for h in holes]]
    bm = bmesh.new()
    edges = []
    for loop in loops:
        vs = [bm.verts.new((x, y, 0)) for x, y in loop]
        edges += [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=dome is None, edges=edges, normal=(0, 0, 1))
    if dome:
        for _ in range(7):
            long = [e for e in bm.edges if e.calc_length() > 0.09]
            if not long:
                break
            bmesh.ops.subdivide_edges(bm, edges=long, cuts=1)
            bmesh.ops.triangulate(bm, faces=bm.faces)
    front = list(bm.faces)
    ret = bmesh.ops.extrude_face_region(bm, geom=front)
    back = [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]
    fixed = set(back)
    for v in bm.verts:
        lift = dome(v.co.x, v.co.y) if dome else 0
        v.co.z = lift + (-depth / 2 if v in fixed else depth / 2)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("slab")
    bm.to_mesh(me)
    bm.free()
    return _link("slab", me, mat, bevel=bevel, segments=segments)


def ring(r, n=48, a0=0, a1=360, x=0, y=0):
    full = abs(a1 - a0) >= 360
    return [(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / (n if full else n - 1))), y + r * math.sin(math.radians(a0 + (a1 - a0) * i / (n if full else n - 1)))) for i in range(n)]


def curved(pts, steps=8):
    return [tuple(q[:2]) for q in smooth_path(pts, steps, closed=True)]


def mirror(pts):
    """Closes a right half, given from the top to the bottom, with its reflection."""
    return list(pts) + [(-x, y) for x, y in reversed(pts) if abs(x) > 1e-6]


# ---- clay ----
class Clay:
    """Soft forms as distances. Every `add` melts into the last ones over the width k and brings its colour."""

    def __init__(self):
        self.ops = []

    def _local(self, inv):
        return lambda p: p @ inv[:3, :3].T + inv[:3, 3]

    def _put(self, mode, f, colour, k, box_, blend=None):
        m = np.array(_stack[-1])
        scale = abs(np.linalg.det(m[:3, :3])) ** (1 / 3)
        inv = np.linalg.inv(m)
        lo, hi = box_
        corners = np.array([(x, y, z, 1) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) @ m.T
        self.ops.append((mode, f, self._local(inv), scale, None if colour is None else np.array(lin(colour)), k * scale, corners[:, :3].min(0), corners[:, :3].max(0), blend))
        return self

    @staticmethod
    def _ellipsoid(c, r):
        c, r = np.array(c, float), np.array(r, float) if hasattr(r, "__len__") else np.full(3, float(r))

        def f(p):
            q = (p - c) / r
            k0 = np.sqrt((q * q).sum(1)) + 1e-9
            k1 = np.sqrt(((q / r) ** 2).sum(1)) + 1e-9
            return k0 * (k0 - 1) / k1

        return f, (c - r, c + r)

    @staticmethod
    def _limb(pts, rs):
        pts = [np.array(q, float) for q in pts]
        rs = list(rs) if hasattr(rs, "__len__") else [rs] * len(pts)

        def f(p):
            best = None
            for a, b, ra, rb in zip(pts, pts[1:], rs, rs[1:]):
                ab = b - a
                t = np.clip(((p - a) @ ab) / (ab @ ab + 1e-12), 0, 1)
                d = np.linalg.norm(p - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)
                best = d if best is None else np.minimum(best, d)
            return best

        m = max(rs)
        return f, (np.min(pts, 0) - m, np.max(pts, 0) + m)

    def egg(self, x, y, z, r, colour, k=0.08):
        return self._put("add", *self._swap(self._ellipsoid((x, y, z), r), colour, k))

    def limb(self, pts, rs, colour, k=0.06):
        return self._put("add", *self._swap(self._limb(pts, rs), colour, k))

    def cut_egg(self, x, y, z, r, colour=None, k=0.05):
        return self._put("cut", *self._swap(self._ellipsoid((x, y, z), r), colour, k))

    def cut_limb(self, pts, rs, colour=None, k=0.04):
        return self._put("cut", *self._swap(self._limb(pts, rs), colour, k))

    def tint(self, x, y, z, r, colour, soft=0.10):
        """Only colour: a patch with a soft edge."""
        return self._put("tint", *self._swap(self._ellipsoid((x, y, z), r), colour, soft))

    def tint_limb(self, pts, rs, colour, soft=0.05):
        return self._put("tint", *self._swap(self._limb(pts, rs), colour, soft))

    @staticmethod
    def _swap(shape, colour, k):
        f, b = shape
        return f, colour, k, b

    def both(self, name, *a, **kw):
        """The same call left and right."""
        for s in (1, -1):
            b = list(a)
            if name in ("limb", "cut_limb", "tint_limb"):
                b[0] = [(s * q[0], *q[1:]) for q in b[0]]
            else:
                b[0] = s * b[0]
            getattr(self, name)(*b, **kw)
        return self

    def field(self, p, colours=False):
        d = np.full(len(p), 9.0)
        col = np.zeros((len(p), 3)) + 0.5 if colours else None
        for mode, f, local, scale, c, k, lo, hi, _ in self.ops:
            if mode == "tint" and not colours:
                continue
            near = ((p > lo - 3 * k - 0.06) & (p < hi + 3 * k + 0.06)).all(1)
            if not near.any():
                continue
            e = f(local(p[near])) * scale
            if mode == "tint":
                w = np.clip(0.5 - e / k, 0, 1)
                w = (w * w * (3 - 2 * w))[:, None]
                col[near] = col[near] * (1 - w) + c * w
                continue
            old = d[near]
            if mode == "add":
                h = np.clip(0.5 + 0.5 * (old - e) / k, 0, 1)
                d[near] = old * (1 - h) + e * h - k * h * (1 - h)
            else:
                h = np.clip(0.5 - 0.5 * (old + e) / k, 0, 1)
                d[near] = old * (1 - h) - e * h + k * h * (1 - h)
            if colours and c is not None:
                w = (np.clip((h - 0.5) * 2.2 + 0.5, 0, 1))[:, None]  # paint has a firmer edge than the form
                col[near] = col[near] * (1 - w) + c * w
        return (d, col) if colours else d

    def make(self, mat, size=0.02):
        solid = [o for o in self.ops if o[0] == "add"]
        lo, hi = np.min([o[6] for o in solid], 0) - 0.12, np.max([o[7] for o in solid], 0) + 0.12
        big = 4
        n = np.ceil((hi - lo) / (size * big)).astype(int) + 1
        axes = [lo[i] + np.arange(n[i]) * size * big for i in range(3)]
        grid = np.stack(np.meshgrid(*axes, indexing="ij"), -1).reshape(-1, 3)
        coarse = self.field(grid).reshape(n)
        full = np.repeat(np.repeat(np.repeat(coarse, big, 0), big, 1), big, 2).astype(np.float32)
        # Exact values only near the surface. A cell covers its corner to the next one.
        where = np.argwhere(np.abs(coarse) < size * big * 2.4)
        off = np.stack(np.meshgrid(*[np.arange(big)] * 3, indexing="ij"), -1).reshape(-1, 3)
        for part in np.array_split(where, max(1, len(where) // 6000)):
            ijk = (part[:, None, :] * big + off[None]).reshape(-1, 3)
            full[ijk[:, 0], ijk[:, 1], ijk[:, 2]] = self.field(lo + ijk * size)
        g = openvdb.FloatGrid(9.0)
        g.copyFromArray(full)
        pts, quads = g.convertToQuads(isovalue=0.0)
        pts = pts * size + lo
        _, col = self.field(pts, colours=True)
        me = bpy.data.meshes.new("clay")
        me.from_pydata(pts.tolist(), [], quads[:, ::-1].tolist())
        a = me.color_attributes.new("paint", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.c_[np.clip(col, 0, 1), np.ones(len(col))].astype(np.float32).ravel())
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        keep, _stack[:] = _stack[:], [Matrix.Identity(4)]  # the points are in the world already
        ob = _link("clay", me, mat, smooth=180)
        _stack[:] = keep
        return ob


# ---- light, camera, render ----
def light(kind="icon"):
    """A high window on the left, the warm hall on the right, a cool edge from behind. One light for all."""
    sc = bpy.context.scene
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    tex = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tex.outputs["Generated"], sep.inputs[0])
    mm = nt.nodes.new("ShaderNodeMapRange")
    mm.inputs[1].default_value, mm.inputs[2].default_value = -1, 1
    nt.links.new(sep.outputs[2], mm.inputs[0])
    nt.links.new(mm.outputs[0], mr.inputs[0])
    cr = mr.color_ramp
    cr.elements[0].color, cr.elements[1].color = (0.10, 0.045, 0.025, 1), (0.80, 0.86, 1.0, 1)
    for p, c in ((0.42, (0.16, 0.08, 0.05, 1)), (0.55, (0.62, 0.50, 0.40, 1))):
        cr.elements.new(p).color = c
    nt.links.new(mr.outputs[0], nt.nodes["Background"].inputs[0])
    nt.nodes["Background"].inputs[1].default_value = 0.55

    def area(loc, size, power, colour):
        d = bpy.data.lights.new("a", "AREA")
        d.energy, d.size, d.color = power, size, colour
        o = bpy.data.objects.new("a", d)
        sc.collection.objects.link(o)
        o.location = TO_BLENDER @ Vector(loc)
        o.rotation_euler = (-Vector(o.location)).to_track_quat("-Z", "Y").to_euler()

    area((-3.2, 4.2, 4.0), 1.8, 330, (1.0, 0.93, 0.80))
    area((4.2, 0.6, 3.2), 2.6, 70, (1.0, 0.72, 0.46))
    area((2.6, 3.0, -3.6), 1.6, 260, (0.80, 0.90, 1.0))
    area((-3.6, -0.4, -2.4), 1.6, 120, (1.0, 0.80, 0.55))


def camera(half=1.28, tilt=12, turn=0, x=0, y=0, lens=85):
    sc = bpy.context.scene
    c = bpy.data.cameras.new("c")
    o = bpy.data.objects.new("c", c)
    sc.collection.objects.link(o)
    sc.camera = o
    c.lens, c.sensor_width = lens, 36
    dist = half * lens / 18
    t, u = math.radians(tilt), math.radians(turn)
    v = Vector((math.sin(u) * math.cos(t), math.sin(t), math.cos(u) * math.cos(t))) * dist
    aim = Vector((x, y, 0))
    o.location = TO_BLENDER @ (aim + v)
    o.rotation_euler = (TO_BLENDER.to_3x3() @ -v).to_track_quat("-Z", "Y").to_euler()


def render(path, px, samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device, cy.samples, cy.use_adaptive_sampling = "CPU", samples, False
    cy.use_denoising, cy.denoiser, cy.seed = True, "OPENIMAGEDENOISE", 1
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces = 5, 2, 3, 4
    cy.caustics_reflective = cy.caustics_refractive = False
    sc.render.resolution_x = sc.render.resolution_y = px
    sc.render.film_transparent = True
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGBA"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
