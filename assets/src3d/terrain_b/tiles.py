"""The three terrains, each in two versions and one with few triangles.

A tile keeps free what docs/ART3D.md asks for: the centre, the corners, the sides and the robber's
place. Tall things stand east, north-east and north-west; in front of the number nothing is over 0.25.
"""
import math

import numpy as np
from mathutils import Vector

import paint
from mesh import Mesh, uv

SIDE = 0.97
ROBBER = (-0.42, 0.0)


def top_uv(x, z):
    w, h = paint.CELL
    return ((x * paint.PER_UNIT + w / 2 - 3) / (w - 6), 1 - (z * paint.PER_UNIT + h / 2 - 3) / (h - 6))


def body(m, kind, v, rings):
    """The plate: flat top with its own painting, a worn lip and sides of earth."""
    def edge(size, y):
        return [(size * math.sin(a), y, size * math.cos(a)) for a in (math.pi / 3 * k for k in range(6))]
    corner = edge(0.955, 0)
    base, at = len(m.v), {}
    for r in range(rings + 1):
        for k in range(6 if r else 1):
            for i in range(r or 1):
                a, b = corner[k], corner[(k + 1) % 6]
                f, g = r / rings, (i / r if r else 0)
                at[r, k * r + i] = len(m.v) - base
                m.v.append(((a[0] + (b[0] - a[0]) * g) * f, 0, (a[2] + (b[2] - a[2]) * g) * f))
    sheet = f"{kind}_{v}"

    def tri(*keys):
        idx = [base + at[k] for k in keys]
        m.face(idx, sheet, [top_uv(m.v[i][0], m.v[i][2]) for i in idx], True)
    for r in range(1, rings + 1):
        n, inner = 6 * r, max(6 * (r - 1), 1)
        for k in range(6):
            for i in range(r):
                p, q = (r, k * r + i), (r, (k * r + i + 1) % n)
                low = (r - 1, (k * (r - 1) + i) % inner)
                tri(low, p, q)
                if i:
                    tri((r - 1, (k * (r - 1) + i - 1) % inner), p, low)
    rim = [corner, edge(0.97, -0.014), edge(0.962, -0.14)]
    for k in range(6):
        for i, (t0, t1) in enumerate(((1, 0.86), (0.86, 0))):
            q = len(m.v)
            m.v += [rim[i + 1][k], rim[i + 1][(k + 1) % 6], rim[i][(k + 1) % 6], rim[i][k]]
            m.face((q, q + 1, q + 2, q + 3), "rim_" + kind, ((0, t1), (1, t1), (1, t0), (0, t0)))


def grown(m, k, x, z, make, *args):
    """Make a thing and let it grow around its foot."""
    start = len(m.v)
    make(m, x, z, *args)
    m.v[start:] = [(x + (a - x) * k, b * k, z + (c - z) * k) for a, b, c in m.v[start:]]


def clear(x, z, keep, pad=0.0):
    """May something with this radius stand here?"""
    return (math.hypot(x, z) > 0.33 + pad and float(paint.side(x, z)) > 0.145 + pad and float(paint.corner(x, z)) > 0.27 + pad
            and math.hypot(x - ROBBER[0], z - ROBBER[1]) > 0.18 + pad and all(math.hypot(x - a, z - b) > r + pad for a, b, r in keep))


# ---- fields ----
def ear(m, x, y, z, lean, size=1.0):
    """Three faces: its foot is always hidden in the crop."""
    a = m.r.uniform(-0.5, 0.5) + lean
    b = m.r.uniform(-0.4, 0.4)
    d = Vector((math.sin(a), 1.0, b)).normalized()
    u = d.cross(Vector((0, 0.2, 1))).normalized()
    w = d.cross(u)
    p, r, h = Vector((x, y, z)), 0.0135 * size, 0.056 * size
    turn = m.r.uniform(0, 6)
    ring = [p + d * h * 0.3 + (u * math.cos(q) + w * math.sin(q)) * r for q in (turn + 2.0944 * k for k in range(3))]
    base = len(m.v)
    m.v += [*(tuple(q) for q in ring), tuple(p + d * h)]
    for k in range(3):
        a, b, s = k, (k + 1) % 3, (0, 0.5, 1)
        m.face((base + a, base + b, base + 3), "ear", ((s[a], 0.2), (s[b], 0.2), (0.5, 1)), True)


def wheat(m, v, keep, low=False, tall=0.168):
    s = 1 if v == "a" else -1
    dx = 0.125 if low else 0.075
    half = 0.046 if low else 0.043

    def z_of(c, x):
        return (c * paint.ROW - s * x * 0.30 - 0.20 * (x + s * 0.25) ** 2) / 0.94
    for c in range(-10, 11):
        run = []
        for i in range(int(1.5 / dx) + 2):
            x = -0.75 + i * dx
            z = z_of(c, x)
            if i <= int(1.5 / dx) and clear(x, z, keep, 0.018):
                run.append((x, z))
                continue
            if len(run) >= 2:
                hedge(m, run, half, tall, s, low)
            run = []


