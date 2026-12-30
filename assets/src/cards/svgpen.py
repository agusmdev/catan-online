"""The shared Pen, drawing to SVG instead of Blender.

Interface art is seen at 20 to 200 px on any screen density, and it is flat pigment and pen lines. As SVG it
is sharp everywhere and weighs a few KB. SvgPen takes the same calls as shared.pen.Pen, so the resource signs
and player marks of the kit are drawn here by the same code as on the board.
"""
import math
import sys
import types
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


class _Vector:
    """The little of mathutils.Vector that shared.pen.offset needs."""

    def __init__(self, v):
        self.x, self.y = v[0], v[1]

    @property
    def length(self):
        return math.hypot(self.x, self.y)

    def dot(self, o):
        return self.x * o.x + self.y * o.y

    def normalized(self):
        k = self.length or 1
        return _Vector((self.x / k, self.y / k))

    def __add__(self, o):
        return _Vector((self.x + o.x, self.y + o.y))

    def __truediv__(self, k):
        return _Vector((self.x / k, self.y / k))


def _without_blender():
    """shared.pen imports Blender's modules at the top. Its shapes and colours do not use them."""
    bpy, mathutils, geometry = (types.ModuleType(n) for n in ("bpy", "mathutils", "mathutils.geometry"))
    mathutils.Vector, geometry.tessellate_polygon = _Vector, None
    sys.modules.update({"bpy": bpy, "mathutils": mathutils, "mathutils.geometry": geometry})


if "bpy" not in sys.modules:
    _without_blender()

from shared.pen import area, offset  # noqa: E402
from shared.spec import INK, MIN_LINE  # noqa: E402

UNIT = 600  # SVG units in 1 W: whole numbers stay exact to a third of a pixel at 200 px
FILL, KEY = 0.62, 0.38  # the light of shared/scene.py
KEY_FROM = (-0.55, 0.60, 1.0)


def _shade(col, nx, ny, nz):
    """The colour of a slope under the key light of the board."""
    k = math.sqrt(sum(c * c for c in KEY_FROM))
    n = math.sqrt(nx * nx + ny * ny + nz * nz)
    lit = max(0.0, (nx * KEY_FROM[0] + ny * KEY_FROM[1] + nz) / (k * n)) * k  # 1.0 on the flat page
    lin = lambda v: v / 12.92 if v < 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    out = lambda v: v * 12.92 if v < 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055
    return "#" + "".join(f"{round(255 * min(1, out(lin(int(col[i : i + 2], 16) / 255) * (FILL + KEY * lit)))):02x}" for i in (1, 3, 5))


def _thin(p, eps, closed):
    """Drop the points a smooth line does not need (Ramer, Douglas and Peucker)."""
    if len(p) < 4:
        return p
    a = np.array(p + [p[0]] if closed else p, float)
    keep, todo = {0, len(a) - 1}, [(0, len(a) - 1)]
    if closed:
        far = int(np.argmax(np.hypot(*(a - a[0]).T)))
        keep.add(far)
        todo = [(0, far), (far, len(a) - 1)]
    while todo:
        i, j = todo.pop()
        if j - i < 2:
            continue
        d, q = a[j] - a[i], a[i + 1 : j] - a[i]
        n = math.hypot(*d)
        dist = np.abs(d[0] * q[:, 1] - d[1] * q[:, 0]) / n if n > 1e-9 else np.hypot(*q.T)
        k = int(np.argmax(dist))
        if dist[k] > eps:
            m = i + 1 + k
            keep.add(m)
            todo += [(i, m), (m, j)]
    out = [tuple(a[i]) for i in sorted(keep)]
    return out[:-1] if closed else out


