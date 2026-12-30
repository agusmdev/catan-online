"""The two awards, as things of wood, gold and enamel that one wants to own. `<name>_small` is for a player's plate."""
from kit import *
from arms import *


def gold(kind=0):
    m = flat("#e2a83a", 0.27, 1.0, 0.16, 11)
    return m


def sprig(points, leafs, size, mat, stem=0.012, flip=1):
    """A branch of laurel in thick gilded leaves along a path in the XZ plane."""
    path = smooth_path(points, 10)
    objs = [tube(path, stem, mat, taper=[1.2 - 0.7 * i / (len(path) - 1) for i in range(len(path))])]
    for k in range(leafs):
        t = (k + 0.6) / leafs * (len(path) - 1)
        i = min(int(t), len(path) - 2)
        p = path[i].lerp(path[i + 1], t - i)
        d = (path[i + 1] - path[i]).normalized()
        for s in (-1, 1):
            side = Vector((d.z, 0, -d.x)) * s
            way = (d * 0.80 + side * 0.62 + Vector((0, -0.24, 0))).normalized()
            l = size * (1.0 - 0.30 * k / leafs) * rng.uniform(0.9, 1.08)
            n = 9
            v = []
            across = way.cross(Vector((0, -1, 0))).normalized()
            for q in range(n):
                u = q / (n - 1)
                w = 0.25 * l * math.sin(math.pi * u ** 0.8) + 0.002
                c = p + way * l * u + Vector((0, -0.05 * l * math.sin(math.pi * u), 0))
                v += [c - across * w + Vector((0, 0.10 * w * 2, 0)), c + Vector((0, -0.16 * w * 2, 0)), c + across * w + Vector((0, 0.10 * w * 2, 0))]
            f = [(q * 3 + j, q * 3 + j + 1, q * 3 + j + 4, q * 3 + j + 3) for q in range(n - 1) for j in (0, 1)]
            o = mesh("leaf", v, f, mat, True)
            mod(o, "SOLIDIFY", thickness=0.012, offset=0)
            mod(o, "SUBSURF", levels=1, render_levels=1)
            objs.append(o)
        if k % 2:
            objs.append(ball(p + Vector((0, -0.035, 0)), size * 0.10, mat, 12))
    return objs


def ribbon(points, wide, mat, thick=0.012):
    """A band whose width stands up from the path. Points are (x, y, z)."""
    path = smooth_path(points, 10)
    v = []
    for i, p in enumerate(path):
        v += [p + Vector((0, 0, -wide / 2)), p + Vector((0, -0.012, 0)), p + Vector((0, 0, wide / 2))]
    f = [(i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3) for i in range(len(path) - 1) for j in (0, 1)]
    o = mesh("ribbon", v, f, mat, True)
    mod(o, "SOLIDIFY", thickness=thick)
    mod(o, "BEVEL", width=0.004, segments=2, limit_method="ANGLE")
    return o


def ring(r, z=0.0, n=160, y=0.0):
    return [Vector((r * math.cos(2 * math.pi * i / n), y, z + r * math.sin(2 * math.pi * i / n))) for i in range(n)]


def road_line(t):
    """The road from the lower edge (0) to the gate (1): x, z and half its width."""
    x = 0.30 * math.sin(t * math.pi * 2.05 + 0.15) * (1 - 0.72 * t) + 0.02
    return x, -0.785 + 1.065 * t ** 0.80, 0.150 * (1 - t) ** 1.15 + 0.026


