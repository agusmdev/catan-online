"""Meshes of the family `hall`: the table, what lies on it, and the shell that carries the picture of the hall.

Measures are those of docs/ART3D.md: X right, Y up, Z to the player. `Mesh.make` turns them for Blender.
"""
import math

import bpy
import numpy as np

from paint import LENGTH, RECTS, SIZE

TOP = -0.26  # the top of the table, where the frame of the sea stands
# It ends soon behind the sea, so that the view of the game looks past its far edge into the hall
X0, X1, Z0, Z1 = -16.0, 16.0, -8.6, 12.5
END = 1.78  # width of the boards across both ends
RNG = np.random.default_rng(77)


class Mesh:
    def __init__(self):
        self.v, self.f, self.uv = [], [], []

    def face(self, points, uvs):
        n = len(self.v)
        self.v += [tuple(p) for p in points]
        self.f.append(tuple(range(n, n + len(points))))
        self.uv += [tuple(q) for q in uvs]

    def grid(self, points, uvs, flip=False):
        """Rows of points; the normal is (next column) x (next row)."""
        for j in range(len(points) - 1):
            for i in range(len(points[0]) - 1):
                k = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
                if flip:
                    k.reverse()
                seen, use = [], []
                for a, b in k:
                    q = tuple(round(c, 6) for c in points[a][b])
                    if q not in seen:
                        seen.append(q)
                        use.append((a, b))
                if len(use) > 2:
                    self.face([points[a][b] for a, b in use], [uvs[a][b] for a, b in use])

    def lathe(self, profile, rect, seg=24, at=(0, 0, 0), turns=1.0, wobble=None):
        """profile: (radius, height, v) from the bottom outside, up and over to the inside."""
        pts, uvs = [], []
        for r, y, v in profile:
            row, uv = [], []
            for i in range(seg + 1):
                a = 2 * math.pi * (i % seg) / seg
                k = wobble(a, y) if wobble else 1
                row.append((at[0] + r * k * math.sin(a), at[1] + y, at[2] + r * k * math.cos(a)))
                uv.append(place(rect, i / seg * turns % 1.0001, v))
            pts.append(row)
            uvs.append(uv)
        self.grid(pts, uvs)

    def disc(self, y, r, rect, seg=24, at=(0, 0, 0), up=True):
        """A round face with the picture of `rect` seen from above."""
        ring = [2 * math.pi * i / seg for i in range(seg)]
        if not up:
            ring.reverse()
        self.face([(at[0] + r * math.sin(a), at[1] + y, at[2] + r * math.cos(a)) for a in ring],
                  [place(rect, 0.5 + 0.485 * math.sin(a), 0.5 + 0.485 * math.cos(a)) for a in ring])

    def box(self, a, b, rect, wood=True):
        """A box from corner a to b, grain along its longest side."""
        lo, hi = np.minimum(a, b), np.maximum(a, b)
        size = hi - lo
        long = int(np.argmax(size))
        for axis in range(3):
            u, w = [k for k in range(3) if k != axis]
            if w == long:
                u, w = w, u
            for side in (0, 1):
                pts, uvs = [], []
                for s, t in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    p = np.array(lo, float)
                    p[axis] = (lo, hi)[side][axis]
                    p[u], p[w] = lo[u] + s * size[u], lo[w] + t * size[w]
                    pts.append(p)
                    uvs.append(place(rect, s * size[u] / LENGTH, 0.08 + 0.84 * t * min(1, size[w] / 1.78)))
                n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
                if n[axis] * (1 if side else -1) < 0:
                    pts.reverse()
                    uvs.reverse()
                self.face(pts, uvs)

    def add(self, other, move=(0, 0, 0), turn=0.0, tilt=None):
        n = len(self.v)
        c, s = math.cos(turn), math.sin(turn)
        for p in other.v:
            x, y, z = p if tilt is None else tilt(p)
            self.v.append((x * c + z * s + move[0], y + move[1], -x * s + z * c + move[2]))
        self.f += [tuple(i + n for i in f) for f in other.f]
        self.uv += other.uv

    def make(self, name, material, angle=38):
        me = bpy.data.meshes.new(name)
        me.from_pydata([(x, -z, y) for x, y, z in self.v], [], self.f)
        layer = me.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", np.array(self.uv, "f").ravel())
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        import bmesh

        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(angle))
        me.materials.append(material)
        return ob


