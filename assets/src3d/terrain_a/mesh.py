"""Small carving tools: a Part is a list of corners and faces, with a paint name for each face.

Blender axes here: X right, Y away from the player, Z up. The export turns them into the axes of the game.
Each corner also carries `mask`, 0 to 1, which the paint uses to go from dark (deep, low) to light (tips, tops),
and `co`, the place where the paint is taken: the long side of a thing runs along its Z.
"""
import math
import random

from functools import wraps

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise


class Part:
    def __init__(self):
        self.v, self.f, self.m, self.k, self.c, self.s = [], [], [], [], [], []

    def add(self, verts, faces, paint, mask=None, co=None, seed=None):
        """paint: one name, or one for each face. mask: one number for each corner, else its height."""
        n = len(self.v)
        verts = [tuple(p) for p in verts]
        self.v += verts
        self.f += [tuple(i + n for i in f) for f in faces]
        self.m += [paint] * len(faces) if isinstance(paint, str) else list(paint)
        self.k += list(mask) if mask is not None else [None] * len(verts)
        if co is None:  # another start for each thing, so that no two have the same marks
            q = (len(verts) * 0.37 + sum(abs(c) for p in verts for c in p) * 7.1) % 5
            co = [(p[0] + q, p[1] - q, p[2] + q) for p in verts]
        self.c += [tuple(p) for p in co]
        if seed is None:
            seed = (sum(p[0] * 13.7 + p[1] * 7.9 + p[2] * 3.3 for p in verts) + len(verts) * 0.618) % 1
        self.s += [seed] * len(verts) if isinstance(seed, float) else list(seed)
        return self

    def put(self, other, x=0.0, y=0.0, z=0.0, turn=0.0, size=1.0, tilt=(0.0, 0.0)):
        """Add another part: turned about Z, tilted about X and Y, scaled, moved."""
        s = size if hasattr(size, "__len__") else (size,) * 3
        mat = (Matrix.Translation((x, y, z)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(tilt[1], 4, "Y")
               @ Matrix.Rotation(tilt[0], 4, "X") @ Matrix.Diagonal((*s, 1.0)))
        return self.add([mat @ Vector(p) for p in other.v], other.f, other.m, other.k, other.c, other.s)

    def seal(self):
        """Corners without a mask get their height in the part, from 0 to 1."""
        z = [p[2] for p in self.v]
        low, span = min(z), max(max(z) - min(z), 1e-6)
        self.k = [(p[2] - low) / span if k is None else k for p, k in zip(self.v, self.k)]
        return self

    @property
    def triangles(self):
        return sum(len(f) - 2 for f in self.f)


LEVEL = {"low": False}


def kept(fn):
    """A part that stands in many places is made once for each level, and shares its place in the atlas."""
    made = {}

    @wraps(fn)
    def make(*args, **kwargs):
        key = (LEVEL["low"], args, tuple(sorted(kwargs.items())))
        if key not in made:
            made[key] = fn(*args, **kwargs)
            made[key].name = fn.__name__.removeprefix("plain_")
        return made[key]
    return make


class Tile(Part):
    """The body of a tile, and a list of the things that stand on it: (part, where, tint)."""

    def __init__(self):
        super().__init__()
        self.stands = []

    def put(self, other, x=0.0, y=0.0, z=0.0, turn=0.0, size=1.0, tilt=(0.0, 0.0), tint=None):
        s = size if hasattr(size, "__len__") else (size,) * 3
        where = (Matrix.Translation((x, y, z)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(tilt[1], 4, "Y")
                 @ Matrix.Rotation(tilt[0], 4, "X") @ Matrix.Diagonal((*s, 1.0)))
        self.stands.append((other, where, tint))
        return self

    @property
    def triangles(self):
        return super().triangles + sum(p.triangles for p, _, _ in self.stands)


def wobble(p, amount, scale, seed=0.0):
    q = Vector(p) * scale + Vector((seed * 7.3, seed * 3.1, seed * 5.7))
    return Vector(p) + noise.noise_vector(q) * amount


def lathe(profile, n, paint, *, jitter=0.0, seed=0, turn=0.0, oval=1.0, mask=None):
    """Turn a list of (radius, height) about Z. A radius of 0 at an end closes it."""
    rng, part = random.Random(seed), Part()
    verts, faces, rings, masks = [], [], [], []
    for i, (r, z) in enumerate(profile):
        k = None if mask is None else mask[i]
        if r <= 1e-6:
            rings.append([len(verts)])
            verts.append((0, 0, z))
            masks.append(k)
            continue
        rings.append(list(range(len(verts), len(verts) + n)))
        for j in range(n):
            a = turn + math.tau * j / n
            q = r * (1 + rng.uniform(-jitter, jitter))
            verts.append((q * math.cos(a), q * math.sin(a) * oval, z + rng.uniform(-jitter, jitter) * r * 0.5))
            masks.append(k)
    paints = []
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        name = paint if isinstance(paint, str) else paint[i]
        for j in range(n):
            j2 = (j + 1) % n
            if len(a) == 1:
                f = (a[0], b[j2], b[j])
            elif len(b) == 1:
                f = (a[j], a[j2], b[0])
            else:
                f = (a[j], a[j2], b[j2], b[j])
            if len(a) == 1 and len(b) == 1:
                continue
            faces.append(f)
            paints.append(name)
    return part.add(verts, faces, paints, masks, co=[(x, y, z + seed * 0.37) for x, y, z in verts])


def tube(path, radii, n, paint, *, ends=None, turn=0.0, jitter=0.0, seed=0):
    """A round bar along a path. ends: the paint of the two cut faces, or None for open ends."""
    rng, part = random.Random(seed), Part()
    pts = [Vector(p) for p in path]
    radii = radii if hasattr(radii, "__len__") else [radii] * len(pts)
    verts, faces, co = [], [], []
    start, gone = (seed * 0.731 + pts[0].x * 3.7 + pts[0].z * 5.1 + pts[-1].y * 9.7) % 3, 0.0
    ref = Vector((0, 0, 1))
    if abs((pts[-1] - pts[0]).normalized().dot(ref)) > 0.9:
        ref = Vector((1, 0, 0))
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = d.cross(ref).normalized()
        up = side.cross(d)
        gone += (p - pts[i - 1]).length if i else 0
        for j in range(n):
            a = turn + math.tau * j / n
            r = radii[i] * (1 + rng.uniform(-jitter, jitter))
            verts.append(p + side * (math.cos(a) * r) + up * (math.sin(a) * r))
            co.append((math.cos(a) * r, math.sin(a) * r, start + gone))
    for i in range(len(pts) - 1):
        for j in range(n):
            j2 = (j + 1) % n
            faces.append((i * n + j, i * n + n + j, i * n + n + j2, i * n + j2))
    paints = [paint] * len(faces)
    if ends:
        last = (len(pts) - 1) * n
        faces += [tuple(range(n)), tuple(range(last, last + n))[::-1]]
        paints += [ends, ends]
    return part.add(verts, faces, paints, co=co)


def box(sx, sy, sz, paint, *, jitter=0.0, seed=0, bottom=False, taper=1.0, z=0.0):
    """A block that stands on z. The bottom is left out, nobody sees it."""
    rng = random.Random(seed)
    verts = []
    for h, t in ((0, 1.0), (1, taper)):
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            verts.append((x * sx / 2 * t + rng.uniform(-jitter, jitter), y * sy / 2 * t + rng.uniform(-jitter, jitter),
                          z + h * (sz + rng.uniform(-jitter, jitter))))
    faces = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
    if bottom:
        faces.append((3, 2, 1, 0))
    q = rng.uniform(0, 5)
    longest = max((sx, 0), (sy, 1), (sz, 2))[1]
    order = {0: (1, 2, 0), 1: (0, 2, 1), 2: (0, 1, 2)}[longest]
    return Part().add(verts, faces, paint, co=[(p[order[0]] + q, p[order[1]] - q, p[order[2]] + q) for p in verts])


def ball(rx, ry, rz, paint, *, detail=2, rough=0.0, scale=6.0, seed=0, z=0.0):
    """detail 1 is 20 triangles, 2 is 80, 3 is 320."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1.0)
    verts = [wobble((v.co.x, v.co.y, v.co.z), rough, scale / 4, seed) for v in bm.verts]
    faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return Part().add([(p.x * rx, p.y * ry, p.z * rz + z) for p in verts], faces, paint)


def crown(balls, paint, triangles, *, voxel=0.02, lump=0.02, seed=0):
    """Foliage: balls grown together, made uneven, then cut down to a number of triangles."""
    bm = bmesh.new()
    for x, y, z, r in balls:
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r, matrix=Matrix.Translation((x, y, z)))
    mesh = bpy.data.meshes.new("crown")
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new("crown", mesh)
    bpy.context.collection.objects.link(ob)
    remesh = ob.modifiers.new("r", "REMESH")
    remesh.mode, remesh.voxel_size = "VOXEL", voxel
    smooth = ob.modifiers.new("s", "SMOOTH")
    smooth.iterations = 2
    full = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    count = sum(len(p.vertices) - 2 for p in full.polygons)
    cut = ob.modifiers.new("d", "DECIMATE")
    cut.ratio = min(1.0, triangles / count)
    out = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    verts = [wobble(v.co, lump, 14, seed) for v in out.vertices]
    faces = [tuple(p.vertices) for p in out.polygons]
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(mesh)
    return Part().add(verts, faces, paint)


def slab(outline, z0, z1, side, top, *, lean=0.02, jitter=0.006, seed=0, steps=1):
    """An outline (counterclockwise) raised from z0 to z1 with cut sides that lean inwards."""
    rng, n = random.Random(seed), len(outline)
    c = np.mean(np.array(outline), axis=0)
    verts, faces = [], []
    for s in range(steps + 1):
        t = s / steps
        for x, y in outline:
            d = np.array((x, y)) - c
            d = d / (np.linalg.norm(d) + 1e-9)
            pull = lean * t + rng.uniform(-jitter, jitter)
            verts.append((x - d[0] * pull, y - d[1] * pull, z0 + (z1 - z0) * t + (rng.uniform(-jitter, jitter) if s else 0) * 0.6))
    for s in range(steps):
        for j in range(n):
            j2 = (j + 1) % n
            faces.append((s * n + j, s * n + j2, s * n + n + j2, s * n + n + j))
    paints = [side] * len(faces)
    faces.append(tuple(range(steps * n, steps * n + n)))
    return Part().add(verts, faces, paints + [top])


def tuft(blades, height, spread, paint, seed=0, width=0.010):
    """Grass: each blade is a thin pyramid of three sides."""
    rng, part = random.Random(seed), Part()
    for i in range(blades):
        a = math.tau * (i + rng.uniform(-0.3, 0.3)) / blades
        out = spread * rng.uniform(0.5, 1.0)
        h = height * rng.uniform(0.65, 1.0)
        base = Vector((math.cos(a), math.sin(a), 0)) * spread * 0.25
        tip = Vector((math.cos(a) * out, math.sin(a) * out, h))
        ring = [base + Vector((math.cos(a + b), math.sin(a + b), 0)) * width for b in (0, 2.1, 4.2)]
        part.add([*ring, tip], [(0, 1, 3), (1, 2, 3), (2, 0, 3)], paint, (0, 0, 0, 1))
    return part
