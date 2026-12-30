"""Shields, swords and carved ropes, for the knight and for the award of the largest army."""
from kit import *


def rope(points, r, mat, closed=True, turns=40):
    """Two strands twisted, as a gilder carves a rope."""
    objs = []
    n = len(points)
    for s in (0, math.pi):
        out = []
        for i in range(n):
            p = Vector(points[i])
            d = (Vector(points[(i + 1) % n]) - Vector(points[i - 1])).normalized()
            side = d.cross(Vector((0, 1, 0))).normalized()
            a = 2 * math.pi * turns * i / n + s
            out.append(p + (side * math.cos(a) + Vector((0, 1, 0)) * math.sin(a)) * r * 0.55)
        objs.append(tube(out, r * 0.62, mat, closed=closed, res=6))
    return objs


def heater(half, top, tip, n=26):
    """The outline of a shield, from the left top corner around."""
    right = []
    for i in range(n + 1):
        t = i / n
        z = top - (top - tip) * t
        right.append((half * (1 if t < 0.32 else math.cos((t - 0.32) / 0.68 * math.pi / 2) ** 0.78), z))
    left, back = [(-x, z) for x, z in right][:-1], right[::-1]
    return left + back + [(half * (1 - 2 * k / 14), top) for k in range(1, 14)]


def bowed(outline, y, bow, mat, thick=0.05, inner=0.0):
    """A shield from an outline: rings that shrink to the middle line, bowed towards us."""
    v, f = [], []
    n, rings = len(outline), 26
    cx, cz = 0, sum(z for _, z in outline) / n * 0.55 + max(z for _, z in outline) * 0.45
    for k in range(rings + 1):
        s = (1 - inner) * (1 - k / rings) + 1e-3
        for x, z in outline:
            px, pz = cx + (x - cx) * s, cz + (z - cz) * s
            v.append((px, y - bow * (1 - (px / 0.8) ** 2), pz))
    for k in range(rings):
        for i in range(n):
            j = (i + 1) % n
            f.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    o = mesh("shield", v, f, mat, True)
    mod(o, "SOLIDIFY", thickness=thick, offset=-1)
    return o


def sword(mat, guard, grip, thick=1.0):
    """1.0 long blade up from the guard at 0. Flat side to the viewer."""
    w, l, d = 0.062 * thick, 1.18, 0.020 * thick
    v = []
    for z, k in ((0, 1.0), (l * 0.55, 0.88), (l * 0.86, 0.70)):
        v += [(-w * k, 0, z), (-w * k * 0.25, -d * k, z), (w * k * 0.25, -d * k * 0.55, z), (w * k, 0, z), (0, d, z)]
    v.append((0, 0, l))
    f = [(k * 5 + i, k * 5 + (i + 1) % 5, k * 5 + 5 + (i + 1) % 5, k * 5 + 5 + i) for k in range(2) for i in range(5)] + [(10 + i, 10 + (i + 1) % 5, 15) for i in range(5)]
    objs = [mesh("blade", v, f, mat)]
    objs.append(tube(smooth_path([(-0.21 * thick, 0, 0.05), (-0.13 * thick, 0, 0.0), (0, 0, -0.012), (0.13 * thick, 0, 0.0), (0.21 * thick, 0, 0.05)], 6), 0.026 * thick, guard, res=8, taper=[0.7 + 0.5 * math.sin(math.pi * i / 24) for i in range(25)]))
    objs += [ball((s * 0.215 * thick, 0, 0.055), 0.036 * thick, guard, 16) for s in (-1, 1)]
    objs.append(lathe([(0.024 * thick, -0.02), (0.031 * thick, -0.10), (0.031 * thick, -0.16), (0.024 * thick, -0.23)], grip, seg=20))
    objs += [tube([(0.031 * thick * math.cos(a), 0.031 * thick * math.sin(a), -0.03 - 0.19 * a / (2 * math.pi * 7)) for a in np.linspace(0, 2 * math.pi * 7, 90)], 0.0055 * thick, guard)]
    objs.append(ball((0, 0, -0.275), 0.056 * thick, guard, 24, 0.9))
    objs.append(ball((0, -0.046 * thick, -0.275), 0.024 * thick, flat("#b4282d", 0.08, coat=1.0), 14))
    return group(objs)


def crested_shield(field, second, au, emblem=True, half=0.62, top=0.66, tip=-0.88):
    """A shield of two colours in four quarters under a golden rim, with a golden tower. About 1.5 high, face to -Y."""
    out = heater(half, top, tip)
    objs = [bowed(out, 0.08, 0.20, au)]
    inner = [(x * 0.865, (z - 0.02) * 0.875 + 0.005) for x, z in out]
    face = bowed(inner, 0.035, 0.20, field, 0.03)
    face.data.materials.append(second)
    zc = 0.02
    bm = bmesh.new()  # cut the skin along both borders, so that the quarters meet in a straight line
    bm.from_mesh(face.data)
    for co, no in (((0, 0, 0), (1, 0, 0)), ((0, 0, zc), (0, 0, 1))):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    bm.to_mesh(face.data)
    bm.free()
    for p in face.data.polygons:
        c = p.center
        if (c.x > 0) == (c.z > zc):
            p.material_index = 1
    objs.append(face)
    front = lambda x: -0.20 * (1 - (x / 0.8) ** 2)
    objs.append(tube([Vector((x, front(x) + 0.055, z)) for x, z in out], 0.045, au, closed=True, res=8))
    for i in range(0, len(out), 4):
        x, z = out[i]
        objs.append(ball((x * 0.93, front(x) + 0.03, (z - 0.02) * 0.93 + 0.01), 0.026, au, 14))
    if emblem:
        y = front(0) - 0.02
        t = [((0, y, -0.10), (0.140, 0.035, 0.230), None), ((0, y - 0.01, 0.150), (0.200, 0.045, 0.045), None), ((0, y - 0.01, -0.34), (0.205, 0.045, 0.040), None)]
        t += [((x, y - 0.01, 0.235), (0.045, 0.043, 0.055), None) for x in (-0.155, 0.0, 0.155)]
        objs.append(pieces("tower", t, flat("#f0b83c", 0.38, 0.75, 0.15, 10), 0.016))
        dark = flat("#3a1614")
        c = [(-0.055, 0)] + [(x, z) for x, z in arch_curve(0.055, 0.10, 0, 12)] + [(0.055, 0)]
        objs.append(mesh("door", [(x, y - 0.037, z - 0.30) for x, z in c], [tuple(range(len(c)))], dark))
        objs += [box((x, y - 0.036, 0.02), (0.034, 0.01, 0.09), dark, bev=0.004) for x in (-0.065, 0.065)]
    return group(objs)


def plume(top, mat, size=1.0, sweep=1.0):
    """Nine carved feathers that rise from a socket and fall to one side."""
    out = []
    for k in range(9):
        a = (k - 4) * 0.17
        p = [Vector(q) * size for q in ((0, 0, 0), (0.05 * a, 0.0, 0.075), (0.13 * a + 0.05 * sweep, 0.07, 0.125 - 0.05 * abs(a)),
                                        (0.20 * a + 0.12 * sweep, 0.17, 0.07 - 0.09 * abs(a)), (0.24 * a + 0.17 * sweep, 0.23, -0.05 - 0.10 * abs(a)))]
        out.append(tube(smooth_path([Vector(top) + q for q in p], 6), 0.030 * size, mat, res=8, taper=[0.55 + 0.75 * math.sin(math.pi * min(1, i / 22)) - 0.25 * i / 24 for i in range(25)]))
    return out