def hedge(m, run, half, tall, s, low):
    n, off = len(run), m.r.random() * 0.3
    rows = [[] for _ in range(5)]
    for i, (x, z) in enumerate(run):
        end = 0.72 if i in (0, n - 1) else 1
        h = tall * m.r.uniform(0.86, 1.04) * (0.9 if end < 1 else 1) * (0.82 if z > 0.2 else 1)
        w, sway = half * end, s * 0.012
        for row, (dz, dy) in zip(rows, ((0.8, 0), (1.05, 0.60), (0.25, 1), (-0.7, 0.85), (-0.8, 0))):
            row.append((x + sway * dy * 1.5, h * dy, z + w * dz))
        if not low:
            for _ in range(6):
                ex, ez = x + m.r.uniform(-0.038, 0.038), z + m.r.uniform(-0.5, 1.0) * w
                if clear(ex, ez, [], 0.024):
                    ear(m, ex, h * m.r.uniform(0.68, 0.90), ez, s * 0.35, 1.22)
    q = max(n - 1, 1)
    m.grid(rows, "wheat", lambda i, j: (off + 0.6 * j / q * min(q / 12, 1), i / 4), True)
    for e in (0, n - 1):  # the cut ends of the row
        base = len(m.v)
        m.v += [row[e] for row in rows]
        idx = [base + k for k in range(5)]
        st = [(off, 0), (off + 0.05, 0.3), (off + 0.07, 0.5), (off + 0.09, 0.3), (off + 0.12, 0)]
        m.face(idx if e else idx[::-1], "wheat", st if e else st[::-1])


def sheaf(m, x, z, h=0.15, sides=8, ears=7):
    turn = m.r.uniform(0, 1)
    lean = m.r.uniform(-0.01, 0.01)
    m.lathe((x, 0, z), [(0.050, 0), (0.026, h * 0.52), (0.026, h * 0.6), (0.056, h * 0.95)], "straw", sides, turn, wob=0.12)
    m.lathe((x, h * 0.50, z), [(0.0305, 0), (0.0305, h * 0.13)], "rope", sides, turn)
    ring = [(x + 0.056 * math.sin(a), h * 0.95, z + 0.056 * math.cos(a)) for a in (2 * math.pi * k / sides + turn for k in range(sides))]
    m.fan(ring, (x + lean, h * 1.14, z), "ear", (0, 1), (0.2, 1))
    for k in range(ears):
        a = 2 * math.pi * k / ears
        ear(m, x + 0.043 * math.sin(a), h * 0.92, z + 0.043 * math.cos(a), 0.7 * math.sin(a), 0.95)


def windmill(m, x, z, low=False):
    n = 6 if low else 9
    m.lathe((x, 0, z), [(0.096, 0), (0.088, 0.05), (0.076, 0.29)], "wall", n, 0.2, False)
    m.lathe((x, 0.275, z), [(0.096, 0), (0.094, 0.02), (0.050, 0.085)] if not low else [(0.096, 0), (0.050, 0.085)], "shingle", n, 0.2, False)
    m.fan([(x + 0.050 * math.sin(a), 0.36, z + 0.050 * math.cos(a)) for a in (2 * math.pi * k / n + 0.2 for k in range(n))], (x, 0.41, z), "shingle", t=(0.4, 1))
    if not low:
        m.box((x - 0.01, 0.045, z + 0.09), (0.045, 0.085, 0.02), "dark")
        m.box((x - 0.01, 0.092, z + 0.094), (0.062, 0.013, 0.024), "timber")
        m.box((x + 0.012, 0.185, z + 0.076), (0.026, 0.034, 0.016), "glow")
    hub = Vector((x, 0.312, z + 0.122))
    m.beam((x, 0.312, z), hub + Vector((0, 0, 0.012)), 0.022, "timber")
    for k in range(4):
        a = math.radians(45 + 90 * k)
        back = 0.10  # nearly upright, as a real one
        d, side = Vector((math.cos(a), math.sin(a), -back * math.sin(a))), Vector((-math.sin(a), math.cos(a), -back * math.cos(a)))
        if not low:
            m.beam(hub, hub + d * 0.23, 0.011, "timber")
        o = hub + Vector((0, 0, 0.004))
        pts = [o + d * 0.05 - side * 0.006, o + d * 0.23 - side * 0.006, o + d * 0.23 + side * 0.066 + Vector((0, 0, 0.012)), o + d * 0.05 + side * 0.060 + Vector((0, 0, 0.012))]
        base = len(m.v)
        m.v += [tuple(p) for p in pts] + [tuple(p - Vector((0, 0, 0.004))) for p in pts]
        m.face([base, base + 1, base + 2, base + 3], "sail", ((0, 0), (1, 0), (1, 1), (0, 1)))
        m.face([base + 7, base + 6, base + 5, base + 4], "sail", ((0, 1), (1, 1), (1, 0), (0, 0)))


