"""Monopolio: a merchant prince weighs gold behind heaps of goods. Light falls on the hands and the coins, the face stays in shade."""
from kit import *
from people import *


def coins(places, gold, lean=0.0):
    """Many coins in one mesh: each is a disc with a raised rim. A place is (x, y, z, tilt matrix or None)."""
    seg, r, t = 20, 0.0165, 0.0030
    prof = [(0.0, 0.7 * t), (0.72 * r, 0.7 * t), (0.80 * r, t), (0.97 * r, t), (r, 0.6 * t), (r, -0.6 * t), (0.97 * r, -t), (0.80 * r, -t), (0.72 * r, -0.7 * t), (0.0, -0.7 * t)]
    v, f = [], []
    for x, y, z, m in places:
        b = len(v)
        for q, h in prof:
            for i in range(seg):
                a = 2 * math.pi * i / seg
                p = Vector((q * math.cos(a), q * math.sin(a), h))
                v.append((m @ p if m else p) + Vector((x, y, z)))
        f += [(b + k * seg + i, b + k * seg + (i + 1) % seg, b + (k + 1) * seg + (i + 1) % seg, b + (k + 1) * seg + i) for k in range(len(prof) - 1) for i in range(seg)]
    o = mesh("coins", v, f, gold, True)
    mod(o, "EDGE_SPLIT", split_angle=math.radians(40))
    return o


def heap(cx, cy, z0, r, h, n):
    out = []
    for _ in range(n):
        q = r * math.sqrt(rng.random())
        a = rng.uniform(0, 6.28)
        top = h * max(0, 1 - (q / r) ** 1.5)
        z = z0 + 0.004 + top * (rng.random() ** 0.25)
        k = 0.45 if top > 0.01 else 0.10
        out.append((cx + q * math.cos(a), cy + q * math.sin(a), z, Euler((rng.gauss(0, k), rng.gauss(0, k), 0)).to_matrix()))
    return out


def stack(cx, cy, z0, n):
    return [(cx + rng.uniform(-0.0014, 0.0014), cy + rng.uniform(-0.0014, 0.0014), z0 + 0.0031 + k * 0.0062, None) for k in range(n)]


