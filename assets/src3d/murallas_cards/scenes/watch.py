"""Guardia: five scenes of the walls and of the road."""
from props import *


def parapet(x0, x1, y, z, mat, cap, index, tooth=0.42, gap=0.34, h=0.42, deep=0.36, foot=0.62):
    """The breast wall of a wall walk, with teeth."""
    items, tops = [], []
    n = max(1, round((x1 - x0) / 0.42))
    for row in range(3):
        for i in range(n + 1):
            a, b = x0 + (i - 0.5 * (row % 2)) * (x1 - x0) / n, x0 + (i + 1 - 0.5 * (row % 2)) * (x1 - x0) / n
            a, b = max(a, x0), min(b, x1)
            if b - a > 0.04:
                items.append((((a + b) / 2, y, z + (row + 0.5) * foot / 3), ((b - a) / 2 - 0.006, deep / 2 + rng.uniform(-0.012, 0.012), foot / 6 - 0.006), None))
    x = x0
    while x < x1 - 0.1:
        w = min(tooth, x1 - x)
        for row in range(2):
            items.append(((x + w / 2, y, z + foot + (row + 0.5) * h / 2), (w / 2 - 0.004, deep / 2 + rng.uniform(-0.01, 0.01), h / 4 - 0.005), None))
        tops.append(((x + w / 2, y, z + foot + h + 0.035), (w / 2 + 0.03, deep / 2 + 0.03, 0.035), None))
        x += tooth + gap
    mark(index, pieces("parapet", items, mat, 0.018, 0.004), pieces("cap", tops, cap, 0.016, 0.004))


def great_bell(size=1.0):
    """The mouth at the origin, 1.0 wide and about 1.0 high."""
    bronze = flat("#c98e3a", 0.22, 1.0, 0.12, 9)
    objs = [lathe([(0.0005, 0.90), (0.13, 0.895), (0.22, 0.85), (0.262, 0.74), (0.285, 0.50), (0.335, 0.27), (0.425, 0.10), (0.500, 0.0), (0.480, -0.014), (0.43, 0.05), (0.31, 0.24), (0.0005, 0.75)], bronze, seg=72, sub=1)]
    objs += [tube([(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 60, endpoint=False)], q, bronze, closed=True) for r, z, q in ((0.272, 0.70, 0.013), (0.277, 0.65, 0.009), (0.395, 0.165, 0.013), (0.418, 0.125, 0.009))]
    for k in range(12):  # a garland cast into it
        a = 2 * math.pi * k / 12
        objs.append(tube([(q * math.cos(a + t), q * math.sin(a + t), 0.50 - 0.075 * math.sin(math.pi * t / 0.5236)) for t in np.linspace(0, 0.5236, 9) for q in (0.290 + 0.020 * math.sin(math.pi * t / 0.5236),)], 0.0085, bronze, res=6))
    dark = flat("#3a332c", 0.4, 0.9)
    objs += [tube([(0, 0, 0.7), (-0.10, 0, 0.03)], 0.026, dark), ball((-0.108, 0, -0.03), 0.085, dark, 20)]
    objs += [tube([(s * 0.055, 0, 0.88), (s * 0.075, 0, 0.97), (0, 0, 1.03)], 0.030, bronze) for s in (-1, 1)]
    return group(objs, scale=size)


# ---- Toque de rebato ----
def alarm_bell():
    """Night on the wall. The great bell swings, the watch hangs on its rope, and fires answer from hill to hill."""
    ok, ir = oak(0.95), iron()
    c = Vector((-0.34, 0.10, 2.40))
    b = great_bell()
    b.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(math.radians(24), 4, "Y") @ Matrix.Translation((0, 0, -1.16)) @ Matrix.Scale(1.06, 4)
    mark(14, b)
    yoke = [pieces("yoke", [((0, 0, 0.02), (0.36, 0.11, 0.115), None), ((0, 0, 0.16), (0.20, 0.09, 0.05), None)], ok, 0.02), box((0.0, 0, -0.06), (0.10, 0.26, 0.10), ir, bev=0.01)] + [box((s * 0.20, 0, 0.02), (0.045, 0.245, 0.255), ir, bev=0.006) for s in (-1, 1)]
    arm = tube([(0.30, 0, 0.05), (0.68, 0, 0.12)], 0.032, ok, taper=[1.2, 0.9])
    y = group(yoke + [arm])
    y.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(math.radians(24), 4, "Y")
    mark(13, y)
    mark(12, lathe([(0.0005, -0.95), (0.045, -0.95), (0.045, 0.40), (0.0005, 0.40)], ir, c, 20, rot=(90, 0, 0)))
    # the frame stands behind the bell, and the axle comes forward from it
    yy, top = 0.86, c.z + 0.16
    mark(9, [beam((c.x + q * 1.22, yy, 0.0), (c.x + q * 0.66, yy, top), 0.17, ok) for q in (-1, 1)], beam((c.x - 1.05, yy, top), (c.x + 1.05, yy, top), 0.20, ok), beam((c.x - 1.05, yy, 0.60), (c.x + 1.05, yy, 0.60), 0.12, ok),
         [beam((c.x + q * 0.80, yy, top - 0.62), (c.x + q * 0.22, yy, top - 0.05), 0.11, ok) for q in (-1, 1)])
    _, a = folk("m-ringer", dict(at=(0.60, -0.16, 0.0), turn=-66, belt=False, coat="#2c5f8a", hose="#4a3a30", length=0.36, sleeves=1.3, carved=0.8, hat="kettle", undersleeve="#7a8088",
        pose={"hips": (-10, 0, 0), "belly": (-8, 0, 0), "chest": (-10, 0, 0), "neck": (-8, 0, 0), "head": (-10, 0, 0)}, step={"L": ((0.17, -0.42, 0.09), (0.3, -1.4, 0.7)), "R": ((-0.17, 0.20, 0.10), (-0.3, -1.4, 0.4))},
        reach={"R": ((-0.05, -0.28, 1.74), (-0.8, -0.2, 1.35)), "L": ((0.05, -0.29, 1.52), (0.8, -0.2, 1.15))}, hand={"R": GRIP, "L": GRIP}, palm={"R": ((0.15, -0.25, 0.95), (0.6, 0.8, 0)), "L": ((-0.15, -0.25, 0.95), (-0.6, 0.8, 0))}), 16)
    end = Matrix.Translation(c) @ Matrix.Rotation(math.radians(24), 4, "Y") @ Vector((0.66, 0, 0.12))
    g1, g2 = a["grip.R"], a["grip.L"]
    down = g2 + (g2 - g1) * 1.2 + Vector((0.02, 0, -0.25))
    mark(17, tube([end, end.lerp(g1, 0.5) + Vector((0.01, 0, 0)), g1, g2, down, down + Vector((0.05, 0, -0.35))], 0.021, flat("#d8b878", 0.9, bump=0.8, bump_scale=60), res=8), ball(down + Vector((0.05, 0, -0.36)), 0.036, flat("#d8b878", 0.9), 14))
    st, cap = stone(1.5, 0.75), stone(1.2, 0.95)
    parapet(-3.2, 3.2, 1.55, 0.0, st, cap, 6)
    mark(5, cobbles((-3.2, 3.2, -1.6, 1.4), 0.17, stone(1.4, 0.62, tint="#8d8a80", mix=0.6)))
    # hills with fires, each answers the last
    mark(2, ground((140, 70), scan("leafy_grass", 6.0, tint="#28324c", mix=0.7, bright=0.6), (0, 45, 0), 0.5, 0.3, 7, lambda x, yy: -7 + 7.8 * math.exp(-((x + 9) / 8) ** 2 - ((yy - 36) / 12) ** 2) + 9.5 * math.exp(-((x - 10) / 9) ** 2 - ((yy - 52) / 14) ** 2) + 11.0 * math.exp(-((x + 5) / 10) ** 2 - ((yy - 70) / 10) ** 2)))
    for x, yy, z, s in ((-9, 35, 1.1, 1.9), (8.2, 50, 3.0, 2.3), (-4.2, 68, 4.6, 2.4)):
        flame((x, yy, z), 1.9 * s, 0.46 * s, 8, 0)
        light("POINT", (x, yy - 3, z + 2.2), power=1500, colour=(1, 0.46, 0.14), size=0.8)
        mark(8, tube([(x - 0.5, yy, z - 1), (x, yy, z + 0.4)], 0.12, oak(0.4)), tube([(x + 0.5, yy, z - 1), (x, yy, z + 0.4)], 0.12, oak(0.4)))
    sky(colour=(0.09, 0.13, 0.30), strength=0.9)
    hero = seen(9)
    only(light("AREA", (-2.2, -2.2, 2.4), (-0.2, 0, 1.7), 165, (1.0, 0.74, 0.42), 0.5), hero)
    only(light("AREA", (2.3, 2.4, 3.8), (0, 0.1, 1.8), 170, (0.50, 0.62, 1.0), 0.9), hero)
    only(light("AREA", (0.2, -3.2, 1.0), (0, 0, 1.5), 10, (0.85, 0.80, 0.8), 1.0), hero)
    camera((-0.04, -5.2, 1.70), (0.02, 0.2, 1.58), 56)
    return {"back": {"at": (0.40, 0.42), "reach": 0.9, "light": "#b8583c", "dark": "#141c40"}, "mist": {"from": 12, "to": 95, "curve": 0.7, "most": 0.45}, "canvas": "#1c1e34", "darks": "#101634", "bloom": 0.5, "saturation": 1.2,
            "brush": {2: 0.85, 5: 0.65, 6: 0.6, 7: 0.4, 8: 0.25, 9: 0.45}}