def wheel(m, centre, r, yaw, sides=10, thick=0.014, both=True):
    ang = [2 * math.pi * k / sides for k in range(sides)]
    base = len(m.v)
    pts = [(r * math.cos(a), r * math.sin(a), q) for q in (thick / 2, -thick / 2) for a in ang]
    m.v += m.turned(pts, (0, yaw, 0), centre)
    st = [(0.5 + 0.49 * math.cos(a), 0.5 + 0.49 * math.sin(a)) for a in ang]
    m.face([base + k for k in range(sides)], "wheel", st)
    if both:
        m.face([base + sides + k for k in reversed(range(sides))], "wheel", st[::-1])
    for k in range(sides):
        j = (k + 1) % sides
        m.face((base + k, base + sides + k, base + sides + j, base + j), "iron", ((0, 0), (0, 1), (0.3, 1), (0.3, 0)))


def haycart(m, x, z, yaw, low=False):
    def at(px, py, pz):
        return m.turned([(px, py, pz)], (0, yaw, 0), (x, 0, z))[0]
    m.box(at(0, 0.062, 0), (0.20, 0.014, 0.105), "plank", (0, yaw, 0))
    for s in (-1, 1):
        m.box(at(0, 0.088, s * 0.055), (0.21, 0.034, 0.009), "plank", (s * 12, yaw, 0))
        wheel(m, at(0.01, 0.048, s * 0.072), 0.048, yaw, 6 if low else 11, both=not low)
        if not low:
            m.beam(at(-0.09, 0.062, s * 0.035), at(-0.215, 0.018, s * 0.030), 0.009, "timber")
    if not low:
        m.box(at(0.103, 0.088, 0), (0.009, 0.04, 0.11), "plank", (0, yaw, 0))
    heap = [(0.096, 0.052, 0), (0.100, 0.056, 0.03), (0.070, 0.042, 0.066), (0.028, 0.018, 0.084)]
    n = 6 if low else 10
    rows = [[at(a * math.sin(q), 0.078 + h * m.r.uniform(0.9, 1.1), b * math.cos(q)) for q in (2 * math.pi * k / n for k in range(n))] for a, b, h in heap[low:]]
    m.grid(rows, "straw", lambda i, j: (j / n, i / 4), True, True)
    m.fan(rows[-1], at(0, 0.172, 0), "straw", t=(0.75, 1), smooth=True)


def scarecrow(m, x, z, low=False):
    m.beam((x, 0, z), (x, 0.31, z), 0.016, "timber")
    m.beam((x - 0.105, 0.215, z), (x + 0.105, 0.232, z), 0.013, "timber")
    n = 5 if low else 8
    m.lathe((x, 0.10, z), [(0.052, 0), (0.030, 0.085), (0.034, 0.13), (0.012, 0.15)], "tunic", n, 0.3)
    for s in (-1, 1):
        a, b = Vector((x + s * 0.022, 0.222 + s * 0.002, z)), Vector((x + s * 0.092, 0.222 + s * 0.007, z))
        m.tube([a, b], [0.020, 0.027], "tunic", 4 if low else 6)
        if not low:
            for q in (-1, 0, 1):
                m.beam(b, b + Vector((s * 0.035, -0.012 + q * 0.014, q * 0.012)), 0.006, "straw")
    m.lathe((x, 0.248, z), [(0.014, 0), (0.030, 0.018), (0.028, 0.042), (0.008, 0.056)], "cloth", n, 0.1)
    m.lathe((x, 0.284, z), [(0.062, 0), (0.030, 0.012), (0.004, 0.062)], "straw", n, 0.2, False)
    if not low:  # a crow that is not afraid
        cx, cy = x + 0.085, 0.262
        m.stone((cx, cy - 0.012, z), (0.042, 0.026, 0.022), "hide", 4, rough=0.05)
        m.stone((cx + 0.021, cy + 0.009, z), (0.019, 0.018, 0.016), "hide", 5, rough=0.05)
        m.beam((cx + 0.028, cy + 0.017, z), (cx + 0.043, cy + 0.013, z), 0.005, "glow")
        m.beam((cx - 0.015, cy, z), (cx - 0.044, cy - 0.010, z), 0.012, "hide", 0.006)


def poppies(m, spots, low=False):
    for x, z, n in spots:
        for _ in range(n):
            px, pz = x + m.r.uniform(-0.055, 0.055), z + m.r.uniform(-0.035, 0.035)
            h, r, turn = m.r.uniform(0.022, 0.038), m.r.uniform(0.014, 0.020), m.r.random() * 6
            q = 4 if low else 5
            ring = [(px + r * math.sin(a), h + 0.006 * (k % 2), pz + r * math.cos(a)) for k, a in enumerate(turn + 2 * math.pi * k / q for k in range(q))]
            m.fan(ring, (px, h - 0.012, pz + 0.002), "poppy")