def merchant():
    velvet = flat("#5e1238", 0.62, bump=0.18, bump_scale=28, sheen=0.22)
    f = Figure(at=(0.0, 0.52, -0.62), turn=0, pose={"belly": (6, 0, 0), "chest": (10, 0, 0), "neck": (14, 0, 0), "head": (20, 5, 0), "collar.L": (0, 0, -3), "collar.R": (0, 0, 3)},
               reach={"R": ((-0.235, -0.425, 0.805), (-0.75, -0.02, 0.85)), "L": ((0.165, -0.36, 1.115), (0.80, 0.10, 0.95))},
               hand={"R": PINCH, "L": PINCH}, palm={"R": ((0.42, -0.75, -0.28), (0.1, -0.1, -1)), "L": ((-0.72, -0.35, 0.25), (-0.2, -0.75, -0.55))}, skin="#b67d5a")
    robe = dress(f, velvet, sleeves=1.72, length=0.5, flare=0.2, grow=0.042, frames=15, fold=0.04, voxel=0.018)
    f.hide_skin(["hips", "belly", "chest", "collar", "arm", "thigh", "shin", "foot"])
    # wide fur collar and cuffs: tufts laid along a curve
    fur = flat("#c9b08a", 0.9, vary=0.35, sheen=0.6)
    neck = f.bone("neck")[0].translation
    path = [neck + Vector(p) for p in ((-0.055, -0.185, -0.36), (-0.065, -0.175, -0.24), (-0.10, -0.135, -0.10), (-0.135, -0.03, 0.0), (-0.09, 0.075, 0.055), (0.0, 0.105, 0.068), (0.09, 0.075, 0.055), (0.135, -0.03, 0.0), (0.10, -0.135, -0.10), (0.065, -0.175, -0.24), (0.055, -0.185, -0.36))]
    tufts(smooth_path(path, 10), 0.048, fur, 5200)
    for s in "LR":
        m, n = f.bone(f"fore.{s}")
        ring = [m @ Vector((0.052 * math.cos(a), 0.052 * math.sin(a), n * 0.74)) for a in np.linspace(0, 2 * math.pi, 30)]
        tufts(ring, 0.024, fur, 1300)
    # a wide velvet hat with a rolled brim and a jewel: it keeps the face in the dark
    head, n = f.bone("head")
    up = head.to_3x3() @ Vector((0, 0, 1))
    hat = flat("#7a1220", 0.6, bump=0.2, bump_scale=25, sheen=0.22)
    roll = [Vector((0.128 * math.cos(a), 0.142 * math.sin(a), 0.012 * math.sin(a * 5))) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
    a = tube(roll, 0.040, hat, closed=True, res=12, taper=[1 + 0.13 * math.sin(i * 1.7) for i in range(48)])
    b = lathe([(0.125, 0.0), (0.150, 0.045), (0.155, 0.085), (0.120, 0.120), (0.05, 0.132), (0.0005, 0.134)], hat, seg=48, sub=1)
    for v in b.data.vertices:
        t = math.atan2(v.co.y, v.co.x)
        v.co.x, v.co.y = v.co.x * (1 + 0.05 * math.sin(t * 7)) + v.co.z * 0.35, v.co.y * (1 + 0.05 * math.cos(t * 6))
    jewel = [ball((-0.035, -0.180, 0.004), 0.017, flat("#d9a441", 0.25, 1.0), 20, 1.0), ball((-0.035, -0.193, 0.004), 0.010, flat("#d01a2a", 0.05, coat=1.0, trans=0.3), 16)]
    e = group([a, b] + jewel)
    z = (up + Vector((0.05, 0.02, 0.05))).normalized()
    y = (Vector((0, 1, 0)) - z * z.y).normalized()
    e.matrix_world = Matrix.Translation(head.translation + up * 0.118 + Vector((0, 0.012, 0))) @ Matrix((y.cross(z), y, z)).transposed().to_4x4()
    # beard, cut short: tufts on the jaw
    jaw = [head @ Vector(p) for p in ()]
    chin = head.translation + up * 0.015 + (head.to_3x3() @ Vector((0, 0, 0)))
    side = Vector((1, 0, 0))
    front = z.cross(side).normalized()
    front = front if front.y < 0 else -front
    line = [chin + side * (0.068 * math.cos(t)) + front * (0.055 + 0.052 * math.sin(t)) + up * (0.045 - 0.052 * math.sin(t)) for t in np.linspace(0.15, math.pi - 0.15, 16)]
    tufts(line, 0.020, flat("#4a2c18", 0.8, vary=0.3), 1500, down=0.8)
    # chain of office over the fur, rings
    gold = flat("#e0aa3e", 0.22, 1.0, 0.08, 30)
    ch = smooth_path([neck + Vector(p) for p in ((-0.150, -0.02, 0.035), (-0.135, -0.165, -0.10), (-0.07, -0.222, -0.235), (0, -0.236, -0.285), (0.07, -0.222, -0.235), (0.135, -0.165, -0.10), (0.150, -0.02, 0.035))], 6)
    for i, p in enumerate(ch):
        ball(p, 0.0125 if i % 2 else 0.008, gold, 14, 0.8)
    ball(neck + Vector((0, -0.244, -0.318)), 0.026, gold, 22, 0.9)
    ball(neck + Vector((0, -0.264, -0.318)), 0.013, flat("#1c7a4a", 0.05, coat=1.0, trans=0.3), 16)
    for s, fs in (("R", ("index", "ring")), ("L", ("middle",))):
        for g in fs:
            m, n = f.bone(f"{g}0.{s}")
            r = tube([m @ Vector((0.0102 * math.cos(t), 0.0102 * math.sin(t), n * 0.72)) for t in np.linspace(0, 2 * math.pi, 20, endpoint=False)], 0.0020, gold, closed=True)
            back = -f.rig_state[f"palm.{s}"]
            ball(m @ Vector((0, 0, n * 0.72)) + back * 0.0125, 0.0055, flat("#c21a2a" if g != "ring" else "#1b4fa8", 0.05, coat=1.0), 14)
    for s in "LR":
        e = link(bpy.data.objects.new(f"tip.{s}", None))
        e.location = (f.rig_state[f"index2.{s}"][1] + f.rig_state[f"thumb2.{s}"][1]) / 2


def tufts(path, r, mat, n, down=0.0):
    """Fur: thin blades that stand out of a roll and lie over with their own weight."""
    v, f = [], []
    m = len(path) - 1
    for _ in range(n):
        u = rng.random() * m
        i = min(int(u), m - 1)
        p = path[i].lerp(path[i + 1], u - i)
        t = (path[i + 1] - path[i]).normalized()
        d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))
        d = (d - t * d.dot(t)).normalized()
        a = p + d * r * 0.45
        tip = p + d * r * rng.uniform(0.95, 1.35) + t * r * rng.uniform(-0.35, 0.35) + Vector((0, 0, -r * (0.25 + down)))
        s = d.cross(t).normalized() * r * 0.055
        mid = a.lerp(tip, 0.55) + d * r * 0.12
        b = len(v)
        v += [a - s, a + s, mid + s * 0.8, mid - s * 0.8, tip]
        f += [(b, b + 1, b + 2, b + 3), (b + 3, b + 2, b + 4)]
    mesh("fur", v, f, mat, True)
    return tube(path, r * 0.72, mat, res=10)


