"""What several cards of the expansion share: dressed people, trees, houses, flags, fire, tools and light.

Built on the kit and the people of `../devcards`. Metres, Z up, the camera looks towards +Y. A person at turn 0 faces the camera,
and `turn=90` faces the right side of the card.
"""
from kit import *
from people import *
from arms import sword  # noqa: F401  (for the scenes)
from buildings import cobbles, dove, timber_wall, turf, window  # noqa: F401
from monopoly import coins, heap, stack, tufts  # noqa: F401
from roads import mallet  # noqa: F401

CLOTH_VERSION = 10  # a change below that changes the clothes: they are kept between runs


def cloth(colour, sheen=0.15):
    return flat(colour, 0.88, bump=0.35, bump_scale=42, sheen=sheen)


def fired(colour="#b4502c"):
    """Bricks: rough, no two of one colour."""
    return flat(colour, 0.85, bump=0.9, bump_scale=26, vary=0.28)


def oak(bright=0.95, size=0.9):
    return scan("rough_wood", size, tint="#8a5a2c", mix=0.7, bright=bright)


def leather(bright=0.7, tint=None):
    return scan("brown_leather", 0.5, bright=bright, tint=tint, mix=0.85 if tint else 0)


def steel(rough=0.28):
    return flat("#b9bfc9", rough, 1.0, 0.10, 9)


def iron():
    return flat("#3a3634", 0.45, 0.8, 0.3, 14)


def gold(vary=0.0):
    return flat("#e6ac3c", 0.24, 1.0, 0.08, 30, vary=vary)


def stone(size=1.6, bright=0.9, **k):
    return scan("medieval_wall_01", size, bright=bright, **({"sat": 0.7, "vary": 0.18, "bump": 0.8} | k))


# ---- people ----
def frame_of(z, y):
    """A turn whose Z is `z` and whose Y is as near to `y` as it can be."""
    z = Vector(z).normalized()
    y = Vector(y)
    y = (y - z * y.dot(z)).normalized()
    return Matrix((y.cross(z), y, z)).transposed().to_4x4()


def stand(o, at, z, y, scale=1.0):
    o.matrix_world = Matrix.Translation(at) @ frame_of(z, y) @ Matrix.Scale(scale, 4)
    return o


def hood(centre, turn, colour, open_=50, tail=True, cape=True, neck=None, up=None, back=None, size=1.0):
    """A hood with an open front, a rolled edge and a point that falls to the back. `turn` maps Z up, -Y front."""
    m = cloth(colour)
    rx, ry, rz = 0.112, 0.138, 0.152
    n, k = 56, 36
    front = Vector((0, -1, -0.16)).normalized()
    v, f, seen_ = [], [], []
    for j in range(k + 1):
        th = math.pi * j / k
        for i in range(n):
            a = 2 * math.pi * i / n
            d = Vector((math.sin(th) * math.cos(a), math.sin(th) * math.sin(a), math.cos(th)))
            r = Vector((d.x * rx, d.y * ry, d.z * rz))
            ang = math.degrees(d.angle(front))
            seen_.append(ang)
            r += Vector((0, -1, 0)) * 0.050 * max(0, 1 - max(0, ang - open_) / 38) ** 2   # the edge reaches past the brow
            r *= 1 + 0.018 * math.sin(a * 5 + th * 4) + (0.05 * max(0, d.z - 0.6) if d.y > -0.2 else 0)
            v.append(r)
    for j in range(k):
        for i in range(n):
            q = (j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n)
            c = sum((v[p] for p in q), Vector()) / 4
            if min(seen_[p] for p in q) > open_ - 3 and c.z > -rz * 0.93:
                f.append(q)
    o = mesh("hood", v, f, m, True)
    mod(o, "SOLIDIFY", thickness=0.010, offset=1)
    mod(o, "SUBSURF", levels=1, render_levels=1)
    side = Vector((1, 0, 0))
    upw = front.cross(side).normalized()
    rim = []
    for i in range(40):
        a = 2 * math.pi * i / 40
        d = front * math.cos(math.radians(open_ + 1)) + (side * math.cos(a) + upw * math.sin(a)) * math.sin(math.radians(open_ + 1))
        rim.append(Vector((d.x * rx, d.y * ry - 0.050, d.z * rz)))
    objs = [o, tube(rim, 0.011, m, closed=True, res=8)]
    if tail:
        objs.append(tube(smooth_path([(0, 0.06, 0.13), (0, 0.15, 0.14), (0, 0.22, 0.05), (0, 0.23, -0.10)], 6), 0.036, m, res=10, taper=[1.6 - 1.25 * i / 18 for i in range(19)]))
    for q in objs:
        q.matrix_world = Matrix.Translation(centre) @ turn @ Matrix.Scale(size, 4)
    if cape:
        c = lathe([(0.070, 0.085), (0.095, 0.045), (0.145, 0.010), (0.215, -0.035), (0.262, -0.105), (0.282, -0.175)], m, seg=72, sy=0.82, sub=1)
        for p in c.data.vertices:
            a = math.atan2(p.co.y, p.co.x)
            p.co.z += 0.013 * math.sin(a * 9) * max(0, -p.co.z / 0.17)
            if p.co.z < -0.16:
                p.co.z -= 0.022 * (1 if int((a + math.pi) / (2 * math.pi) * 24) % 2 else 0)  # cut in teeth
        mod(c, "SOLIDIFY", thickness=0.009)
        stand(c, neck, up, back, size)
        objs.append(c)
    return objs