def tuft(m, x, z, sw="leaf", h=0.04, blades=4):
    for _ in range(blades):
        a, q = m.r.uniform(-0.7, 0.7), m.r.uniform(0, 3.1)
        dx, dz = 0.007 * math.cos(q), 0.007 * math.sin(q)
        px, pz = x + m.r.uniform(-0.014, 0.014), z + m.r.uniform(-0.010, 0.010)
        base, k = len(m.v), m.r.uniform(0.7, 1.15) * h
        m.v += [(px - dx, 0, pz - dz), (px + dx, 0, pz + dz), (px + a * k, k, pz + m.r.uniform(-0.3, 0.3) * k)]
        m.face((base, base + 1, base + 2), sw, ((0.2, 0), (0.5, 0), (0.35, 1)))
        m.face((base + 1, base, base + 2), sw, ((0.5, 0), (0.2, 0), (0.35, 1)))


def fields(v, low=False):
    m = Mesh(11 if v == "a" else 12)
    body(m, "fields", v, 2 if low else 6)
    if v == "a":
        keep = [(0.525, -0.11, 0.17), (0.36, 0.36, 0.23), (0.58, 0.10, 0.12)]
        windmill(m, 0.525, -0.15, low)
        for x, z in ((0.32, 0.31), (0.49, 0.27), (0.27, 0.50))[:2 if low else 3]:
            grown(m, 1.22, x, z, sheaf, 0.15, 5 if low else 8, 0 if low else 6)
        spots = [(-0.10, 0.62, 3), (0.12, 0.66, 3), (-0.60, 0.16, 3), (0.60, 0.16, 3)]
    else:
        keep = [(-0.35, 0.38, 0.24), (0.46, -0.22, 0.09), (-0.50, 0.22, 0.12)]
        scarecrow(m, 0.46, -0.22, low)
        grown(m, 1.3, -0.29, 0.385, haycart, 24, low)
        spots = [(0.05, 0.66, 3), (0.30, 0.55, 2), (-0.60, -0.16, 3), (0.62, 0.02, 3), (-0.12, 0.60, 2)]
        if not low:
            sheaf(m, -0.52, 0.22, 0.12, 7, 5)
    wheat(m, v, keep, low)
    poppies(m, [s for s in spots][:2 if low else None], low)
    return m


# ---- mountains ----
def crag(m, x, z, r, h, seed, sides=20, rings=8, squash=1.0, snow=1.0, turn=0.0):
    """A carved peak: a few strong buttresses with gullies between them, cut in flat faces."""
    g = np.random.default_rng(seed)
    strong = max(4, round(sides / 4))  # buttresses around the peak
    phase = g.uniform(0, 1)
    tipx, tipz = g.uniform(-0.28, 0.28, 2) * r
    size = g.uniform(0.80, 1.15, strong)
    rows = []
    for i in range(rings):
        t = i / rings
        row = []
        for k in range(sides):
            a = 2 * math.pi * (k + 0.4 * (i % 2)) / sides + turn
            w = (k + 0.4 * (i % 2)) / sides * strong + phase + 0.25 * t
            rib = 1 - 2 * abs(w % 1 - 0.5)  # 1 on the edge of a buttress, 0 in the gully
            wide = (1 - t) ** 0.85 + 0.045 * math.sin(t * 16 + 5 * size[int(w) % strong]) * (1 - t)
            q = r * wide * ((0.76 + 0.42 * rib) * size[int(w) % strong] ** (1 - t) + g.uniform(-0.06, 0.06))
            y = h * (t + (g.uniform(-0.035, 0.035) + 0.05 * (rib - 0.5) if i else 0)) - (0.004 if not i else 0)
            row.append((x + tipx * t + q * math.sin(a), y, z + tipz * t + q * squash * math.cos(a)))
        rows.append(row)
    top = [snow * 1.1 * i / rings for i in range(rings + 1)]
    m.grid(rows, "crag", lambda i, j: (j / sides, top[i]), False, True)
    m.fan(rows[-1], (x + tipx, h, z + tipz), "crag", (0, 1), (top[-2], top[-1]))


def room(x, z):
    """How far a point is from the nearest place that must stay free. Below 0: inside it."""
    return min(math.hypot(x, z) - 0.325, float(paint.side(x, z)) - 0.112, float(paint.corner(x, z)) - 0.25, math.hypot(x - ROBBER[0], z - ROBBER[1]) - 0.185)