class SvgPen:
    def __init__(self, name, box, ink=MIN_LINE):
        """box: x0, y0, x1, y1 in W, y up. ink: the width of a contour when a call gives none."""
        self.name, self.box, self.ink = name.replace("/", "-"), box, ink
        self.out, self.last, self.clips = [], None, 0

    # ---- the calls of shared.pen.Pen ----
    def fill(self, pts, col, ink=None, line=INK):
        ink = self.ink if ink is None else ink
        return self._path(pts if area(pts) > 0 else pts[::-1], True, col, ink, line)

    def line(self, pts, w=None, col=INK, closed=False, round_ends=True):
        return self._path(pts, closed, None, w or self.ink, col, round_ends and not closed)

    def raised(self, pts, h, col, chamfer=None):
        pts = pts if area(pts) > 0 else pts[::-1]
        c = chamfer or h
        inner = offset(pts, -c)
        self.fill(pts, col, 0)
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            (ax, ay), (bx, by) = pts[i], pts[j]
            n = math.hypot(bx - ax, by - ay) or 1
            self.fill([pts[i], pts[j], inner[j], inner[i]], _shade(col, (by - ay) / n * h, (ax - bx) / n * h, c), 0)
        return self.fill(inner, col, 0)

    def dot(self, x, y, r, col=INK, ink=0):
        return self.disc(x, y, r, col, ink)

    def ring(self, pts, w, col):
        return self.line(pts, w, col, True)

    # ---- what only SVG has ----
    def disc(self, x, y, r, col, ink=None, ry=None, line=INK):
        ink = self.ink if ink is None else ink
        (cx, cy), a, b = self._xy(x, y), round(r * UNIT), round((ry or r) * UNIT)
        d = f"M{round(cx) - a} {round(cy)}a{a} {b} 0 1 0 {2 * a} 0a{a} {b} 0 1 0 {-2 * a} 0z"
        return self._mark(d, col, ink, line, False)

    def clip(self, pts):
        """Everything until end() stays inside this shape."""
        self.clips += 1
        i = f"{self.name}-{self.clips}"
        self.out.append(f'<clipPath id="{i}"><path d="{self._d(pts, True)}"/></clipPath><g clip-path="url(#{i})">')
        self.last = None
        return self

    def end(self):
        self.out.append("</g>")
        self.last = None
        return self

    def put(self, other, x, y, s, turn=0):
        """Another picture inside this one: its middle at x, y, s times its size, turned by degrees."""
        (cx, cy), (x0, y0, x1, y1) = self._xy(x, y), other.box
        self.out.append(f'<g transform="translate({cx:g} {cy:g}) rotate({-turn}) scale({s}) translate({(x0 - x1) / 2 * UNIT:g} {(y0 - y1) / 2 * UNIT:g})">{other.body()}</g>')
        self.last = None
        return self

    def body(self):
        return "".join(e if isinstance(e, str) else f'<path{e[0]} d="{"".join(e[1])}"/>' for e in self.out)

    def svg(self):
        x0, y0, x1, y1 = self.box
        w, h = round((x1 - x0) * UNIT), round((y1 - y0) * UNIT)
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" fill="none" stroke="{INK}" stroke-miterlimit="3">{self.body()}</svg>\n'

    # ---- inside ----
    def _xy(self, x, y):
        return (x - self.box[0]) * UNIT, (self.box[3] - y) * UNIT

    def _d(self, pts, closed):
        p = [(round(x), round(y)) for x, y in _thin([self._xy(*q) for q in pts], 0.35, closed)]
        d, (px, py) = f"M{p[0][0]} {p[0][1]}", p[0]
        for x, y in p[1:]:
            if (x, y) != (px, py):
                d += f"l{x - px} {y - py}" if x != px and y != py else f"h{x - px}" if y == py else f"v{y - py}"
                px, py = x, y
        return (d + "z" if closed else d).replace(" -", "-")

    def _path(self, pts, closed, col, w, line, caps=False):
        return self._mark(self._d(pts, closed), col, w, line, caps)

    def _mark(self, d, col, w, line, caps):
        a = f' fill="{col}"' if col else ""
        a += f' stroke-width="{round(w * UNIT, 1):g}"' if w else ' stroke="none"'
        if w and line != INK:
            a += f' stroke="{line}"'
        if caps:
            a += ' stroke-linecap="round"'
        # Neighbours that look the same share one element, unless a contour must cover the one before.
        if self.last and self.last[0] == a and not (col and w):
            self.last[1].append(d)
        else:
            self.last = (a, [d])
            self.out.append(self.last)
        return self