def place(rect, u, v):
    """From 0..1 in a part of the atlas (v down) to the picture. Parts of full width repeat along u."""
    x, y, w, h = RECTS[rect]
    pad = 0 if w == SIZE else 2
    return (x + pad + u * (w - 2 * pad)) / SIZE, 1 - (y + 2 + v * (h - 4)) / SIZE


# ------------------------------------------------------------------ table


def board(m, rect, length, width, lift, shift, flip, corner):
    """One plank with worn edges. corner(s, t, y) puts it in its place."""
    rim = 0.05
    rows = [(0.0, -0.12), (0.0, -rim), (rim, 0.0), (width - rim, 0.0), (width, -rim), (width, -0.12)]
    cuts = [0, 0.05, length / 3, 2 * length / 3, length - 0.05, length]
    pts, uvs = [], []
    for t, y in rows:
        drop = [rim * 0.8, 0, 0, 0, 0, rim * 0.8]
        pts.append([corner(s, t, y + lift - (d if y == 0 else 0)) for s, d in zip(cuts, drop)])
        v = np.clip(t / width, 0.004, 0.996)
        uvs.append([place(rect, (shift + (s if flip > 0 else length - s) / LENGTH), v if flip > 0 else 1 - v)
                    for s in cuts])
    m.grid(pts, uvs, flip=True)


def table():
    m = Mesh()
    gap = 0.025
    n = 11
    width = (Z1 - Z0) / n
    order = [3, 0, 4, 2, 1, 3, 0, 4, 1, 2, 0, 3, 4]
    shifts = [0.1, 0.55, 0.3, 0.8, 0.05, 0.62, 0.93, 0.72, 0.40, 0.22, 0.31, 0.85, 0.07]
    for k in range(n):
        z = Z0 + k * width
        lift = TOP + [0.0, -0.012, 0.004, -0.006][k % 4]
        board(m, f"plank{order[k]}", X1 - X0 - 2 * END - 2 * gap, width - gap, lift, shifts[k],
              1 if k % 2 else -1, lambda s, t, y, z=z: (X0 + END + gap + s, y, z + t))
    # The boards across the ends. Their carving runs along the outer edge
    board(m, "end", Z1 - Z0, END, TOP + 0.004, 0.0, 1, lambda s, t, y: (X0 + t, y, Z1 - s))
    board(m, "end", Z1 - Z0, END, TOP + 0.004, 0.0, 1, lambda s, t, y: (X1 - t, y, Z0 + s))
    # The edge: carved rope, rounded above, set back below
    prof = [(0.0, -0.10, 0.0), (0.10, -0.16, 0.10), (0.12, -0.35, 0.16), (0.17, -0.60, 0.40),
            (0.12, -0.85, 0.64), (0.02, -1.00, 0.76), (-0.30, -1.12, 0.9), (-0.9, -1.12, 1.0)]
    ring = [(X0, Z1), (X1, Z1), (X1, Z0), (X0, Z0)]
    for k in range(4):
        (ax, az), (bx, bz) = ring[k], ring[(k + 1) % 4]
        long = math.hypot(bx - ax, bz - az)
        dx, dz = (bx - ax) / long, (bz - az) / long
        pts, uvs = [], []
        for out, y, v in prof:
            a, b = -out, long + out
            pts.append([(ax + dx * s - dz * out, TOP + y, az + dz * s + dx * out) for s in (a, b)])
            uvs.append([place("mould", s / LENGTH, v) for s in (a, b)])
        m.grid(pts, uvs, flip=True)
    # Apron and legs
    for z in (Z0 + 1.2, Z1 - 1.6):
        m.box((X0 + 1.6, TOP - 3.0, z), (X1 - 1.6, TOP - 1.1, z + 0.4), "plank1")
    for x in (X0 + 1.2, X1 - 1.6):
        m.box((x, TOP - 3.0, Z0 + 1.6), (x + 0.4, TOP - 1.1, Z1 - 1.6), "plank1")
    for x in (X0 + 1.0, X1 - 3.0):
        for z in (Z0 + 1.0, Z1 - 3.0):
            m.box((x, FLOOR, z), (x + 2, TOP - 1.1, z + 2), "plank2")
    runner(m)
    return m


