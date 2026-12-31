"""Feria: five scenes of people who trade and feast."""
from props import *
from works import pole


def stripes(a, b, c, d, n, one, two, sag=0.0, thick=0.012, rows=10):
    """Cloth in stripes between a-b (low edge) and d-c (high edge)."""
    a, b, c, d = map(Vector, (a, b, c, d))
    k = 6
    v, f, m = [], [], []
    for j in range(rows + 1):
        t = j / rows
        for i in range(n * k + 1):
            u = i / (n * k)
            p = a.lerp(b, u).lerp(d.lerp(c, u), t)
            p.z -= sag * math.sin(math.pi * t) + 0.012 * abs(math.sin(math.pi * u * n)) * math.sin(math.pi * t)
            v.append(p)
    w = n * k + 1
    for j in range(rows):
        for i in range(n * k):
            f.append((j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i))
            m.append(i // k % 2)
    o = mesh("awning", v, f, one, True)
    o.data.materials.append(two)
    o.data.polygons.foreach_set("material_index", m)
    mod(o, "SOLIDIFY", thickness=thick, offset=0)
    return o


def valance(a, b, n, one, two, h=0.24):
    """The rounded flaps that hang from the low edge."""
    a, b = Vector(a), Vector(b)
    out = []
    for i in range(n):
        p, q = a.lerp(b, i / n), a.lerp(b, (i + 1) / n)
        s = 0.03 * math.sin(i * 2.1)
        pts = [p, q] + [p.lerp(q, 0.5 + 0.5 * math.cos(t)) + Vector((0, -0.02 - s, -h * (0.55 + 0.45 * math.sin(t)))) for t in np.linspace(0, math.pi, 12)]
        o = mesh("flap", pts, [(1, 0) + tuple(range(len(pts) - 1, 1, -1))], (one, two)[i % 2])
        mod(o, "SOLIDIFY", thickness=0.012, offset=0)
        out.append(o)
    out.append(tube([a + (b - a) * -0.0, b], 0.020, cloth("#e6ac3c")))
    return out


def basket(at, r=0.20, h=0.17, index=11, turn=0):
    """A round basket: stakes and a woven side."""
    m = scan("thatch_roof_angled", 0.25, tint="#a86f34", mix=0.85, bright=1.5)
    objs = []
    rows = 8
    n = 26
    for j in range(rows):
        t = j / (rows - 1)
        q = r * (0.78 + 0.24 * t)
        pts = [((q + 0.011 * (1 if (i + j) % 2 else -1)) * math.cos(2 * math.pi * i / n), (q + 0.011 * (1 if (i + j) % 2 else -1)) * math.sin(2 * math.pi * i / n), 0.012 + h * t) for i in range(n)]
        objs.append(tube(pts, 0.0135, m, closed=True, res=6))
    ring = [(r * 1.03 * math.cos(t), r * 1.03 * math.sin(t), h + 0.02) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
    objs.append(tube(ring, 0.017, m, closed=True))
    objs.append(lathe([(0.0005, 0.005), (r * 0.8, 0.005), (r * 0.98, h * 0.9)], flat("#2c1a0e", 0.9), seg=24))
    g = group(objs, at, (0, 0, turn))
    mark(index, g)
    return g


def fruit(at, r, n, colour, size=0.045, index=12, squash=0.92, h=0.10):
    """A heap of apples, or of anything round."""
    x, y, z = at
    objs = []
    for k in range(n):
        a, q = k * 2.399, r * math.sqrt((k + 0.5) / n)
        c = colour if isinstance(colour, str) else colour[k % len(colour)]
        m = flat(c, 0.28, bump=0.10, bump_scale=14, coat=0.5, vary=0.0)
        s = size * rng.uniform(0.9, 1.1)
        p = Vector((x + q * math.cos(a), y + q * math.sin(a), z + h * (1 - (q / r) ** 2) + s * 0.6))
        o = lathe([(0.0005, -0.88), (0.35, -0.95), (0.75, -0.72), (1.0, -0.05), (0.92, 0.5), (0.55, 0.88), (0.20, 0.90), (0.0005, 0.70)], m, p, 18, sub=1)
        o.scale = (s, s, s * squash)
        o.rotation_euler = (rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), 0)
        objs.append(o)
    mark(index, objs)
    return objs


def bunting(p, q, n, colours, sag=0.35, size=0.22, index=9):
    """Little flags on a cord."""
    p, q = Vector(p), Vector(q)
    line = [p.lerp(q, t) - Vector((0, 0, sag * math.sin(math.pi * t))) for t in np.linspace(0, 1, n * 2 + 1)]
    objs = [tube(line, 0.010, flat("#d8c8a0", 0.9))]
    for i in range(n):
        a, b = line[2 * i], line[2 * i + 1] if n > 40 else line[2 * i + 1].lerp(line[2 * i + 2], 0.6)
        c = (a + b) / 2 - Vector((rng.uniform(-0.02, 0.02), rng.uniform(-0.05, 0.05), size))
        o = mesh("pennant", [a, b, c], [(0, 1, 2)], cloth(colours[i % len(colours)]))
        mod(o, "SOLIDIFY", thickness=0.006, offset=0)
        objs.append(o)
    mark(index, objs)
    return objs


# ---- Dia de mercado ----
def market_day():
    """A stall under a striped awning, full to the edge. Who sells there holds out an apple."""
    red, cream = cloth("#a81a18"), cloth("#e8d6ac")
    ok = oak(1.0)
    _, a = folk("m-seller", dict(at=(0.30, 0.95, 0.0), turn=-12, coat="#2f6a4a", length=0.5, sleeves=1.35, carved=0.7, apron="#d8c49a", hat="felt", hat_colour="#c98a24", undersleeve="#efe2c4",
        pose={"chest": (6, 0, 0), "neck": (6, 0, 0), "head": (8, 6, 0)}, reach={"R": ((-0.36, -0.52, 1.20), (-0.9, 0.0, 0.9)), "L": ((0.34, -0.36, 1.02), (0.9, 0.1, 0.9))},
        hand={"R": dict(index=(20, 28, 18), middle=(22, 30, 18), ring=(24, 32, 18), little=(26, 34, 18), thumb=(10, 12, 10)), "L": FLAT}, palm={"R": ((-0.2, -0.95, 0.12), (0.1, 0.12, 1)), "L": ((0.2, -0.9, -0.15), (0, 0, -1))}), 11)
    fruit((a["palm.R"].x, a["palm.R"].y - 0.01, a["palm.R"].z + 0.020), 0.001, 1, "#c8281c", 0.050, 13, h=0)
    # the counter, with a cloth in front
    w, z = 1.24, 0.86
    mark(8, pieces("counter", [((0.0, -0.02 + k * 0.17, z - 0.025), (w, 0.082, 0.025), None) for k in range(5)], ok, 0.008, 0.002))
    boards = scan("rough_wood", 0.9, tint="#6e4422", mix=0.7, bright=0.85, vary=0.22)
    mark(9, pieces("front", [((-w + (i + 0.5) * 2 * w / 13, -0.06, 0.42), (w / 13 - 0.006, 0.016, 0.42), None) for i in range(13)], boards, 0.006, 0.003))
    mark(10, valance((-w, -0.125, z + 0.004), (w, -0.125, z + 0.004), 9, cloth("#1f5a4a"), cloth("#d8a43a"), 0.20))
    # sacks of grain, jars and a small barrel stand before it
    linen = flat("#c8ac7c", 0.95, bump=0.7, bump_scale=26)
    for x, y, r_, what in ((-0.20, -0.50, 0.19, "#e0b04a"), (0.16, -0.62, 0.17, "#8a4a26")):
        o = lathe([(0.0005, 0), (r_ * 0.8, 0), (r_ * 1.05, r_ * 0.5), (r_, r_ * 1.35), (r_ * 0.80, r_ * 1.75), (r_ * 0.98, r_ * 1.95), (r_ * 1.10, r_ * 1.90), (r_ * 1.08, r_ * 1.75), (r_ * 0.90, r_ * 1.70)], linen, (x, y, 0), 40, sub=1)
        rough_up(o, 0.035, 8, 1)
        mark(13, o)
        grain = [((x + q * math.cos(t), y + q * math.sin(t), r_ * 1.72 + 0.07 * (1 - (q / r_) ** 2) + rng.uniform(0, 0.012)), (0.011, 0.007, 0.007), Euler((rng.random(), rng.random(), rng.random() * 3)).to_matrix()) for q, t in ((r_ * 0.85 * math.sqrt(rng.random()), rng.uniform(0, 6.28)) for _ in range(420))]
        mark(15, pieces("grain", grain, flat(what, 0.6, vary=0.3), 0.002))
    glazed_ = [flat(c, 0.2, bump=0.15, bump_scale=9, coat=0.8) for c in ("#2a6f8a", "#a8582a", "#d8c49a")]
    for x, y, q, k in ((0.98, -0.42, 0.105, 0), (1.14, -0.60, 0.085, 1), (0.93, -0.70, 0.075, 2)):
        mark(14, lathe([(0.0005, 0), (q * 0.7, 0), (q * 1.05, q * 1.1), (q, q * 2.1), (q * 0.55, q * 2.8), (q * 0.55, q * 3.1), (q * 0.72, q * 3.3), (q * 0.6, q * 3.25), (0.0005, q * 2.9)], glazed_[k], (x, y, 0), 36, sub=1))
    # crates that tilt to the buyer
    k = 0
    for x, colours, r in ((-0.78, ("#c8281c", "#d8401e", "#b81e1c"), 0), (-0.22, ("#e8b428", "#e0a020"), 1)):
        fr = pieces("crate", [((x, -0.10, z + 0.075), (0.26, 0.012, 0.075), None), ((x, 0.36, z + 0.20), (0.26, 0.012, 0.075), None)] + [((x + s * 0.255, 0.13, z + 0.135), (0.012, 0.235, 0.070), Matrix.Rotation(0.26, 3, "X")) for s in (-1, 1)], oak(1.25), 0.004)
        mark(10, fr)
        objs = []
        for i in range(6):
            for j in range(5):
                q = Vector((x - 0.205 + i * 0.082 + rng.uniform(-0.008, 0.008), -0.05 + j * 0.090, z + 0.105 + j * 0.026 + rng.uniform(0, 0.012)))
                objs += fruit(q, 0.001, 1, colours[(i + j) % len(colours)], 0.046, 12 + r, h=0)
        k += 1
    cheese((0.42, 0.10, z), 0.17, 62, 14)
    cheese((0.45, 0.12, z + 0.105), 0.14, 20, 15, cut=False)
    for i, (x, y, zz, t) in enumerate(((0.86, 0.02, 0, 74), (0.84, 0.16, 0, 84), (0.90, 0.10, 0.10, 65))):
        loaf((x, y, z + zz), 0.33, t, 16)
    # the awning on four posts
    for s in (-1, 1):
        mark(9, beam((s * 1.18, -0.06, 0), (s * 1.18, -0.06, 1.98), 0.075, ok), beam((s * 1.18, 1.35, 0), (s * 1.18, 1.35, 2.62), 0.075, ok))
    mark(14, stripes((-1.38, -0.62, 1.90), (1.38, -0.62, 1.90), (1.38, 1.40, 2.74), (-1.38, 1.40, 2.74), 11, red, cream, 0.05), valance((-1.38, -0.63, 1.905), (1.38, -0.63, 1.905), 11, red, cream))
    # strings of onions and sausages in the shade of it
    mark(9, tube([(-1.18, -0.05, 1.80), (1.18, -0.05, 1.80)], 0.018, ok))
    for x in (0.72, 0.92):
        pts = [(x, -0.06, 1.80 - 0.065 * i) for i in range(6)]
        mark(13, [ball((px + 0.030 * math.cos(i * 2.4), py + 0.030 * math.sin(i * 2.4), pz - 0.02), 0.042, flat("#d89a4a", 0.35, coat=0.4, bump=0.2), 14) for i, (px, py, pz) in enumerate(pts)], tube([(x, -0.06, 1.8), (x, -0.06, 1.42)], 0.008, flat("#c8a868", 0.9)))
    for x in (-0.86, -0.70):
        for i in range(3):
            mark(13, tube(smooth_path([(x - 0.045, -0.06, 1.79 - i * 0.15), (x - 0.05, -0.08, 1.70 - i * 0.15), (x, -0.09, 1.645 - i * 0.15), (x + 0.05, -0.08, 1.70 - i * 0.15), (x + 0.045, -0.06, 1.79 - i * 0.15)], 5), 0.020, flat("#8c3420", 0.4, bump=0.4, coat=0.3), res=8))
    # baskets before it
    basket((-0.82, -0.60, 0.0), 0.27, 0.24, 13)
    fruit((-0.82, -0.60, 0.17), 0.22, 26, ("#6f9a30", "#88a838"), 0.062, 15, h=0.14)
    basket((0.58, -0.56, 0.0), 0.22, 0.20, 13)
    fruit((0.58, -0.56, 0.14), 0.18, 20, ("#7a3a6a", "#6a2c5c"), 0.060, 15, h=0.13)
    # the square
    mark(4, cobbles((-3.6, 3.8, -1.5, 10), 0.13, stone(1.4, 0.82, tint="#8d8a80", mix=0.6)))
    mark(3, ground((40, 40), scan("brown_mud_03", 2.0, bright=0.8), (0, 15, -0.08), 0.02, 1.0, 5))
    for i, (x, y, h, c, t) in enumerate(((-4.4, 9, 4.0, "#d0a860", 10), (-0.9, 10.5, 4.6, "#b5583a", 0), (2.6, 10.3, 4.1, "#e2cc9a", -4), (6.0, 9.4, 4.4, "#c98f4a", -10))):
        house((x, y, 0), 3.3, h, c, t, 5, deep=2)
    # another stall, and bunting over the square
    mark(6, stripes((1.9, 4.4, 1.9), (4.4, 4.4, 1.9), (4.4, 5.6, 2.6), (1.9, 5.6, 2.6), 8, cloth("#2a5f94"), cream), box((3.1, 5.0, 0.45), (2.3, 0.9, 0.9), oak(0.8)))
    bunting((-3.4, 7.0, 4.9), (4.4, 7.6, 5.2), 15, ("#c8281c", "#e8b428", "#2a5f94", "#f3e6c6"), 0.8, 0.42, 7)
    sky("belfast_sunset_puresky", 0.28, 60)
    light("SUN", (0, 0, 9), (7.0, 2.6, 5.0), 3.0, (1.0, 0.74, 0.42), size=1.0)
    only(light("AREA", (-2.6, -1.9, 1.9), (0, 0.1, 0.9), 78, (1.0, 0.78, 0.48), 0.5), seen(8))
    only(light("AREA", (2.4, 2.4, 3.2), (0, 0.3, 1.3), 60, (0.56, 0.68, 1.0), 0.9), seen(8))
    camera((-1.55, -4.3, 1.72), (-0.02, 0.2, 1.13), 52)
    return {"back": {"at": (0.4, 0.15), "reach": 0.9, "light": "#ffe8b8", "dark": "#5a9cc4"}, "mist": {"from": 12, "to": 45, "curve": 1.0, "most": 0.45}, "canvas": "#5a3a20", "darks": "#1c1c2c", "saturation": 1.18, "exposure": 0.80, "contrast": 0.50,
            "brush": {3: 0.9, 4: 0.7, 5: 0.65, 6: 0.65, 7: 0.5, 8: 0.45, 9: 0.45}}


# ---- Portazgo ----
def toll():
    """The bar is down. The toll-keeper holds out an open hand, and the chest beside them is open too."""
    _, a = folk("m-toll", dict(at=(-0.02, 0.42, 0.0), turn=-6, coat="#a01c22", length=0.52, sleeves=1.30, carved=0.9, hat="kettle", undersleeve="#7c8088", beard="#5a3a22", beard_down=1.4, cape="#4a1418", cape_long=1.1, boots=0.5,
        pose={"chest": (4, 0, 0), "neck": (4, 0, 0), "head": (6, -4, 0), "collar.R": (0, 0, 4)}, step={"L": ((0.17, -0.04, 0.085), (0.3, -1.4, 0.5)), "R": ((-0.16, 0.05, 0.085), (-0.3, -1.4, 0.5))},
        reach={"R": ((-0.33, -0.52, 1.27), (-0.8, 0.0, 0.85)), "L": ((0.40, -0.20, 1.18), (0.9, 0.3, 0.85))},
        hand={"R": dict(index=(8, 14, 10), middle=(9, 15, 10), ring=(12, 17, 10), little=(15, 20, 12), thumb=(-4, 4, 4)), "L": GRIP},
        palm={"R": ((-0.10, -0.98, 0.10), (0.05, 0.10, 1)), "L": ((0.15, -0.85, 0.45), (-1, 0, 0.1))}))
    p = a["palm.R"]
    mark(15, big_coins([(p.x + dx, p.y + dy, p.z + dz + 0.016, Euler(t).to_matrix()) for dx, dy, dz, t in
                        ((0, 0, 0, (0.15, 0.1, 0)), (0.034, 0.010, 0.008, (-0.1, 0.25, 0)), (-0.030, 0.014, 0.007, (0.2, -0.25, 0)), (0.004, -0.034, 0.010, (0.3, 0.1, 0)), (0.006, 0.006, 0.018, (0.35, -0.2, 0)), (-0.012, -0.012, 0.028, (0.5, 0.2, 0)))], 1.55))
    halberd((a["grip.L"].x + 0.02, a["grip.L"].y, 0.0), (a["grip.L"].x - 0.01, a["grip.L"].y + 0.02, 2.05), (-0.3, -1, 0), 14)
    # the striped bar across the way, before the knees, on a forked post, with a stone as weight
    red, white = flat("#b3201c", 0.6, bump=0.3, bump_scale=12), flat("#efe6d0", 0.6, bump=0.3, bump_scale=12)
    x0, x1, n = -1.60, 1.30, 11
    b0, b1 = Vector((x0, -0.32, 0.80)), Vector((x1, -0.30, 0.88))
    for i in range(n):
        mark(13, tube([b0.lerp(b1, i / n), b0.lerp(b1, (i + 1) / n)], 0.055, (red, white)[i % 2], res=12))
    # the chest at the left, open, with coins to the brim
    chest((-0.62, -0.62, 0.0), 18)
    # a gate of the city behind, its lamp is lit
    CHUNK[0] = 1.25
    st, dressed = stone(1.8, 0.72), stone(1.5, 0.95)
    hole = inside_arch(1.15, 1.9, 0.0, 0.30)
    w = wall(9, 5.4, st, 0.28, 0.48, 0.5, hole=lambda x, z, u, v: hole(x - 0.30, z, u, v))
    w.location = (0, 3.0, 0)
    ar = voussoirs(1.15, 1.9, dressed, 0.0, 0.34, 0.8, y=-0.12, n=15)
    ar.location = (0.30, 3.0, 0)
    CHUNK[0] = 1.0
    mark(4, w)
    mark(5, ar)
    lantern((-1.18, 2.60, 2.25), 1.7, 8, 7)
    mark(7, tube([(-1.18, 2.95, 2.86), (-1.18, 2.60, 2.88), (-1.18, 2.60, 2.80)], 0.025, iron()))
    mark(4, cobbles((-3.2, 3.4, -1.6, 12), 0.14, stone(1.4, 0.62, tint="#8d8a80", mix=0.6)))
    house((-1.7, 13, 0), 3.2, 3.6, "#d0a860", 6, 3, 0.8)
    house((2.0, 14, 0), 3.2, 4.0, "#c98f4a", -4, 3, 0.8)
    sky(colour=(0.20, 0.20, 0.32), strength=0.8)
    light("AREA", (0.6, 9, 6), (0.3, 6, 0.5), 500, (1.0, 0.72, 0.42), 2.5)
    hero = seen(10)
    only(light("AREA", (-1.8, -2.3, 2.5), (-0.1, 0.2, 1.1), 82, (1.0, 0.80, 0.52), 0.55), hero)
    only(light("AREA", (1.7, 2.3, 2.8), (0, 0.4, 1.4), 110, (0.60, 0.70, 1.0), 0.9), hero)
    light("AREA", (0.4, -3.4, 0.8), (0, 0.4, 1.0), 8, (1.0, 0.8, 0.6), 1.0)
    light("AREA", (-3, -1.5, 5), (0, 3, 1.5), 70, (0.62, 0.68, 1.0), 1.6)
    camera((-0.16, -3.05, 1.60), (-0.05, 0.2, 1.10), 44)
    return {"back": {"at": (0.55, 0.4), "reach": 0.8, "light": "#f0b468", "dark": "#40486e"}, "mist": {"from": 9, "to": 30, "curve": 0.9, "most": 0.55}, "canvas": "#3a2420", "darks": "#181a30", "bloom": 0.35, "saturation": 1.15,
            "brush": {3: 0.85, 4: 0.75, 5: 0.6, 7: 0.5, 8: 0.35, 9: 0.2}}


def chest(at, turn, index=11):
    """An open chest of oak and iron, 0.62 wide, heaped with coins."""
    ok, ir = oak(0.95), flat("#5a534c", 0.36, 0.9, 0.25, 16)
    w, d, h = 0.31, 0.20, 0.27
    objs = [pieces("box", [((0, s * d, 0.03 + (k + 0.5) * h / 3), (w, 0.018, h / 6.2), None) for k in range(3) for s in (-1, 1)] + [((s * w, 0, 0.03 + (k + 0.5) * h / 3), (0.018, d, h / 6.2), None) for k in range(3) for s in (-1, 1)] + [((0, 0, 0.03), (w, d, 0.02), None)], ok, 0.005)]
    objs.append(pieces("bands", [((x, -d - 0.021, 0.03 + h / 2), (0.022, 0.006, h / 2 + 0.01), None) for x in (-0.23, 0.23)] + [((0, -d - 0.021, h + 0.02), (w + 0.024, 0.007, 0.018), None)] + [((s * (w + 0.021), 0, h + 0.02), (0.007, d + 0.02, 0.018), None) for s in (-1, 1)] + [((0, -d - 0.028, h - 0.04), (0.045, 0.008, 0.055), None)], ir, 0.004))
    objs += [ball((x, -d - 0.029, z), 0.010, ir, 10) for x in (-0.23, 0.23) for z in (0.07, 0.16, 0.25)]
    # the lid stands open at the back
    seg = 9
    lid = []
    for k in range(seg):
        t0, t1 = math.pi * k / seg, math.pi * (k + 1) / seg
        q = [Vector((x, d - 0.02 + (0.06 + 0.10 * math.sin(t)) * 1.0 + (rr - 0.2) * math.sin(t) * 0.3, h + 0.03 + 0.20 - rr * math.cos(t))) for x, rr, t in ((-w, 0.20, t0), (w, 0.20, t0), (w, 0.20, t1), (-w, 0.20, t1), (-w, 0.175, t0), (w, 0.175, t0), (w, 0.175, t1), (-w, 0.175, t1))]
        lid.append(q)
    objs.append(pieces("lid", lid, ok, 0.004))
    g = group(objs, at, (0, 0, turn))
    mark(index, g)
    pile = []
    m = Matrix.Rotation(math.radians(turn), 3, "Z")
    for _ in range(420):
        u, v = rng.uniform(-1, 1), rng.uniform(-1, 1)
        p = Vector((u * (w - 0.03), v * (d - 0.03), h - 0.02 + 0.13 * (1 - u * u) * (1 - v * v) * rng.uniform(0.5, 1) + rng.uniform(0, 0.015)))
        q = m @ p + Vector(at)
        pile.append((q.x, q.y, q.z, Euler((rng.gauss(0, 0.45), rng.gauss(0, 0.45), 0)).to_matrix()))
    mark(index + 1, big_coins(pile))
    return g


# ---- Trueque forzoso ----
def forced_barter():
    """Over a counter one takes the wheat out of the arms of the other, and pushes bricks across for it."""
    _, a = folk("m-taker", dict(at=(-0.64, 0.10, -0.14), turn=66, coat="#a01c22", length=0.45, sleeves=1.45, carved=0.9, hat="felt", hat_colour="#3a2a20", beard="#4a2c18", undersleeve="#e6d6b0", hat_size=1.05,
        pose={"hips": (4, 0, 0), "belly": (8, 0, 0), "chest": (12, 0, 0), "neck": (2, 0, 0), "head": (2, 0, 0)},
        reach={"R": ((-0.10, -0.72, 1.36), (-0.9, 0.0, 0.95)), "L": ((0.20, -0.52, 1.08), (0.9, 0.1, 0.95))}, hand={"R": GRIP, "L": FLAT},
        palm={"R": ((0.15, -0.95, 0.10), (0.75, 0.15, -0.3)), "L": ((0.0, -0.8, 0.5), (0.0, -0.8, -0.6))}))
    _, b = folk("m-giver", dict(at=(0.60, 0.18, -0.14), turn=-58, coat="#2a5f7a", length=0.45, sleeves=1.45, carved=0.9, hood="#c98a24", open=54, undersleeve="#d8c8a0",
        pose={"hips": (-4, 0, 0), "belly": (-6, 0, 0), "chest": (-6, 0, 0), "neck": (4, 0, 0), "head": (6, 0, 0)},
        reach={"R": ((-0.16, -0.40, 1.24), (-0.9, 0.1, 0.9)), "L": ((0.10, -0.48, 1.06), (0.9, 0.1, 0.9))}, hand={"R": GRIP, "L": GRIP},
        palm={"R": ((0.35, -0.80, 0.25), (0.9, 0.2, -0.1)), "L": ((-0.55, -0.75, 0.05), (-0.2, 0.2, 0.95))}))
    mid = (a["grip.R"] * 0.5 + b["grip.R"] * 0.5)
    sheaf((mid.x, mid.y - 0.03, mid.z + 0.02), 0.80, (0.34, -0.10, 0.94), 14, 170, 0.95)
    z = 0.80
    ok = scan("wood_table_worn", 1.1, bright=0.95)
    mark(9, pieces("counter", [((0, -0.44 + k * 0.17, z - 0.03), (1.6, 0.082, 0.03), None) for k in range(5)], ok, 0.008, 0.002))
    mark(8, box((0, 0.02, 0.38), (2.8, 0.62, 0.76), oak(0.7), bev=0.01))
    bricks((-0.02, -0.17, z), 4, 3, 0.125, 6, 13)
    bricks((-0.46, -0.32, z), 1, 1, 0.125, -20, 13)
    mark(12, big_coins([(0.43, -0.34, z + 0.005 + 0.0100 * k, None) for k in range(5)] + [(0.50, -0.30, z + 0.005 + 0.0100 * k, None) for k in range(3)] + [(0.36, -0.39, z + 0.005, None), (0.52, -0.40, z + 0.005, None)], 1.6))
    # a room with shelves and a window at the back
    dark, pl = scan("dark_wood", 1.2, bright=0.8), scan("plastered_wall_04", 2.2, tint="#a87c50", mix=0.8, bright=0.75)
    mark(3, box((0, 2.2, 1.3), (6, 0.1, 4), pl))
    mark(4, pieces("frame", [((x, 2.12, 1.3), (0.07, 0.06, 2.0), None) for x in (-1.25, 0.0, 1.25)] + [((0, 2.12, q), (3, 0.06, 0.07), None) for q in (0.9, 2.45)], dark, 0.01))
    mark(6, window((0.62, 2.08, 1.25), 0.88, 0.98, oak(0.6), 1.5, mullions=(3, 3)))
    for k, zz in enumerate((1.18, 1.62, 2.06)):
        mark(5, box((-0.64, 1.95, zz), (1.05, 0.30, 0.04), dark))
        for i in range(5):
            c = ("#b5532c", "#d8c49a", "#5a7a8a", "#c98a24")[(i + k) % 4]
            q = rng.uniform(0.055, 0.08)
            mark(6, lathe([(0.0005, 0), (q * 0.7, 0), (q, q * 0.9), (q * 0.9, q * 1.9), (q * 0.55, q * 2.4), (q * 0.65, q * 2.7), (0.0005, q * 2.6)], flat(c, 0.4, bump=0.2, coat=0.3), (-1.04 + i * 0.20, 1.93, zz + 0.02), 20))
    sky(colour=(0.14, 0.12, 0.14), strength=0.45)
    hero = seen(8)
    only(light("AREA", (-1.0, -2.1, 2.4), (0, 0, 1.15), 70, (1.0, 0.80, 0.52), 0.5), hero)
    only(light("AREA", (1.3, 1.5, 2.4), (0, 0.1, 1.3), 52, (0.58, 0.68, 1.0), 0.7), hero)
    only(light("AREA", (-1.4, 1.4, 2.2), (-0.4, 0.1, 1.3), 24, (1.0, 0.66, 0.36), 0.6), hero)
    light("AREA", (0.3, -2.8, 0.9), (0, 0, 1.1), 5, (1.0, 0.8, 0.6), 1.0)
    light("POINT", (0.62, 1.4, 1.8), power=18, colour=(1, 0.62, 0.30), size=0.3)
    camera((-0.02, -3.6, 1.60), (-0.02, 0.05, 1.27), 55)
    return {"back": {"at": (0.6, 0.3), "reach": 0.8, "light": "#6a4428", "dark": "#181010"}, "canvas": "#3a2414", "darks": "#1a1420", "bloom": 0.35, "saturation": 1.15,
            "brush": {3: 0.9, 4: 0.8, 5: 0.7, 6: 0.5, 8: 0.6, 9: 0.55}}


# ---- Fiesta mayor ----
def town_feast():
    """A maypole in the square at dusk, ribbons, dancers, lamps, and a table that bends under the feast."""
    cols = ("#c8281c", "#f0c030", "#2a7a9a", "#f3e6c6", "#c8281c", "#3f8a4a", "#e8862a", "#f3e6c6")
    px, py, top = -0.12, 1.10, 3.35
    white, red = flat("#f3ead2", 0.6, bump=0.2), flat("#b8241e", 0.6, bump=0.2)
    mark(12, tube([(px, py, 0), (px, py, top)], 0.050, white, res=12), tube([(px + 0.054 * math.cos(t), py + 0.054 * math.sin(t), t / (2 * math.pi) * 0.36) for t in np.linspace(0, 2 * math.pi * top / 0.36, 260)], 0.021, red, res=6))
    # a wreath with flowers at the top
    leafm = flat("#4c7a2c", 0.8, vary=0.25)
    ring = [(px + 0.36 * math.cos(t), py + 0.36 * math.sin(t), top - 0.18) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
    mark(13, tube(ring, 0.055, leafm, closed=True, res=8), tufts([Vector(p) for p in ring + ring[:1]], 0.075, leafm, 900))
    mark(14, [lathe([(0.0005, 0.0), (0.045, 0.012), (0.055, 0.03), (0.0005, 0.02)], flat(cols[k % 8], 0.6), (px + 0.41 * math.cos(t), py + 0.41 * math.sin(t), top - 0.17 + 0.03 * math.sin(k * 3)), 10, rot=(70, 0, math.degrees(t) + 90)) for k, t in enumerate(np.linspace(0, 2 * math.pi, 18, endpoint=False))])
    mark(14, ball((px, py, top + 0.10), 0.095, gold(), 24), lathe([(0.0005, 0.0), (0.05, 0), (0.0005, 0.30)], gold(), (px, py, top + 0.18), 12))
    # the dancers hold the ends
    ends = []
    wish = [("m-dancer-a", (-0.86, 0.42), 118, "#c8541e", dict(hood=None, hat="cap", hat_colour="#2a5f7a"), "#f0c030"), ("m-dancer-b", (0.74, 0.62), -96, "#2f7a5a", dict(hat="felt", hat_colour="#a01c22"), "#5b4a34"),
            ("m-dancer-c", (0.30, 2.35), 200, "#b03a5a", dict(hood="#e0a030"), "#4a3a5a"), ("m-dancer-d", (-0.98, 2.15), 160, "#2a5f94", dict(hat="straw", hat_colour="#a01c22"), "#5b4a34")]
    for k, (name, (x, y), t, coat, head, hose) in enumerate(wish):
        s = 1 if k % 2 else -1
        w = dict(at=(x, y, 0.05 if k < 2 else 0.02), turn=t, coat=coat, hose=hose, length=0.44, flare=0.22, fold=0.10, sleeves=1.35, carved=0.8, pose={"hips": (3, 0, 4 * s), "belly": (-4, 0, -4 * s), "chest": (-6, 0, -4 * s), "neck": (-2, 0, 0), "head": (-6, 0, 0)},
                 step={"L": ((0.16, -0.44, 0.24), (0.2, -1.6, 0.7)), "R": ((-0.12, 0.10, 0.10), (-0.14, -1.4, 0.5))},
                 reach={"R": ((-0.24, -0.34, 1.76), (-0.9, 0.0, 1.5)), "L": ((0.46, 0.06, 1.18), (0.8, 0.5, 0.9))}, hand={"R": GRIP}, palm={"R": ((0.0, -0.2, 1), (0.9, 0, 0))})
        w |= {q: v for q, v in head.items() if v}
        _, g = folk(name, w, 15 + k if k < 2 else 8)
        ends.append(g["grip.R"])
    m = len(ends)
    for k in range(9):  # ribbons
        t = 2 * math.pi * k / 9 + 0.2
        a = Vector((px + 0.30 * math.cos(t), py + 0.30 * math.sin(t), top - 0.22))
        if k < m:
            b = ends[k]
            a = Vector((px, py, top - 0.22)) + (Vector((b.x - px, b.y - py, 0)).normalized() * 0.33)
        else:
            t = (0.5, 1.0, 1.5, 2.0, 2.6)[k - m]
            b = Vector((px + 1.45 * math.cos(t), py + 1.45 * math.sin(t), 0.9 + 0.3 * math.sin(k * 2)))
        ribbon(a, b, cloth(cols[k % 8]), 20 + k)
    # a table in front with the feast
    ok, z = scan("wood_table_worn", 1.1, bright=1.0), 0.56
    mark(9, pieces("table", [((0.10, -1.05 + k * 0.15, z - 0.02), (1.35, 0.072, 0.02), None) for k in range(4)], ok, 0.006, 0.002))
    roast((-0.36, -0.82, z), 13)
    loaf((0.26, -0.98, z), 0.27, 70, 14)
    loaf((0.36, -0.80, z), 0.25, 100, 14)
    cheese((0.66, -0.86, z), 0.135, 50, 16)
    basket((0.02, -0.70, z), 0.13, 0.10, 11)
    fruit((0.02, -0.70, z + 0.07), 0.11, 14, ("#c8281c", "#e8b428", "#6f9a30"), 0.040, 12, h=0.08)
    from goods import foam
    for x, y in ((-0.72, -0.70), (0.10, -1.03)):
        mark(12, lathe([(0.0005, 0), (0.052, 0), (0.055, 0.01), (0.050, 0.08), (0.056, 0.14), (0.0005, 0.12)], scan("oak_wood_planks", 0.5, tint="#b07838", mix=0.5, bright=1.1), (x, y, z), 30))
        foam((x, y, z + 0.13), 0.055, 0.03, 17, 40)
    # the square at dusk
    mark(5, cobbles((-3.6, 3.8, -1.8, 9), 0.13, stone(1.4, 0.66, tint="#8d8a80", mix=0.6)))
    mark(3, ground((40, 40), scan("brown_mud_03", 2.0, bright=0.6), (0, 15, -0.08), 0.02, 1.0, 5))
    for x, y, h, c, t in ((-4.2, 7.6, 3.7, "#b08a5a", 14), (-0.9, 9.4, 4.0, "#a0583a", 0), (2.6, 9.0, 3.6, "#c0a878", -6), (5.8, 8, 4.0, "#a8743a", -14)):
        house((x, y, 0), 3.2, h, c, t, 4, 1.9, 2)
    bunting((-3.2, 5.5, 4.2), (px, py + 0.2, 3.1), 12, ("#c8281c", "#e8b428", "#2a5f94", "#f3e6c6"), 0.5, 0.30, 7)
    bunting((px, py + 0.2, 3.1), (3.4, 5.5, 4.2), 12, ("#c8281c", "#e8b428", "#2a5f94", "#f3e6c6"), 0.5, 0.30, 7)
    for k, x in enumerate((-2.1, -1.3, 0.75, 1.5, 2.2)):
        q = Vector((x, 4.6, 2.75 - 0.3 * abs(math.sin(k * 1.8))))
        mark(9, ball(q, 0.13, flat("#ffb04a", 1, glow=3.2), 18, 1.15))
        light("POINT", q + Vector((0, -0.3, 0)), power=16, colour=(1, 0.60, 0.26), size=0.12)
    sky(colour=(0.14, 0.18, 0.42), strength=0.85)
    hero = seen(9)
    only(light("AREA", (-2.4, -2.4, 3.0), (-0.1, 0.6, 1.4), 170, (1.0, 0.78, 0.48), 0.7), hero)
    only(light("AREA", (2.2, 3.8, 3.8), (-0.1, 1.0, 1.7), 220, (0.54, 0.64, 1.0), 1.1), hero)
    light("AREA", (0.2, -3.6, 1.6), (0, 0, 1.2), 12, (1.0, 0.76, 0.5), 1.0)
    light("AREA", (-5, -4, 8), (0, 5, 1), 260, (0.52, 0.60, 1.0), 3)
    camera((0.0, -5.6, 1.95), (0.0, 0.6, 1.66), 52)
    return {"back": {"at": (0.5, 0.55), "reach": 0.9, "light": "#e88a58", "dark": "#28346e"}, "mist": {"from": 11, "to": 40, "curve": 0.9, "most": 0.4}, "canvas": "#3a2a38", "darks": "#181a3c", "bloom": 0.5, "saturation": 1.2, "exposure": 1.2,
            "brush": {3: 0.9, 4: 0.75, 5: 0.65, 7: 0.45, 8: 0.45, 9: 0.45}}


def ribbon(a, b, mat, index, w=0.045):
    """A band that hangs a little and turns in the air."""
    a, b = Vector(a), Vector(b)
    n = 40
    side = (b - a).cross(Vector((0, 1, 0))).normalized()
    v = []
    for i in range(n + 1):
        t = i / n
        p = a.lerp(b, t) - Vector((0, 0, 0.42 * math.sin(math.pi * t) * (b - a).length / 2.4))
        s = Matrix.Rotation(0.9 * math.sin(t * 7 + index), 3, (b - a).normalized()) @ side * w
        v += [p - s, p + s]
    o = mesh("ribbon", v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)], mat, True)
    mod(o, "SOLIDIFY", thickness=0.005, offset=0)
    mark(index, o)
    return o


