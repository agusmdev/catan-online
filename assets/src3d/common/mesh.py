"""Shapes, places and small tools. Units and axes of docs/ART3D.md, as Blender has them:
X right, Y away from the player, Z up. The front of a piece looks to -Y. The export turns it.

Each shape returns an object that you may move, turn and scale. What you make inside a model
function belongs to that model. Few sides are enough: bake.py rounds the edges in the picture.
"""

import math
import random
from functools import wraps

import bmesh
import bpy
from mathutils import Matrix, Vector, noise as mnoise

TILE_SIDE, TILE_BOTTOM = 0.97, -0.14
FREE_CENTRE, FREE_CORNER, FREE_SIDE = 0.31, 0.24, 0.13
ROBBER, ROBBER_RADIUS = (-0.42, 0.0), 0.17
CORNERS = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(30, 390, 60)]  # side 1


def from_bmesh(bm, name, mat, smooth=40, closed=True):
    """An object from your own mesh. closed=False: an open sheet, whose faces already look outwards."""
    mesh = bpy.data.meshes.new(name)
    if closed:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    if mat:
        mesh.materials.append(mat)
    return soft(o, smooth)


def soft(o, angle=40):
    """Smooth shading, with hard edges where faces meet at more than `angle` degrees."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for f in bm.faces:
        f.smooth = angle > 0
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0) <= math.radians(angle)
    bm.to_mesh(o.data)
    bm.free()
    return o


def move(o, x=0, y=0, z=0, turn=0, tilt=(0, 0), scale=1):
    """Place it. `turn` is about the vertical and `tilt` about X and Y, in degrees."""
    o.location = (x, y, z)
    o.rotation_euler = (math.radians(tilt[0]), math.radians(tilt[1]), math.radians(turn))
    o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    return o


# ---- shapes ----


def box(x, y, z, mat, taper=1.0, bevel=0.0, cuts=0):
    """Standing on Z = 0. `taper`: size of the top. `cuts` along the longest side, for jitter()."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        k = taper if v.co.z > 0 else 1
        v.co = Vector((v.co.x * x * k, v.co.y * y * k, (v.co.z + 0.5) * z))
    if cuts:
        long = max(range(3), key=(x, y, z).__getitem__)
        edges = [e for e in bm.edges if abs((e.verts[0].co - e.verts[1].co).normalized()[long]) > 0.9]
        bmesh.ops.subdivide_edges(bm, edges=edges, cuts=cuts, use_grid_fill=True)
    if bevel:
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 0.5], offset=bevel, segments=1, affect="EDGES", profile=0.7)
    return from_bmesh(bm, "box", mat)


def lathe(profile, mat, sides=16, smooth=40):
    """Turn a profile [(radius, z), ...], from bottom to top, about Z. Radius 0 closes it."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        n = 1 if r == 0 else sides
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / sides), r * math.sin(2 * math.pi * i / sides), z)) for i in range(n)])
    for a, b in zip(rings, rings[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            corners = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
            bm.faces.new(list(dict.fromkeys(corners)))
    return from_bmesh(bm, "lathe", mat, smooth, closed=profile[0][0] == 0 == profile[-1][0])


def cylinder(r, z, mat, top=None, sides=12, smooth=40):
    """Standing on Z = 0. `top` is the radius above: 0 makes a cone."""
    top = r if top is None else top
    return lathe([(0, 0), (r, 0), (top, z)] + ([(0, z)] if top else []), mat, sides, smooth)


def blob(r, mat, detail=2, rough=0.25, seed=0, squash=1.0, smooth=60):
    """A round lump with its centre at the origin: bushes, sheep, rocks (smooth=20)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1)
    for v in bm.verts:
        k = 1 + rough * mnoise.noise(v.co * 1.7 + Vector((seed * 7.3, seed * 3.1, 0)))
        v.co = Vector((v.co.x, v.co.y, v.co.z * squash)) * r * k
    return from_bmesh(bm, "blob", mat, smooth)


def prism(outline, z, mat, bevel=0.0):
    """A flat shape [(x, y), ...] pulled up by z. Turn it with move() for gables and signs."""
    bm = bmesh.new()
    low = [bm.verts.new((x, y, 0)) for x, y in outline]
    high = [bm.verts.new((x, y, z)) for x, y in outline]
    bm.faces.new(low[::-1])
    bm.faces.new(high)
    for i in range(len(low)):
        j = (i + 1) % len(low)
        bm.faces.new((low[i], low[j], high[j], high[i]))
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES", profile=0.7)
    return from_bmesh(bm, "prism", mat)


def tube(points, r, mat, sides=6, end=None):
    """A round bar along points: ropes, branches, handles. `end`: radius at the last point."""
    pts = [Vector(p) for p in points]
    end = r if end is None else end
    bm = bmesh.new()
    rings, side = [], None
    for i, p in enumerate(pts):
        ahead = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = side or ahead.orthogonal()
        side = (side - ahead * side.dot(ahead)).normalized()
        k = r + (end - r) * i / max(1, len(pts) - 1)
        rings.append([bm.verts.new(p + Matrix.Rotation(2 * math.pi * s / sides, 3, ahead) @ side * k) for s in range(sides)])
    for a, b in zip(rings, rings[1:]):
        for i in range(sides):
            bm.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    return from_bmesh(bm, "tube", mat)


