"""The awards of Murallas y Estandartes: the three landmarks on medals of enamel, and the laurel of the defender.

`<name>_small` is for a player's plate. They are of the same gold, enamel and light as the two awards of awards.py,
and need no scan: `build.py --only award-works` downloads nothing."""
from kit import *
from awards import frame_it, gold, ribbon, ring, sprig
from arms import rope

# Each branch: the enamel behind its building, the ribbon below it.
FIELD = {"works": ("#1f5fa6", "#1c4f94"), "fair": ("#c9781c", "#a8521a"), "watch": ("#4e5b69", "#3c4a5a")}
stone_ = lambda c="#d9c9a2": flat(c, 0.6, bump=0.35, bump_scale=12, vary=0.10)
dark_ = lambda: flat("#1a0e0a", 0.8)
Y = -0.16  # the face of the medal


def medal(kind, au, small):
    """A plaque with a golden rim. The building stands before it and rises over its edge."""
    field, _ = FIELD[kind]
    mark(10, lathe([(0.0005, 0.10), (0.92, 0.10), (0.95, 0.06), (0.95, -0.05), (0.0005, -0.10)], flat("#4a2514", 0.5, bump=0.3, bump_scale=9), seg=96, rot=(90, 0, 0)))
    mark(12, lathe([(0.78, 0.08), (0.80, 0.16), (0.87, 0.20), (0.93, 0.16), (0.96, 0.08)], au, seg=96, rot=(90, 0, 0)))
    mark(5, lathe([(0.0005, 0.125), (0.79, 0.115)], flat(field, 0.22, coat=0.8, bump=0.08, bump_scale=6), seg=96, rot=(90, 0, 0)))
    if small:
        return
    mark(12, rope(ring(0.90, y=-0.165, n=720), 0.026, au, turns=52))
    rays, o = [], Vector((0, -0.128, -0.10))  # golden rays behind the building
    for k in range(28):
        a = 2 * math.pi * k / 28
        d, s = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
        e = 0.95 if k % 2 else 0.70
        while (o + d * e).xz.length > 0.77:
            e -= 0.01
        q = [o + d * 0.2 + s * 0.006, o + d * 0.2 - s * 0.006, o + d * e - s * (0.006 + 0.022 * e), o + d * e + s * (0.006 + 0.022 * e)]
        rays.append([p + Vector((0, 0.004, 0)) for p in q] + [p + Vector((0, -0.006, 0)) for p in q])
    mark(6, pieces("rays", rays, au, 0.002))


def wreath(au, colour, radius=1.02, count=12):
    """Laurel around the lower half and the ribbon that ties it."""
    for s in (-1, 1):
        pts = [(s * radius * math.sin(a), -0.10, -radius * math.cos(a)) for a in np.linspace(0.16, 1.75, 9)]
        mark(17, sprig(pts, count, 0.225, au, 0.018))
    cloth, z = flat(colour, 0.55, sheen=0.6, bump=0.15, bump_scale=8), -radius
    for s in (-1, 1):
        mark(18, ribbon([(s * 0.02, -0.20, z), (s * 0.16, -0.30, z + 0.05), (s * 0.30, -0.24, z - 0.04), (s * 0.22, -0.18, z - 0.09), (s * 0.02, -0.22, z - 0.01)], 0.10, cloth))
        mark(18, ribbon([(s * 0.03, -0.20, z - 0.03), (s * 0.13, -0.24, z - 0.14), (s * 0.26, -0.20, z - 0.19), (s * 0.40, -0.25, z - 0.28)], 0.10, cloth))
    mark(19, ball((0, -0.27, z - 0.01), 0.062, au, 24, 0.9))


def stones(w, h, at_, mat, small, deep=0.30):
    """A wall of dressed stones, its foot in the middle of `at_`."""
    if small:
        return box((at_[0], at_[1], at_[2] + h / 2), (w, deep, h), mat, bev=0.02)
    items, z, row = [], 0.0, 0
    while z < h - 0.01:
        c = min(0.085, h - z)
        x = -w / 2 - (0.07 if row % 2 else 0)
        while x < w / 2 - 0.005:
            l = rng.uniform(0.11, 0.16)
            a, b = max(x, -w / 2), min(x + l, w / 2)
            if b - a > 0.02:
                items.append(((at_[0] + (a + b) / 2, at_[1] - rng.uniform(0, 0.008), at_[2] + z + c / 2), ((b - a) / 2 - 0.003, deep / 2, c / 2 - 0.003), None))
            x += l
        z, row = z + c, row + 1
    return pieces("stones", items, mat, 0.008)


