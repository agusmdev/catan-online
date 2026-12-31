"""Shapes that several models of Mareas share. Blender's axes: X right, Y away from the player, Z up.

What stands in the sea has its waterline at Z = 0: the code puts it on the water, at Y = -0.10.
"""

import math
import random

import bmesh
import numpy as np
from common import *
from common.nodes import mix, noise, step
from common.paint import material, shade
from mathutils import Matrix, Vector

BASALT, BASALT_DARK, LICHEN = "#77777f", "#3b3a45", "#b9b39a"
PITCH, PLUM, BONE = "#2b2230", "#46304f", "#efe2c2"
FOAM = "#eef6ee"


# ---- paints ----


@material
def foam(p, seed):
    """Carved foam: white crests over pale green hollows."""
    crest = step(noise(p, 24, 3), 0.42, 0.58)
    return dict(colour=mix(shade("#3f918f", 0.9), linear(FOAM), crest), height=crest * 0.006, rough=0.6, edge=0.2, brush=0.05)


@material
def cloth(p, seed, colour="#e9dcc0", worn=0.35):
    """Sailcloth and awnings: a weave too fine to see, and folds that hold the dirt."""
    fold = noise(p, 13, 3)
    c = mix(shade(colour, 0.72), shade(colour, 1.1), step(fold, 0.3, 0.62))
    return dict(colour=c, height=fold * 0.006 + noise(p, 70, 2) * 0.002, rough=0.9, edge=worn, brush=0.08)


@material
def crag(p, seed, colour=BASALT, dark=BASALT_DARK, moss=LICHEN):
    """Sea rock: dark flanks, a pale dry brush, and salt where the waves reach."""
    t = noise(p, 13, 4, 0.6, 0.4)
    c = mix(shade(dark, 0.8), shade(colour, 1.15), step(t, 0.36, 0.64))
    salt = step(noise(p, 21, 3), 0.60, 0.72)
    return dict(colour=mix(c, linear(moss), salt * 0.55), height=t * 0.026, rough=0.85, edge=1.0)


# ---- shapes ----


def sheet(rows, mat, smooth=50, thick=0.0, closed=False):
    """A surface through rows of points, seen from the side that the rows turn counter-clockwise to.
    `thick`: the back lies this far behind along the normals, and the rim is closed."""
    bm = bmesh.new()
    made = {}  # points in the same place are one corner: that is how a sheet ends in a tip
    grid = [[made.get(tuple(p)) or made.setdefault(tuple(p), bm.verts.new(p)) for p in row] for row in rows]
    n = len(rows[0])
    for a, b in zip(grid, grid[1:]):
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            corners = list(dict.fromkeys((a[i], a[j], b[j], b[i])))
            if len(corners) > 2:
                bm.faces.new(corners)
    if thick:
        bm.normal_update()
        front = {v: v.normal.copy() for v in bm.verts}
        faces = list(bm.faces)
        back = {v: bm.verts.new(v.co - front[v] * thick) for v in list(front)}
        rim = [e for e in bm.edges if len(e.link_faces) == 1]
        for f in faces:
            bm.faces.new([back[v] for v in reversed(f.verts)])
        for e in rim:
            loop = next(x for x in e.link_faces[0].loops if x.edge == e)
            a, b = loop.vert, loop.link_loop_next.vert
            bm.faces.new((b, a, back[a], back[b]))
    return from_bmesh(bm, "sheet", mat, smooth, closed=False)


def sheet_of(bm, mat, smooth):
    """An open mesh of your own, whose faces already look outwards."""
    return from_bmesh(bm, "sheet", mat, smooth, closed=False)


def bar(a, b, r, mat, sides=5, end=None):
    """A straight round bar."""
    return tube([a, b], r, mat, sides, end)


def plank(a, b, w, h, mat):
    """A squared beam from a to b, its wide side level."""
    a, b = Vector(a), Vector(b)
    d = b - a
    o = box(d.length, w, h, mat)
    o.data.transform(Matrix.Translation((0, 0, -h / 2)))
    return move(o, *((a + b) / 2), turn=math.degrees(math.atan2(d.y, d.x)), tilt=(0, -math.degrees(math.asin(d.z / d.length))))