# ---- Leva ----
def round_shield(at, face, r=0.36, one="#24508f", two="#efe2c0", index=16):
    """Boards, four quarters, an iron boss and a rim."""
    f = Vector(face).normalized()
    v, fc, k = [], [], []
    n, rings = 56, 8
    for j in range(rings + 1):
        q = r * j / rings
        v += [(q * math.cos(2 * math.pi * i / n), -0.055 * (1 - (j / rings) ** 2), q * math.sin(2 * math.pi * i / n)) for i in range(n)]
    for j in range(rings):
        for i in range(n):
            fc.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
            k.append((i // (n // 4)) % 2)
    m = lambda c: flat(c, 0.45, bump=0.45, bump_scale=8, coat=0.2)
    o = mesh("shield", v, fc, m(one), True)
    o.data.materials.append(m(two))
    o.data.polygons.foreach_set("material_index", k)
    mod(o, "SOLIDIFY", thickness=0.022, offset=1)
    s = steel(0.30)
    objs = [o, tube([(r * math.cos(a), 0.0, r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 56, endpoint=False)], 0.019, s, closed=True),
            lathe([(0.115, 0.0), (0.112, 0.012), (0.080, 0.020), (0.074, 0.050), (0.045, 0.078), (0.0005, 0.088)], s, (0, -0.045, 0), 36, sub=1, rot=(90, 0, 0))]
    objs += [ball((0.098 * math.cos(a), -0.062, 0.098 * math.sin(a)), 0.010, s, 10) for a in np.linspace(0, 2 * math.pi, 8, endpoint=False)]
    objs += [ball((r * 0.90 * math.cos(a), -0.022, r * 0.90 * math.sin(a)), 0.011, s, 10) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)]
    g = group(objs)
    g.matrix_world = Matrix.Translation(at) @ frame_of((0, 0, 1), -f) if abs(f.z) < 0.01 else Matrix.Translation(at) @ (Matrix((Vector((0, 0, 1)).cross(-f).normalized() * -1, -f, (-f).cross(Vector((0, 0, 1)).cross(-f).normalized() * -1) * -1)).transposed().to_4x4())
    mark(index, g)
    return g


def levy():
    """The banner is up and the first ones stand under it: spears, iron hats, round shields."""
    def soldier(name, at, turn, coat, index, shield, kind="kettle", hat_colour="#7a1c16", beard=None, spear_top=2.5, lean=0.0, sleeve="#d8c8a0", size=1.0):
        _, a = folk(name, dict(at=at, turn=turn, coat=coat, hose="#5a4a38", length=0.42, sleeves=1.25, carved=0.9, hat=kind, hat_colour=hat_colour, beard=beard, undersleeve=sleeve, size=size, coif="#8a8f98" if kind == "kettle" else None,
            pose={"chest": (0, 0, 0), "neck": (2, 0, 0), "head": (4, 0, 0)}, step={"L": ((0.16, -0.05, 0.085), (0.3, -1.4, 0.5)), "R": ((-0.15, 0.04, 0.085), (-0.3, -1.4, 0.5))},
            reach={"R": ((-0.37, -0.22, 1.24), (-0.9, 0.2, 0.85)), "L": ((0.17, -0.31, 1.06), (0.8, 0.0, 0.8))}, hand={"R": GRIP, "L": GRIP}, palm={"R": ((0.12, -0.75, 0.55), (0.95, 0.1, 0)), "L": ((-0.9, -0.2, 0.1), (0, 1, 0))}), index)
        p = a["grip.R"]
        spear((p.x + 0.01, p.y, at[2]), (p.x + lean, p.y, at[2] + spear_top), index + 1, 0.019, 0.30, tassel="#a01c22")
        if shield:
            q = a["grip.L"]
            f = Matrix.Rotation(math.radians(turn), 3, "Z") @ Vector((0.05, -1, 0))
            round_shield(q + f * 0.10 + Vector((0, 0, -0.06)), f, 0.37 * size, *shield, index + 2)
        return a
    soldier("m-levy-front", (-0.22, 0.0, 0.0), 6, "#c98a24", 12, ("#1f4d8c", "#efe2c0"), beard="#5a3018", spear_top=2.42, lean=-0.05)
    soldier("m-levy-right", (0.62, 1.05, 0.0), -10, "#5f6b3a", 9, ("#a01c22", "#efe2c0"), spear_top=2.42)
    soldier("m-levy-left", (-1.00, 1.45, 0.0), 14, "#7a3a2a", 9, None, "cap", "#2f6a4a", spear_top=2.4, sleeve="#b8a884")
    soldier("m-levy-far", (0.10, 2.3, 0.0), 0, "#4a5a78", 8, None, "felt", "#5a4028", spear_top=2.4)
    soldier("m-levy-far2", (1.35, 2.7, 0.0), -8, "#8a5a34", 8, None, "kettle", spear_top=2.4)
    # the banner behind the first one
    mark(18, tube([(0.34, 0.62, 0.0), (0.34, 0.62, 3.05)], 0.028, oak(1.0)), ball((0.34, 0.62, 3.09), 0.055, gold(), 20))
    flag((0.34, 0.46, 2.96), 0.98, 1.36, "#1f4d8c", None, tower_sign, 0.09, -4, True, 19)
    # the city gate and its walls in the morning
    st = stone(1.9, 0.62, tint="#8a8290", mix=0.45)
    hole = inside_arch(0.95, 1.6, 0.2, 0.28)
    w = wall(14, 4.0, st, 0.30, 0.52, 0.5, hole=lambda x, z, u, v: hole(x + 1.2, z, u, v))
    w.location = (0, 7.2, 0)
    ar = voussoirs(0.95, 1.6, stone(1.5, 1.1), 0.2, 0.30, 0.8, y=-0.1, n=13)
    ar.location = (-1.2, 7.2, 0)
    mark(5, w, ar)
    mark(5, pieces("teeth", [((-6.6 + k * 0.92, 7.4, 4.28), (0.26, 0.25, 0.28), None) for k in range(15)], st, 0.025))
    for x in (-3.2, 0.85, 5.2):
        t = lathe([(1.05, 0), (0.98, 0.5), (0.98, 5.0), (1.14, 5.15), (1.14, 5.55), (0.9, 5.55), (0.9, 5.2)], st, (x, 7.4, 0), 40)
        mark(4, t, pieces("teeth", [((x + 1.03 * math.cos(a), 7.4 + 1.03 * math.sin(a), 5.75), (0.12, 0.18, 0.22), Matrix.Rotation(a, 3, "Z")) for a in np.linspace(0, 2 * math.pi, 10, endpoint=False)], st, 0.02))
    mark(3, box((-1.2, 7.9, 1.2), (1.9, 0.05, 2.6), flat("#1c1410", 1), bev=0))
    mark(3, ground((50, 40), scan("brown_mud_03", 2.2, tint="#a88a5c", mix=0.4, bright=1.3), (0, 14, -0.02), 0.06, 0.9, 6))
    turf(130, (-3.2, 3.4, -1.0, 6.5), lambda x, y: abs(x + 0.2) < 0.9 and y < 6, size=(0.7, 1.3), index=4)
    for x, y, h in ((-5.0, 14, 8), (-2.4, 17, 9), (3.2, 15, 9), (6.4, 14, 8)):
        fir((x, y, 0), h, 2, int(x * 3))
    sky("belfast_sunset_puresky", 0.3, 60)
    light("SUN", (0, 0, 9), (5.2, 1.6, 3.4), 2.6, (1.0, 0.74, 0.42), size=1.0)
    hero = seen(8)
    only(light("AREA", (-2.4, -2.2, 2.6), (-0.1, 0.2, 1.4), 125, (1.0, 0.78, 0.48), 0.6), hero)
    only(light("AREA", (2.0, 2.8, 3.4), (0, 0.4, 1.6), 130, (0.58, 0.72, 1.0), 1.0), hero)
    camera((-0.06, -5.0, 1.52), (0.0, 0.2, 1.50), 57)
    return {"back": {"at": (0.35, 0.35), "reach": 1.0, "light": "#ffe2a8", "dark": "#5a90bc"}, "mist": {"from": 11, "to": 45, "curve": 0.9, "most": 0.48}, "canvas": "#4a3a28", "darks": "#182036", "saturation": 1.15,
            "brush": {2: 0.9, 3: 0.8, 4: 0.65, 5: 0.6, 8: 0.5, 9: 0.4}}


# ---- Emboscada ----
def ambush():
    """Under the trees an archer draws the bow. Down on the road the raven banner goes by and nobody looks up."""
    _, a = folk("m-archer", dict(at=(-0.40, 0.0, 0.0), turn=14, coat="#4f6b2c", hose="#4a3a28", length=0.34, sleeves=1.25, carved=0.8, hood="#3c5a24", beard="#6a3a1c", beard_down=0.6, open=56, undersleeve="#a8743a", gloves=None, belt=True,
        pose={"hips": (0, 0, 0), "belly": (0, 6, 0), "chest": (2, 8, 0), "neck": (2, 12, 0), "head": (2, 14, 0), "collar.R": (0, 0, 5)}, step={"L": ((0.26, -0.16, 0.085), (0.5, -1.3, 0.5)), "R": ((-0.24, 0.10, 0.085), (-0.5, -1.2, 0.5))},
        reach={"L": ((0.66, -0.30, 1.42), (0.5, 0.2, 0.9)), "R": ((-0.10, -0.27, 1.47), (-0.95, -0.05, 1.62))}, hand={"L": GRIP, "R": dict(index=(55, 70, 30), middle=(55, 70, 30), ring=(60, 75, 30), little=(75, 80, 40), thumb=(10, 15, 10))},
        palm={"L": ((0.92, -0.35, 0.10), (-0.30, -0.95, 0)), "R": ((0.90, -0.30, 0.0), (0.3, 0.9, 0.0))}))
    g, s = a["grip.L"], a["palm.R"] + Vector((0.03, -0.01, 0))
    aim = (g - s).normalized()
    up = (Vector((0, 0, 1)) - aim * aim.z).normalized()
    # the bow: a long stave, bent
    pts = [g + up * h - aim * (0.44 * (abs(h) / 0.80) ** 1.9) + aim * 0.02 for h in np.linspace(-0.80, 0.80, 25)]
    yew = scan("rough_wood", 0.4, tint="#b06a2c", mix=0.7, bright=1.35)
    mark(15, tube(pts, 0.0195, yew, res=10, taper=[0.45 + 0.75 * math.cos(math.pi * (i / 24 - 0.5)) for i in range(25)]))
    mark(15, tube([g - up * 0.07 + aim * 0.02, g + up * 0.07 + aim * 0.02], 0.025, leather(0.6), res=10))
    mark(17, tube([pts[0], s, pts[-1]], 0.0042, flat("#f3ead2", 0.6), res=4))
    # the arrow
    tip = g + aim * 0.20 + up * 0.035
    s2 = s + up * 0.0
    d = (tip - s2).normalized()
    mark(18, tube([s2, tip], 0.0085, flat("#e8c88a", 0.6), res=8))
    h = mesh("point", [(-0.028, 0, -0.02), (0, -0.012, 0.0), (0.028, 0, -0.02), (0, 0.012, 0.0), (0, 0, 0.095)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (0, 3, 2, 1)], steel(0.18))
    mark(19, stand(h, tip, d, (0, 1, 0)))
    for k in range(3):
        t = 2 * math.pi * k / 3 + 0.4
        n = Matrix.Rotation(t, 3, d) @ up
        o = mesh("feather", [s2 + d * 0.035, s2 + d * 0.050 + n * 0.030, s2 + d * 0.135 + n * 0.026, s2 + d * 0.165], [(0, 1, 2, 3)], cloth("#c8281c"))
        mod(o, "SOLIDIFY", thickness=0.003, offset=0)
        mark(18, o)
    # a quiver on the back
    q0 = a["chest"] + Vector((-0.16, 0.16, -0.26))
    qd = Vector((-0.32, 0.10, 0.94)).normalized()
    mark(16, tube([q0 - qd * 0.18, q0 + qd * 0.30], 0.058, leather(0.8, "#7a4424"), res=12, taper=[0.85, 1.1]))
    for k in range(7):
        e = q0 + qd * rng.uniform(0.40, 0.47) + Vector((rng.uniform(-0.035, 0.035), rng.uniform(-0.03, 0.03), 0))
        mark(18, tube([q0 + qd * 0.25, e], 0.006, flat("#e8c88a", 0.6)), [tube([e - qd * 0.10, e - qd * 0.02], 0.016, cloth(("#c8281c", "#f3e6c6")[k % 2]), taper=[1, 0.6])])
    # the wood: great trunks at both sides, ferns in front
    bark = scan("rough_wood", 1.3, tint="#54422e", mix=0.75, bright=0.75, bump=1.0, moss=0.30)
    for x, y, r, i in ((-1.62, 1.1, 0.34, 9), (1.72, 0.9, 0.36, 9), (-2.5, 3.6, 0.40, 6), (2.7, 4.6, 0.42, 5), (-1.1, 5.4, 0.30, 5), (-3.8, 7.5, 0.4, 4), (4.2, 8.5, 0.45, 4)):
        o = lathe([(r * 1.65, -0.2), (r * 1.22, 0.18), (r * 1.02, 0.7), (r * 0.95, 2.4), (r * 0.86, 7.0)], bark, (x, y, 0), 40)
        for v in o.data.vertices:
            t = math.atan2(v.co.y, v.co.x)
            k = 1 + 0.10 * math.sin(t * 7 + v.co.z * 0.5) + 0.16 * max(0, 0.5 - v.co.z) * math.sin(t * 5 + x)
            v.co.x *= k
            v.co.y *= k
        rough_up(o, 0.06, 5, 2)
        mark(i, o)
    lie = lambda x, y: -0.02 - (0.25 * max(0, y - 1.6) ** 0.95 if y < 9 else 0.25 * 7.4 ** 0.95) + 0.10 * math.sin(x * 1.3) * math.sin(y * 1.1) + (0.16 * max(0, y - 13) if y > 13 else 0)
    mark(4, ground((40, 44), scan("leafy_grass", 2.2, tint="#48561e", mix=0.6, bright=0.75), (0, 20, 0), 0.14, 0.9, 8, lie))
    for x, y, sc, i in ((-1.05, -0.62, 1.5, 11), (0.52, -0.55, 1.25, 11), (1.15, -0.45, 1.2, 11), (-0.62, -0.95, 1.1, 11), (0.08, -0.88, 0.95, 11), (-1.4, 0.4, 1.7, 8), (1.5, 1.6, 1.2, 7)):
        mark(i, prop("fern_02", (x, y, lie(x, y) - 0.03), (0, 0, rng.uniform(0, 360)), sc, centre=True))
    leaves = flat("#5d7f28", 0.8, vary=0.30, bump=0.3)
    for (x, y, z), n, sp in (((-1.0, 0.3, 2.66), 420, (0.75, 0.4, 0.26)), ((0.85, 0.2, 2.80), 420, (0.8, 0.4, 0.24)), ((-0.1, 0.9, 2.92), 260, (0.9, 0.4, 0.18))):  # boughs hang into the picture
        v, f = [], []
        for _ in range(n):
            p = Vector((x + rng.gauss(0, sp[0]) * 0.8, y + rng.gauss(0, sp[1]), z + rng.gauss(0, sp[2])))
            w = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(-0.6, 0.6))).normalized()
            u = w.cross(Vector((rng.gauss(0, 1), rng.gauss(0, 1), 1))).normalized()
            l = rng.uniform(0.05, 0.10)
            b = len(v)
            v += [p, p + w * l * 0.4 + u * l * 0.34, p + w * l, p + w * l * 0.4 - u * l * 0.34]
            f.append((b, b + 1, b + 2, b + 3))
        mark(10, mesh("leaves", v, f, leaves))
    # the road below in the light, with those who pass
    z = lie(0, 10)
    mark(5, mesh("road", [(x, 10.2 + 0.25 * math.sin(x * 0.5) + s * 1.3, z + 0.08) for x in np.linspace(-14, 14, 40) for s in (-1, 1)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(39)], scan("brown_mud_03", 1.6, tint="#d8b070", mix=0.5, bright=1.9), True))
    raiders((1.55, 10.1, z + 0.08), 4, scale=1.12)
    for x, y, h_ in ((-7, 15, 8), (-3.6, 17, 9), (1.4, 18.5, 9), (5.0, 16.5, 9), (8.4, 15, 8), (-1.0, 23, 11), (4, 24, 11), (-6, 24, 11)):
        fir((x, y, lie(x, y)), h_, 3 if y < 19 else 2, int(x * 2))
    sky("belfast_sunset_puresky", 0.30, 150)
    light("AREA", (2, 6, 9), (1.0, 10.5, z), 2600, (1.0, 0.84, 0.54), 3)
    hero = seen(10)
    only(light("AREA", (-1.7, -2.0, 2.7), (-0.2, 0, 1.3), 74, (1.0, 0.84, 0.56), 0.55), hero)
    only(light("AREA", (1.7, 2.0, 2.7), (-0.2, 0, 1.4), 105, (0.80, 0.92, 0.80), 0.8), hero)
    light("AREA", (-3, -2, 5), (0, 2, 1), 60, (0.62, 0.78, 0.70), 2)
    camera((-0.10, -4.4, 1.66), (0.02, 0.2, 1.36), 58)
    return {"back": {"at": (0.70, 0.48), "reach": 0.75, "light": "#f4e2a0", "dark": "#38584a"}, "mist": {"from": 14, "to": 45, "curve": 1.0, "most": 0.28}, "rays": [((0.80, 0.0), 1.1, 105, 0.10, "#fff0b0")], "canvas": "#2c3018", "darks": "#101c1a", "saturation": 1.15,
            "brush": {2: 0.8, 3: 0.65, 4: 0.7, 5: 0.6, 6: 0.65, 7: 0.5, 8: 0.3, 9: 0.5}}