def roast(at, index):
    """A great bird on a dish, brown and shining."""
    m, dish = flat("#a8541c", 0.28, bump=0.35, bump_scale=16, coat=0.7, vary=0), flat("#c8ccd2", 0.25, 1.0, 0.05, 14)
    x, y, z = at
    objs = [lathe([(0.0005, 0.004), (0.16, 0.004), (0.24, 0.022), (0.245, 0.030), (0.16, 0.018), (0.0005, 0.018)], dish, at, 48, sx=1.25)]
    body = lathe([(0.0005, -0.17), (0.07, -0.15), (0.115, -0.06), (0.120, 0.03), (0.085, 0.12), (0.035, 0.165), (0.0005, 0.17)], m, (x, y, z + 0.115), 32, sub=1, rot=(0, 86, 12), sy=0.95)
    objs.append(body)
    for s in (-1, 1):
        leg = tube(smooth_path([(x + 0.04, y + s * 0.075 - 0.02, z + 0.12), (x - 0.06, y + s * 0.110 - 0.02, z + 0.15), (x - 0.17, y + s * 0.075 - 0.02, z + 0.175)], 6), 0.044, m, res=10, taper=[1.1 - 0.85 * i / 12 for i in range(13)])
        objs += [leg, ball((x - 0.185, y + s * 0.072 - 0.02, z + 0.180), 0.021, flat("#f0e2c4", 0.5), 12)]
        objs.append(tube(smooth_path([(x + 0.09, y + s * 0.10, z + 0.12), (x + 0.03, y + s * 0.135, z + 0.10), (x + 0.10, y + s * 0.13, z + 0.085)], 6), 0.026, m, res=8))
    green = flat("#5a8a34", 0.7, vary=0.2)
    for k in range(16):
        a = 2 * math.pi * k / 16
        c = Vector((x + 0.25 * math.cos(a), y + 0.18 * math.sin(a), z + 0.030))
        objs.append(ball(c, 0.030, flat(("#d8401e", "#e8b428")[k % 2], 0.3, coat=0.5), 12) if k % 3 == 0 else ball(c, 0.030, green, 8, 0.6))
    mark(index, objs)
    return objs