def pan(at, r, gold, iron, top):
    x, y, z = at
    objs = [lathe([(0.0005, 0), (r * 0.5, 0.004), (r * 0.86, 0.018), (r, 0.036), (r * 1.03, 0.040), (r * 0.98, 0.039), (r * 0.84, 0.022), (r * 0.48, 0.008), (0.0005, 0.004)], gold, at, 48)]
    for k in range(3):
        a = 2 * math.pi * k / 3 + math.pi / 2
        p, q = Vector((x + r * math.cos(a), y + r * math.sin(a), z + 0.038)), Vector(top)
        n = max(4, int((q - p).length / 0.011))
        for i in range(n):
            c = p.lerp(q, (i + 0.5) / n)
            o = tube([(0.0024 * math.cos(t), 0, 0.0066 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 8, endpoint=False)], 0.0011, gold, closed=True, res=2)
            o.location = c
            o.rotation_euler = ((q - p).to_track_quat("Z", "Y").to_matrix() @ Matrix.Rotation(math.pi / 2 * (i % 2), 3, "Z")).to_euler()
            objs.append(o)
    return objs


def build():
    people = kept("merchant", merchant)
    mark(12, people)
    tip = {o.name.split(".")[1][0]: o.location.copy() for o in people if o.name.startswith("tip")}
    gold, brass, iron = flat("#f0b83c", 0.20, 1.0, 0.05, 60, vary=0.12), flat("#c99a42", 0.25, 1.0, 0.06, 14), flat("#3a3430", 0.45, 0.8, 0.2, 20)
    # a table with a green cloth and a border
    cloth = scan("quatrefoil_jacquard_fabric", 0.55, tint="#1f6a48", mix=0.95, bright=0.62, sheen=0.08)
    mark(6, ground((2.4, 1.0), cloth, (0, 0.0, 0.0), 0.006, 6, 7))
    # the balance hangs from the left hand
    h = tip["L"]
    beamy = h + Vector((0, -0.005, -0.085))
    tilt = 0.045
    l = beamy + Vector((-0.205, 0, -tilt))
    r = beamy + Vector((0.205, 0, tilt))
    bal = [tube(smooth_path([l, l.lerp(beamy, 0.35) + Vector((0, 0, 0.012)), beamy + Vector((0, 0, 0.004)), beamy.lerp(r, 0.65) + Vector((0, 0, 0.012)), r], 8), 0.0062, brass, res=8, taper=[0.7 + 0.8 * math.sin(math.pi * i / 32) for i in range(33)]),
           ball(l, 0.009, brass), ball(r, 0.009, brass), ball(beamy, 0.016, brass, 20, 1.0),
           tube([beamy + Vector((0, 0, 0.01)), beamy + Vector((0, 0, 0.055))], 0.004, brass),
           tube([h + Vector((0.012 * math.cos(t), 0, -0.018 + 0.014 * math.sin(t))) for t in np.linspace(0, 2 * math.pi, 16, endpoint=False)], 0.003, brass, closed=True),
           tube([beamy, beamy + Vector((-0.004, 0, -0.055))], 0.003, brass, taper=[1, 0.1])]
    pl, pr = l + Vector((0, 0, -0.215)), r + Vector((0, 0, -0.215))
    bal += pan(pl, 0.088, brass, iron, l) + pan(pr, 0.088, brass, iron, r)
    mark(14, bal)
    mark(15, coins(heap(pl.x, pl.y, pl.z + 0.014, 0.070, 0.052, 170), gold))
    # the other pan: grain
    grains = []
    for _ in range(900):
        q, a = 0.074 * math.sqrt(rng.random()), rng.uniform(0, 6.28)
        z = pr.z + 0.014 + 0.050 * max(0, 1 - (q / 0.078) ** 1.6) * rng.random() ** 0.2
        grains.append(((pr.x + q * math.cos(a), pr.y + q * math.sin(a), z), (0.0046, 0.0021, 0.0021), Euler((rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.uniform(0, 3.1))).to_matrix()))
    mark(15, pieces("grain", grains, flat("#d99a2e", 0.55, vary=0.3), 0.0009))
    # heaps before him: gold, and towers of coins
    c = heap(-0.20, -0.155, 0, 0.150, 0.085, 760) + heap(0.02, -0.235, 0, 0.11, 0.028, 190) + heap(-0.36, -0.06, 0, 0.09, 0.035, 130)
    for x, y, n in ((0.075, -0.115, 15), (0.118, -0.135, 9), (0.095, -0.080, 21), (-0.02, -0.10, 12), (0.155, -0.10, 6), (-0.395, -0.175, 14), (-0.36, -0.20, 7)):
        c += stack(x, y, 0, n)
    c += [(rng.uniform(-0.42, 0.42), rng.uniform(-0.34, -0.2), 0.004, None) for _ in range(22)]
    c.append((tip["R"].x, tip["R"].y, tip["R"].z, Euler((1.1, 0.2, 0.3)).to_matrix()))
    mark(10, coins(c, gold))
    # goods on the right: wool, ore, logs, a brick, wheat
    mark(9, prop("treasure_chest", (-0.50, 0.33, 0.0), (0, 0, 32), 0.40))
    mark(8, prop("brass_goblets", (0.36, -0.12, 0.0), (0, 0, 0), 0.62, "brass_goblet_01", centre=True))
    sack(0.40, 0.14)
    ore(0.27, -0.215)
    brick = scan("clay_roof_tiles_02", 0.8, tint="#b5432a", mix=0.9, bright=1.0)
    mark(9, pieces("bricks", [((0.475, -0.05, 0.024), (0.075, 0.036, 0.022), Matrix.Rotation(0.3, 3, "Z")), ((0.485, -0.045, 0.069), (0.075, 0.036, 0.022), Matrix.Rotation(-0.15, 3, "Z"))], brick, 0.004, 0.001))
    # the room: panels in the dark, a window with small panes on the left, a candle
    dark = scan("dark_wood", 1.2, bright=0.6)
    mark(3, box((0, 1.55, 0.6), (4, 0.1, 3), dark))
    mark(3, pieces("panels", [((-1.4 + k * 0.42, 1.48, 0.6), (0.03, 0.03, 1.5), None) for k in range(8)] + [((0, 1.48, z), (2, 0.035, 0.035), None) for z in (0.35, 1.05)], dark, 0.008))
    mark(8, prop("brass_candleholders", (0.50, 0.36, 0.0), (0, 0, 20), 0.95, "brass_candleholder_02", centre=True))
    for dx in (-0.10, 0.0, 0.10):
        a = math.radians(20)
        p = Vector((0.50 + dx * math.cos(a), 0.36 + dx * math.sin(a), 0.395 + (0.0 if dx else 0.02)))
        mark(8, lathe([(0.001, 0), (0.008, 0.012), (0.009, 0.022), (0.005, 0.042), (0.0006, 0.062)], flat("#ff9a34", 1, glow=11), p, 14))
        light("POINT", p + Vector((0, 0, 0.03)), power=1.6, colour=(1, 0.56, 0.22), size=0.02)
    sky(colour=(0.16, 0.13, 0.14), strength=0.35)
    light("AREA", (-1.25, -0.75, 1.15), (-0.02, 0.05, 0.12), 26, (1.0, 0.80, 0.52), 0.35)
    light("AREA", (1.0, 1.25, 1.1), (0.0, 0.5, 0.65), 15, (0.55, 0.66, 1.0), 0.6)
    light("AREA", (0.5, -1.4, 0.5), (0, 0, 0.3), 2.2, (1.0, 0.72, 0.5), 0.9)
    camera((-0.02, -1.80, 0.70), (0.0, 0.12, 0.415), 49)
    return {"back": {"at": (0.4, 0.3), "reach": 0.7, "light": "#4a2c22", "dark": "#140c0c"}, "canvas": "#3a2010", "darks": "#200c12", "bloom": 0.35}