FLOOR = -18.0
CLOTH_X, HEM = 2.85, 1.6  # half of its width, and how far it ends before the edge of the table
RIM = 5.14  # nothing of ours may be nearer: the frame of the sea stands there


def runner(m):
    """The cloth comes out from under the sea to the back and to the front, with a fringe at both ends."""
    # Its ends are measured from the middle of the sea: CLOTH_Z at each side
    mid = 0.0
    CLOTH_Z = {-1: -Z0 - HEM, 1: Z1 - HEM}
    y = TOP + 0.045
    xs = [0, 1.0, 2.0, 2.6, CLOTH_X]
    both = {s: list(np.linspace(RIM, CLOTH_Z[s], 7)) for s in (-1, 1)}

    def lie(x, z):
        """Soft waves, only outside of the sea."""
        free = max(0.0, min(1.0, (abs(z) - 5.7) / 1.2))
        w = 0.055 * math.sin(x * 1.7 + z * 0.9) + 0.03 * math.sin(x * 3.1 - z * 1.3)
        hem = 0.6 if abs(x) >= CLOTH_X or abs(z) >= CLOTH_Z[1 if z > 0 else -1] else 1
        return y + free * (0.05 + w) * hem

    for sx in (-1, 1):
        for sz in (-1, 1):
            zs = both[sz]
            pts, uvs = [], []
            for z in zs:
                pts.append([(sx * x, lie(sx * x, sz * z), mid + sz * z) for x in xs])
                uvs.append([place("cloth", 1 - (CLOTH_Z[sz] - z) / 11.0, 1 - (CLOTH_X - x) / 3.5) for x in xs])
            m.grid(pts, uvs, flip=sx * sz > 0)
        # The hem hangs down to the wood
        for sz in (-1, 1):
            zs = both[sz]
            pts = [[(sx * (CLOTH_X + o), lie(sx * CLOTH_X, sz * z) + d, mid + sz * z) for z in zs]
                   for o, d in ((0, 0), (0.03, -0.09))]
            uvs = [[place("cloth", z / 11.4, v) for z in zs] for v in (0.985, 0.999)]
            m.grid(pts, uvs, flip=sx * sz < 0)
    for sz in (-1, 1):  # fringe
        n = 40
        for i in range(n):
            x = -CLOTH_X + (i + 0.5) * 2 * CLOTH_X / n
            w = CLOTH_X / n * 0.62
            top = lie(x, sz * CLOTH_Z[sz])
            sway = RNG.normal(0, 0.05)
            long = 0.52 + RNG.normal(0, 0.03)
            z0, z1 = mid + sz * CLOTH_Z[sz], mid + sz * (CLOTH_Z[sz] + long)
            low = TOP + 0.02
            ridge = (x + sway / 2, low + 0.07, (z0 + z1) / 2)
            a, b = (x - w, top, z0), (x + w, top, z0)
            c, d = (x + sway + w * 1.3, low, z1), (x + sway - w * 1.3, low, z1)
            gold = [place("cloth", 0.2, 1 - 0.2 / 3.5 + o) for o in (-0.004, 0.004, 0.0)]
            for p, q in ((a, b), (b, c), (c, d), (d, a)):
                tri = [p, q, ridge]
                if sz > 0:
                    tri.reverse()
                m.face(tri, gold)