def gate(x, z, half, high, y, mat):
    c = [(-half, 0)] + [(px, pz) for px, pz in arch_curve(half, high, 0, 16)] + [(half, 0)]
    return mesh("gate", [(x + px, y, z + pz) for px, pz in c], [tuple(range(len(c)))[::-1]], mat)


def works(au, small):
    """The clock tower and its crane."""
    s, y = stone_(), Y - 0.18
    k = 1.35 if small else 1.0
    mark(14, stones(0.46 * k, 0.12, (0, y, -0.66), stone_("#a8977a"), small, 0.36))
    mark(15, stones(0.36 * k, 0.62, (0, y, -0.54), s, small))
    mark(16, gate(0, -0.54, 0.075 * k, 0.12, y - 0.165, dark_()))
    mark(16, box((0, y, 0.10), (0.46 * k, 0.38, 0.055), au, bev=0.012))
    mark(15, stones(0.44 * k, 0.46, (0, y, 0.125), s, small, 0.32))
    mark(16, box((0, y, 0.61), (0.52 * k, 0.40, 0.06), au, bev=0.012))
    c, r = (0, y - 0.17, 0.355), 0.185 * k
    mark(18, lathe([(r, 0), (r * 1.04, 0.03), (r * 0.96, 0.055), (r * 0.86, 0.04)], au, c, 72, rot=(90, 0, 0)))
    mark(19, lathe([(0.0005, 0.034), (r * 0.88, 0.034)], flat("#fbf2da", 0.3, coat=0.5), c, 72, rot=(90, 0, 0)))
    ink = flat("#1b1013", 0.5)
    for i in range(12):
        a = 2 * math.pi * i / 12
        mark(20, box((c[0] + r * 0.72 * math.sin(a), c[1] - 0.038, c[2] + r * 0.72 * math.cos(a)), (0.016 * k, 0.008, (0.05 if i % 3 == 0 else 0.026) * k), ink, (0, math.degrees(a), 0), 0.002))
    for a, l, w in ((-60, 0.50, 0.030), (60, 0.70, 0.022)):
        q = math.radians(a)
        mark(20, box((c[0] + r * l / 2 * math.sin(q), c[1] - 0.046, c[2] + r * l / 2 * math.cos(q)), (w * k, 0.010, r * l), ink, (0, a, 0), 0.003))
    mark(20, ball((c[0], c[1] - 0.05, c[2]), 0.022 * k, au, 16))
    roof = lathe([(0.36 * k, 0), (0.20 * k, 0.17), (0.045, 0.42)], flat("#4a4650", 0.45, bump=0.4, bump_scale=30), (0, y, 0.64), 4, rot=(0, 0, 45))
    mark(15, roof)
    mark(17, lathe([(0.045, 0), (0.06, 0.03), (0.02, 0.07), (0.012, 0.15), (0.001, 0.20)], au, (0, y, 1.04), 24), ball((0, y, 1.12), 0.045, au, 20))
    oak = flat("#7a4a22", 0.6, bump=0.3, bump_scale=26)
    x = 0.20 * k
    mark(17, beam((x, y - 0.12, 0.66), (x + 0.05, y - 0.12, 0.98), 0.05, oak), beam((x - 0.10, y - 0.12, 0.88), (x + 0.42, y - 0.12, 0.95), 0.05, oak), beam((x + 0.04, y - 0.12, 0.74), (x + 0.24, y - 0.12, 0.92), 0.034, oak))
    mark(17, tube([(x + 0.37, y - 0.12, 0.94), (x + 0.37, y - 0.12, 0.52)], 0.011, flat("#e8dcc0", 0.8)))
    mark(17, box((x + 0.37, y - 0.12, 0.44), (0.17, 0.15, 0.15), flat("#c8542f", 0.7, bump=0.3, bump_scale=15), (0, 0, 18), 0.014))