def raiders(at, n, index=8, scale=1.0, banner=True):
    """The Mesnada on the march, seen from the side: dark cloaks, hoods and spears, and their banner with a raven."""
    x, y, z = at
    objs, spots = folk("m-raider", dict(at=(0, 0, 0), turn=-74, coat="#3a2c38", hose="#241e22", length=0.50, sleeves=1.5, carved=0.8, hood="#2a2430", boots=0.35, undersleeve="#4a4450", gloves="#3a2a20",
        pose={"hips": (5, 0, 0), "chest": (6, 0, 0)}, step={"L": ((0.12, -0.30, 0.09), (0.15, -1.6, 0.6)), "R": ((-0.12, 0.30, 0.15), (-0.14, -1.4, 0.5))}, reach={"R": ((-0.34, -0.30, 1.22), (-0.8, 0.2, 0.8))}, hand={"R": GRIP}, palm={"R": ((0.15, -0.8, 0.45), (0.9, 0.2, 0))}), index)
    g = spots["grip.R"]
    for k in range(n):
        at_ = Vector((x + (k - (n - 1) / 2) * 0.92 * scale, y + 0.35 * (k % 2), z))
        for o in objs:
            if o.type != "EMPTY":
                c = link(o.copy())
                c.matrix_world = Matrix.Translation(at_) @ Matrix.Scale(scale, 4) @ o.matrix_world
        if k != 1:
            spear((at_.x + g.x * scale, at_.y + g.y * scale, z), (at_.x + (g.x - 0.05) * scale, at_.y + g.y * scale, z + 2.6 * scale), index, 0.024 * scale, 0.34 * scale)
    for o in objs:
        bpy.data.objects.remove(o)
    if banner:
        px = x - (n - 1) / 2 * 0.92 * scale + 0.80 * scale
        mark(index, tube([(px, y - 0.2, z), (px, y - 0.2, z + 3.3 * scale)], 0.035 * scale, oak(0.5)))
        g = flag((px, y - 0.26, z + 3.25 * scale), 1.05 * scale, 1.35 * scale, "#1c1a22", None, raven_sign, 0.06, 0, True, index + 1, sign_colour="#c9402c")