def hat(kind, colour, size=1.0):
    """On its own: foot at the origin, up +Z, front -Y."""
    if kind == "straw":
        m = scan("thatch_roof_angled", 0.30, tint="#d8a448", mix=0.85, bright=2.0, sat=0.9)
        o = lathe([(0.225, -0.030), (0.205, -0.010), (0.155, 0.006), (0.112, 0.016), (0.106, 0.050), (0.096, 0.088), (0.066, 0.112), (0.02, 0.120), (0.0005, 0.121)], m, seg=56, sub=1)
        mod(o, "SOLIDIFY", thickness=0.006)
        return [o, tube([(0.110 * math.cos(a), 0.110 * math.sin(a), 0.030) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)], 0.010, cloth(colour), closed=True)]
    if kind == "kettle":  # an iron hat with a wide brim, for those who stand on the wall
        m = steel(0.30)
        o = lathe([(0.205, -0.062), (0.198, -0.048), (0.150, -0.018), (0.122, 0.000), (0.120, 0.040), (0.108, 0.088), (0.072, 0.128), (0.024, 0.146), (0.0005, 0.150)], m, seg=64, sub=1, sy=1.10)
        mod(o, "SOLIDIFY", thickness=0.005)
        band = tube([(0.1235 * math.cos(a), 0.136 * math.sin(a), 0.010) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)], 0.007, gold(), closed=True)
        nails = [ball((0.176 * math.cos(a), 0.194 * math.sin(a), -0.030), 0.0065, gold(), 10) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
        ridge = tube([(0, y, z) for y, z in ((-0.128, 0.03), (-0.112, 0.092), (-0.07, 0.134), (0, 0.153), (0.07, 0.134), (0.112, 0.092), (0.128, 0.03))], 0.006, m)
        return [o, band, ridge] + nails
    m = cloth(colour)
    if kind == "felt":  # a broad hat, turned up on one side, with a feather
        o = lathe([(0.215, -0.012), (0.195, 0.000), (0.150, 0.004), (0.114, 0.014), (0.112, 0.060), (0.100, 0.105), (0.060, 0.125), (0.0005, 0.122)], m, seg=56, sub=1)
        for p in o.data.vertices:
            r = math.hypot(p.co.x, p.co.y)
            if r > 0.13:
                p.co.z += (r - 0.13) * (0.75 * max(0, p.co.x / r) - 0.18 + 0.10 * math.sin(3 * math.atan2(p.co.y, p.co.x)))
        mod(o, "SOLIDIFY", thickness=0.007)
        q = [Vector(p) for p in ((0.10, -0.05, 0.02), (0.135, 0.00, 0.12), (0.13, 0.10, 0.20), (0.09, 0.22, 0.20))]
        fe = feather(smooth_path(q, 8))
        return [o, fe, tube([(0.116 * math.cos(a), 0.116 * math.sin(a), 0.024) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)], 0.009, leather(0.5), closed=True)]
    # "cap": a soft bonnet with a rolled edge
    roll = [Vector((0.102 * math.cos(a), 0.118 * math.sin(a), 0.006 * math.sin(a * 5))) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
    a = tube(roll, 0.021, m, closed=True, res=10)
    b = lathe([(0.098, 0.0), (0.114, 0.030), (0.110, 0.058), (0.078, 0.080), (0.0005, 0.086)], m, seg=48, sub=1)
    for p in b.data.vertices:
        p.co.x += p.co.z * 0.35
    return [a, b]


def feather(line, wide=0.026):
    """A quill with a vane on both sides, cut here and there."""
    v, f, n = [], [], len(line)
    for i, p in enumerate(line):
        t = i / (n - 1)
        way = (line[min(i + 1, n - 1)] - line[max(i - 1, 0)]).normalized()
        side = (way.cross(Vector((1, 0, 0))).normalized() + Vector((0.55, 0, 0))).normalized()
        w = wide * math.sin(math.pi * min(1, t * 0.93 + 0.07)) ** 0.6 * (0.72 if i in (9, 16) else 1)
        v += [p - side * w * 0.7 - way * w * 0.6, p, p + side * w - way * w * 0.6]
        if i:
            b = 3 * (i - 1)
            f += [(b, b + 1, b + 4, b + 3), (b + 1, b + 2, b + 5, b + 4)]
    o = mesh("feather", v, f, cloth("#efe4c8"))
    mod(o, "SOLIDIFY", thickness=0.003, offset=0)
    return o


def person(s, version):
    """A dressed figure from a table of wishes. It leaves empties called grip.L, grip.R, wrist.*, head and chest."""
    c = s.get("carved", 0.5)
    f = Figure(at=s.get("at", (0, 0, 0)), turn=s.get("turn", 0), pose=s.get("pose"), reach=s.get("reach"), step=s.get("step"), hand=s.get("hand"), palm=s.get("palm"),
               skin=s.get("skin", "#b57c58"), size=s.get("size", 1.0), carved=c)
    size = s.get("size", 1.0)
    coat = dress(f, cloth(s.get("coat", "#a5341f")), sleeves=s.get("sleeves", 1.55), length=s.get("length", 0.36), flare=s.get("flare", 0.13), grow=s.get("grow", 0.030), frames=s.get("frames", 16),
                 fold=s.get("fold", 0.06), thick=0.009)
    coat.name = "coat"
    f.region(["hips", "thigh", "shin"], 0.012, cloth(s.get("hose", "#5b4a34")), 1)
    boots = leather(s.get("boots", 0.6))
    shoe = f.region(["foot"], 0.020, boots, 0)  # closed and smooth: no toes
    bm = bmesh.new()
    bm.from_mesh(shoe.data)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    bmesh.ops.triangulate(bm, faces=[q for q in bm.faces if len(q.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(shoe.data)
    bm.free()
    mod(shoe, "REMESH", mode="VOXEL", voxel_size=0.012 * s.get("size", 1.0), use_smooth_shade=True)
    mod(shoe, "SMOOTH", factor=0.6, iterations=9)
    f.region(["shin"], 0.021, boots, 1)
    if s.get("gloves"):
        f.region(["hand", "index", "middle", "ring", "little", "thumb"], 0.004, leather(0.85, s["gloves"]), 1)
    under = cloth(s.get("undersleeve", "#e6d8b4"))  # a shirt, so that a wide sleeve never opens on nothing
    f.region(["arm"], 0.013, under, 1)
    if s.get("undersleeve"):
        f.region(["arm", "fore"], 0.014, under, 1)
    body = f.world.to_3x3()
    ahead = (body @ Vector((0, -1, 0))).normalized()
    hip, _ = f.bone("hips")
    if s.get("belt", True):
        z = (hip.to_3x3() @ Vector((0, 0, 1))).normalized()
        middle = hip @ Vector((0, 0, 0.06 * size))
        b = layer(coat, leather(0.5), 0.004 * size, 0.014 * size, [(middle + z * 0.026 * size, z), (middle - z * 0.026 * size, -z)])
        hit = min((v.co for v in b.data.vertices), key=lambda p: -(p - middle).dot(ahead) + 3 * abs((p - middle).dot(ahead.cross(z))))
        q = box((0, 0, 0), (0.066, 0.020, 0.060), gold(), bev=0.006)
        q.matrix_world = Matrix.Translation(hit + ahead * 0.012 * size - z * (hit - middle).dot(z)) @ frame_of(z, -ahead) @ Matrix.Scale(size, 4)
    if s.get("apron"):
        apron(coat, f, leather(s.get("apron_light", 0.95), s["apron"]), size)
    # the head: its own up and front
    m, _ = f.bone("head")
    up = (m.to_3x3() @ Vector((0, 0, 1))).normalized()
    x = m.to_3x3() @ Vector((1, 0, 0))
    front = up.cross(x).normalized()
    look = s.get("pose", {}).get("head", (0, 0, 0))[1] + s.get("pose", {}).get("neck", (0, 0, 0))[1] + s.get("pose", {}).get("chest", (0, 0, 0))[1] + s.get("pose", {}).get("belly", (0, 0, 0))[1]
    hint = body @ (Matrix.Rotation(math.radians(look), 3, "Z") @ Vector((0, -1, 0)))
    if front.dot(hint) < 0:
        front = -front
    hs = size * (1 + 0.20 * c)
    here = m.translation
    middle = here + (up * 0.105 + front * 0.018) * hs
    turn = frame_of(up, -front)
    neck = f.bone("neck")[0].translation
    chest = f.bone("chest")[0].to_3x3() @ Vector((0, 0, 1))
    if s.get("hood"):
        hood(middle, turn, s["hood"], s.get("open", 50), s.get("tail", True), True, neck + chest * 0.012, (chest + Vector((0, 0, 0.5))).normalized(), -ahead, hs)
    elif s.get("coif"):
        f.region(["head"], 0.010, cloth(s["coif"]), 1, cut=_brow(m, front, here, hs))
    else:
        side = up.cross(front).normalized()
        colour = flat(s.get("hair") or s.get("beard") or ("#4a2c18", "#7a4a22", "#2a1c14", "#8a5a30")[sum(s.get("coat", "").encode()) % 4], 0.8, vary=0.3, bump=0.8, bump_scale=60)
        f.region(["head"], 0.012, colour, 1, cut=_brow(m, front, here, hs))
        nape = [here + (side * (0.082 * math.cos(t)) - front * (0.078 * math.sin(t) - 0.012) + up * (0.075 - 0.030 * math.sin(t))) * hs for t in np.linspace(-0.15, math.pi + 0.15, 16)]
        tufts(nape, 0.028 * hs, colour, 1500, down=1.3)
    if s.get("hat"):
        for o in hat(s["hat"], s.get("hat_colour", "#7a1c16"), 1.0):
            o.matrix_world = Matrix.Translation(here + up * s.get("hat_up", {"kettle": 0.165, "felt": 0.150, "straw": 0.140}.get(s["hat"], 0.148)) * hs + front * 0.012 * hs) @ turn @ Matrix.Rotation(math.radians(s.get("hat_tilt", 0)), 4, "X") @ Matrix.Scale(hs * s.get("hat_size", 1.0), 4) @ o.matrix_world
    if s.get("beard"):
        side = up.cross(front).normalized()
        chin = here + front * 0.018 * hs
        line = [chin + (side * (0.064 * math.cos(t)) + front * (0.040 + 0.052 * math.sin(t)) + up * (0.045 - 0.050 * math.sin(t))) * hs for t in np.linspace(0.12, math.pi - 0.12, 16)]
        tufts(line, 0.024 * hs, flat(s["beard"], 0.8, vary=0.3), 1700, down=s.get("beard_down", 1.2))
    if s.get("cape"):
        L, R = f.rig_state["arm.L"][0], f.rig_state["arm.R"][0]
        over = Vector((0, 0, 0.075 * size))
        pts = [L + ahead * 0.10 * size + over, L + over * 1.1, neck - ahead * 0.10 * size + Vector((0, 0, 0.03)), R + over * 1.1, R + ahead * 0.10 * size + over]
        cape(pts, s.get("cape_long", 1.05) * size, cloth(s["cape"]), [f.body, coat], wide=s.get("cape_wide", 2.0), frames=20, wind=s.get("wind", (0.2, 0.2, 0)), folds=6, deep=0.10, stiff=9)
    f.hide_skin(["hips", "belly", "chest", "collar", "arm", "thigh", "shin", "foot"])  # last: region() counts on a whole body
    for side_ in "LR":
        b, _ = f.bone(f"hand.{side_}")
        way = (b.to_3x3() @ Vector((0, 0, 1))).normalized()
        grow = size * (1 + 0.28 * c)
        for name, at in (("grip", b.translation + way * 0.085 * grow + f.rig_state[f"palm.{side_}"] * 0.030 * grow), ("wrist", b.translation), ("palm", b.translation + way * 0.085 * grow + f.rig_state[f"palm.{side_}"] * 0.012 * grow)):
            e = link(bpy.data.objects.new(f"{name}.{side_}", None))
            e.location = at
    for name, at in (("head", middle), ("chest", neck)):
        e = link(bpy.data.objects.new(name, None))
        e.location = at


def _brow(m, front, here, hs):
    """A coif: the head without the face."""
    inv = m.inverted()

    def cut(p):
        d = (p - here)
        up = (inv @ p).z
        return up < -0.02 or (d.dot(front) > 0.040 * hs and up < 0.150 * hs)
    return cut


def layer(coat, mat, out, thick, cuts):
    """A part of the coat once more, a little outside it. Everything beyond the `cuts` (place, way out) goes away."""
    bm = bmesh.new()
    bm.from_mesh(coat.data)
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * out
    for at, no in cuts:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=at, plane_no=no, clear_outer=True)
    left, best = set(bm.verts), []  # the largest piece only: a sleeve at the same height is no belt
    while left:
        todo = [left.pop()]
        piece = list(todo)
        while todo:
            for e in todo.pop().link_edges:
                for v in e.verts:
                    if v in left:
                        left.remove(v)
                        todo.append(v)
                        piece.append(v)
        best = max(best, piece, key=len)
    keep = set(best)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in keep], context="VERTS")
    me = bpy.data.meshes.new("layer")
    bm.to_mesh(me)
    bm.free()
    me.materials.clear()
    me.materials.append(mat)
    me.shade_smooth()
    o = link(bpy.data.objects.new("layer", me))
    mod(o, "SOLIDIFY", thickness=thick, offset=1)
    mod(o, "SUBSURF", levels=1, render_levels=1)
    return o


def apron(coat, f, mat, size):
    """Leather over the front of the coat: the back away, the top at the chest, sides that run out to the hem."""
    w, turn = f.world, f.world.to_3x3()
    return layer(coat, mat, 0.020 * size, 0.010 * size, [(w @ Vector(at), turn @ Vector(no)) for at, no in
                 (((0, 0.0, 1), (0, 1, 0)), ((0, 0, 1.29), (0, 0, 1)), ((0.125, 0, 1.29), (1, 0, 0.13)), ((-0.125, 0, 1.29), (-1, 0, 0.13)))])


def folk(name, wishes, index=12):
    """A person from the cache, and where the hands and the head are."""
    objs = kept(name, person, wishes, CLOTH_VERSION)
    rng.seed(name)  # the same scene follows, whether the clothes were made now or before
    mark(index, objs)
    spots = {}
    for o in objs:
        if o.type == "EMPTY" and (o.name[0] in "gwphc"):
            key = o.name.split(".")
            spots[".".join(key[:2]) if key[0] in ("grip", "wrist", "palm") else key[0]] = o.location.copy()
    return objs, spots


# ---- light ----
def stage(hero=(0, 0, 1), k=1.0, key=1.0, rim=1.0, fill=1.0, side=-1, warm=(1.0, 0.80, 0.52), cool=(0.55, 0.66, 1.0), objs=None):
    """The light of all cards: one warm key close to the hero, one cool edge from behind on the other side, hardly any fill."""
    h = Vector(hero)
    a = light("AREA", h + Vector((side * 1.25, -1.0, 1.0)) * k, h, 28 * key * k * k, warm, 0.40 * k)
    b = light("AREA", h + Vector((-side * 1.05, 1.25, 1.0)) * k, h, 17 * rim * k * k, cool, 0.6 * k)
    c = light("AREA", h + Vector((-side * 0.5, -1.5, 0.3)) * k, h, 2.4 * fill * k * k, (1.0, 0.76, 0.55), 0.9 * k)
    if objs:
        for lamp in (a, b, c):
            only(lamp, objs)
    return a, b, c


def seen(low=10, high=99):
    """Everything with a number from `low` to `high`, for `only`."""
    bpy.context.view_layer.update()
    return [o for o in bpy.context.scene.objects if low <= o.pass_index <= high and o.type in ("MESH", "CURVE")]


def flame(at, h=0.30, r=None, index=9, power=11, size=0.08, colour=(1, 0.50, 0.18)):
    """Three tongues, one in the other, as on Caballero."""
    r = r or h * 0.22
    x, y, z = at
    for k, (dx, hh, rr, c, p) in enumerate(((0, 1.0, 1.0, "#ff6410", 2.2), (0.04, 0.70, 0.66, "#ff8a1c", 4.5), (0.02, 0.42, 0.40, "#ffc060", 9))):
        hh, rr = hh * h, rr * r
        f = lathe([(0.0005, 0), (rr * 0.8, hh * 0.12), (rr, hh * 0.28), (rr * 0.72, hh * 0.55), (rr * 0.30, hh * 0.82), (0.0005, hh)], flat(c, 1, glow=p), (x + dx * h, y - 0.30 * r * k, z), 20)
        for v in f.data.vertices:
            v.co.x += 0.14 * h * math.sin(v.co.z / hh * 3.2) * v.co.z / hh * (1 if k % 2 else -0.6)
        mark(index, f)
    if power:
        return light("POINT", (x, y - 1.6 * r, z + h * 0.35), power=power, colour=colour, size=size)


def torch(at, lean=(0, 0, 1), length=0.55, h=0.34, power=11, index=9):
    """A stick with an iron basket. `at` is the foot."""
    p, d = Vector(at), Vector(lean).normalized()
    q = p + d * length
    mark(index, tube([p, q], 0.020, oak(0.7)), lathe([(0.026, -0.02), (0.050, 0.05), (0.066, 0.11), (0.055, 0.11), (0.0005, 0.09)], iron(), q, 20))
    return flame(q + Vector((0, 0, 0.08)), h, power=power, index=index + 1)


def lantern(at, size=1.0, index=13, power=6):
    """An iron lamp with four panes. The foot is at `at`, about 0.36 high."""
    m = iron()
    x, y, z = at
    s = 0.075 * size
    h = 0.17 * size
    objs = [box((x, y, z + 0.012 * size), (2.5 * s, 2.5 * s, 0.024 * size), m, bev=0.004 * size), box((x, y, z + 0.03 * size + h), (2.6 * s, 2.6 * s, 0.018 * size), m, bev=0.004 * size)]
    objs += [beam((x + a * s, y + b * s, z + 0.02 * size), (x + a * s, y + b * s, z + 0.03 * size + h), 0.013 * size, m, bev=0.002) for a in (-1, 1) for b in (-1, 1)]
    objs.append(lathe([(1.55 * s, 0), (0.9 * s, 0.05 * size), (0.45 * s, 0.075 * size), (0.0005, 0.08 * size)], m, (x, y, z + 0.035 * size + h), 4, rot=(0, 0, 45)))
    objs.append(tube([(x + 0.032 * size * math.cos(a), y, z + h + (0.145 + 0.032 * math.sin(a)) * size) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)], 0.005 * size, m, closed=True))
    mark(index, objs)
    flame((x, y, z + 0.03 * size), 0.14 * size, 0.036 * size, index + 1, 0)
    if power:
        light("POINT", (x, y - 0.13 * size, z + 0.12 * size), power=power * size * size, colour=(1, 0.58, 0.24), size=0.04 * size)
    return objs