# ---- Caravana ----
def wheel(r, at, turn, wood, ir, lean=0.0, spokes=10):
    """A cart wheel that stands in the XZ plane."""
    objs = [bevel(lathe([(r * 0.84, -0.04), (r * 0.985, -0.04), (r * 0.985, 0.04), (r * 0.84, 0.04), (r * 0.84, -0.04)], wood, seg=56, rot=(90, 0, 0)), 0.006),
            lathe([(r * 0.985, -0.045), (r * 1.015, -0.043), (r * 1.015, 0.043), (r * 0.985, 0.045)], ir, seg=56, rot=(90, 0, 0)),
            lathe([(0.0005, -0.12), (r * 0.10, -0.12), (r * 0.16, -0.05), (r * 0.17, 0.05), (r * 0.10, 0.10), (0.0005, 0.10)], wood, seg=24, rot=(90, 0, 0)),
            lathe([(r * 0.105, -0.115), (r * 0.125, -0.112), (r * 0.125, -0.085), (r * 0.12, -0.08)], ir, seg=24, rot=(-90, 0, 0))]
    objs.append(pieces("spokes", [((math.cos(a) * r * 0.50, 0, math.sin(a) * r * 0.50), (r * 0.37, 0.020, r * 0.038), Matrix.Rotation(-a, 3, "Y")) for a in np.linspace(0, 2 * math.pi, spokes, endpoint=False) + 0.2], wood, 0.006))
    return group(objs, at, (lean, 0, turn))