# ---- Exploradores ----
def scouts():
    """Two scouts on a ledge at first light. One shades the eyes, the other points: the fires of the Mesnada fill the valley."""
    _, a = folk("m-scout", dict(at=(-0.38, 0.0, 0.02), turn=150, coat="#7a4a24", hose="#4a4034", length=0.36, sleeves=1.3, carved=0.8, hood="#2c5a6a", cape="#2c5a6a", cape_long=0.98, cape_wide=2.3, wind=(0.9, 0.3, 0), belt=False,
        pose={"hips": (4, 0, 0), "chest": (4, 0, 0), "neck": (2, -4, 0), "head": (4, -14, 0), "collar.R": (0, 0, 6)}, step={"L": ((0.22, -0.16, 0.09), (0.3, -1.5, 0.8)), "R": ((-0.16, 0.10, 0.09), (-0.3, -1.4, 0.4))},
        reach={"R": ((-0.105, -0.24, 1.665), (-0.95, -0.10, 1.45)), "L": ((0.42, -0.30, 1.16), (0.9, 0.2, 0.9))}, hand={"R": FLAT, "L": GRIP}, palm={"R": ((0.95, -0.20, 0.05), (0.0, 0.1, -1)), "L": ((-0.1, -0.8, 0.5), (-0.9, 0, 0))}), 12)
    g = a["grip.L"]
    mark(14, tube([(g.x - 0.02, g.y, 0.0), (g.x + 0.02, g.y, 2.02)], 0.018, oak(1.1), res=10, taper=[0.9, 1.15]))
    _, b = folk("m-scout-low", dict(at=(0.56, 0.36, -0.40), turn=200, coat="#5a6a30", hose="#5a4630", length=0.32, sleeves=1.3, carved=0.8, hood="#a8501e",
        pose={"hips": (12, 0, 0), "belly": (8, 0, 0), "chest": (8, 0, 0), "neck": (-6, 0, 0), "head": (-10, 0, 0)}, step={"L": ((0.16, -0.40, 0.50), (0.25, -1.2, 1.2)), "R": ((-0.13, 0.42, 0.50), (-0.16, -0.9, 0.0))},
        reach={"R": ((-0.30, -0.62, 1.40), (-0.9, 0.0, 1.05)), "L": ((0.20, -0.46, 0.96), (0.8, 0.0, 0.8))}, hand={"R": dict(index=(2, 3, 2), middle=(70, 80, 40), ring=(75, 85, 40), little=(78, 85, 40), thumb=(20, 20, 20)), "L": RELAX}, palm={"R": ((0.0, -1, 0.02), (0.3, 0, -1))}), 15)
    # the ledge
    rock = scan("rocky_trail", 1.5, tint="#8a7a72", mix=0.55, bright=0.95, sat=0.8, bump=1.0)
    edge = lambda x: 0.62 + 0.20 * math.sin(x * 2.1 + 0.5) + 0.10 * math.sin(x * 5)
    v = lambda x, y: (0.0 if y < edge(x) else -3.2 * min(1, (y - edge(x)) / 0.35)) + 0.05 * math.sin(x * 4) * math.sin(y * 3)
    l = ground((9, 5.4), rock, (0, 0.4, 0), 0.10, 1.6, 8, v)
    mark(10, l)
    for x, y, s, t in ((-0.66, 0.42, 0.34, 0), (1.18, 0.34, 0.42, 40), (-1.45, 0.20, 0.55, 70), (0.10, 0.62, 0.22, 20)):
        o = ball((x, y, 0.02), s, rock, 24, 0.62)
        t_ = bpy.data.textures.new("r", "VORONOI")
        t_.noise_scale = 0.5
        mod(o, "DISPLACE", texture=t_, strength=s * 0.7, mid_level=0.4, texture_coords="GLOBAL")
        mark(11, o)
    for k in range(26):
        prop("grass_medium_01", (rng.uniform(-1.7, 1.7), rng.uniform(-0.9, 0.45), 0), (0, 0, rng.uniform(0, 360)), rng.uniform(0.8, 1.5), rng.choice(("tall_a_LOD1", "tall_b_LOD1")), centre=True, index=9)
    # the valley with its fires and tents
    low = -9.0
    land = lambda x, y: low + 0.4 * math.sin(x * 0.2) + (0.34 * max(0, abs(x) - 13 - 0.10 * y) ** 1.2 if y > 5 else 0) + (0.06 * max(0, y - 62) ** 1.25)
    mark(4, ground((130, 110), scan("leafy_grass", 7.0, tint="#4a4a4e", mix=0.6, bright=0.75), (0, 62, 0), 0.4, 0.25, 8, land))
    river = [(x + 8 + 3 * math.sin(y * 0.12), y, low + 0.45) for y, x in zip(np.linspace(14, 90, 40), np.linspace(-1, 6, 40))]
    m = water((1, 1), (0, 0, 0), "#9ab0c4", 0.2, 1.0).data.materials[0]
    mark(5, mesh("river", [p for x, y, z in river for p in ((x - 1.0, y, z), (x + 1.0, y, z))], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(39)], m, True))
    bpy.data.objects.remove(next(o for o in bpy.context.scene.objects if o.name.startswith("water")))
    tents, fires = [], []
    r = random.Random(5)
    for k in range(84):
        y = r.uniform(19, 62)
        x = r.uniform(-0.24, 0.17) * y
        z = land(x, y)
        s = r.uniform(0.85, 1.3)
        c = ("#4a3a44", "#5a4038", "#3a3442")[k % 3]
        o = lathe([(1.15 * s, 0), (1.10 * s, 0.35 * s), (0.10 * s, 1.75 * s), (0.0005, 2.0 * s)], cloth(c), (x, y, z), 10)
        tents.append(o)
        if k % 2 == 0:
            fx, fy = x + r.uniform(-1.8, 1.8), y - r.uniform(1.4, 2.4)
            flame((fx, fy, land(fx, fy) + 0.1), 1.55 * (0.75 + y / 60), 0.40 * (0.75 + y / 60), 8, 0)
            light("POINT", (fx, fy - 0.3, land(fx, fy) + 1.3), power=150, colour=(1, 0.46, 0.14), size=0.3)
    mark(6, tents)
    for x, y in ((-4.6, 26), (0.9, 31), (4.6, 38)):
        z = land(x, y)
        mark(7, tube([(x, y, z), (x, y, z + 5.2)], 0.09, oak(0.4)))
        flag((x, y - 0.15, z + 5.1), 2.3, 2.9, "#16141c", None, raven_sign, 0.12, 0, True, 7, sign_colour="#d8452c")
    mark(2, ground((200, 40), scan("rocky_trail", 9.0, tint="#6a6488", mix=0.7, bright=0.9), (0, 122, 0), 1.0, 0.2, 7, lambda x, y: 3 + 9 * abs(math.sin(x * 0.062 + 0.5)) ** 1.4 + 3.0 * abs(math.sin(x * 0.17)) - 0.02 * (y - 122) ** 2))
    sky("belfast_sunset_puresky", 0.40, 150)
    light("SUN", (0, 0, 9), (-9, -6.0, 6.5), 1.6, (1.0, 0.62, 0.40), size=1.0)
    hero = seen(9)
    only(light("AREA", (-2.2, -2.3, 2.6), (-0.1, 0, 1.0), 84, (1.0, 0.80, 0.56), 0.7), hero)
    only(light("AREA", (1.8, 3.0, 2.8), (-0.1, 0.1, 1.1), 170, (1.0, 0.62, 0.36), 0.8), hero)
    only(light("AREA", (2.6, -2.0, 2.0), (0, 0, 1.0), 26, (0.52, 0.64, 1.0), 1.0), hero)
    camera((-0.04, -4.5, 2.50), (0.0, 0.3, 1.20), 55)
    return {"back": {"at": (0.72, 0.24), "reach": 0.95, "light": "#ffb878", "dark": "#4a5a8c"}, "mist": {"from": 30, "to": 140, "curve": 0.85, "most": 0.62}, "canvas": "#3a2c34", "darks": "#1a1c38", "bloom": 0.5, "saturation": 1.18,
            "brush": {2: 0.9, 4: 0.75, 5: 0.6, 6: 0.45, 7: 0.3, 8: 0.2, 9: 0.5}}