# ---- flags and arms ----
def flag(top, wide, tall, colour, second=None, sign=None, wave=0.10, turn=0, swallow=True, index=14, lean=0.0, sign_colour="#e6ac3c"):
    """Cloth that hangs from a cross bar at `top` (its middle). `sign(u, v)` is true where the emblem lies: u from -1 to 1,
    v from 0 at the top to 1."""
    nx, ny = 72, 96
    v, uv = [], []
    for j in range(ny + 1):
        t = j / ny
        for i in range(nx + 1):
            u = i / nx * 2 - 1
            low = 1.0 - (0.22 * (1 - abs(u)) if swallow else 0)
            z = -t * tall * low
            y = wave * (0.15 + t) * math.sin(u * 3.4 + 0.9 + t * 1.6) * 0.8 + wave * 0.35 * t * math.sin(u * 8 + t * 5)
            v.append((u * wide / 2 * (1 - 0.05 * t) + lean * t * t, y, z))
            uv.append((u, t * low))
    f, kind = [], []
    for j in range(ny):
        for i in range(nx):
            f.append((j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i))
            u, t = (i + 0.5) / nx * 2 - 1, uv[j * (nx + 1) + i][1] + 0.5 / ny
            edge = abs(u) > 0.90 or j < 4 or j > ny - 5
            kind.append(2 if edge or (sign and sign(u, t)) else 1 if second and u > 0 else 0)
    o = mesh("flag", v, f, cloth(colour), True)
    o.data.materials.append(cloth(second or colour))
    o.data.materials.append(cloth(sign_colour))
    o.data.polygons.foreach_set("material_index", kind)
    mod(o, "SOLIDIFY", thickness=0.006, offset=0)
    bar = tube([(-wide / 2 - 0.05, 0, 0.012), (wide / 2 + 0.05, 0, 0.012)], 0.016, oak(0.7))
    ends = [ball((s * (wide / 2 + 0.055), 0, 0.012), 0.026, gold(), 16) for s in (-1, 1)]
    g = group([o, bar] + ends, top, (0, 0, turn))
    mark(index, g)
    return g