def sack(x, y):
    """A bale of wool with a cord."""
    wool = flat("#efe6cf", 0.95, bump=1.0, bump_scale=30, sheen=0.8)
    o = lathe([(0.0005, 0), (0.09, 0.0), (0.118, 0.03), (0.122, 0.085), (0.112, 0.135), (0.07, 0.165), (0.0005, 0.172)], wool, (x, y, 0), 48, sub=1)
    rough_up(o, 0.035, 26, 2)
    c = flat("#8a5a2a", 0.9)
    mark(9, o, tube([(x + 0.126 * math.cos(t), y + 0.126 * math.sin(t), 0.085 + 0.004 * math.sin(3 * t)) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False)], 0.004, c, closed=True))


def ore(x, y):
    m = scan("rocky_trail", 0.3, bright=0.6, sat=0.3, bump=1.0)
    for dx, dy, r in ((0, 0, 0.046), (0.066, 0.018, 0.034), (0.032, -0.050, 0.026)):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
        for v in bm.verts:
            v.co *= rng.uniform(0.80, 1.16)
        me = bpy.data.meshes.new("ore")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(m)
        me.materials.append(flat("#8fc4f2", 0.12, 0.9))
        for p in me.polygons:
            p.material_index = 1 if rng.random() < 0.16 else 0
        o = link(bpy.data.objects.new("ore", me))
        o.location = (x + dx, y + dy, r * 0.8)
        mod(o, "BEVEL", width=0.002, segments=1)
        mark(9, o)
