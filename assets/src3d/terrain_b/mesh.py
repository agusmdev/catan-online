"""A small mesh builder. Everything is in the game's axes: X right, Y up, Z towards the player."""
import math
import random

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import paint


def rect(name):
    if name in paint.TOPS:
        return (*paint.TOPS[name], *paint.CELL)
    return paint.RECTS[name]


def uv(name, s, t):
    x, y, w, h = rect(name)
    s, t = min(max(s, 0), 1), min(max(t, 0), 1)
    return (x + 3 + s * (w - 6)) / paint.SIZE, 1 - (y + h - 3 - t * (h - 6)) / paint.SIZE


class Mesh:
    def __init__(self, seed=1):
        self.v, self.f, self.uv, self.smooth, self.sheet = [], [], [], [], []
        self.r = random.Random(seed)

    @property
    def triangles(self):
        return sum(len(f) - 2 for f in self.f)

    def face(self, idx, sw, st, smooth=False):
        self.f.append(tuple(idx))
        self.uv.append([uv(sw, *p) for p in st])
        self.smooth.append(smooth)
        self.sheet.append(sw)

    def grid(self, rows, sw, st, smooth=True, loop=False):
        """rows: lists of points of the same length. st(i, j) gives the paint of row i, point j."""
        base, n = len(self.v), len(rows[0])
        for row in rows:
            self.v += [tuple(p) for p in row]
        for i in range(len(rows) - 1):
            for j in range(n if loop else n - 1):
                k = (j + 1) % n
                a, b, c, d = base + i * n + j, base + i * n + k, base + (i + 1) * n + k, base + (i + 1) * n + j
                self.face((a, b, c, d), sw, (st(i, j), st(i, j + 1), st(i + 1, j + 1), st(i + 1, j)), smooth)
        return base

    def fan(self, ring, tip, sw, s=(0, 1), t=(0, 1), smooth=False):
        base, n = len(self.v), len(ring)
        self.v += [tuple(p) for p in ring] + [tuple(tip)]
        for j in range(n):
            u0, u1 = (s[0] + (s[1] - s[0]) * q / n for q in (j, j + 1))
            self.face((base + j, base + (j + 1) % n, base + n), sw, ((u0, t[0]), (u1, t[0]), ((u0 + u1) / 2, t[1])), smooth)

    def box(self, centre, size, sw, turn=(0, 0, 0), taper=1.0, skip=""):
        """The longest side of each face runs along the grain. turn: degrees about X, Y, Z, in that order."""
        sx, sy, sz = (q / 2 for q in size)
        base = len(self.v)
        pts = [(x * (taper if y > 0 else 1), y, z * (taper if y > 0 else 1)) for y in (-sy, sy) for z in (sz, -sz) for x in (-sx, sx)]
        self.v += [tuple(p) for p in self.turned(pts, turn, centre)]
        faces = {"d": (2, 3, 1, 0), "u": (4, 5, 7, 6), "f": (0, 1, 5, 4), "b": (3, 2, 6, 7), "r": (1, 3, 7, 5), "l": (2, 0, 4, 6)}
        dims = {"d": (sx, sz), "u": (sx, sz), "f": (sx, sy), "b": (sx, sy), "r": (sz, sy), "l": (sz, sy)}
        for key, idx in faces.items():
            if key in skip:
                continue
            st = [(0, 0), (1, 0), (1, 1), (0, 1)]
            if dims[key][1] > dims[key][0]:
                st = [(0, 1), (0, 0), (1, 0), (1, 1)]
            self.face([base + i for i in idx], sw, st)

    @staticmethod
    def turned(pts, turn, centre=(0, 0, 0)):
        out = []
        a, b, c = (math.radians(q) for q in turn)
        for x, y, z in pts:
            y, z = y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)
            x, y = x * math.cos(c) - y * math.sin(c), x * math.sin(c) + y * math.cos(c)
            x, z = x * math.cos(b) + z * math.sin(b), -x * math.sin(b) + z * math.cos(b)
            out.append((x + centre[0], y + centre[1], z + centre[2]))
        return out

    def beam(self, a, b, width, sw, depth=None):
        """A board from a to b."""
        a, b = Vector(a), Vector(b)
        d = b - a
        yaw = math.degrees(math.atan2(-d.z, d.x))
        pitch = math.degrees(math.atan2(d.y, math.hypot(d.x, d.z)))
        self.box((a + b) / 2, (d.length, width, depth or width), sw, (0, yaw, pitch))

    def tube(self, path, radii, sw, sides=5, tip=True, smooth=True):
        path = [Vector(p) for p in path]
        rows = []
        for i, p in enumerate(path):
            d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            u = d.cross(Vector((0.13, 0.2, 0.97))).normalized()
            w = d.cross(u)  # this order turns the faces outwards
            rows.append([p + (u * math.cos(q) + w * math.sin(q)) * radii[i] for q in (2 * math.pi * j / sides for j in range(sides))])
        n = len(path) - 1
        self.grid(rows, sw, lambda i, j: (i / n, j / sides), smooth, True)
        if tip:
            self.fan(rows[-1], path[-1] + (path[-1] - path[-2]).normalized() * radii[-1], sw, (0.8, 1), (0, 1), smooth)

    def lathe(self, centre, profile, sw, sides=8, turn=0, smooth=True, span=(0, 1), t=(0, 1), wob=0.0):
        """profile: (radius, height) from the bottom up."""
        cx, cy, cz = centre
        amp = [1 + self.r.uniform(-wob, wob) for _ in range(sides)]
        rows = [[(cx + r * amp[j] * math.sin(a), cy + y, cz + r * amp[j] * math.cos(a))
                 for j, a in enumerate(2 * math.pi * j / sides + turn for j in range(sides))] for r, y in profile]
        n = len(profile) - 1
        self.grid(rows, sw, lambda i, j: (span[0] + (span[1] - span[0]) * j / sides, t[0] + (t[1] - t[0]) * i / n), smooth, True)
        return rows

    def stone(self, centre, size, sw, seed, turn=0, rough=0.22):
        """A chipped stone of 20 flat faces, resting on the ground."""
        r = random.Random(seed)
        g = (1 + 5 ** 0.5) / 2
        raw = [(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)]
        pts = []
        for p in raw:
            k = r.uniform(1 - rough, 1 + rough) / 1.9
            pts.append((p[0] * k * size[0], max(p[1] * k, -0.45) * size[1], p[2] * k * size[2]))
        base = len(self.v)
        self.v += self.turned(pts, (0, turn, 0), (centre[0], centre[1] + 0.4 * size[1], centre[2]))
        tris = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
                (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        for a, b, c in tris:
            if sum(self.v[base + q][1] <= centre[1] + 0.02 * size[1] for q in (a, b, c)) == 3:
                continue  # nobody sees the underside
            s, t = r.random() * 0.6, r.random() * 0.6
            self.face((base + a, base + b, base + c), sw, ((s, t), (s + 0.4, t), (s + 0.2, t + 0.4)))

    def build(self, name, material, shade):
        """shade(points, normals) gives the soft occlusion of the parts, kept in the colour of the corners."""
        me = bpy.data.meshes.new(name)
        me.from_pydata([(x, -z, y) for x, y, z in self.v], [], self.f)
        layer = me.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", np.array([p for f in self.uv for p in f], np.float32).ravel())
        me.polygons.foreach_set("use_smooth", self.smooth)
        me.materials.append(material)
        me.update()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        if shade:
            tint = me.color_attributes.new("Color", "BYTE_COLOR", "CORNER")
            tint.data.foreach_set("color", shade(me))
            me.color_attributes.render_color_index = me.color_attributes.active_color_index = 0
        return ob


def rays(count, seed=3):
    """Directions of a half sphere around +Z, more of them near the pole."""
    out = []
    for i in range(count):
        u, a = (i + 0.5) / count, i * 2.399963 + seed
        r = math.sqrt(u)
        out.append(Vector((r * math.cos(a), r * math.sin(a), math.sqrt(1 - u))))
    return out


def occlusion(tree, point, normal, dirs, reach):
    q = Vector((0, 0, 1)).rotation_difference(normal)
    start = point + normal * 0.004
    hit = 0.0
    for d in dirs:
        where = tree.ray_cast(start, q @ d, reach)
        if where[0] is not None:
            hit += 1 - 0.5 * where[3] / reach
    return 1 - hit / len(dirs)


def tree_of(mesh, sheet=None):
    """For rays. With a sheet, only the faces painted with it."""
    faces = [f for f, s in zip(mesh.f, mesh.sheet) if sheet in (None, s)]
    return BVHTree.FromPolygons([Vector((x, -z, y)) for x, y, z in mesh.v], faces)
