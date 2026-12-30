"""Mesh kit: every model is written as vertices and faces, with one colour and one material per part."""
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")


def lin(c):
    """'#rrggbb' or an (r, g, b) in sRGB -> linear rgb tuple."""
    if isinstance(c, str):
        c = [int(c[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x < 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c[:3])


def mix(a, b, t):
    """Blend two hex colours in sRGB."""
    f = lambda h: [int(h[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(f(a), f(b)))


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(x, y, seed=0):
    """Value noise in -1..1 on numpy arrays."""
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    u, v = x - xi, y - yi
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)

    def h(i, j):
        n = (i * 374761393 + j * 668265263 + seed * 1274126177) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 32767.5 - 1

    return (h(xi, yi) * (1 - u) + h(xi + 1, yi) * u) * (1 - v) + (h(xi, yi + 1) * (1 - u) + h(xi + 1, yi + 1) * u) * v


def fbm(x, y, seed=0, octaves=4):
    return sum(noise(x * 2**o, y * 2**o, seed + o) / 2**o for o in range(octaves)) / 1.8


class Builder:
    """Collects parts, then becomes one object with its own origin."""

    def __init__(self, share=None, m=None):
        self.d = share or dict(v=[], f=[], c=[], m=[], s=[], mats=[])
        self.m = m or Matrix()

    def at(self, x=0, y=0, z=0, rz=0, s=1, rx=0, ry=0):
        scale = Matrix.Diagonal((*(s if isinstance(s, tuple) else (s, s, s)), 1))
        rot = Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rx, 4, "X")
        return Builder(self.d, self.m @ Matrix.Translation((x, y, z)) @ rot @ scale)

    def add(self, verts, faces, col, mat="paint", smooth=False):
        d = self.d
        base = len(d["v"])
        flip = self.m.determinant() < 0
        cols = [lin(col)] * len(verts) if isinstance(col, str) else col
        d["v"] += [tuple(self.m @ Vector(v)) for v in verts]
        d["c"] += cols
        if mat not in d["mats"]:
            d["mats"].append(mat)
        slot = d["mats"].index(mat)
        for f in faces:
            d["f"].append(tuple(base + i for i in (reversed(f) if flip else f)))
            d["m"].append(slot)
            d["s"].append(smooth)
        return self

    # ---- solids ----
    def lathe(self, profile, col, seg=24, mat="paint", smooth=True, wobble=None, cap=True):
        """profile: [(radius, z)] from bottom to top. A radius of 0 closes the end to a point. cap=False leaves rings open."""
        vs, fs, rings = [], [], []
        for r, z in profile:
            if r <= 1e-6:
                rings.append([len(vs)])
                vs.append((0, 0, z))
            else:
                rings.append(list(range(len(vs), len(vs) + seg)))
                for i in range(seg):
                    a = 2 * math.pi * i / seg
                    k = r * (wobble(a, z) if wobble else 1)
                    vs.append((k * math.cos(a), k * math.sin(a), z))
        for lo, hi in zip(rings, rings[1:]):
            for i in range(seg):
                j = (i + 1) % seg
                if len(lo) == 1 and len(hi) == 1:
                    continue
                if len(lo) == 1:
                    fs.append((lo[0], hi[j], hi[i]))
                elif len(hi) == 1:
                    fs.append((lo[i], lo[j], hi[0]))
                else:
                    fs.append((lo[i], lo[j], hi[j], hi[i]))
        if cap and len(rings[0]) > 1:
            fs.append(tuple(reversed(rings[0])))
        if cap and len(rings[-1]) > 1:
            fs.append(tuple(rings[-1]))
        return self.add(vs, fs, col, mat, smooth)

    def ball(self, r, col, seg=14, mat="paint", smooth=True, jitter=0, seed=0):
        """r: radius or (rx, ry, rz), centred on the origin of this builder."""
        rx, ry, rz = r if isinstance(r, tuple) else (r, r, r)
        n = max(4, seg // 2)
        prof = [(math.sin(math.pi * i / n), -math.cos(math.pi * i / n)) for i in range(n + 1)]
        prof[0], prof[-1] = (0, -1), (0, 1)
        rng = np.random.default_rng(seed)
        wob = (lambda a, z: 1 + jitter * (rng.random() * 2 - 1)) if jitter else None
        return self.at(s=(rx, ry, rz)).lathe(prof, col, seg, mat, smooth, wob)

    def box(self, x, y, z, col, mat="paint", top=1.0, base=0.0):
        """Size x, y, z standing on z = base. top < 1 tapers it."""
        a, b, t = x / 2, y / 2, top
        vs = [(-a, -b, base), (a, -b, base), (a, b, base), (-a, b, base)]
        vs += [(px * t, py * t, base + z) for px, py, _ in vs]
        fs = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        return self.add(vs, fs, col, mat)

    def gable(self, w, length, h, col, mat="paint", base=0.0, over=0.0, thick=0.0):
        """Triangular prism with its ridge along x."""
        a, b = length / 2 + over, w / 2 + over
        z = base - thick
        vs = [(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z)]
        vs += [(-a, -b, base), (a, -b, base), (a, b, base), (-a, b, base), (-a, 0, base + h), (a, 0, base + h)]
        fs = [(3, 2, 1, 0), (4, 5, 9, 8), (6, 7, 8, 9), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 9, 5), (3, 0, 4, 8, 7)]
        return self.add(vs, fs, col, mat)

    def prism(self, poly, z0, z1, col, mat="paint", inset=0.0):
        """Extrude a counter-clockwise polygon. inset > 0 chamfers the top edge."""
        n, vs = len(poly), [(x, y, z0) for x, y in poly]
        fs = [tuple(reversed(range(n)))]
        if inset:
            vs += [(x, y, z1 - inset) for x, y in poly]
            vs += [(x, y, z1) for x, y in offset(poly, -inset)]
            fs += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
            fs += [(n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i) for i in range(n)]
            fs.append(tuple(range(2 * n, 3 * n)))
        else:
            vs += [(x, y, z1) for x, y in poly]
            fs += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
            fs.append(tuple(range(n, 2 * n)))
        return self.add(vs, fs, col, mat)

    def tube(self, path, r, col, mat="paint", seg=8, smooth=True):
        """Round tube through 3D points. r: a radius or one radius per point."""
        pts = [Vector(p) for p in path]
        rs = r if isinstance(r, (list, tuple)) else [r] * len(pts)
        vs, fs = [], []
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            side = t.cross(Vector((0, 0, 1)))
            side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
            up = side.cross(t)
            for k in range(seg):
                a = 2 * math.pi * k / seg
                vs.append(tuple(p + (side * math.cos(a) + up * math.sin(a)) * rs[i]))
        for i in range(len(pts) - 1):
            for k in range(seg):
                j = (k + 1) % seg
                fs.append((i * seg + k, i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k)[::-1])
        fs += [tuple(range(seg)), tuple(reversed(range(len(vs) - seg, len(vs))))]
        return self.add(vs, fs, col, mat, smooth)

    # ---- flat drawing ----
    def shape(self, pts, z, col, mat="paint"):
        """Filled flat polygon, concave allowed."""
        tris = tessellate_polygon([[Vector((x, y, 0)) for x, y in pts]])
        up = []
        for a, b, c in tris:
            (ax, ay), (bx, by), (cx, cy) = pts[a], pts[b], pts[c]
            up.append((a, b, c) if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else (a, c, b))
        return self.add([(x, y, z) for x, y in pts], up, col, mat)

    def stroke(self, pts, z, w, col, closed=False, taper=False, mat="paint", seed=0):
        """Pen line whose width breathes like a quill."""
        n = len(pts)
        if n < 2:
            return self
        vs, fs = [], []
        for i in range(n):
            a = pts[(i - 1) % n] if closed or i else pts[0]
            b = pts[(i + 1) % n] if closed or i < n - 1 else pts[-1]
            dx, dy = b[0] - a[0], b[1] - a[1]
            k = math.hypot(dx, dy) or 1
            # A broad nib is thicker in one direction.
            nib = 0.78 + 0.34 * abs(math.sin(math.atan2(dy, dx) - 0.7)) + 0.1 * math.sin(i * 1.7 + seed)
            half = w / 2 * nib
            if taper:
                half *= max(0.12, math.sin(math.pi * min(1, (i + 0.3) / (n - 0.4))) ** 0.6)
            x, y = pts[i]
            vs += [(x - dy / k * half, y + dx / k * half, z), (x + dy / k * half, y - dx / k * half, z)]
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            fs.append((2 * i, 2 * i + 1, 2 * j + 1, 2 * j))
        return self.add(vs, fs, col, mat)

    def text(self, s, size, font, col, mat="paint", z=0.0, depth=0.0, bevel=0.0):
        """Text centred on the origin. size is the real height of the glyphs."""
        vs, fs = glyphs(s, font, depth / size if depth else 0, bevel / size if bevel else 0)
        return self.at(0, 0, z + (depth / 2 if depth else 0), s=size).add(vs, fs, col, mat)

    def build(self, name, mats, loc=(0, 0, 0), parent=None, bevel=0, segments=2, subsurf=0, ink=0):
        d = self.d
        me = bpy.data.meshes.new(name)
        me.from_pydata(d["v"], [], d["f"])
        for m in d["mats"]:
            me.materials.append(mats[m])
        me.polygons.foreach_set("material_index", d["m"])
        me.polygons.foreach_set("use_smooth", d["s"])
        col = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        col.data.foreach_set("color", np.c_[np.array(d["c"], float).reshape(-1, 3), np.ones(len(d["v"]))].ravel())
        me.update()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = loc
        if parent:
            ob.parent = parent
        if subsurf:
            mod = ob.modifiers.new("round", "SUBSURF")
            mod.levels = mod.render_levels = subsurf
        if bevel:
            mod = ob.modifiers.new("chamfer", "BEVEL")
            mod.width, mod.segments, mod.limit_method, mod.angle_limit = bevel, segments, "ANGLE", math.radians(35)
            mod.use_clamp_overlap = True
        if ink:
            ink_outline(ob, mats["ink"], mats["contour"], ink)
        return ob


def ink_outline(ob, mat, hull_mat, width):
    """Contour as an inverted hull plus drawn creases, kept as a child so it can be split off later."""
    import bmesh

    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    creases = Builder()
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(38) and e.calc_length() > 0.025:
            creases.tube([e.verts[0].co, e.verts[1].co], width * 0.36, "#000000", "ink", 5, False)
    hull = bm.copy()
    bm.free()
    bmesh.ops.recalc_face_normals(hull, faces=hull.faces)
    hull.normal_update()
    for v in hull.verts:
        v.co += v.normal * width * min(2.0, v.calc_shell_factor())
    bmesh.ops.reverse_faces(hull, faces=hull.faces)
    me = bpy.data.meshes.new(ob.name + ".contour")
    hull.to_mesh(me)
    hull.free()
    me.materials.clear()
    me.materials.append(hull_mat)
    me.polygons.foreach_set("material_index", [0] * len(me.polygons))
    parts = [bpy.data.objects.new(ob.name + ".contour", me)]
    bpy.context.scene.collection.objects.link(parts[0])
    if creases.d["v"]:
        parts.append(creases.build(ob.name + ".creases", {"ink": mat}))
    for p in parts:
        p.parent = ob
        p.visible_shadow = p.visible_diffuse = p.visible_glossy = False


_glyphs, _fonts = {}, {}


def glyphs(s, font, depth=0.0, bevel=0.0):
    key = (s, font, round(depth, 4), round(bevel, 4))
    if key not in _glyphs:
        if font not in _fonts:
            _fonts[font] = bpy.data.fonts.load(os.path.join(FONTS, font))
        cu = bpy.data.curves.new("glyph", "FONT")
        cu.body, cu.font, cu.resolution_u = s, _fonts[font], 6
        cu.align_x = "CENTER"
        ob = bpy.data.objects.new("glyph", cu)
        bpy.context.scene.collection.objects.link(ob)

        def mesh():
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
            out = [tuple(v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons]
            bpy.data.meshes.remove(me)
            return out

        flat, _ = mesh()
        ys, xs = [v[1] for v in flat], [v[0] for v in flat]
        h = max(ys) - min(ys)
        cu.extrude, cu.bevel_depth, cu.bevel_resolution = depth * h / 2, bevel * h, 1
        cu.offset = -bevel * h
        vs, fs = mesh()
        cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
        _glyphs[key] = [((x - cx) / h, (y - cy) / h, z / h) for x, y, z in vs], fs
        bpy.data.objects.remove(ob)
    return _glyphs[key]


# ---- 2D helpers ----
def offset(poly, d):
    """Move every edge of a closed polygon outwards by d (negative: inwards)."""
    n, out = len(poly), []
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = poly[i - 1], poly[i], poly[(i + 1) % n]
        n1, n2 = Vector((by - ay, ax - bx)).normalized(), Vector((cy - by, bx - cx)).normalized()
        k = n1 + n2
        k = k / max(0.35, k.dot(n1)) if k.length > 1e-6 else n1
        out.append((bx + k.x * d, by + k.y * d))
    return out


def ngon(n, r, turn=0.0):
    return [(r * math.cos(turn + 2 * math.pi * i / n), r * math.sin(turn + 2 * math.pi * i / n)) for i in range(n)]


def hexagon(r):
    return ngon(6, r, math.pi / 6)


def foil(lobes, r, depth, n=96, turn=0.0):
    """Quatrefoil and friends, as a smooth lobed ring."""
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1 - depth + depth * abs(math.cos(lobes * (a - turn) / 2)) ** 0.7
        out.append((r * k * math.cos(a), r * k * math.sin(a)))
    return out


def edge_distance(x, y, r=1.0):
    """Distance to the border of a pointy-top hexagon with circumradius r."""
    ap = r * math.sqrt(3) / 2
    return ap - np.max([x * math.cos(math.radians(60 * i)) + y * math.sin(math.radians(60 * i)) for i in range(6)], axis=0)


def relief(b, fn, n=56, r=0.97, depth=0.22, round_edge=0.05, mat="tile", smooth=True):
    """Hexagonal block whose top is fn(x, y) -> (height, linear rgb array)."""
    pts, idx = [], {}
    for i in range(-n, n + 1):
        for j in range(max(-n, -i - n), min(n, -i + n) + 1):
            idx[(i, j)] = len(pts)
            pts.append((i, j))
    ij = np.array(pts, float)
    # Axes of the lattice point at the corners of a pointy-top hexagon.
    x = r * (ij[:, 0] + ij[:, 1]) / n * math.sqrt(3) / 2
    y = r * (ij[:, 1] - ij[:, 0]) / n / 2
    z, col = fn(x, y)
    d = np.clip(edge_distance(x, y, r), 0, round_edge)
    z = z - (round_edge - np.sqrt(np.maximum(0, round_edge**2 - (round_edge - d) ** 2)))
    fs = []
    for (i, j), a in idx.items():
        p, q, s = idx.get((i + 1, j)), idx.get((i, j + 1)), idx.get((i + 1, j - 1))
        if p is not None and q is not None:
            fs.append((a, p, q))
        if p is not None and s is not None:
            fs.append((a, s, p))
    rim = []
    for (di, dj), start in zip([(-1, 1), (-1, 0), (0, -1), (1, -1), (1, 0), (0, 1)], [(n, 0), (0, n), (-n, n), (-n, 0), (0, -n), (n, -n)]):
        i, j = start
        for _ in range(n):
            rim.append(idx[(i, j)])
            i, j = i + di, j + dj
    vs = list(zip(x, y, z))
    base = len(vs)
    vs += [(x[k], y[k], -depth) for k in rim]
    m = len(rim)
    fs += [(rim[k], base + k, base + (k + 1) % m, rim[(k + 1) % m]) for k in range(m)]
    fs.append(tuple(range(base, base + m))[::-1])
    cols = [tuple(c) for c in col] + [tuple(col[k]) for k in rim]
    return b.add([tuple(map(float, v)) for v in vs], fs, cols, mat, smooth)