# ---- shaping ----


def jitter(o, amount, seed=0):
    """Move each corner a little, so that it looks cut by hand."""
    rng = random.Random(seed)
    for v in o.data.vertices:
        v.co += Vector([rng.uniform(-1, 1) * amount for _ in range(3)])
    return o


def join(*objects):
    """One object from many. Keeps every material. Use it before copies()."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        if o.data.users > 1:
            o.data = o.data.copy()
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return objects[0]


def tint(o, r, g=None, b=None):
    """Multiply the painted colour of this one object: copies of a tree need not be the same green."""
    o["tint"] = (r, r if g is None else g, r if b is None else b)
    return o


def detail(o, k):
    """More (k > 1) or fewer pixels of the atlas for this part."""
    o.data["detail"] = float(k)
    return o


def copies(o, places):
    """Put `o` at each (x, y, z, turn, scale). They share one place in the atlas. `o` is the first."""
    out = []
    for i, (x, y, z, turn, scale) in enumerate(places):
        c = o if i == 0 else bpy.data.objects.new(o.name, o.data)
        if i:
            bpy.context.collection.objects.link(c)
        out.append(move(c, x, y, z, turn, scale=scale))
    return out


def once(fn):
    """A part that several models share: built and baked once, copied after that."""
    kept = {}

    @wraps(fn)
    def make(*args):
        if args not in kept:
            kept[args] = fn(*args).data
            kept[args].use_fake_user = True
            return _object_of(kept[args])
        o = bpy.data.objects.new(fn.__name__, kept[args])
        bpy.context.collection.objects.link(o)
        return o

    return make


def _object_of(mesh):
    return next(o for o in bpy.context.collection.objects if o.data == mesh)


# ---- the terrain tile ----


def in_hexagon(x, y, side=TILE_SIDE):
    """Distance to the border of a hexagon on its point. Negative outside."""
    return side * math.sqrt(3) / 2 - max(abs(x), abs(x) / 2 + abs(y) * math.sqrt(3) / 2)


def room(x, y):
    """Distance from a point on a tile to the nearest place that must stay free. Negative inside one."""
    corner = min(math.hypot(x - a, y - b) for a, b in CORNERS)
    side = in_hexagon(x, y, 1.0) - FREE_SIDE
    return min(math.hypot(x, y) - FREE_CENTRE, corner - FREE_CORNER, side)


def robber_room(x, y):
    """The same for the robber's place, where nothing may be higher than 0.12."""
    return math.hypot(x - ROBBER[0], y - ROBBER[1]) - ROBBER_RADIUS


def scatter(count, gap, seed, size=0.0, robber=True, where=None):
    """Up to `count` points [(x, y), ...] on a tile, `gap` apart, that leave the free places free by
    `size` (the radius of the thing). robber=False: the thing is lower than 0.12. where(x, y): your own rule."""
    rng, out = random.Random(seed), []
    for _ in range(count * 60):
        x, y = rng.uniform(-0.84, 0.84), rng.uniform(-0.97, 0.97)
        if room(x, y) < size or (robber and robber_room(x, y) < size) or (where and not where(x, y)):
            continue
        if all(math.hypot(x - a, y - b) >= gap for a, b in out):
            out.append((x, y))
            if len(out) == count:
                break
    return out


def tile(top, side, height=None, rings=9):
    """The body of a terrain tile. height(x, y) lifts the ground; it fades to 0 in the free places.
    rings=9 has 486 triangles on top, rings=4 has 96."""
    bm = bmesh.new()
    at = {}

    def lift(x, y):
        return height(x, y) * min(1, max(0, (room(x, y) - 0.35 * TILE_SIDE / rings) / 0.08)) if height else 0

    a, b = Vector((math.sqrt(3) / 2, 0.5)) * TILE_SIDE / rings, Vector((0, 1)) * TILE_SIDE / rings
    for i in range(-rings, rings + 1):
        for j in range(max(-rings, -i - rings), min(rings, -i + rings) + 1):
            x, y = a * i + b * j
            at[i, j] = bm.verts.new((x, y, lift(x, y)))
    for (i, j), v in at.items():
        for p, q in (((i + 1, j), (i, j + 1)), ((i + 1, j - 1), (i + 1, j))):
            if p in at and q in at:
                bm.faces.new((v, at[p], at[q]))
    ground = from_bmesh(bm, "ground", top, closed=False)
    bm = bmesh.new()
    corners = [Vector((x * TILE_SIDE, y * TILE_SIDE, 0)) for x, y in CORNERS]
    levels = [(1.0, 0.0), (1.0, TILE_BOTTOM + 0.015), (0.985, TILE_BOTTOM)]
    loops = [[bm.verts.new((c.x * k, c.y * k, z)) for c in corners] for k, z in levels]
    for low, high in zip(loops[1:], loops):
        for i in range(6):
            bm.faces.new((low[i], low[(i + 1) % 6], high[(i + 1) % 6], high[i]))
    bm.faces.new(loops[-1][::-1])
    return ground, from_bmesh(bm, "rim", side, closed=False)
