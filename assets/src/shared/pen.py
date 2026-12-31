"""Drawing in page space. One Pen draws one sprite: each call lies on top of the last one."""
import math
import os

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

from .spec import CORNERS, INK, MIN_LINE

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "GrenzeGotisch-Bold.ttf")
STEP = 0.0004


def linear(h):
    c = [int(h[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x < 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def tint(a, b, t):
    f = lambda h: [int(h[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(f(a), f(b)))


# ---- shapes: every helper returns a list of points ----
def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def circle(x, y, r, n=32, ry=None):
    return [(x + r * math.cos(2 * math.pi * i / n), y + (ry or r) * math.sin(2 * math.pi * i / n)) for i in range(n)]


def hexagon(inset=0.0, k=1.0):
    """The tile outline, moved inwards by inset (W, measured on the page)."""
    pts = [(x * k, y * k) for x, y in CORNERS]
    return offset(pts, -inset) if inset else pts


def curve(ctrl, n=8, closed=True):
    """Smooth line through the control points."""
    out, m = [], len(ctrl)
    for i in range(m if closed else m - 1):
        p = [ctrl[(i + k) % m] if closed else ctrl[min(max(i + k, 0), m - 1)] for k in (-1, 0, 1, 2)]
        for j in range(n):
            t = j / n
            out.append(tuple(0.5 * (2 * p[1][k] + (p[2][k] - p[0][k]) * t + (2 * p[0][k] - 5 * p[1][k] + 4 * p[2][k] - p[3][k]) * t * t + (3 * p[1][k] - p[0][k] - 3 * p[2][k] + p[3][k]) * t**3) for k in (0, 1)))
    return out if closed else out + [ctrl[-1]]


def place(pts, x=0, y=0, s=1.0, turn=0.0, flip=False):
    c, d, f = math.cos(turn), math.sin(turn), -1 if flip else 1
    return [(x + s * f * (a * c - b * d), y + s * (a * d + b * c)) for a, b in pts]


def area(p):
    return sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p))) / 2


def offset(poly, d):
    """Grow (d > 0) or shrink a closed shape."""
    poly = poly if area(poly) > 0 else poly[::-1]
    out, n = [], len(poly)
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = poly[i - 1], poly[i], poly[(i + 1) % n]
        n1, n2 = Vector((by - ay, ax - bx)).normalized(), Vector((cy - by, bx - cx)).normalized()
        k = n1 + n2
        k = k / max(0.35, k.dot(n1)) if k.length > 1e-6 else n1
        out.append((bx + k.x * d, by + k.y * d))
    return out


class Pen:
    def __init__(self):
        self.v, self.f, self.c, self.m, self.z = [], [], [], [], 0.0

    # ---- the three marks everything is made of ----
    def fill(self, pts, col, ink=MIN_LINE, line=INK):
        """Flat pigment with a pen contour. ink=0 leaves the contour out."""
        self.z += STEP
        pts = pts if area(pts) > 0 else pts[::-1]
        tris = tessellate_polygon([[Vector((x, y, 0)) for x, y in pts]])
        faces = []
        for a, b, c in tris:
            (ax, ay), (bx, by), (cx, cy) = pts[a], pts[b], pts[c]
            faces.append((a, b, c) if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else (a, c, b))
        self._add([(x, y, self.z) for x, y in pts], faces, col)
        if ink:
            self.line(pts, ink, line, True)
        return self

    def line(self, pts, w=MIN_LINE, col=INK, closed=False, round_ends=True):
        """Quill line: a little thicker in one direction, never thinner than w."""
        self.z += STEP
        n, vs, fs = len(pts), [], []
        for i in range(n):
            a = pts[(i - 1) % n] if closed or i else pts[0]
            b = pts[(i + 1) % n] if closed or i < n - 1 else pts[-1]
            dx, dy = b[0] - a[0], b[1] - a[1]
            k = math.hypot(dx, dy) or 1
            half = w / 2 * (1 + 0.14 * abs(math.sin(math.atan2(dy, dx) - 0.7)))
            if 0 < i < n - 1 or closed:  # keep the width through sharp corners
                p, q = pts[i - 1], pts[i]
                e = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
                half /= max(0.5, abs((dx * (q[0] - p[0]) + dy * (q[1] - p[1])) / (k * e)))
            x, y = pts[i]
            vs += [(x - dy / k * half, y + dx / k * half, self.z), (x + dy / k * half, y - dx / k * half, self.z)]
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            fs.append((2 * i, 2 * i + 1, 2 * j + 1, 2 * j))
        self._add(vs, fs, col)
        if round_ends and not closed:
            for x, y in (pts[0], pts[-1]):
                self.fill(circle(x, y, w * 0.52, 12), col, 0)
        return self

    def raised(self, pts, h, col, chamfer=None):
        """Low relief with a chamfered edge that catches the key light. For gold and for tiles."""
        pts = pts if area(pts) > 0 else pts[::-1]
        n, z0 = len(pts), self.z + STEP
        inner = offset(pts, -(chamfer or h))
        vs = [(x, y, z0) for x, y in pts] + [(x, y, z0 + h) for x, y in inner]
        self._add(vs, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], col)
        self.z = z0 + h
        return self.fill(inner, col, 0)

    def shift(self, dx, dy, k=1.0):
        """Move everything drawn so far, to fine-tune where the anchor sits, and then make it k times as large."""
        self.v = [((x + dx) * k, (y + dy) * k, z) for x, y, z in self.v]
        return self

    # ---- combinations ----
    def dot(self, x, y, r, col=INK, ink=0):
        return self.fill(circle(x, y, r, 20), col, ink)

    def ring(self, pts, w, col):
        return self.line(pts, w, col, True)

    def text(self, s, x, y, height, col=INK, width=9.0):
        """Text centred on x, y. height is the real height of the glyphs; wider text is squeezed to width."""
        self.z += STEP
        vs, fs = _glyphs(s)
        k = min(1.0, width / (2 * height * max(a for a, _ in vs)))
        self._add([(x + a * height * k, y + b * height, self.z) for a, b in vs], fs, col)
        return self

    def _add(self, vs, fs, col):
        base = len(self.v)
        self.v += vs
        self.c += [linear(col)] * len(vs)
        self.f += [tuple(base + i for i in f) for f in fs]

    def object(self, name, mat):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        me.materials.append(mat)
        col = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        col.data.foreach_set("color", np.c_[np.array(self.c, float), np.ones(len(self.c))].ravel())
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def bounds(self):
        a = np.array(self.v)
        return a[:, 0].min(), a[:, 1].min(), a[:, 0].max(), a[:, 1].max()


_cache = {}


def _glyphs(s):
    if s not in _cache:
        cu = bpy.data.curves.new("glyph", "FONT")
        cu.body, cu.resolution_u, cu.align_x = s, 8, "CENTER"
        cu.font = bpy.data.fonts.load(FONT, check_existing=True)
        ob = bpy.data.objects.new("glyph", cu)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        vs = np.array([v.co[:2] for v in me.vertices])
        lo, hi = vs.min(0), vs.max(0)
        vs = (vs - (lo + hi) / 2) / (hi[1] - lo[1])
        _cache[s] = [tuple(v) for v in vs], [tuple(p.vertices) for p in me.polygons]
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
    return _cache[s]