def massif(m, peaks, first, last, seed, low=False):
    """One range around the back of the number: summits that share a foot, with saddles between them.

    peaks: (angle, distance from the centre, height, half width). Angles in degrees from the far side, clockwise.
    """
    g = np.random.default_rng(seed)
    along, across = (26, 7) if low else (62, 13)
    tops = [(r * math.sin(math.radians(a)), -r * math.cos(math.radians(a)), h, w) for a, r, h, w in peaks]
    ribs = [(g.uniform(0, 6), g.integers(4, 7)) for _ in tops]
    points = []
    for i in range(across + 1):
        row = []
        for j in range(along + 1):
            a = math.radians(first + (last - first) * j / along)
            r = 0.325 + (0.745 - 0.325) * i / across
            if 0 < i < across and 0 < j < along:
                a, r = a + g.uniform(-0.016, 0.016), r + g.uniform(-0.010, 0.010)
            row.append([r * math.sin(a), 0.0, -r * math.cos(a)])
        points.append(row)
    for x, z, _, _ in tops:  # each summit gets a corner of its own, so that it is sharp
        best = min((p for row in points for p in row), key=lambda p: math.hypot(p[0] - x, p[2] - z))
        best[0], best[2] = x, z
    for row in points:
        for p in row:
            x, z = p[0], p[2]
            free, high = room(x, z), 0.0
            for (tx, tz, h, w), (phase, n) in zip(tops, ribs):
                d, q = math.hypot(x - tx, z - tz), math.atan2(x - tx, z - tz)
                rib = 1 - 2 * abs(((q * n / (2 * math.pi)) + phase + d * 1.5) % 1 - 0.5)  # buttress and gully
                t = d / (w * (0.80 + 0.40 * rib))
                high = max(high, h * max(1 - t, 0) ** 1.12)
            end = min(1, 0.25 + 4 * (0.5 - abs((math.degrees(math.atan2(x, -z)) - first) / (last - first) - 0.5)))
            foot = 0.13 * end * min(max(free, 0) / 0.10, 1)  # the common foot of the range
            chip = g.uniform(-0.018, 0.018) if high < 0.98 * max(t[2] for t in tops) else 0
            summit = any(math.hypot(x - t[0], z - t[1]) < 1e-9 for t in tops)
            y = high if summit else max(high, foot + 0.35 * high) + chip
            p[1] = -0.004 if free <= 0 else max(min(y, 0.012 + 3.2 * free), 0.004)
    faces = len(m.f)
    m.grid(points, "crag", lambda i, j: (0, 0), False)
    for k in range(faces, len(m.f)):  # paint by height: snow lies above the same line on every summit
        q = m.f[k]
        s = ((k - faces) % along) / along * 1.6 % 0.93
        m.uv[k] = [uv("crag", s + (0.06 if c in (1, 2) else 0), m.v[v][1] / 0.40) for c, v in enumerate(q)]
    keep = [k for k in range(faces, len(m.f)) if max(m.v[v][1] for v in m.f[k]) > 0]
    for name in ("f", "uv", "smooth", "sheet"):
        full = getattr(m, name)
        setattr(m, name, full[:faces] + [full[k] for k in keep])
    if not low:  # scree that came down between the summits
        for k in range(26):
            a = math.radians(g.uniform(first + 6, last - 6))
            r, q = g.uniform(0.355, 0.40), g.uniform(0.018, 0.040)
            x, z = r * math.sin(a), -r * math.cos(a)
            if room(x, z) > q * 0.6:
                m.stone((x, 0.004, z), (q * 1.3, q, q), "boulder", 70 + k, k * 50)


def pine(m, x, z, h, low=False):
    n, tiers = (5, 2) if low else (8, 3)
    if not low:
        m.lathe((x, 0, z), [(0.013, 0), (0.010, h * 0.25)], "timber", 4)
    for k in range(tiers):
        y, r = h * (0.14 + 0.62 * k / tiers), h * 0.30 * (1 - 0.27 * k * 3 / tiers)
        turn = m.r.random() * 2
        ring = [(x + r * (1 if j % 2 else 0.80) * math.sin(a), y - (0.012 if j % 2 else 0), z + r * (1 if j % 2 else 0.80) * math.cos(a)) for j, a in enumerate(turn + 2 * math.pi * j / n for j in range(n))]
        m.fan(ring, (x, min(y + h * 0.48, h) if k < tiers - 1 else h, z), "pine")
        if not low:
            m.fan(ring[::-1], (x, y + 0.02, z), "dark")


def mine(m, x, z, yaw, low=False):
    """The mouth of the mine. Its front looks along +Z before the turn."""
    def at(px, py, pz):
        return m.turned([(px, py, pz)], (0, yaw, 0), (x, 0, z))[0]
    base = len(m.v)
    m.v += [at(*p) for p in ((-0.062, 0, 0.002), (0.062, 0, 0.002), (0.050, 0.135, 0), (-0.050, 0.135, 0))]
    m.face([base + k for k in range(4)], "dark", ((0, 0), (1, 0), (1, 1), (0, 1)))
    for s in (-1, 1):
        m.beam(at(s * 0.072, 0, 0.018), at(s * 0.054, 0.142, 0.012), 0.026, "timber")
    m.beam(at(-0.092, 0.150, 0.016), at(0.092, 0.154, 0.016), 0.030, "timber", 0.036)
    if low:
        return
    m.beam(at(-0.066, 0.100, 0.026), at(-0.024, 0.140, 0.026), 0.013, "plank_dark")
    m.beam(at(0.066, 0.100, 0.026), at(0.024, 0.140, 0.026), 0.013, "plank_dark")
    m.beam(at(-0.045, 0, -0.03 + 0.036), at(-0.04, 0.13, 0.004), 0.016, "plank_dark")
    m.box(at(0.078, 0.112, 0.040), (0.018, 0.026, 0.018), "glow", (0, yaw, 0))
    m.box(at(0.078, 0.128, 0.040), (0.024, 0.006, 0.024), "iron", (0, yaw, 0))