def longest_road(small=False):
    """A round plaque: a paved road winds over enamel hills to a golden town."""
    au, oak = gold(), scan("dark_wood", 0.9, bright=1.0, sat=1.2)
    mark(10, lathe([(0.0005, 0.10), (1.0, 0.10), (1.02, 0.06), (1.02, -0.05), (0.98, -0.10), (0.0005, -0.10)], oak, seg=96, rot=(90, 0, 0)))
    mark(12, lathe([(0.80, 0.08), (0.815, 0.155), (0.86, 0.185), (0.90, 0.15), (0.93, 0.10)], au, seg=96, rot=(90, 0, 0)))
    if not small:
        mark(12, rope(ring(0.965, y=-0.105, n=720), 0.036, au, turns=46))
        for k in range(24):
            a = 2 * math.pi * k / 24
            mark(13, ball((0.862 * math.cos(a), -0.182, 0.862 * math.sin(a)), 0.017, flat("#b3202a" if k % 2 else "#e9f0f2", 0.08, coat=1.0), 14))
    else:
        mark(12, lathe([(0.92, 0.08), (0.95, 0.16), (1.00, 0.16), (1.03, 0.08)], au, seg=96, rot=(90, 0, 0)))
    # sky of blue enamel with golden rays, hills in three greens, each a relief that stands before the last one
    mark(5, lathe([(0.0005, 0.112), (0.81, 0.112)], flat("#2f7fae", 0.22, coat=0.8, bump=0.08, bump_scale=6), seg=96, rot=(90, 0, 0)))
    sun = Vector((0.02, -0.118, 0.33))
    if not small:
        rays = []
        for k in range(26):
            a = 2 * math.pi * k / 26
            l = 0.95 if k % 2 else 0.60
            d, s = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
            q = [sun + d * 0.12 + s * 0.006, sun + d * 0.12 - s * 0.006]
            e = min(l, 2)
            while (sun + d * e).xz.length > 0.80:
                e -= 0.01
            q += [sun + d * e - s * (0.006 + 0.028 * e), sun + d * e + s * (0.006 + 0.028 * e)]
            rays += [[p + Vector((0, 0.004, 0)) for p in q] + [p + Vector((0, -0.006, 0)) for p in q]]
        mark(6, pieces("rays", rays, au, 0.002))
    hills = ((0.16, 0.10, 2.3, 0.4, "#2c6b4a", 0.120), (-0.06, 0.12, 2.9, 2.2, "#3f8f42", 0.138), (-0.34, 0.11, 2.2, 4.4, "#78ab3a", 0.156))
    for k, (z0, amp, fr, ph, col, y) in enumerate(hills):
        n = 60
        xs = np.linspace(-0.81, 0.81, n)
        v, f = [], []
        for x in xs:
            lo = -math.sqrt(max(0, 0.812 ** 2 - x * x))
            hi = min(z0 + amp * math.sin(x * fr + ph) + 0.03 * math.sin(x * 9 + ph), -lo)
            hi = max(hi, lo)
            for j in range(7):
                t = j / 6
                v.append((x, -y - 0.030 * math.sin(math.pi * 0.5 * (1 - t) ** 0.4) * (hi - lo > 0.02), lo + (hi - lo) * t))
        f = [(i * 7 + j, i * 7 + j + 1, (i + 1) * 7 + j + 1, (i + 1) * 7 + j) for i in range(n - 1) for j in range(6)]
        mark(7 + k, mesh("hill", v, f, flat(col, 0.28, coat=0.7, bump=0.12, bump_scale=9), True))
        if not small:
            top = [Vector((x, -y - 0.012, min(z0 + amp * math.sin(x * fr + ph) + 0.03 * math.sin(x * 9 + ph), math.sqrt(max(0, 0.80 ** 2 - x * x))))) for x in xs if abs(x) < 0.79]
            mark(12, tube(top, 0.007, au))
    # the road: single stones between two golden kerbs
    y = -0.205
    stones, t = [], 0.0
    light_, n = flat("#efe2c4", 0.55, bump=0.3, bump_scale=14, vary=0.16), 0
    while t < 1:
        x, z, w = road_line(t)
        step = max(0.012, w * (0.36 if not small else 0.62))
        t1 = min(1.0, t + step / 0.98 * 0.86)
        x1, z1, w1 = road_line(t1)
        cols = 3 if not small else 1
        off = (n % 2) * 0.5 / cols if cols > 1 else 0
        cuts = [0] + [min(1, max(0, (c + off) / cols)) for c in range(0 if off else 1, cols + (1 if off else 0))] + [1]
        for a, b in zip(cuts, cuts[1:]):
            if b - a < 0.05:
                continue
            g = 0.10 * step
            q = [Vector((x - w + 2 * w * a + g, 0, z + g)), Vector((x - w + 2 * w * b - g, 0, z + g)), Vector((x1 - w1 + 2 * w1 * b - g, 0, z1)), Vector((x1 - w1 + 2 * w1 * a + g, 0, z1))]
            e = y - rng.uniform(0, 0.008)
            stones.append([p + Vector((0, y + 0.05, 0)) for p in q] + [p + Vector((0, e, 0)) for p in q])
        t = t1
        n += 1
    mark(14, pieces("road", stones, light_, 0.007 if not small else 0.012))
    for s in (-1, 1):
        k = [Vector((road_line(t)[0] + s * road_line(t)[2] * 1.05, y + 0.004, road_line(t)[1])) for t in np.linspace(0, 1, 60)]
        k = [p for p in k if p.xz.length < 0.80]
        mark(13, tube(k, 0.017 if not small else 0.030, au, taper=[1.25 - 0.85 * i / (len(k) - 1) for i in range(len(k))]))
    # the town at the end
    b, tops = [], []
    towers = ((-0.17, 0.17, 0.055), (-0.055, 0.25, 0.060), (0.085, 0.33, 0.070), (0.215, 0.20, 0.055)) if not small else ((-0.15, 0.25, 0.085), (0.06, 0.40, 0.105), (0.25, 0.27, 0.085))
    z0 = road_line(1)[1] - 0.04
    for x, h, r in towers:
        o = lathe([(r, 0), (r * 0.94, h), (r * 1.16, h * 1.02), (r * 1.16, h * 1.12)], au, (x, y + 0.03, z0), 24)
        p = lathe([(r * 1.30, h * 1.10), (r * 0.7, h * 1.12 + r * 1.1), (0.001, h * 1.12 + r * 2.5)], flat("#b8261f", 0.25, coat=0.7), (x, y + 0.03, z0), 24)
        mark(15, o)
        mark(16, p)
    mark(15, box((0.03, y + 0.03, z0 + 0.05), (0.50, 0.07, 0.12), au, bev=0.008))
    mark(16, box((road_line(1)[0], y - 0.008, z0 + 0.052), (0.055, 0.02, 0.09), flat("#1c0f08", 0.8), bev=0.004))
    if not small:
        trees = flat("#1d6a2c", 0.6, bump=0.4, bump_scale=30)
        for x, z, s in ((-0.52, 0.02, 1.0), (-0.42, 0.07, 0.8), (-0.60, -0.14, 1.15), (0.50, -0.02, 0.95), (0.60, -0.10, 1.1), (0.42, -0.36, 1.35), (-0.45, -0.46, 1.4), (0.52, 0.10, 0.7)):
            mark(14, lathe([(0.05 * s, 0), (0.028 * s, 0.055 * s), (0.040 * s, 0.05 * s), (0.02 * s, 0.10 * s), (0.028 * s, 0.095 * s), (0.001, 0.165 * s)], trees, (x, -0.20, z), 14))
        # laurel round the lower half and a red band that ties it
        for s in (-1, 1):
            pts = [(s * 1.10 * math.sin(a), -0.10, -1.10 * math.cos(a)) for a in np.linspace(0.16, 2.05, 9)]
            mark(17, sprig(pts, 15, 0.235, au, 0.018))
        red = flat("#a01622", 0.55, sheen=0.6, bump=0.15, bump_scale=8)
        mark(18, ribbon([(0.02, -0.20, -1.08), (0.16, -0.30, -1.03), (0.30, -0.24, -1.12), (0.22, -0.18, -1.17), (0.02, -0.22, -1.09)], 0.10, red), ribbon([(-0.02, -0.20, -1.08), (-0.16, -0.30, -1.03), (-0.30, -0.24, -1.12), (-0.22, -0.18, -1.17), (-0.02, -0.22, -1.09)], 0.10, red))
        for s in (-1, 1):
            mark(18, ribbon([(s * 0.03, -0.20, -1.11), (s * 0.13, -0.24, -1.22), (s * 0.26, -0.20, -1.27), (s * 0.40, -0.25, -1.36)], 0.10, red))
        mark(19, ball((0, -0.27, -1.09), 0.062, au, 24, 0.9))
        frame_it(-0.15, 1.38)
    else:
        frame_it(0, 1.10)
    return {"ratio": 1.0, "back": None, "saturation": 1.15, "bloom": 0.2}