def tower_sign(u, v):
    """A tower with three teeth."""
    x, y = abs(u), v
    if 0.30 < y < 0.62 and x < 0.30:
        return not (y > 0.47 and x < 0.10)
    return 0.22 < y <= 0.30 and (x < 0.11 or 0.22 < x < 0.42) or 0.62 <= y < 0.67 and x < 0.42 or 0.295 < y < 0.34 and x < 0.42


def raven_sign(u, v):
    """The bird of the Mesnada: a body, a beak and a spread wing. Small and far away."""
    x, y = u, v - 0.40
    body = (x / 0.30) ** 2 + (y / 0.11) ** 2 < 1
    head = (x + 0.30) ** 2 + ((y + 0.10) * 1.3) ** 2 < 0.016
    beak = -0.62 < x < -0.38 and abs(y + 0.09) < 0.05 * (x + 0.62) / 0.24
    wing = -0.05 < x < 0.62 and -0.30 + 0.30 * (0.62 - x) / 0.67 * 0.6 < y < 0.02 and (int(x * 18) % 3 != 0 or y > -0.15)
    return body or head or beak or wing


def spear(foot, top, index=14, r=0.016, head=0.26, tassel=None):
    p, q = Vector(foot), Vector(top)
    d = (q - p).normalized()
    s = steel(0.22)
    shaft = tube([p, q], r, oak(1.05), res=10)
    w, l = 0.040 * head / 0.26, head
    v = [(-w, 0, l * 0.30), (0, -0.013, l * 0.30), (w, 0, l * 0.30), (0, 0.013, l * 0.30), (0, 0, l), (0, 0, 0.0)]
    b = mesh("spearhead", v, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)], s)
    c = lathe([(r * 1.1, -0.10), (r * 1.6, -0.04), (r * 1.2, 0.03), (0.0005, 0.06)], s, seg=16)
    for o in (b, c):
        stand(o, q, d, (0, 1, 0))
    objs = [shaft, b, c]
    if tassel:
        t = lathe([(r * 1.1, 0.0), (0.040, -0.03), (0.046, -0.09), (0.030, -0.13), (0.0005, -0.13)], cloth(tassel), seg=20)
        objs.append(stand(t, q - d * 0.10, d, (0, 1, 0)))
    mark(index, objs)
    return objs