def wagon(at, turn, index, canvas="#efe0bc", load=True, detail=True):
    """A covered wagon. It drives towards +Y and we see its back. The tail board is down and shows the goods."""
    ok, ir, cl = scan("rough_wood", 0.8, tint="#9a5a28", mix=0.7, bright=1.05, vary=0.12), iron(), flat(canvas, 0.9, bump=0.5, bump_scale=5, sheen=0.1)
    w, l, z = 0.62, 2.5, 0.80
    objs = [pieces("bed", [((x, l / 2, z), (0.10, l / 2, 0.028), None) for x in np.linspace(-0.52, 0.52, 6)] + [((s * (w + 0.02 * k), l / 2, z + 0.10 + k * 0.155), (0.018, l / 2, 0.072), None) for s in (-1, 1) for k in range(3)] + [((0, 0.02, z - 0.06), (w + 0.05, 0.05, 0.05), None)], ok, 0.006, 0.002)]
    objs.append(pieces("posts", [((s * (w + 0.06), y, z + 0.24), (0.022, 0.032, 0.30), None) for s in (-1, 1) for y in (0.05, 0.85, 1.65, 2.45)], ok, 0.006))
    # hoops and canvas, drawn together at the back like a bag
    R, zc = w + 0.10, z + 0.60
    v, f, n, rows = [], [], 40, 26
    for j in range(rows + 1):
        y = -0.12 + (l + 0.24) * j / rows
        sag = 0.030 * abs(math.sin(math.pi * j / rows * 4)) ** 0.6
        for i in range(n + 1):
            a = math.pi * (i / n)
            q = R * (1 - sag) + 0.012 * math.sin(a * 13 + j * 0.8)
            x, h = -math.cos(a) * q, math.sin(a) ** 0.82 * (q + 0.16)
            v.append((x, y, zc + h - (0.22 if i in (0, n) else 0)))
    f = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(rows) for i in range(n)]
    c = mesh("canvas", v, f, cl, True)
    mod(c, "SOLIDIFY", thickness=0.012, offset=0)
    hoop = [Vector((-math.cos(a) * (R + 0.010), -0.12, zc + math.sin(a) ** 0.82 * (R + 0.17))) for a in np.linspace(0, math.pi, 30)]
    objs += [c, tube(hoop, 0.026, cl), tube([p + Vector((0, 0.06, -0.03)) for p in hoop], 0.020, ok)]
    for s in (-1, 1):
        for y, r in ((0.42, 0.66), (2.05, 0.54)):
            objs.append(wheel(r, (s * (w + 0.20), y, r), 90 if s > 0 else -90, ok, ir))
    objs += [tube([(-w - 0.2, y, r), (w + 0.2, y, r)], 0.045, ok) for y, r in ((0.42, 0.66), (2.05, 0.54))]
    g = group(objs, at, (0, 0, turn))
    mark(index, g)
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    if load:
        inner = made(load_of_goods, z)
        e = group(inner)
        e.matrix_world = m
        lamp = m @ Vector((0.28, -0.28, 1.72))
        lantern(lamp, 1.15, 19, 5)
        mark(18, tube([m @ Vector((0.28, -0.10, 2.10)), lamp + Vector((0, 0, 0.42)), lamp + Vector((0, 0, 0.34))], 0.010, ir))
    return g


