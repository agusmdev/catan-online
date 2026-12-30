"""A small mesh builder. Points are in the space of the game: X right, Y up, Z towards the player."""
import math
import random

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from paint import PX, SIZE, STRIPS

U = SIZE / PX  # length in units of one turn of the sheet
SPAN = {}
_top = 0
for _name, _h in STRIPS.items():
    SPAN[_name] = (_top + 3, _top + _h - 3)
    _top += _h


def v_of(strip, t):
    """V in the file for t = 0 (top of the strip) to 1 (bottom)."""
    a, b = SPAN[strip]
    return 1 - (a + (b - a) * min(1.0, max(0.0, t))) / SIZE


def lin(colour, k=1.0):
    """A colour as people write it to the linear numbers of a vertex colour."""
    out = []
    for i in (1, 3, 5):
        c = int(colour[i:i + 2], 16) / 255
        out.append(min(1.0, (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) * k))
    return tuple(out)


def shade(c, k):
    return tuple(min(1.0, x * k) for x in c)


WHITE = (1.0, 1.0, 1.0)


class Shape:
    def __init__(self, seed=1):
        self.v, self.f, self.uv, self.c, self.s = [], [], [], [], []
        self.rng = random.Random(seed)
        self.m = Matrix.Identity(4)

    # ---- low level
    def add(self, points, faces, uvs, colours, soft):
        """`uvs` and `colours`: one for each face, a list with one item for each corner."""
        base = len(self.v)
        self.v += [tuple(self.m @ Vector(p)) for p in points]
        flip = self.m.determinant() < 0
        for f, uv, c in zip(faces, uvs, colours):
            ids = [base + i for i in f]
            uv, c = list(uv), (list(c) if isinstance(c, list) else [c] * len(f))
            if flip:
                ids.reverse(), uv.reverse(), c.reverse()
            self.f.append(ids), self.uv.append(uv), self.c.append(c), self.s.append(soft)

    def at(self, x=0, y=0, z=0, turn=0, tilt=0, roll=0, size=1):
        """Move the pen: `turn` about Y, `tilt` about X, `roll` about Z, in degrees."""
        self.m = (Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Y")
                  @ Matrix.Rotation(math.radians(tilt), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Z") @ Matrix.Scale(size, 4))
        return self

    # ---- solids
    def box(self, size, centre=(0, 0, 0), strip="oak", tint=WHITE, bevel=0.0, taper=1.0, bottom=False):
        """`bevel` cuts the four upper edges and paints them lighter, as a dry brush does."""
        (sx, sy, sz), (cx, cy, cz) = size, centre
        x, y, z = sx / 2, sy / 2, sz / 2
        b = min(bevel, x * 0.9, z * 0.9)
        rings = [(x, -y, z), (x * taper, y - b, z * taper)]
        if b:
            rings.append((x * taper - b, y, z * taper - b))
        pts = [(cx + i * rx, cy + ry, cz + j * rz) for rx, ry, rz in rings for i, j in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
        faces, uvs, cols = [], [], []
        u0, v0 = self.rng.random(), self.rng.random()
        span = (SPAN[strip][1] - SPAN[strip][0]) / PX

        def lay(face, c):
            p = [Vector(pts[i]) for i in face]
            e1, e2 = p[1] - p[0], p[-1] - p[0]
            n = e1.cross(p[2] - p[0]).normalized()
            long = max((Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))),
                       key=lambda a: (size[[abs(a.x), abs(a.y), abs(a.z)].index(1)] * (abs(a.dot(n)) < 0.75), abs(a.x)))
            along = (long - n * long.dot(n)).normalized()
            side = n.cross(along)
            a, s = [q.dot(along) for q in p], [q.dot(side) for q in p]
            wide = max(s) - min(s)
            k = min(1.0, 1 / max(wide / span, 1e-6))
            room = max(0.0, 1 - wide * k / span)
            faces.append(face)
            uvs.append([(u0 + t / U, v_of(strip, v0 * room + (r - min(s)) * k / span)) for t, r in zip(a, s)])
            cols.append(c)

        for r in range(len(rings) - 1):
            for i in range(4):
                j = (i + 1) % 4
                lay([r * 4 + i, r * 4 + j, r * 4 + 4 + j, r * 4 + 4 + i], shade(tint, 1.35) if r else tint)
        t = 4 * (len(rings) - 1)
        lay([t, t + 1, t + 2, t + 3], tint)
        if bottom:
            lay([3, 2, 1, 0], tint)
        self.add(pts, faces, uvs, cols, False)

    def beam(self, a, b, w, h, strip="oak", tint=WHITE, bevel=0.0):
        """A box from point a to point b."""
        old, a, b = self.m, Vector(a), Vector(b)
        d = b - a
        turn = math.atan2(-d.z, d.x)
        roll = math.asin(d.y / d.length)
        self.m = old @ Matrix.Translation((a + b) / 2) @ Matrix.Rotation(turn, 4, "Y") @ Matrix.Rotation(roll, 4, "Z")
        self.box((d.length, h, w), strip=strip, tint=tint, bevel=bevel, bottom=True)
        self.m = old

    def lathe(self, profile, n=8, strip="paint", tint=WHITE, soft=True, cap=False, start=0.0, turns=1.0, across=False):
        """`profile`: (radius, y) from the bottom up; a third item is the tint of that ring."""
        pts, faces, uvs, cols = [], [], [], []
        length = [0.0]
        for p, q in zip(profile, profile[1:]):
            length.append(length[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
        total = length[-1] or 1
        u0 = self.rng.random()
        tone = [p[2] if len(p) > 2 else tint for p in profile]
        for r, y, *_ in profile:
            for i in range(n):
                a = 2 * math.pi * i / n + start
                pts.append((r * math.sin(a), y, r * math.cos(a)))
        big = max(p[0] for p in profile)
        around = max(0.02, 2 * math.pi * big / U) * turns
        for k in range(len(profile) - 1):
            for i in range(n):
                j = (i + 1) % n
                f = [k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i]
                t0, t1 = 1 - length[k] / total, 1 - length[k + 1] / total
                a, b = i / n, (i + 1) / n
                uv = [(u0 + a * around, v_of(strip, t0)), (u0 + b * around, v_of(strip, t0)),
                      (u0 + b * around, v_of(strip, t1)), (u0 + a * around, v_of(strip, t1))]
                if across:  # the grain runs along the axis
                    uv = [(u0 + length[m] / U, v_of(strip, abs(2 * q - 1))) for m, q in ((k, a), (k, b), (k + 1, b), (k + 1, a))]
                c = [tone[k], tone[k], tone[k + 1], tone[k + 1]]
                if profile[k + 1][0] < 1e-6:
                    f, uv, c = f[:3], uv[:3], c[:3]
                elif profile[k][0] < 1e-6:
                    f, uv, c = f[1:], uv[1:], c[1:]
                faces.append(f), uvs.append(uv), cols.append(c)
        self.add(pts, faces, uvs, cols, soft)
        if cap:
            r, y = profile[-1][0], profile[-1][1]
            self.disc(r, y, n, strip, tone[-1], start)

    def disc(self, r, y, n, strip, tint, start=0.0):
        ring = [(r * math.sin(2 * math.pi * i / n + start), y, r * math.cos(2 * math.pi * i / n + start)) for i in range(n)]
        u0, span = self.rng.random(), (SPAN[strip][1] - SPAN[strip][0]) / PX
        k = min(1, span / (2 * r))
        self.add(ring, [list(range(n))], [[(u0 + p[0] / U, v_of(strip, 0.5 + p[2] * k / span)) for p in ring]], [tint], False)

    def tube(self, path, radius, n=5, strip="rope", tint=WHITE, ends=False):
        """A round bar along points; `radius` may be a list."""
        path = [Vector(p) for p in path]
        rad = radius if isinstance(radius, list) else [radius] * len(path)
        pts, u, us = [], self.rng.random(), []
        for i, p in enumerate(path):
            d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            side = d.cross(Vector((0, 1, 0)) if abs(d.y) < 0.9 else Vector((1, 0, 0))).normalized()
            up = side.cross(d)
            if i:
                u += (p - path[i - 1]).length / U
            us.append(u)
            pts += [p + rad[i] * (side * math.cos(2 * math.pi * k / n) + up * math.sin(2 * math.pi * k / n)) for k in range(n)]
        faces, uvs = [], []
        for i in range(len(path) - 1):
            for k in range(n):
                j = (k + 1) % n
                faces.append([i * n + k, i * n + n + k, i * n + n + j, i * n + j])
                a, b = (abs(2 * q / n - 1) for q in (k, k + 1))
                uvs.append([(us[i], v_of(strip, a)), (us[i + 1], v_of(strip, a)), (us[i + 1], v_of(strip, b)), (us[i], v_of(strip, b))])
        if ends:
            for ring in (list(range(n)), list(range(len(pts) - 1, len(pts) - n - 1, -1))):
                faces.append(ring), uvs.append([(us[0] + 0.02 * k, v_of(strip, 0.5)) for k in range(n)])
        self.add(pts, faces, uvs, [tint] * len(faces), True)

    def blob(self, radius, centre=(0, 0, 0), level=1, rough=0.0, strip="rock", tint=WHITE, soft=False, top=None, squash=1.0, floor=None):
        """A ball with lumps. `top`: a second tint for what looks up. `floor`: cut what lies below."""
        pts, tris = ico(level)
        rx, ry, rz = radius if isinstance(radius, tuple) else (radius, radius * squash, radius)
        bump = {i: 1 + rough * (self.rng.random() * 2 - 1) for i in range(len(pts))}
        out = [(centre[0] + p[0] * rx * bump[i], centre[1] + p[1] * ry * bump[i], centre[2] + p[2] * rz * bump[i]) for i, p in enumerate(pts)]
        span, u0 = (SPAN[strip][1] - SPAN[strip][0]) / PX, self.rng.random()
        faces, uvs, cols = [], [], []
        for t in tris:
            if floor is not None and max(out[i][1] for i in t) < floor:
                continue
            p = [Vector(out[i]) for i in t]
            n = (p[1] - p[0]).cross(p[2] - p[0]).normalized()
            axis = max(range(3), key=lambda k: abs(n[k]))
            a, b = [(2, 1), (0, 2), (0, 1)][axis]
            size = 2 * max(rx, ry, rz)
            k = min(1.0, span / size)
            faces.append(list(t))
            uvs.append([(u0 + (q[a] - centre[a]) * k / U, v_of(strip, 0.5 + (q[b] - centre[b]) * k / span)) for q in p])
            if top is None:
                cols.append(tint)
            else:
                w = [min(1, max(0, (q.y - centre[1]) / ry * 0.9 + 0.35)) if soft else min(1, max(0, n.y * 1.3)) for q in p]
                cols.append([tuple(x + (y - x) * k for x, y in zip(tint, top)) for k in w])
        self.add(out, faces, uvs, cols, soft)

    def sheet(self, grid, uv, tint, soft=True, closed=False, least=0.0):
        """A surface through rows of points. `uv(row, col)` gives the pair, `tint` a colour or a function."""
        rows, cols = len(grid), len(grid[0])
        pts = [p for row in grid for p in row]
        faces, uvs, cs = [], [], []
        for r in range(rows - 1):
            for k in range(cols if closed else cols - 1):
                j = (k + 1) % cols
                corner = [(r, k), (r + 1, k), (r + 1, k + 1), (r, k + 1)]
                if least:
                    a, b, c, d = (Vector(grid[p][q % cols]) for p, q in corner)
                    if (c - a).cross(d - b).length / 2 < least:
                        continue
                faces.append([r * cols + k, (r + 1) * cols + k, (r + 1) * cols + j, r * cols + j])
                uvs.append([uv(*q) for q in corner])
                cs.append([tint(a, b % cols) for a, b in corner] if callable(tint) else tint)
        used = sorted({i for f in faces for i in f})
        new = {old: i for i, old in enumerate(used)}
        self.add([pts[i] for i in used], [[new[i] for i in f] for f in faces], uvs, cs, soft)

    # ---- the end
    @property
    def triangles(self):
        return sum(len(f) - 2 for f in self.f)

    def drop_below(self, y):
        """Leave out the faces that the water hides."""
        keep = [i for i, f in enumerate(self.f) if max(self.v[k][1] for k in f) > y]
        self.f, self.uv, self.c, self.s = ([x[i] for i in keep] for x in (self.f, self.uv, self.c, self.s))

    def fit_uv(self):
        """Small things: every U into 0..1, so that the file holds 16-bit numbers instead of floats."""
        for uv in self.uv:
            low, high = min(u for u, _ in uv), max(u for u, _ in uv)
            assert high - low <= 1
            move = -math.floor(low)
            if high + move > 1:
                move = 1 - high
            uv[:] = [(min(1.0, max(0.0, u + move)), v) for u, v in uv]

    def inside_out(self, n=60):
        """Places where a player would look at the back of a face, which the browser does not draw."""
        tree = BVHTree.FromPolygons(self.v, self.f)
        lo, hi = ([f(v[i] for v in self.v) for i in range(3)] for f in (min, max))
        bad, hits = [], 0
        for turn in range(6):
            a = math.radians(60 * turn + 10)
            d = Vector((math.sin(a) * 0.62, -0.78, math.cos(a) * 0.62)).normalized()
            for i in range(n):
                for k in range(n):
                    p = Vector((lo[0] + (hi[0] - lo[0]) * (i + 0.5) / n, (lo[1] + hi[1]) / 2, lo[2] + (hi[2] - lo[2]) * (k + 0.5) / n))
                    loc, normal, face, _ = tree.ray_cast(p - d * 30, d)
                    if loc is not None:
                        hits += 1
                        if normal.dot(d) > 0.02:
                            bad.append((face, *(round(q, 2) for q in loc)))
        return hits, bad

    def occlude(self, reach=0.22, rays=26, floor=None, depth=0.62):
        """Soft shadow where things meet, into the vertex colours. The only light in the paint."""
        tree = BVHTree.FromPolygons(self.v, self.f)
        dirs = []
        for i in range(rays):
            y = 1 - 2 * (i + 0.5) / rays
            r, a = math.sqrt(1 - y * y), i * 2.39996
            dirs.append(Vector((r * math.cos(a), y, r * math.sin(a))))
        normal = [Vector() for _ in self.v]
        for f in self.f:
            p = [Vector(self.v[i]) for i in f]
            n = (p[1] - p[0]).cross(p[-1] - p[0])
            for i in f:
                normal[i] += n
        cache = {}
        for f, c, s in zip(self.f, self.c, self.s):
            p = [Vector(self.v[i]) for i in f]
            flat = (p[1] - p[0]).cross(p[-1] - p[0])
            if flat.length < 1e-12:
                continue
            flat.normalize()
            for k, i in enumerate(f):
                n = normal[i].normalized() if s and normal[i].length > 1e-12 else flat
                key = (i, round(n.x, 2), round(n.y, 2), round(n.z, 2))
                if key not in cache:
                    o, hit, total = Vector(self.v[i]) + n * 0.004, 0.0, 0.0
                    for d in dirs:
                        w = d.dot(n)
                        if w <= 0.05:
                            continue
                        total += w
                        loc, _, _, far = tree.ray_cast(o, d, reach)
                        if loc is not None:
                            hit += w * (1 - far / reach) ** 0.5
                        elif floor is not None and d.y < 0 and (o.y - floor) / -d.y < reach:
                            hit += w * (1 - max(0, o.y - floor) / -d.y / reach) ** 0.5
                    cache[key] = 1 - depth * round(8 * hit / total) / 8  # few steps: the file packs far better
                c[k] = shade(c[k], cache[key])

    def object(self, name, material):
        mesh = bpy.data.meshes.new(name)
        used = {k: i for i, k in enumerate(sorted({k for f in self.f for k in f}))}
        mesh.from_pydata([tuple(round(q * 1024) / 1024 for q in (self.v[k][0], -self.v[k][2], self.v[k][1])) for k in used], [], [[used[k] for k in f] for f in self.f])
        layer = mesh.uv_layers.new(name="UVMap")
        col = mesh.color_attributes.new("Color", "BYTE_COLOR", "CORNER")
        i = 0
        for uv, c in zip(self.uv, self.c):
            for a, b in zip(uv, c):
                layer.data[i].uv = round(a[0] * 2048) / 2048, round(a[1] * 2048) / 2048
                col.data[i].color = (*b, 1)
                i += 1
        mesh.polygons.foreach_set("use_smooth", self.s)
        if material:
            mesh.materials.append(material)
        mesh.update()
        ob = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(ob)
        return ob


_ico = {}


def ico(level):
    if level not in _ico:
        t = (1 + 5**0.5) / 2
        pts = [Vector(p).normalized() for p in ((-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1))]
        tris = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        for _ in range(level):
            mid, out = {}, []

            def half(a, b):
                key = (min(a, b), max(a, b))
                if key not in mid:
                    mid[key] = len(pts)
                    pts.append((pts[a] + pts[b]).normalized())
                return mid[key]

            for a, b, c in tris:
                x, y, z = half(a, b), half(b, c), half(c, a)
                out += [(a, x, z), (b, y, x), (c, z, y), (x, y, z)]
            tris = out
        _ico[level] = (pts, tris)
    return _ico[level]