def halberd(foot, top, face=(0, -1, 0), index=14):
    """An axe blade, a hook and a spike on a long shaft. `face` is where the flat of the blade looks."""
    p, q = Vector(foot), Vector(top)
    d = (q - p).normalized()
    s = steel(0.22)
    blade = [(0.02, -0.02), (0.10, -0.10), (0.20, -0.13), (0.235, 0.02), (0.20, 0.17), (0.10, 0.13), (0.02, 0.07)]
    hook = [(-0.02, 0.07), (-0.10, 0.075), (-0.19, 0.00), (-0.12, 0.02), (-0.02, -0.01)]
    objs = [tube([p, q + d * 0.1], 0.017, oak(0.9), res=10)]
    for poly in (blade, hook):
        o = mesh("axe", [(x, 0, z) for x, z in poly], [tuple(range(len(poly)))], s)
        mod(o, "SOLIDIFY", thickness=0.012, offset=0)
        mod(o, "BEVEL", width=0.004, segments=2)
        objs.append(o)
    objs.append(mesh("spike", [(-0.022, 0, 0.06), (0, -0.014, 0.06), (0.022, 0, 0.06), (0, 0.014, 0.06), (0, 0, 0.40)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], s))
    objs.append(lathe([(0.024, -0.10), (0.027, 0.0), (0.024, 0.10)], iron(), seg=14))
    m = Matrix.Translation(q) @ frame_of(d, -Vector(face))
    for o in objs[1:]:
        o.matrix_world = m
    mark(index, objs)
    return objs