def largest_army(small=False):
    """A shield of red enamel before two crossed swords, with a helm above and laurel around."""
    from people import helm
    au, steel, leather = gold(), flat("#c9d0da", 0.20, 1.0, 0.06, 10), flat("#4a2514", 0.7, bump=0.4, bump_scale=30)
    for s in (-1, 1):
        w = sword(steel, au, leather, 1.0 if not small else 1.75)
        k = (2.12, 1.55, 1.55) if not small else (2.02, 1.5, 1.5)
        w.scale = (k[1], k[2], k[0])
        w.rotation_euler = (0, math.radians(s * (42 if not small else 43)), 0)
        w.location = (-s * (0.86 if not small else 0.72), 0.10 + 0.05 * s, -0.80 if not small else -0.66)
        mark(12 if s > 0 else 11, w)
    red = flat("#9c1420", 0.26, coat=0.7, bump=0.15, bump_scale=7)
    if not small:  # the arms of the knight on his card: his shield, his helm, his plume
        shield = crested_shield(red, flat("#e6d3a4", 0.34, bump=0.2, bump_scale=8, coat=0.4), au)
        shield.location = (0, -0.16, 0)
        mark(15, shield)
        rim = [Vector((x, -0.16 - 0.20 * (1 - (x / 0.8) ** 2) + 0.055, z)) for x, z in heater(0.62, 0.66, -0.88)]
        dense = []
        for i in range(len(rim)):
            p, q = rim[i], rim[(i + 1) % len(rim)]
            m = max(1, int((q - p).length / 0.008))
            dense += [p.lerp(q, j / m) for j in range(m)]
        mark(14, rope([p + Vector((0, 0.02, 0)) for p in dense], 0.046, au, turns=len(dense) * 0.008 / 0.15))
        mark(19, helm((0, -0.12, 0.92), steel, au, flat("#040404", 0.9), turn=-6, tilt=5, size=2.1))
        mark(20, plume((0.0, -0.06, 1.54), flat("#b0201c", 0.7, bump=0.5, bump_scale=30), 2.0))
        mark(19, ball((0, -0.08, 1.54), 0.06, au, 18))
    else:
        out = heater(0.62, 0.66, -0.88)
        front = lambda x: -0.20 - 0.20 * (1 - (x / 0.8) ** 2)
        mark(14, bowed(out, -0.12, 0.20, au))
        mark(15, bowed([(x * 0.865, (z - 0.02) * 0.875 + 0.005) for x, z in out], -0.165, 0.20, red, 0.03))
        mark(14, tube([Vector((x, front(x) + 0.055, z)) for x, z in out], 0.055, au, closed=True, res=8))
        y, k = front(0) - 0.012, 1.22
        t = [((0, y, -0.12), (0.150 * k, 0.03, 0.235 * k), None), ((0, y - 0.01, 0.145 * k), (0.205 * k, 0.04, 0.040 * k), None), ((0, y - 0.01, -0.36 * k), (0.215 * k, 0.04, 0.036 * k), None)]
        t += [((x * k, y - 0.01, 0.225 * k), (0.042 * k, 0.038, 0.052 * k), None) for x in (-0.160, 0.0, 0.160)]
        mark(17, pieces("tower", t, flat("#f5c04a", 0.38, 0.7, 0.1, 10), 0.012))
        c = [(-0.055 * k, 0)] + [(x * k, z * k) for x, z in arch_curve(0.055, 0.10, 0, 12)] + [(0.055 * k, 0)]
        mark(18, mesh("door", [(x, y - 0.034, z - 0.325 * k) for x, z in c], [tuple(range(len(c)))], flat("#2c0808", 0.7)))
    if not small:
        for s in (-1, 1):
            pts = [(s * (0.12 + 0.86 * math.sin(a)), 0.02, -0.98 * math.cos(a) - 0.12) for a in np.linspace(0.02, 1.95, 9)]
            mark(13, sprig(pts, 13, 0.235, au, 0.018))
        blue = flat("#1f4f8c", 0.55, sheen=0.6, bump=0.15, bump_scale=8)
        for s in (-1, 1):
            mark(18, ribbon([(s * 0.02, -0.10, -1.08), (s * 0.16, -0.20, -1.03), (s * 0.30, -0.14, -1.12), (s * 0.22, -0.08, -1.17), (s * 0.02, -0.12, -1.09)], 0.10, blue),
                 ribbon([(s * 0.03, -0.10, -1.11), (s * 0.13, -0.14, -1.20), (s * 0.27, -0.10, -1.24), (s * 0.42, -0.15, -1.32)], 0.10, blue))
        mark(19, ball((0, -0.17, -1.09), 0.062, au, 24, 0.9))
        frame_it(0.22, 1.72)
    else:
        frame_it(0.05, 1.30)
    return {"ratio": 1.0, "back": None, "saturation": 1.12, "bloom": 0.2}


def frame_it(z, half):
    """Camera and light for a thing that lies on dark oak: warm window at the left, cool hall at the right."""
    c = camera((0, -9, z + 0.9), (0, 0, z), 50)
    c.data.type, c.data.ortho_scale = "ORTHO", half * 2
    c.data.sensor_fit = "AUTO"
    sky(colour=(0.42, 0.38, 0.36), strength=0.5)
    light("AREA", (-3.4, -4.2, 4.2), (0, 0, 0), 520, (1.0, 0.86, 0.64), 1.5)
    light("AREA", (4.0, -2.0, -0.6), (0, 0, 0), 120, (0.62, 0.76, 1.0), 2.0)
    light("AREA", (0.4, -5.5, 5.0), (0, 0, 0.2), 160, (1.0, 0.95, 0.86), 0.7)


def build(part):
    name, _, small = part.partition("_")
    return {"road": longest_road, "army": largest_army}[name](bool(small))