def fair(au, small):
    """The market hall."""
    s, y = stone_(), Y - 0.24
    k = 1.12 if small else 1.0
    mark(14, stones(1.20 * k, 0.11, (0, y, -0.58), stone_("#a8977a"), small, 0.48))
    mark(13, box((0, y + 0.10, -0.26), (1.02 * k, 0.16, 0.44), dark_(), bev=0.0))
    n = 5 if not small else 4
    for i in range(n):
        x = (i / (n - 1) - 0.5) * 0.98 * k
        mark(16, lathe([(0.055, 0), (0.055, 0.03), (0.040, 0.05), (0.036, 0.34), (0.056, 0.38), (0.060, 0.42)], s, (x, y - 0.16, -0.47), 24, sx=k, sy=k))
        if i < n - 1:
            mark(15, box((x + 0.49 * k / (n - 1), y - 0.02, -0.38), (0.15 * k, 0.12, 0.12), flat("#ffb84a", 0.5, glow=0.7), bev=0.02))
    mark(16, box((0, y - 0.06, -0.035), (1.08 * k, 0.40, 0.05), au, bev=0.012))
    a, b, r, low, top = 0.68 * k, 0.40, 0.42 * k, -0.03, 0.50
    m = 9 if not small else 5
    for i in range(m):
        u0, u1 = i / m * 2 - 1, (i + 1) / m * 2 - 1
        p = [Vector((u0 * a, y - b, low)), Vector((u1 * a, y - b, low)), Vector((u1 * r, y, top)), Vector((u0 * r, y, top))]
        mat = flat("#6f4320" if i % 2 == 0 else "#f6ecd2", 0.7, sheen=0.2, bump=0.15, bump_scale=14)
        mark(17 if i % 2 else 18, pieces("stripe", [[*p, *(q + Vector((0, 0.03, -0.03)) for q in p)]], mat, 0.004))
        w = (u1 - u0) * a / 2
        c = [(-w, 0)] + [(w * math.cos(t), -0.075 * k - 0.06 * math.sin(t)) for t in np.linspace(math.pi, 2 * math.pi, 10)] + [(w, 0)]
        tongue = mesh("tongue", [((u0 + u1) / 2 * a + px, y - b - 0.004, low + 0.012 + (pz if 0 < j < len(c) - 1 else 0)) for j, (px, pz) in enumerate(c)], [tuple(range(len(c)))], mat)
        mod(tongue, "SOLIDIFY", thickness=0.022)
        mark(17 if i % 2 else 18, tongue)
    mark(19, beam((-r - 0.05, y, top + 0.01), (r + 0.05, y, top + 0.01), 0.065, au))
    for x in (-r - 0.05, r + 0.05):
        mark(19, ball((x, y, top + 0.07), 0.062, au, 20))
    mark(18, lathe([(0.105 * k, 0), (0.105 * k, 0.13)], flat("#ffc25a", 0.5, glow=0.7), (0, y, top + 0.02), 8))
    mark(19, lathe([(0.15 * k, 0), (0.14 * k, 0.04), (0.06 * k, 0.15), (0.02, 0.27), (0.001, 0.33)], au, (0, y, top + 0.14), 32))


def flames(at_, size):
    for colour, dx, w, h, dy in (("#f0641e", 0.0, 0.13, 0.50, 0.0), ("#f0641e", -0.115, 0.085, 0.33, -0.03), ("#f0641e", 0.115, 0.08, 0.27, -0.03), ("#ff9a34", 0.01, 0.10, 0.32, -0.10), ("#ffc850", -0.02, 0.07, 0.19, -0.17)):
        prof = [(w * 1.25 * math.sin(math.pi * t ** 0.5) * (1 - t) ** 0.35 + 0.002, h * t) for t in np.linspace(0, 1, 12)]
        mark(20, lathe([(p * size, q * size) for p, q in prof], flat(colour, 0.6, glow=1.1), (at_[0] + dx * size, at_[1] + dy, at_[2]), 24))