# ---- land ----
def fir(at, h=4.0, index=3, tone=0, tiers=9):
    """A fir as a painter sees it: tiers of hanging boughs with ragged ends."""
    x, y, z = at
    m = flat(("#274a30", "#30563a", "#1e3c2e", "#3a5a34")[tone % 4], 0.85, bump=0.6, bump_scale=9, vary=0.18)
    v, f = [], []
    for k in range(tiers):
        t = k / tiers
        r0, z0 = h * 0.235 * (1 - t) ** 0.85 + 0.02 * h, h * (0.12 + 0.86 * t)
        n = max(9, int(19 - 9 * t))
        top = len(v)
        v.append((0, 0, z0 + h * 0.17))
        for i in range(n * 2):
            a = math.pi * i / n + k * 0.7
            r = r0 * (rng.uniform(0.92, 1.18) if i % 2 else rng.uniform(0.50, 0.66))
            v.append((math.cos(a) * r, math.sin(a) * r, z0 - (0.055 * h * (1 - t) + 0.02 * h) * (1 if i % 2 else 0.25)))
        f += [(top, top + 1 + i, top + 1 + (i + 1) % (2 * n)) for i in range(2 * n)]
    o = mesh("fir", v, f, m)
    mod(o, "SOLIDIFY", thickness=0.012 * h, offset=-1)
    tr = lathe([(0.030 * h, -0.05 * h), (0.022 * h, 0.2 * h), (0.0005, 0.8 * h)], oak(0.5), seg=10)
    g = group([o, tr], (x, y, z), (rng.uniform(-2, 2), rng.uniform(-2, 2), rng.uniform(0, 360)))
    mark(index, g)
    return g