# ------------------------------------------------------------------ props


def tankard():
    m = Mesh()
    out = [(0.98, 0.0, 0.86), (1.02, 0.02, 0.86), (1.02, 0.18, 0.80), (0.985, 0.20, 0.795), (0.955, 0.55, 0.74),
           (0.985, 0.57, 0.735), (0.965, 0.87, 0.625), (0.935, 0.89, 0.615), (0.87, 1.95, 0.275), (0.905, 1.97, 0.265),
           (0.90, 2.25, 0.175), (0.865, 2.27, 0.165), (0.86, 2.5, 0.075), (0.90, 2.52, 0.065), (0.89, 2.68, 0.005),
           (0.80, 2.68, 0.005), (0.79, 2.40, 0.10)]
    m.lathe(out, "stave", 28)
    m.lathe([(0.80, 2.42, 0.992), (0.42, 2.40, 0.93), (0.0, 2.40, 0.88)], "stave", 28)
    # Handle: a bent piece of oak
    arc = [(0.88, 2.30), (1.30, 2.36), (1.62, 2.12), (1.68, 1.55), (1.55, 1.05), (1.25, 0.76), (0.94, 0.70)]
    pts, uvs = [], []
    for i, (x, y) in enumerate(arc):
        a, b = arc[max(0, i - 1)], arc[min(len(arc) - 1, i + 1)]
        t = np.array([b[0] - a[0], b[1] - a[1]])
        t = t / np.linalg.norm(t)
        n = np.array([t[1], -t[0]])
        row, uv = [], []
        for k in range(9):
            q = 2 * math.pi * (k % 8) / 8
            o, z = 0.12 * math.cos(q), 0.17 * math.sin(q)
            row.append((x + n[0] * o, y + n[1] * o, z))
            uv.append(place("plank1", 0.2 + i * 0.02, 0.2 + k / 8 * 0.3))
        pts.append(row)
        uvs.append(uv)
    m.grid(pts, uvs)
    return m


def candle():
    """Three candles of different height on a dish of forged iron, with the wax of many evenings."""
    m = Mesh()
    m.lathe([(0.0, 0.03, 0.02), (1.28, 0.03, 0.1), (1.34, 0.06, 0.12), (1.42, 0.26, 0.2), (1.34, 0.27, 0.24),
             (1.24, 0.12, 0.3), (0.0, 0.10, 0.9)], "iron", 28)
    ring = Mesh()
    pts, uvs = [], []
    for i in range(13):
        a = 2 * math.pi * (i % 12) / 12
        c = (1.62 + 0.24 * math.cos(a), 0.24, 0.24 * math.sin(a))
        row, uv = [], []
        for k in range(7):
            q = 2 * math.pi * (k % 6) / 6
            r = 0.055 * math.cos(q)
            row.append((c[0] + r * math.cos(a), c[1] + 0.055 * math.sin(q), c[2] + r * math.sin(a)))
            uv.append(place("iron", i / 12, k / 6))
        pts.append(row)
        uvs.append(uv)
    ring.grid(pts, uvs, flip=True)
    m.add(ring, turn=0.7)
    for (x, z), r, h, seed in CANDLES:
        def melt(a, y, seed=seed, h=h):
            run = 0.05 * math.sin(3 * a + seed) + 0.04 * math.sin(5 * a + 2 * seed)
            return 1 + run * (0.4 + 0.6 * y / h) + 0.10 * max(0, 1 - y / 0.25)
        m.lathe([(r * 1.35, 0.10, 0.90), (r * 1.12, 0.2, 0.85), (r, 0.42, 0.75), (r * 0.98, h * 0.7, 0.35),
                 (r * 1.03, h * 0.93, 0.08), (r * 0.97, h, 0.02), (r * 0.80, h - 0.02, 0.02),
                 (r * 0.62, h - 0.12, 0.1), (0.05, h - 0.14, 0.14)], "wax", 18, (x, 0, z), wobble=melt)
        m.lathe([(0.035, h - 0.16, 0.95), (0.03, h + 0.12, 0.96), (0, h + 0.13, 0.97)], "wax", 5, (x, 0, z))
        for k in range(4):  # runs of wax
            a = seed + k * 1.7
            top, low = h * (0.96 - 0.04 * k), h * (0.35 + 0.13 * ((k * 7 + seed) % 3))
            c = (x + r * 1.0 * math.sin(a), 0, z + r * 1.0 * math.cos(a))
            m.lathe([(0.0, low - 0.07, 0.5), (0.065, low, 0.45), (0.05, low + 0.12, 0.4), (0.035, top - 0.1, 0.05),
                     (0.0, top, 0.02)], "wax", 6, c)
    return m