# ---- Salvoconducto ----
def charter(w=0.62, h=0.80):
    """A sheet of parchment that wants to roll at both ends: a painted open gate, a border, a great seal. No writing."""
    n = 560
    y, x = np.mgrid[0:n, 0:n] / n
    c = np.zeros((n, n, 3))
    c[:] = srgb("#f0dcae")
    ink, red, blue, au = (np.array(srgb(k)) for k in ("#5a3214", "#a01c22", "#1f4d8c", "#d9992c"))

    def lay(mask, col):
        c[mask] = col
    e = np.minimum(np.minimum(x, 1 - x) * w / h, np.minimum(y, 1 - y))
    lay((e > 0.045) & (e < 0.085), blue)
    t = np.where(np.minimum(x, 1 - x) * w / h < np.minimum(y, 1 - y), y * h / w, x)
    lay((e > 0.052) & (e < 0.078) & (np.abs(np.sin(t * 46)) > 0.55), au)
    lay((np.abs(e - 0.045) < 0.004) | (np.abs(e - 0.085) < 0.004), ink)
    # the gate with two towers, its doors open to a road
    u, v = (x - 0.5) * w / h * 1.55, (0.47 - y) * 1.55
    a = np.abs(u)
    lay((a < 0.30) & (np.abs(v) < 0.20), red * 0.9 + 0.02)
    lay((a > 0.17) & (a < 0.33) & (v > -0.20) & (v < 0.30), blue)
    lay((a > 0.15) & (a < 0.35) & (v > 0.30) & (v < 0.36) & (np.abs((a - 0.25) % 0.08 - 0.04) > 0.018), blue)
    lay((a < 0.15) & (v > 0.20) & (v < 0.25) & (np.abs(u % 0.07 - 0.035) > 0.014), red * 0.9 + 0.02)
    door = (a < 0.115) & (v > -0.20) & ((v < 0.0) | (np.hypot(u, v) < 0.115))
    lay(door, np.array(srgb("#f8edc8")))
    lay(door & (a < 0.030 + 0.30 * np.clip(-v, 0, 1)) & (v < -0.02), au)
    lay((np.hypot(u, v - 0.055) < 0.034) & door, au)
    lay((np.abs(a - 0.25) < 0.018) & (np.abs(v - 0.14) < 0.055), np.array(srgb("#f0dcae")))
    lay((a < 0.40) & (v < -0.20) & (v > -0.225), ink)
    for k in range(3):  # laurel under it
        for s in (-1, 1):
            for i in range(6):
                q = np.hypot((u - s * (0.05 + i * 0.052)) * 1.0, (v + 0.285 + 0.010 * math.sin(i)) * (2.4 if (i + k) % 2 else 1.6))
                lay(q < 0.020, np.array(srgb("#4c7a34")))
    r = np.random.default_rng(3)
    for _ in range(40):
        px, py, s = *r.random(2), r.uniform(0.03, 0.18)
        c *= (1 + r.uniform(-0.14, 0.07) * np.exp(-((x - px) ** 2 + (y - py) ** 2) / s ** 2))[..., None]
    c *= (0.72 + 0.28 * np.clip(e / 0.05, 0, 1))[..., None]
    im = bpy.data.images.new("charter", n, n, float_buffer=True)
    im.pixels.foreach_set(np.dstack([c[::-1], np.ones((n, n))]).astype(np.float32).ravel())
    im.pack()
    m = bpy.data.materials.new("charter")
    m.use_nodes = True
    b, tx = m.node_tree.nodes["Principled BSDF"], m.node_tree.nodes.new("ShaderNodeTexImage")
    tx.image = im
    m.node_tree.links.new(tx.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.7
    rows, cols = 90, 30
    vv, uv = [], []
    for j in range(rows + 1):
        t = j / rows
        z, yy = h * (0.5 - t), 0.0
        for s, q in ((1, 0.09 - t), (-1, t - 0.93)):
            if q > 0:
                rr = 0.030 if s > 0 else 0.026
                k = q / (0.09 if s > 0 else 0.07) * 4.6
                z = s * (h * (0.41 if s > 0 else 0.43) + rr * math.sin(k))
                yy = -rr * (1 - math.cos(k))
        for i in range(cols + 1):
            p = i / cols
            vv.append(((p - 0.5) * w, yy + 0.030 * math.sin(p * math.pi) * -1 + 0.008 * math.sin(p * 9 + t * 5), z))
            uv.append((p, 1 - t))
    f = [(j * (cols + 1) + i, (j + 1) * (cols + 1) + i, (j + 1) * (cols + 1) + i + 1, j * (cols + 1) + i + 1) for j in range(rows) for i in range(cols)]
    o = mesh("charter", vv, f, m, True)
    l = o.data.uv_layers.new()
    for p in o.data.polygons:
        for k in p.loop_indices:
            l.data[k].uv = uv[o.data.loops[k].vertex_index]
    mod(o, "SOLIDIFY", thickness=0.004, offset=0)
    return o


def seal(at, r, turn=0):
    """Red wax with a raised rim and a key pressed in, on two ribbons."""
    wax = flat("#b3161c", 0.24, bump=0.12, bump_scale=9, coat=0.7)
    n, rings = 90, 40
    v = []
    for j in range(rings + 1):
        for i in range(n):
            a = 2 * math.pi * i / n
            q = j / rings
            edge = 1 + 0.055 * math.sin(a * 5 + 1) + 0.035 * math.sin(a * 9)
            x, z = q * r * math.cos(a) * (edge if q > 0.75 else 1 + (edge - 1) * max(0, (q - 0.6) / 0.15)), q * r * math.sin(a) * (edge if q > 0.75 else 1 + (edge - 1) * max(0, (q - 0.6) / 0.15))
            h = 0.16 + 0.10 * math.exp(-((q - 0.86) / 0.09) ** 2) - (0.16 if q > 0.985 else 0)
            h += 0.045 * math.exp(-((q - 0.68) / 0.025) ** 2)
            u, w = x / r, z / r
            key = min(abs(math.hypot(u, w - 0.30) - 0.155) - 0.045, max(abs(u) - 0.048, abs(w + 0.13) - 0.30), max(abs(u - 0.12) - 0.10, abs(w + 0.36) - 0.045), max(abs(u - 0.10) - 0.08, abs(w + 0.22) - 0.040))
            h += 0.085 * max(0, min(1, -key / 0.03 + 0.3))
            v.append((x, -h * r, z))
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(rings) for i in range(n)]
    o = mesh("seal", v, f, wax, True)
    mod(o, "SOLIDIFY", thickness=0.02, offset=-1)
    o.location, o.rotation_euler = at, (0, math.radians(turn), 0)
    return o