def leafy(at, h=4.0, index=3, colour="#5c7a2c", blobs=16):
    """A broad tree: a trunk and clouds of leaves."""
    x, y, z = at
    m = flat(colour, 0.9, bump=1.0, bump_scale=6, vary=0.22)
    objs = [lathe([(0.05 * h, -0.05 * h), (0.035 * h, 0.12 * h), (0.028 * h, 0.5 * h)], oak(0.5), seg=12)]
    v, f = [], []
    for _ in range(blobs * 230):  # single leaves in tufts, not balls
        k = rng.randrange(blobs)
        r_ = random.Random(k * 7 + int(x * 10))
        c = Vector((r_.gauss(0, 0.17), r_.gauss(0, 0.17), 0.66 + r_.uniform(-0.17, 0.24))) * h
        d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
        p = c + d * h * 0.125 * rng.uniform(0.70, 1.25)
        s = d.orthogonal().normalized()
        s.rotate(Matrix.Rotation(rng.uniform(0, 6.28), 3, d))
        t = d.cross(s) * 0.8 + Vector((0, 0, -0.5))
        l = h * rng.uniform(0.020, 0.036)
        b = len(v)
        v += [p - s * l * 0.6, p + t * l * 0.4, p + s * l * 0.6, p - t * l + d * l * 0.4]
        f.append((b, b + 1, b + 2, b + 3))
    objs.append(mesh("leaves", v, f, m))
    for k in range(blobs):
        r_ = random.Random(k * 7 + int(x * 10))
        c = Vector((r_.gauss(0, 0.17), r_.gauss(0, 0.17), 0.66 + r_.uniform(-0.17, 0.24))) * h
        objs.append(ball(c, 0.095 * h, flat(colour, 0.95, bump=1.0, bump_scale=9), 12))
    g = group(objs, (x, y, z))
    mark(index, g)
    return g


def house(at, w=3.2, h=3.6, colour="#d0a860", turn=0, index=5, lit=0.0, deep=3.0):
    """A small timber house with its gable to the front."""
    pl, ok = scan("plastered_wall_04", 2.5, tint=colour, mix=0.95, bright=0.95), oak(0.65)
    t = timber_wall(w, h, (-w / 2 + 0.07, 0, w / 2 - 0.07), (0.1, h * 0.52, h - 0.08), pl, ok, ((-w / 2 + 0.1, h * 0.55, -w / 4, h - 0.2), (w / 2 - 0.1, h * 0.55, w / 4, h - 0.2)))
    roof = scan("clay_roof_tiles_02", 2.0, bright=0.95, sat=1.15)
    rise = w * 0.62
    objs = [t, mesh("gable", [(-w / 2, 0.02, h), (w / 2, 0.02, h), (0, 0.02, h + rise)], [(0, 1, 2)], pl), box((0, deep / 2, h / 2), (w * 0.98, deep, h), pl, bev=0)]
    objs += [beam((s * w / 2, -0.04, h), (0, -0.04, h + rise), 0.14, ok, 0.10) for s in (-1, 1)]
    e = 0.35
    for s in (-1, 1):
        a = [Vector((s * (w / 2 + e), -0.35, h - e * 1.2)), Vector((s * (w / 2 + e), deep + 0.2, h - e * 1.2)), Vector((0, deep + 0.2, h + rise + 0.05)), Vector((0, -0.35, h + rise + 0.05))]
        objs.append(tiled(*(a if s > 0 else [a[1], a[0], a[3], a[2]]), roof, 0.24, 0.34, 0.12))
    for s in (-1, 1):
        objs.append(window((s * w / 4, -0.05, h * 0.62), 0.52, 0.72, ok, glow=lit))
    objs.append(window((0, -0.06, h + rise * 0.18), 0.46, 0.56, ok, glow=lit))
    objs.append(box((0, -0.06, 0.95), (0.8, 0.08, 1.9), oak(0.55), bev=0.02))
    g = group(objs, at, (0, 0, turn))
    mark(index, g)
    return g


def hills(at=(0, 30, -1), size=(90, 60), colour="#6d7a34", swell=2.4, index=2, seed=0.0, shape=None):
    f = shape or (lambda x, y: swell * (0.5 * math.sin(x * 0.11 + seed) + 0.35 * math.sin(x * 0.23 + y * 0.06 + seed * 2) + 0.03 * (y - at[1])))
    o = ground(size, scan("leafy_grass", 3.0, tint=colour, mix=0.55, bright=0.95), at, 0.25, 0.4, 7, f)
    mark(index, o)
    return o


# ---- goods in the hand and on the table ----
def big_coins(places, size=1.5, mat=None):
    """Coins that one can still see on a small card: larger than the coins of Monopolio. A place is (x, y, z, turn or None)."""
    x0, y0, z0, _ = places[0]
    o = coins([((x - x0) / size, (y - y0) / size, (z - z0) / size, m) for x, y, z, m in places], mat or gold(0.12))
    o.scale, o.location = (size,) * 3, (x0, y0, z0)
    return o