def ore_heap(m, x, y, z, r, count, seed):
    for k in range(count):
        a, q = k * 2.4 + seed, r * math.sqrt(k / count)
        s = m.r.uniform(0.036, 0.052)
        m.stone((x + q * math.sin(a), y + 0.012 * (1 - q / max(r, 0.01)), z + q * math.cos(a)), (s, s, s), "ore", seed * 10 + k, k * 40)


def orecart(m, x, z, yaw, low=False):
    def at(px, py, pz):
        return m.turned([(px, py, pz)], (0, yaw, 0), (x, 0, z))[0]
    m.box(at(0, 0.064, 0), (0.088, 0.058, 0.066), "plank_dark", (0, yaw, 0), 1.28)
    if not low:
        for h in (0.045, 0.085):
            m.box(at(0, h, 0), (0.098 + (h - 0.045) * 0.35, 0.008, 0.076 + (h - 0.045) * 0.35), "iron", (0, yaw, 0), 1.03)
    for sx in (-1, 1):
        for sz in (-1, 1):
            if not low or sz > 0:
                wheel(m, at(sx * 0.030, 0.026, sz * 0.041), 0.021, yaw, 5 if low else 7, 0.010, False)
    ore_heap(m, *at(0, 0.088, 0), 0.036, 3 if low else 6, 7)


def rails(m, a, b, sleepers):
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    q = Vector((-d.z, 0, d.x)) * 0.036
    for k in range(sleepers):
        p = a.lerp(b, (k + 0.5) / sleepers)
        m.beam(p - q * 1.55, p + q * 1.55, 0.010, "plank_dark", 0.018)
    for s in (-1, 1):
        m.beam(a + q * s + Vector((0, 0.009, 0)), b + q * s + Vector((0, 0.009, 0)), 0.008, "iron")


def mountains(v, low=False):
    m = Mesh(21 if v == "a" else 22)
    body(m, "mountains", v, 2 if low else 5)
    s, g = (14, 5) if low else (22, 9)
    if v == "a":
        massif(m, ((-62, 0.53, 0.22, 0.20), (-38, 0.52, 0.36, 0.25), (-8, 0.53, 0.29, 0.21), (17, 0.53, 0.35, 0.22), (52, 0.53, 0.545, 0.31), (80, 0.54, 0.27, 0.20)), -74, 98, 3, low)
        crag(m, 0.56, 0.04, 0.130, 0.27, 7, s - 2, g - 1, 1.0, 0.72)
        grown(m, 1.15, 0.50, 0.18, mine, -12, low)
        a, b = (0.485, 0.008, 0.21), (0.36, 0.008, 0.50)
        cart, trees = (0.415, 0.375, 66), ((-0.35, 0.36, 0.25), (-0.24, 0.47, 0.21), (-0.48, 0.32, 0.22), (-0.36, 0.52, 0.17), (-0.58, 0.24, 0.16))
        stones = ((0.08, 0.55, 0.09), (-0.06, 0.60, 0.05), (0.62, 0.24, 0.06), (0.20, 0.52, 0.05), (-0.20, 0.60, 0.05))
    else:
        massif(m, ((-46, 0.53, 0.54, 0.31), (-12, 0.53, 0.33, 0.22), (14, 0.53, 0.28, 0.20), (40, 0.53, 0.38, 0.25), (74, 0.54, 0.30, 0.23)), -74, 104, 13, low)
        crag(m, -0.43, 0.42, 0.120, 0.20, 18, s - 3, g - 2, 0.9, 0.56)
        grown(m, 1.1, -0.36, 0.49, mine, 32, low)
        a, b = (-0.33, 0.008, 0.52), (-0.06, 0.008, 0.62)
        cart, trees = (-0.17, 0.575, 22), ((0.38, 0.35, 0.25), (0.52, 0.26, 0.23), (0.27, 0.48, 0.20), (0.40, 0.51, 0.16), (0.60, 0.13, 0.17))
        stones = ((0.16, 0.56, 0.08), (0.44, 0.10, 0.05), (0.25, 0.60, 0.04), (0.50, 0.42, 0.05))
    if not low:
        rails(m, a, b, 5)
    grown(m, 1.25, *cart[:2], orecart, cart[2], low)
    for x, z, h in trees:
        pine(m, x, z, h, low)
    for k, (x, z, q) in enumerate(stones[:2 if low else None]):
        m.stone((x, 0, z), (q * 1.2, q, q), "boulder", 30 + k, k * 70)
        if not low and k < 3:
            m.stone((x + q * 0.8, 0, z + q * 0.35), (q * 0.5, q * 0.45, q * 0.5), "ore" if k == 0 else "boulder", 40 + k, k * 50)
    return m