def safe_conduct():
    """Somebody on the road holds up a sealed letter, and the crossed halberds of the gate open."""
    _, a = folk("m-envoy", dict(at=(-0.02, 0.45, 0.0), turn=0, coat="#24508f", hose="#4a4034", length=0.52, sleeves=1.35, carved=0.9, hat="felt", hat_colour="#8a1a20", hat_up=0.128, undersleeve="#efe2c4", cape="#6a4a2c", cape_long=1.1, beard="#6a4426",
        pose={"chest": (0, 0, 0), "neck": (4, 0, 0), "head": (8, 0, 0)}, reach={"R": ((-0.37, -0.40, 1.32), (-0.9, 0.1, 0.95)), "L": ((0.33, -0.40, 1.32), (0.9, 0.1, 0.95))},
        hand={"R": dict(index=(40, 50, 25), middle=(45, 55, 25), ring=(50, 60, 28), little=(55, 60, 30), thumb=(-8, 5, 5)), "L": dict(index=(40, 50, 25), middle=(45, 55, 25), ring=(50, 60, 28), little=(55, 60, 30), thumb=(-8, 5, 5))},
        palm={"R": ((0.55, -0.55, 0.15), (0.25, 0.85, 0.0)), "L": ((-0.55, -0.55, 0.15), (-0.25, 0.85, 0.0))}))
    mid = (a["palm.R"] + a["palm.L"]) / 2
    s = charter(0.66, 0.84)
    s.location = (mid.x - 0.02, mid.y - 0.030, mid.z - 0.335)
    s.rotation_euler = (math.radians(-5), 0, 0)
    mark(15, s)
    foot = s.location + Vector((-0.10, -0.075, -0.30))
    red = cloth("#a01c22")
    for x0, x1, l in ((-0.03, -0.075, 0.30), (0.03, 0.065, 0.26)):
        p = [(foot.x + x0, foot.y + 0.01, foot.z + 0.05), (foot.x + (x0 + x1) / 2, foot.y - 0.02, foot.z - l * 0.4), (foot.x + x1, foot.y - 0.03, foot.z - l)]
        line = smooth_path(p, 6)
        v = [q + Vector((dx, 0, 0)) for q in line for dx in (-0.026, 0.026)]
        v[-1].z -= 0.03
        v[-2].z += 0.01
        o = mesh("ribbon", v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(line) - 1)], red)
        mod(o, "SOLIDIFY", thickness=0.005, offset=0)
        mark(16, o)
    mark(17, seal((foot.x, foot.y - 0.015, foot.z + 0.015), 0.128, 8))
    # two guards at the sides behind, their halberds open like a door
    for sx, name in ((-1, "m-guard-l"), (1, "m-guard-r")):
        _, g = folk(name, dict(at=(sx * 1.10, 1.75, 0.0), turn=-sx * 26, coat="#5a626e", hose="#3a3a40", length=0.46, sleeves=1.3, carved=0.8, hat="kettle", undersleeve="#7c8088", coif="#8a8f98",
            pose={"head": (4, 0, 0)}, reach={"R" if sx > 0 else "L": ((-sx * 0.34, -0.30, 1.30), (-sx * 0.9, 0.2, 0.9))}, hand={"R": GRIP, "L": GRIP}, palm={"R" if sx > 0 else "L": ((sx * 0.1, -0.8, 0.5), (sx * 0.95, 0.1, 0))}), 9)
        p = g["grip.R" if sx > 0 else "grip.L"]
        halberd((p.x + sx * 0.02, p.y, 0.0), (p.x + sx * 0.02, p.y, 2.16), (0, -1, 0), 10)
    # the gate stands open, the day is behind it
    CHUNK[0] = 1.25
    st, dressed = stone(1.8, 0.62), stone(1.5, 0.92)
    hole = inside_arch(1.05, 2.05, 0.25, 0.30)
    w = wall(9, 5.4, st, 0.28, 0.48, 0.5, hole=hole)
    w.location = (0, 3.2, 0)
    ar = voussoirs(1.05, 2.05, dressed, 0.25, 0.32, 0.9, y=-0.12, n=15)
    ar.location = (0, 3.2, 0)
    CHUNK[0] = 1.0
    mark(4, w)
    mark(6, ar)
    for sx in (-1, 1):
        mark(5, pieces("door", [((sx * (1.0 - 0.02 * k), 4.15 + k * 0.17, 1.35), (0.035, 0.080, 1.35), None) for k in range(6)], oak(0.7), 0.008))
    mark(4, cobbles((-3.0, 3.0, -1.4, 5), 0.14, stone(1.4, 0.60, tint="#8d8a80", mix=0.6)))
    land = lambda x, y: -0.05 + 0.05 * max(0, y - 8)
    mark(2, ground((60, 60), scan("leafy_grass", 3.0, tint="#7c9034", mix=0.5, bright=1.1), (0, 35, 0), 0.2, 0.5, 6, land))
    way = lambda y: 0.9 * math.sin((y - 5) * 0.22)
    mark(3, mesh("road", [(way(y) + s_ * 0.85, y, land(0, y) + 0.09) for y in np.linspace(4, 46, 50) for s_ in (-1, 1)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(49)], scan("brown_mud_03", 1.6, tint="#e0bc80", mix=0.6, bright=2.0), True))
    for x, y, h in ((-3.4, 15, 4.5), (3.0, 18, 4.8), (-2.4, 27, 5), (5.0, 28, 5)):
        leafy((x, y, land(x, y) - 0.1), h, 3, "#6c8a2e")
    sky("belfast_sunset_puresky", 0.45, 60)
    light("SUN", (0, 0, 9), (3.4, -5.0, 6.0), 4.2, (1.0, 0.84, 0.56), size=1.0)
    hero = seen(9)
    only(light("AREA", (-1.6, -2.3, 2.5), (-0.05, 0.1, 1.15), 74, (1.0, 0.82, 0.56), 0.6), hero)
    only(light("AREA", (1.7, 2.4, 2.9), (0, 0.5, 1.3), 110, (0.62, 0.74, 1.0), 0.9), hero)
    light("AREA", (0.3, -3.4, 1.0), (0, 0.2, 1.1), 7, (1.0, 0.85, 0.7), 1.0)
    camera((-0.04, -4.0, 1.50), (-0.02, 0.2, 1.16), 60)
    return {"back": {"at": (0.5, 0.35), "reach": 0.8, "light": "#f6d692", "dark": "#4a86b4"}, "mist": {"from": 14, "to": 60, "curve": 0.9, "most": 0.48}, "canvas": "#3a3024", "darks": "#161c30", "bloom": 0.3, "saturation": 1.18, "exposure": 0.88, "contrast": 0.45,
            "brush": {2: 0.85, 3: 0.8, 4: 0.7, 5: 0.65, 6: 0.55, 9: 0.45}}


def build(part):
    return {"alarm-bell": alarm_bell, "levy": levy, "ambush": ambush, "scouts": scouts, "safe-conduct": safe_conduct}[part]()