# Low ones: the flames have to show under the plate of the player on the right
CANDLES = [((-0.35, 0.25), 0.40, 1.05, 1), ((0.48, 0.30), 0.34, 0.75, 2), ((0.12, -0.52), 0.36, 1.6, 4)]


def flame():
    """The flames, for the night. They have a material of their own and no light on them."""
    m = Mesh()
    for (x, z), _, h, _ in CANDLES:
        prof = [(0.0, 0.0), (0.075, 0.07), (0.11, 0.18), (0.095, 0.32), (0.05, 0.50), (0.0, 0.68)]
        m.lathe([(r, y + h + 0.04, 0.5) for r, y in prof], "wax", 8, (x, 0, z))
    return m


def dicecup():
    m = Mesh()
    m.lathe([(0.0, 0.0, 0.97), (0.70, 0.0, 0.97), (0.76, 0.05, 0.95), (0.74, 0.2, 0.87), (0.72, 0.42, 0.76),
             (0.76, 1.1, 0.45), (0.86, 1.72, 0.12), (0.93, 1.86, 0.05), (0.94, 1.93, 0.02), (0.88, 1.95, 0.01),
             (0.84, 1.86, 0.03), (0.72, 1.1, 0.3), (0.64, 0.14, 0.9), (0.0, 0.14, 0.92)], "leather", 28)
    return m


def coins():
    m = Mesh()

    def one(kind, r, at, turn, tilt=0.0):
        c = Mesh()
        c.disc(0.075, r, kind, 18)
        pts = [[((r + o) * math.sin(2 * math.pi * (i % 18) / 18), y, (r + o) * math.cos(2 * math.pi * (i % 18) / 18))
                for i in range(19)] for y, o in ((0.0, 0), (0.035, 0.012), (0.075, 0))]
        uvs = [[place(kind, 0.5, 0.03)] * 19 for _ in range(3)]
        c.grid(pts, uvs)
        m.add(c, at, turn, lambda p: (p[0], p[1] + p[0] * math.sin(tilt) + r * abs(math.sin(tilt)), p[2]))

    for k in range(5):
        one("coin_gold", 0.33, (0.03 * math.sin(k * 2.1), k * 0.077, 0.035 * math.cos(k * 1.7)), k * 1.3)
    for k in range(3):
        one("coin_silver", 0.29, (0.72 + 0.03 * math.sin(k), k * 0.077, 0.28 + 0.03 * math.cos(k * 3)), k * 0.8)
    one("coin_gold", 0.33, (0.62, 0, -0.52), 0.6)
    one("coin_silver", 0.29, (-0.62, 0, 0.42), 2.2)
    one("coin_gold", 0.33, (-0.20, 0, 0.72), 1.0, 0.16)
    one("coin_silver", 0.29, (1.32, 0, -0.25), 0.3)
    return m