# ---- desert ----
def open_sand(x, z):
    """1 where a dune may rise. It runs out before the free places."""
    return (paint.step(0.31, 0.42, np.hypot(x, z)) * paint.step(0.15, 0.25, paint.side(x, z)) * paint.step(0.25, 0.34, paint.corner(x, z))
            * paint.step(0.15, 0.25, np.hypot(x - ROBBER[0], z - ROBBER[1])))


def dune(m, v, x, z, turn, long, wide, h, low=False):
    """A crescent with a sharp crest. It is painted with the ground under it, so the sand goes on."""
    cols = 6 if low else 16
    steps = ((-1, 0), (-0.45, 0.50), (0, 1), (0.42, 0)) if low else ((-1, 0), (-0.72, 0.17), (-0.42, 0.52), (-0.16, 0.86), (0, 1), (0.10, 0.80), (0.44, 0))
    rows = []
    for u, y in steps:
        row = []
        for k in range(cols + 1):
            w = 2 * k / cols - 1
            fall = max(1 - abs(w) ** 2.2, 0)
            px = u * long * (0.25 + 0.75 * fall) + 0.55 * long * w * w
            row.append((px, h * y * fall + (0.001 if y else -0.002), w * wide))
        rows.append([(a, b * float(open_sand(a, c)), c) for a, b, c in m.turned(row, (0, turn, 0), (x, 0, z))])
    sheet = f"desert_{v}"
    m.grid(rows, sheet, lambda i, j: top_uv(rows[i][j][0], rows[i][j][2]), True)


def deadtree(m, x, z, h, turn, low=False):
    def limb(p, d, length, r, depth):
        bend = Vector((m.r.uniform(-0.3, 0.3), m.r.uniform(0, 0.2), m.r.uniform(-0.3, 0.3)))
        mid = p + d * length * 0.5
        end = mid + (d + bend).normalized() * length * 0.5
        m.tube([p, mid, end], [r, r * 0.78, r * 0.55], "deadwood", 3 if low or depth > 1 else 5, depth == 2)
        if depth < (1 if low else 2):
            for k in range(2 if depth else 3):
                a = turn + k * (2.1 if not depth else 2.8) + depth + m.r.uniform(-0.4, 0.4)
                out = ((end - mid).normalized() + Vector((math.sin(a), 0.15, math.cos(a) * 0.55)) * 0.95).normalized()
                limb(end if k else mid.lerp(end, 0.6), out, length * m.r.uniform(0.55, 0.75), r * 0.55, depth + 1)
    limb(Vector((x, -0.005, z)), Vector((-0.12, 1, 0.05)).normalized(), h * 0.48, h * 0.075, 0)
    if not low:
        for k in range(4):
            a = k * 1.6 + 0.4
            m.tube([(x + 0.012 * math.sin(a), 0.03, z + 0.012 * math.cos(a)), (x + 0.062 * math.sin(a), 0, z + 0.062 * math.cos(a))], [0.013, 0.004], "deadwood", 3)


def ribs(m, x, z, yaw, count, size):
    def at(px, py, pz):
        return m.turned([(px * size, py * size, pz * size)], (0, yaw, 0), (x, 0, z))[0]
    for k in range(count):
        px, q = (k - (count - 1) / 2) * 0.058, 1 - 0.09 * abs(k - 1)
        for s in (-1, 1):
            arc = [at(px + 0.012 * i, max(0.118 * q * math.sin(math.radians(92 - 31 * i)), 0) , s * 0.088 * q * math.sin(math.radians(4 + 31 * i))) for i in range(4)]
            m.tube(arc, [0.0105 * size, 0.0095 * size, 0.008 * size, 0.004 * size], "bone", 4, False)
    m.tube([at(-0.058 * count / 2 - 0.02, 0.110, 0), at(0, 0.124, 0), at(0.058 * count / 2 + 0.02, 0.100, 0)], [0.011 * size, 0.015 * size, 0.009 * size], "bone", 5)


def skull(m, x, z, yaw, size=1.0, low=False):
    def at(px, py, pz):
        return m.turned([(px * size, py * size, pz * size)], (0, yaw, 0), (x, 0, z))[0]
    n = 5 if low else 7
    m.tube([at(0, 0.052, -0.045), at(0, 0.058, -0.012), at(0, 0.040, 0.030), at(0, 0.022, 0.072)], [0.030 * size, 0.040 * size, 0.027 * size, 0.019 * size], "bone", n)
    for s in (-1, 1):
        m.tube([at(s * 0.028, 0.068, -0.022), at(s * 0.078, 0.082, -0.030), at(s * 0.108, 0.128, -0.016)], [0.015 * size, 0.011 * size, 0.003 * size], "bone", 3 if low else 5)
        if not low:
            m.stone(at(s * 0.027, 0.045, 0.014), (0.017 * size, 0.017 * size, 0.017 * size), "dark", 3, rough=0.05)