def load_of_goods(z):
    """What the terrains give: wheat, wood, wool, bricks, ore."""
    sheaf((-0.33, 0.30, z + 0.44), 0.80, (-0.12, -0.10, 1), 14, 130, 0.9)
    wood = scan("rough_wood", 0.7, tint="#8a5228", mix=0.55, bright=1.05)
    for x, h, r in ((0.22, 0.10, 0.085), (0.40, 0.10, 0.085), (0.31, 0.25, 0.08)):
        pole((x, -0.12, z + h), (x, 1.2, z + h), r, wood, 15)
    wool = flat("#f0e8d4", 0.95, bump=1.0, bump_scale=26, sheen=0.4)
    o = lathe([(0.0005, 0), (0.18, 0.0), (0.24, 0.06), (0.25, 0.19), (0.22, 0.30), (0.12, 0.36), (0.0005, 0.37)], wool, (0.31, 0.34, z + 0.315), 40, sub=1)
    rough_up(o, 0.06, 14, 2)
    mark(16, o, [tube([(0.31 + 0.252 * math.cos(t), 0.34 + 0.252 * math.sin(t), z + 0.475 + dz) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False)], 0.010, cloth("#8a5a2a"), closed=True) for dz in (-0.05, 0.05)])
    bricks((-0.02, 0.02, z + 0.02), 2, 4, 0.11, 0, 17)
    from works import lumps
    ore = [((-0.36 + rng.gauss(0, 0.075), 0.0 + rng.gauss(0, 0.045), z + 0.05 + 0.10 * rng.random()), rng.uniform(0.030, 0.062)) for _ in range(34)]
    mark(19, lumps(ore, scan("rocky_trail", 0.4, tint="#6a7898", mix=0.7, bright=1.0), 0), lumps([((x, y - 0.035, h + 0.02), 0.020) for (x, y, h), _ in ore[::2]], flat("#a8d0f4", 0.12, 0.9), 0.8))