def loaf(at, l=0.26, turn=0, index=11):
    m = flat("#c07a34", 0.6, bump=0.7, bump_scale=14, vary=0.1)
    o = lathe([(0.0005, -0.5), (0.16, -0.44), (0.24, -0.25), (0.26, 0), (0.24, 0.25), (0.16, 0.44), (0.0005, 0.5)], m, seg=28, sub=1, sy=0.8)
    o.scale = (l,) * 3
    o.rotation_euler = (math.radians(90), 0, math.radians(turn))
    o.location = Vector(at) + Vector((0, 0, 0.21 * l))
    cuts = []
    for k in (-0.24, 0, 0.24):
        c = tube([(-0.15 * l, 0, 0.195 * l), (0, 0.03 * l, 0.215 * l), (0.15 * l, 0.06 * l, 0.195 * l)], 0.016 * l, flat("#f0cf94", 0.8))
        c.matrix_world = Matrix.Translation(o.location) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Translation((0, k * l, 0))
        cuts.append(c)
    mark(index, o, cuts)
    return o


def cheese(at, r=0.13, turn=0, index=11, cut=True):
    """A wheel with a yellow rind; one piece is out."""
    rind, inside = flat("#e0982a", 0.45, bump=0.3, bump_scale=20, coat=0.2), flat("#f6dc8c", 0.55, bump=0.2)
    n, h = 48, r * 0.62
    keep = range(n) if not cut else range(7, n)
    v, f, k = [], [], []
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        v += [(r * math.cos(a), r * math.sin(a), 0), (r * 1.03 * math.cos(a), r * 1.03 * math.sin(a), h * 0.5), (r * math.cos(a), r * math.sin(a), h)]
    b = len(v)
    v += [(0, 0, 0), (0, 0, h)]
    for i in keep:
        q = i * 3
        f += [(q, q + 3, q + 4, q + 1), (q + 1, q + 4, q + 5, q + 2), (q + 2, q + 5, b + 1)]
        k += [0, 0, 0]
    if cut:
        for i in (7, n):
            q = i * 3
            f.append((q, q + 1, q + 2, b + 1, b))
            k.append(1)
    o = mesh("cheese", v, f, rind)
    o.data.materials.append(inside)
    o.data.polygons.foreach_set("material_index", k)
    mod(o, "BEVEL", width=0.006, segments=2)
    o.location, o.rotation_euler = at, (0, 0, math.radians(turn))
    mark(index, o)
    return o


def sheaf(at, h=0.6, lean=(0, 0, 1), index=11, n=120, spread=1.0):
    """Wheat tied in the middle. `at` is where the cord is."""
    straw, ear = flat("#d9a441", 0.6, vary=0.25, bump=0.3), flat("#e8b24a", 0.6, vary=0.3, bump=0.4)
    m = Matrix.Translation(at) @ frame_of(lean, (0, 1, 0))
    v, f, ears = [], [], []
    for _ in range(n):
        a, q = rng.uniform(0, 6.28), math.sqrt(rng.random())
        d = Vector((math.cos(a) * q, math.sin(a) * q, 0))
        lo, mid, hi = d * 0.13 * h * 1.0 + Vector((0, 0, -0.42 * h)), d * 0.055 * h, d * 0.30 * h * spread + Vector((0, 0, (0.40 + 0.10 * rng.random()) * h))
        for p, q2 in ((lo, mid), (mid, hi)):
            s = (q2 - p).cross(Vector((rng.gauss(0, 1), rng.gauss(0, 1), 0.1))).normalized() * 0.0065 * h
            t = (q2 - p).cross(s).normalized() * 0.0065 * h
            b = len(v)
            v += [p - s, p + s, p + t, q2 - s, q2 + s, q2 + t]
            f += [(b, b + 1, b + 4, b + 3), (b + 1, b + 2, b + 5, b + 4), (b + 2, b, b + 3, b + 5)]
        w = (hi - mid).normalized()
        w = (w + Vector((d.x, d.y, -0.2)) * 0.5).normalized()
        turn = w.to_track_quat("Z", "Y").to_matrix()
        for g in range(8):
            for s in (-1, 1):
                c = hi + w * (0.020 * g) * h + turn @ Vector((s * 0.012 * h, 0, 0))
                ears.append((c, (0.0092 * h, 0.0092 * h, 0.0205 * h), turn @ Matrix.Rotation(s * 0.50, 3, "Y")))
    objs = [mesh("straw", v, f, straw), pieces("ears", ears, ear, 0.003 * h)]
    objs.append(tube([(0.075 * h * math.cos(a), 0.075 * h * math.sin(a), 0.006 * h * math.sin(a * 3)) for a in np.linspace(0, 2 * math.pi, 30, endpoint=False)], 0.022 * h, flat("#9a4a22", 0.9, bump=0.5), closed=True))
    for o in objs:
        o.matrix_world = m
    mark(index, objs)
    return objs


def bricks(at, nx=3, nz=3, size=0.11, turn=0, index=11, colour="#b5432a"):
    m = fired(colour)
    it = []
    for k in range(nz):
        for i in range(nx):
            for j in range(2):
                it.append((((i - (nx - 1) / 2 + 0.12 * (k % 2)) * size * 1.05 + rng.uniform(-0.05, 0.05) * size, (j - 0.5) * size * 1.1, (k + 0.5) * size * 0.52), (size * 0.49, size * 0.50, size * 0.24), Matrix.Rotation(rng.uniform(-0.05, 0.05), 3, "Z")))
    o = pieces("bricks", it, m, size * 0.04, size * 0.012)
    o.location, o.rotation_euler = at, (0, 0, math.radians(turn))
    mark(index, o)
    return o