def arch(m, x, z, yaw, low=False):
    """Two pillars and what is left of the arch between them."""
    def at(px, py, pz=0):
        return m.turned([(px, py, pz)], (0, yaw, 0), (x, 0, z))[0]
    r = m.r
    for s, tall in ((-1, 3), (1, 3)):
        m.box(at(s * 0.105, 0.012), (0.092, 0.03, 0.092), "sandstone", (0, yaw, 0))
        for k in range(1 if low else tall):
            hh = 0.066 * (3 if low else 1)
            m.box(at(s * 0.105 + r.uniform(-0.003, 0.003), 0.026 + hh * (k + 0.5)), (0.070, hh - 0.003, 0.070), "sandstone", (0, yaw + r.uniform(-5, 5) * (not low), 0))
        m.box(at(s * 0.105, 0.236), (0.088, 0.022, 0.086), "sandstone", (0, yaw, 0))
    stones = (12, 38, 64, 90, 116) if not low else (20, 60, 98)
    for a in stones:  # it broke on the right
        q = math.radians(180 - a)
        size = (0.066, 0.052, 0.070) if not low else (0.066, 0.086, 0.070)
        m.box(at(0.107 * math.cos(q), 0.246 + 0.107 * math.sin(q)), size, "sandstone", (0, yaw, math.degrees(q)), 0.98)


def well(m, x, z, low=False):
    n = 7 if low else 10
    m.lathe((x, 0, z), [(0.092, 0), (0.084, 0.075)], "wall", n, 0, False)
    m.lathe((x, 0.075, z), [(0.090, 0), (0.090, 0.016), (0.056, 0.016), (0.054, -0.05)], "sandstone", n, 0, False)
    m.fan([(x + 0.055 * math.sin(a), 0.045, z + 0.055 * math.cos(a)) for a in (2 * math.pi * k / n for k in range(n))], (x, 0.045, z), "dark")
    for s in (-1, 1):
        m.beam((x + s * 0.080, 0.02, z), (x + s * 0.074, 0.235 - 0.02 * (s > 0), z), 0.018, "deadwood")
    m.beam((x - 0.105, 0.232, z), (x + 0.105, 0.208, z), 0.017, "deadwood")
    if not low:
        m.beam((x + 0.012, 0.220, z), (x + 0.016, 0.128, z), 0.006, "cloth")
        m.lathe((x + 0.016, 0.094, z), [(0.017, 0), (0.024, 0.036)], "plank_dark", 7)


def desert(v, low=False):
    m = Mesh(31 if v == "a" else 32)
    body(m, "desert", v, 2 if low else 5)
    if v == "a":
        dune(m, v, 0.02, -0.50, 205, 0.18, 0.25, 0.125, low)
        dune(m, v, 0.33, 0.42, 25, 0.21, 0.25, 0.085, low)
        dune(m, v, -0.34, 0.41, 20, 0.21, 0.25, 0.080, low)
        dune(m, v, 0.55, 0.06, 200, 0.15, 0.20, 0.070, low)
        grown(m, 1.35, 0.42, -0.31, arch, -24, low)
        grown(m, 1.12, -0.36, -0.40, deadtree, 0.46, 0.7, low)
        skull(m, -0.02, 0.50, 22, 1.45, low)
        if not low:
            ribs(m, 0.53, 0.26, -58, 4, 1.1)
            m.box((0.22, 0.02, -0.24 - 0.10), (0.075, 0.05, 0.06), "sandstone", (14, 40, 9))
            m.box((0.52, 0.016, -0.18), (0.06, 0.05, 0.05), "sandstone", (-10, 15, 16))
    else:
        dune(m, v, 0.10, -0.50, -25, 0.18, 0.25, 0.125, low)
        dune(m, v, -0.36, 0.39, 160, 0.21, 0.26, 0.085, low)
        dune(m, v, 0.54, 0.06, 170, 0.15, 0.21, 0.070, low)
        dune(m, v, -0.55, -0.24, -20, 0.10, 0.13, 0.080, low)
        grown(m, 1.4, 0.44, -0.30, well, low)
        grown(m, 1.15, -0.32, -0.42, deadtree, 0.46, 2.0, low)
        skull(m, 0.42, 0.36, -30, 1.45, low)
        if not low:
            ribs(m, 0.08, 0.53, 12, 5, 1.15)
    if not low:
        for k in range(7):
            a = k * 2.4 + (v == "b")
            x, z = 0.5 * math.sin(a), 0.5 * math.cos(a)
            if clear(x, z, []):
                q = m.r.uniform(0.018, 0.034)
                m.stone((x, 0, z), (q * 1.3, q, q), "sandstone", 50 + k, k * 60)
    return m


KINDS = {"fields": fields, "mountains": mountains, "desert": desert}


def everything():
    """name: (mesh, name of its ground painting). The low version stands on the same painting."""
    out = {}
    for kind, make in KINDS.items():
        for v in "ab":
            out[f"terrain_{kind}_{v}"] = (make(v), f"{kind}_{v}")
            out[f"terrain_{kind}_{v}_low"] = (make(v, True), f"{kind}_{v}")
    return out