def caravan():
    """Wagons on the road over the pass in the evening. In the last one we see a little of everything."""
    land = lambda x, y: -0.03 + 0.010 * max(0, y - 2) ** 1.55 + 1.5 * (1 - math.exp(-max(0, abs(x - path(y)) - 1.7) * 0.16)) * min(1, max(0.25, y / 8)) + 0.35 * math.sin(x * 0.35 + 1) * min(1, max(0, y - 5) / 8)
    path = lambda y: 0.10 + 2.9 * math.sin(max(0, y - 1.0) * 0.125) - 0.0045 * max(0, y - 12) ** 2 * 1.4
    wagon((-0.12, -0.10, 0.0), -9, 12)
    for y, t in ((7.4, -9), (14.0, 6), (20.5, 26)):
        p = Vector((path(y), y, land(path(y), y)))
        g = wagon(p, t, 9 if y < 9 else 7 if y < 16 else 6, ("#e8c890", "#d8d0c0", "#e0b078")[int(y) % 3], False)
        g.rotation_euler.x = math.atan(0.010 * 1.55 * max(0.01, y - 1) ** 0.55)
    # somebody walks beside it with a staff
    _, a = folk("m-carter", dict(at=(1.32, 1.35, 0.0), turn=186, coat="#a01c22", hose="#4a4034", length=0.44, sleeves=1.3, carved=0.6, hat="straw", hat_colour="#2a5f7a", pose={"hips": (4, 0, 0), "chest": (6, 0, 0)},
        step={"L": ((0.12, -0.28, 0.09), (0.15, -1.6, 0.6)), "R": ((-0.12, 0.28, 0.15), (-0.14, -1.4, 0.5))}, reach={"R": ((-0.42, -0.30, 1.22), (-0.8, 0.2, 0.8)), "L": ((0.30, 0.10, 0.92), (0.8, 0.4, 0.9))}, hand={"R": GRIP}, palm={"R": ((0.2, -0.8, 0.4), (0.9, 0.2, 0))}), 11)
    mark(13, tube([(a["grip.R"].x, a["grip.R"].y, 0.02), (a["grip.R"].x + 0.02, a["grip.R"].y, 1.95)], 0.017, oak(1.1)))
    mark(3, ground((90, 90), scan("leafy_grass", 2.6, tint="#8a7e34", mix=0.55, bright=1.0), (0, 40, 0), 0.16, 0.6, 8, land))
    ys = np.linspace(-1.8, 34, 150)
    v = [(path(y) + s * 1.12 * (1 + 0.06 * math.sin(y * 2 + s)), y, land(path(y), y) + 0.085 - (0.030 if abs(abs(s) - 0.6) < 0.01 else 0)) for y in ys for s in (-1, -0.72, -0.6, -0.48, 0, 0.48, 0.6, 0.72, 1)]
    o = mesh("road", v, [(j * 9 + i, j * 9 + i + 1, (j + 1) * 9 + i + 1, (j + 1) * 9 + i) for j in range(len(ys) - 1) for i in range(8)], scan("brown_mud_03", 1.6, tint="#c89a60", mix=0.5, bright=1.6), True)
    rough_up(o, 0.025, 3)
    mark(5, o)
    turf(220, (-3.6, 3.8, -1.5, 7), lambda x, y: abs(x - path(y)) < 1.2, land, (0.9, 1.7), 4)
    mark(2, ground((160, 40), scan("rocky_trail", 9.0, tint="#7a6a80", mix=0.6, bright=0.9), (0, 78, 0), 1.2, 0.2, 7, lambda x, y: 6 + 11 * abs(math.sin(x * 0.055 + 0.7)) ** 1.5 + 5 * math.sin(x * 0.13) - 0.02 * (y - 78) ** 2))
    for x, y, h in ((-3.6, 7, 5), (-4.8, 10.5, 6), (5.4, 8, 5.5), (-5.6, 16, 6.5), (6.4, 15, 6.5), (-3.6, 22, 6), (8, 22, 7), (-8, 24, 7)):
        fir((x, y, land(x, y) - 0.1), h, 4 if y < 12 else 3, int(x))
    sky("belfast_sunset_puresky", 0.55, 150)
    light("SUN", (0, 0, 9), (5.2, -3.0, 6.2), 5.0, (1.0, 0.68, 0.36), size=1.2)
    hero = seen(10)
    only(light("AREA", (-2.6, -3.4, 3.0), (-0.1, 0.4, 1.3), 140, (1.0, 0.80, 0.54), 0.9), hero)
    only(light("AREA", (2.6, 2.6, 3.6), (0, 0.6, 1.6), 120, (0.62, 0.74, 1.0), 1.1), hero)
    only(light("AREA", (0.0, -2.2, 1.7), (-0.1, 0.4, 1.3), 22, (1.0, 0.76, 0.46), 0.5), hero)
    camera((-0.05, -5.8, 1.85), (0.08, 0.4, 1.48), 50)
    return {"back": {"at": (0.80, 0.52), "reach": 0.95, "light": "#ffbe6a", "dark": "#3a5a90"}, "mist": {"from": 26, "to": 130, "curve": 0.9, "most": 0.5}, "rays": [((0.95, 0.10), 1.1, 150, 0.08, "#ffd890")], "canvas": "#5a4020", "darks": "#1e2034", "saturation": 1.22, "contrast": 0.5,
            "brush": {2: 0.9, 3: 0.8, 4: 0.7, 5: 0.65, 6: 0.55, 7: 0.5, 9: 0.45}}


def build(part):
    return {"market-day": market_day, "toll": toll, "forced-barter": forced_barter, "town-feast": town_feast, "caravan": caravan}[part]()