def chart():
    """A map, half open: a sheet between two rolls."""
    m = Mesh()
    path = []  # along the sheet: x, y
    r = 0.27
    for i in range(15):  # the left roll, from inside to outside
        a = math.pi * (-2.9 + i * 0.2286)
        q = r * (0.62 + 0.38 * i / 14)
        path.append((-1.75 + q * math.sin(a), r + 0.02 - q * math.cos(a)))
    left = path[:]
    sheet = [(-1.0, 0.03), (-0.2, 0.05), (0.6, 0.035), (1.2, 0.03)]
    right = [(-x, y) for x, y in reversed(left)]
    path = left + sheet + right
    dist = [0.0]
    for a, b in zip(path, path[1:]):
        dist.append(dist[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    pts, uvs = [], []
    for z in (-1.35, 0.0, 1.35):
        pts.append([(x * (1 + 0.012 * z), y, z + 0.03 * x) for x, y in path])
        uvs.append([place("map", d / dist[-1], 0.5 + z / 2.7) for d in dist])
    m.grid(pts, uvs, flip=True)
    for row in pts:  # the paper has two sides
        for i, p in enumerate(row):
            row[i] = (p[0], p[1] - 0.012, p[2])
    m.grid(pts, [[place("map", 0.02 + 0.02 * (i % 2), 0.45 + 0.05 * j) for i in range(len(path))] for j in range(3)])
    return m


def nuts():
    m = Mesh()
    m.lathe([(0.0, 0.0, 0.5), (0.62, 0.0, 0.45), (0.66, 0.08, 0.42), (0.62, 0.14, 0.40), (1.02, 0.34, 0.30), (1.24, 0.66, 0.15),
             (1.29, 0.86, 0.05), (1.24, 0.90, 0.02), (1.17, 0.85, 0.6), (0.92, 0.42, 0.8), (0.0, 0.26, 0.98)],
            "bowl", 28)

    def nut(kind, at, turn, lean, size):
        n = Mesh()
        prof = [(0.0, 0.0), (0.62, 0.16), (0.98, 0.62), (0.92, 1.08), (0.5, 1.5), (0.0, 1.72)]
        n.lathe([(r * size, (y - 0.86) * size, 1 - y / 1.72) for r, y in prof], kind, 9)
        c, s = math.cos(lean), math.sin(lean)
        m.add(n, at, turn, lambda p: (p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2]))

    rng = np.random.default_rng(5)
    for k in range(17):
        ringed = 0 if k == 0 else (1 if k < 6 else 2)
        a = k * 2.399
        d = (0.0, 0.42, 0.84)[ringed]
        kind = "walnut" if k % 3 else "hazel"
        y = (0.98, 0.86, 0.74)[ringed] + rng.normal(0, 0.03)
        nut(kind, (d * math.sin(a), y, d * math.cos(a)), rng.uniform(0, 6), rng.uniform(0.5, 1.6),
            0.25 if kind == "walnut" else 0.19)
    nut("walnut", (1.62, 0.23, 0.55), 1.0, 1.4, 0.25)
    nut("hazel", (1.30, 0.17, 1.02), 2.0, 1.5, 0.18)
    return m


def chair():
    """An oak chair with a tall pointed back and a red cushion, as in the pictures of the pages. It looks to +Z."""
    m = Mesh()
    w, top, spring, seat = 5.2, 31.0, 24.5, 10.5  # half of its width, heights from the floor

    def pointed(half, low, start, peak, n=6):
        """The outline of a panel with a pointed head, from the lower left, against the clock."""
        side = [(half * math.cos(a) ** 0.85, start + (peak - start) * math.sin(a)) for a in np.linspace(0, math.pi / 2, n)]
        return [(-half, low), (half, low), *side, *[(-x, y) for x, y in reversed(side[:-1])]]

    def slab(outline, z0, z1, rect):
        for z, line in ((z1, outline), (z0, outline[::-1])):
            m.face([(x, y, z) for x, y in line], [place(rect, 0.1 + y / 48, 0.5 + x / 13) for x, y in line])
        for (ax, ay), (bx, by) in zip(outline, outline[1:] + outline[:1]):
            if abs(ax - bx) + abs(ay - by) > 1e-6:
                m.face([(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)],
                       [place(rect, 0.1 + ay / 48, 0.2), place(rect, 0.1 + by / 48, 0.2), place(rect, 0.1 + by / 48, 0.28), place(rect, 0.1 + ay / 48, 0.28)])

    slab(pointed(w, seat, spring, top), -5.0, -4.0, "plank2")
    slab(pointed(w - 1.7, seat + 3.2, spring - 0.8, top - 2.6), -4.0, -3.7, "plank4")
    for x in (-2.0, 0.0, 2.0):  # three ribs before the panel, and a rail across them
        m.box((x - 0.22, seat + 3.2, -3.8), (x + 0.22, spring + 1.4 - abs(x) * 0.7, -3.3), "plank1")
    m.box((-w + 1.2, spring - 1.0, -3.8), (w - 1.2, spring - 0.3, -3.2), "plank1")
    for side in (-1, 1):
        x = side * (w - 0.6)
        m.box((x - 0.6, 0, -5.1), (x + 0.6, spring + 0.6, -3.7), "plank1")  # back posts with a ball
        m.lathe([(0.35, 0, 0.5), (0.8, 0.7, 0.5), (0.72, 1.4, 0.5), (0.0, 2.0, 0.5)], "bowl", 10, (x, spring + 0.6, -4.4))
        m.box((x - 0.6, 0, 3.6), (x + 0.6, seat + 5.4, 4.8), "plank1")
        m.box((x - 0.7, seat + 5.4, -4.2), (x + 0.7, seat + 6.2, 5.2), "plank3")  # arms
    m.box((-w, seat - 1.2, -4.8), (w, seat, 4.8), "plank3")
    rows = [(-3.6, 0.0), (-3.3, 0.9), (0.3, 1.25), (3.9, 0.9), (4.2, 0.0)]
    across = [(-w + 1.3, 0.0), (-w + 1.7, 0.8), (0, 1.0), (w - 1.7, 0.8), (w - 1.3, 0.0)]
    m.grid([[(x, seat + 1.1 * min(h, k), z) for x, k in across] for z, h in rows],
           [[place("cloth", 0.3 + x / 40, 0.72 + z / 60) for x, _ in across] for z, _ in rows], flip=True)
    return m


# x, z and turn of each chair: across the table a little pushed back, and two that wait beside the wall
CHAIRS = [(-3.0, -14.5, 0.14), (-17.5, -26.0, 0.7), (17.5, -25.0, -0.6)]
LOW = 0.8  # smaller than life: over the edge of the table they show their heads, and not hide the hall


def chairs():
    m, one = Mesh(), chair()
    for x, z, turn in CHAIRS:
        m.add(one, (x, FLOOR, z), turn, lambda p: (p[0] * LOW, p[1] * LOW, p[2] * LOW))
    return m


# Where they stand: x, z, turn. All of them show beside the panels of the game at 1280, 1440 and 1920 px:
# right of the frame, left of it, and in the two gaps behind the island. The code may leave them out
PROPS = {
    "candle": (candle, (7.5, -2.5), 0.9),
    "flame": (flame, (7.5, -2.5), 0.9),
    "tankard": (tankard, (6.1, -6.7), -0.2),
    "map": (chart, (-8.3, -2.7), 1.25),
    "dicecup": (dicecup, (10.4, -1.5), 0.5),
    "coins": (coins, (5.7, 5.0), 0.4),
    "nuts": (nuts, (-4.0, -7.0), 1.2),
    "chairs": (chairs, (0.0, 0.0), 0.0),
}