def rock(r, h, seed, mat, sides=7, rings=3, lean=(0.0, 0.0)):
    """A crag of a few flat faces that grows out of the water. Its top is cut, never round."""
    rng = random.Random(seed)
    bm = bmesh.new()
    loops = []
    for k in range(rings + 1):
        t = k / rings
        wide = r * (1 - 0.62 * t ** 1.3)
        loop = []
        for i in range(sides):
            a = 2 * math.pi * (i + 0.35 * (k % 2) + rng.uniform(-0.14, 0.14)) / sides
            q = wide * rng.uniform(0.82, 1.14)
            z = h * (t + (rng.uniform(-0.07, 0.07) if 0 < k else 0))
            loop.append(bm.verts.new((q * math.cos(a) + lean[0] * t, q * math.sin(a) + lean[1] * t, z)))
        loops.append(loop)
    for a, b in zip(loops, loops[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            if (a[i].co - b[j].co).length < (a[j].co - b[i].co).length:
                bm.faces.new((a[i], a[j], b[j])), bm.faces.new((a[i], b[j], b[i]))
            else:
                bm.faces.new((a[i], a[j], b[i])), bm.faces.new((a[j], b[j], b[i]))
    top = bm.verts.new((lean[0], lean[1], h * 1.05))
    for i in range(sides):
        bm.faces.new((loops[-1][i], loops[-1][(i + 1) % sides], top))
    return from_bmesh(bm, "rock", mat, smooth=18, closed=False)


def surf(rx, ry, wide, n=24, waves=9, seed=0, inner=0.02):
    """A carved ring of foam where something stands in the water. Its outer edge reaches rx + wide."""
    rng = random.Random(seed)
    shift = rng.uniform(0, 6)
    rows = []
    for d, z in ((1.0, 0.001), (0.5, 0.012), (-inner / wide, 0.004)):
        row = []
        for i in range(n):
            a = 2 * math.pi * i / n
            k = wide * d * (0.35 + 0.65 * abs(math.sin(a * waves / 2 + shift))) if d > 0 else wide * d
            row.append(((rx + k) * math.cos(a), (ry + k) * math.sin(a), z))
        rows.append(row)
    return sheet(rows, foam(), closed=True)


def hull(long, half, low, high, mats, stations=9, ribs=((0.0, 0.62), (0.5, 0.98), (1.0, 1.0)), bow=1.0, stern=1.0, deck=0.55, inside=None, lip=None, rail=0.80):
    """A clinker-built hull along X, bow at +X, from Z = 0 to `low` amidships and `high` at the ends.
    ribs: (share of the height, share of the width). mats: one paint for each band between two ribs.
    lip and rail: the paint of the gunwale, and where it ends inwards, as a share of the width."""
    ts = [-1 + 2 * i / (stations - 1) for i in range(stations)]

    def wide(t):
        return half * max(0.0, 1 - abs(t) ** 2.4) ** 0.62 + 0.006

    def top(t):
        return low + (high - low) * abs(t) ** 2.6 * (bow if t > 0 else stern)

    def at(t, k, side):
        q, w = k
        reach = long / 2 * t * (1 - 0.16 * (1 - q) * abs(t))
        return reach, side * wide(t) * w, top(t) * q

    for i, mat in enumerate(mats):
        for side in (-1, 1):
            rows = [[at(t, k, side) for t in ts] for k in ribs[i : i + 2]]
            sheet(rows if side < 0 else [r[::-1] for r in rows], mat, 40)
    inner = inside or mats[-1]
    for side in (-1, 1):  # the inner face of the gunwale, down to the deck
        edge, down = ([(at(t, (1, 1), side)[0] * 0.985, side * wide(t) * rail, top(t) * q) for t in ts] for q in (1.0, deck))
        for rows, mat in (([[at(t, ribs[-1], side) for t in ts], edge], lip or inner), ([edge, down], inner)):
            sheet(rows if side < 0 else [r[::-1] for r in rows], mat, 30)
    boards = [[(at(t, (1, 1), 1)[0] * 0.985, s * wide(t) * rail, top(t) * deck) for t in ts] for s in (-1, 1)]
    sheet(boards, wood("pine"), 30)
    return wide, top


def pattern(o, middle=(0.0, 0.0), on=None):
    """The second UV map of the player's colour: on faces that `on(normal)` accepts, x and z in units from
    `middle`, so that the mark of the player lies there. All the rest is far from every mark."""
    layer = o.data.uv_layers.new(name="pattern")
    for f in o.data.polygons:
        marked = on is not None and on(f.normal)
        for i in f.loop_indices:
            co = o.data.vertices[o.data.loops[i].vertex_index].co
            u = (co.x - middle[0]) * (1 if f.normal.y < 0 else -1)
            layer.data[i].uv = (u, co.z - middle[1]) if marked else (0.0, 1.0)
    return o


def spots(o, fit=lambda co: (co.x, co.y)):
    """The attribute that common.ground.paint reads: where a corner lies in the painted picture, -1 to 1."""
    data = np.array([(*fit(v.co), 0.0) for v in o.data.vertices], np.float32)
    o.data.attributes.new("spot", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", data.ravel())
    return o