def watch(au, small):
    """The citadel and its beacon."""
    y = Y - 0.28
    k = 1.14 if small else 1.0
    grey, pale = stone_("#b3a78f"), stone_("#d3c6a6")
    mark(15, lathe([(0.52 * k, 0), (0.45 * k, 0.08), (0.40 * k, 0.60), (0.54 * k, 0.76), (0.54 * k, 0.94), (0.44 * k, 0.94), (0.44 * k, 0.86), (0.001, 0.86)], grey, (0, y + 0.12, -0.68), 72, sy=0.55))
    if not small:
        items = []
        for row in range(6):  # courses that catch the light
            for i in range(20):
                a = 2 * math.pi * (i + 0.5 * (row % 2)) / 20
                if math.sin(a) > 0.2:
                    continue
                r, z = 0.443 - 0.007 * row, -0.565 + 0.088 * row
                items.append(((r * math.cos(a), y + 0.12 + r * 0.55 * math.sin(a), z), (0.060, 0.022, 0.038), Matrix.Rotation(math.atan2(0.55 * math.cos(a), -math.sin(a)), 3, "Z")))
        mark(16, pieces("courses", items, grey, 0.010))
    n = 12 if not small else 9
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        mark(17, box((0.49 * k * math.cos(a), y + 0.12 + 0.27 * k * math.sin(a), 0.33), (0.15 * k, 0.09, 0.17), pale, (0, 0, math.degrees(math.atan2(0.55 * math.cos(a), -math.sin(a)))), 0.014))
    mark(18, lathe([(0.545 * k, 0), (0.575 * k, 0.025), (0.545 * k, 0.05)], au, (0, y + 0.12, 0.10), 72, sy=0.56))
    front = y + 0.12 - 0.44 * k * 0.55
    mark(16, gate(0, -0.66, 0.15 * k, 0.17, front - 0.03, pale), gate(0, -0.66, 0.105 * k, 0.165, front - 0.045, dark_()))
    for x in (-0.22, 0.22):
        mark(16, box((x * k, front + 0.035, -0.20), (0.05 * k, 0.03, 0.17), dark_(), bev=0.006))
    mark(19, lathe([(0.06, 0), (0.05, 0.16), (0.20 * k, 0.28), (0.22 * k, 0.35), (0.001, 0.34)], au, (0, y + 0.06, 0.18), 40))
    flames((0, y + 0.02, 0.50), 1.0 * k)


def laurel(small):
    """The laurel of who held the walls: a golden wreath around a round shield with a tower."""
    au, steel = gold(), flat("#b9c4d2", 0.24, 1.0, 0.10, 10)
    y = -0.14
    r = 0.57
    mark(14, lathe([(r, 0), (r * 1.06, 0.03), (r, 0.10), (r * 0.86, 0.09)], au, (0, y, 0), 80, rot=(90, 0, 0)))
    mark(15, lathe([(r * 0.90, 0.07), (r * 0.6, 0.15), (0.0005, 0.19)], steel, (0, y, 0), 80, rot=(90, 0, 0)))
    if not small:
        for i in range(12):
            a = 2 * math.pi * i / 12
            mark(14, ball((r * 0.97 * math.cos(a), y - 0.10, r * 0.97 * math.sin(a)), 0.026, au, 14))
    q, f = 1.18, y - 0.20
    t = [((0, f, -0.03 * q), (0.13 * q, 0.035, 0.17 * q), None), ((0, f - 0.01, 0.155 * q), (0.18 * q, 0.045, 0.035 * q), None), ((0, f - 0.01, -0.21 * q), (0.185 * q, 0.045, 0.03 * q), None)]
    t += [((x * q, f - 0.01, 0.225 * q), (0.040 * q, 0.043, 0.045 * q), None) for x in (-0.14, 0.0, 0.14)]
    mark(17, pieces("tower", t, au, 0.012))
    mark(18, gate(0, -0.19 * q, 0.05 * q, 0.09 * q, f - 0.045, dark_()))
    for s in (-1, 1):
        pts = [(s * 0.80 * math.sin(a), -0.10, -0.80 * math.cos(a) + 0.02) for a in np.linspace(0.12, 2.86, 11)]
        mark(16, sprig(pts, 17 if not small else 10, 0.30 if not small else 0.46, au, 0.020 if not small else 0.034))
    blue = flat("#1f4f9c", 0.55, sheen=0.6, bump=0.15, bump_scale=8)
    z, w = -0.82, 0.10 if not small else 0.15
    for s in (-1, 1):
        mark(18, ribbon([(s * 0.02, -0.20, z), (s * 0.18, -0.30, z + 0.05), (s * 0.34, -0.24, z - 0.04), (s * 0.24, -0.18, z - 0.10), (s * 0.02, -0.22, z - 0.01)], w, blue))
        mark(18, ribbon([(s * 0.03, -0.20, z - 0.03), (s * 0.13, -0.24, z - 0.15), (s * 0.27, -0.20, z - 0.21), (s * 0.42, -0.25, z - 0.31)], w, blue))
    mark(19, ball((0, -0.27, z - 0.01), 0.066 if not small else 0.095, au, 24, 0.9))
    frame_it(-0.10, 1.16)


def build(part):
    name, _, small = part.partition("_")
    small = bool(small)
    if name == "laurel":
        laurel(small)
    else:
        au = gold()
        medal(name, au, small)
        {"works": works, "fair": fair, "watch": watch}[name](au, small)
        if not small:
            wreath(au, FIELD[name][1])
        frame_it(0.0, 1.36 if not small else 1.22)
    return {"ratio": 1.0, "back": None, "saturation": 1.15, "bloom": 0.2}
