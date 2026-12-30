"""A small mesh kit for carved miniatures. Every part is written at up to three levels at once:
"h" the carved original (single stones, shingles, beams), only used to bake, "m" the game mesh and
"l" the mesh of the low level. Blender axes: X right, Y away from the player, Z up; one unit is the
side of a hexagon."""
import math
import random

from mathutils import Matrix, Vector

TAU = math.tau


def at(x=0.0, y=0.0, z=0.0, rz=0.0, rx=0.0, ry=0.0, s=1.0):
    """A place: turned around X, then Y, then Z (degrees), then moved."""
    turn = Matrix.Rotation(math.radians(rz), 4, "Z") @ Matrix.Rotation(math.radians(ry), 4, "Y") @ Matrix.Rotation(math.radians(rx), 4, "X")
    return Matrix.Translation((x, y, z)) @ turn @ Matrix.Scale(s, 4)


def rgb(text):
    """A colour written as #rrggbb, in linear light."""
    values = [int(text[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in values)


class Mesh:
    def __init__(self):
        self.verts, self.faces, self.paint, self.player, self.mark = [], [], [], [], []
        self.key = []  # (colour, metal, rough) of each face: which material carve.py gives it
        self.co, self.seed = [], []  # of each corner: where it is in the grain of its part


class Model:
    def __init__(self, name, seed):
        self.name, self.rng = name, random.Random(seed)
        self.levels = {"h": Mesh(), "m": Mesh(), "l": Mesh()}
        self.place = Matrix.Identity(4)
        self.solids = []  # what the outline in the game goes around

    def solid(self, front, near, far):
        """A block for the outline: a convex front (x, z), counter-clockwise, from y = near to y = far."""
        self.solids.append((front, near, far))

    def add(self, levels, shape, where=None, colour="#808080", vary=0.0, rough=0.8, metal=0.0, player=False, mark=None):
        """`mark(point)` gives the place of a point in the pattern of the player, in units: level, up."""
        verts, faces = shape
        seed = self.rng.random()
        shift = [self.rng.uniform(0, 50) for _ in range(3)]
        spans = [max(v[i] for v in verts) - min(v[i] for v in verts) for i in range(3)]
        long = max(range(3), key=spans.__getitem__)  # the grain runs along the long side
        grain = [tuple(v[(long + 1 + i) % 3] + shift[i] for i in range(3)) for v in verts]
        spot = self.place @ (where or Matrix.Identity(4))
        flip = spot.determinant() < 0
        base = rgb(colour)
        tone = 1 + vary * self.rng.uniform(-1, 1)
        paint = (*(min(1.0, c * tone) for c in base), rough, metal)
        for level in levels:
            mesh = self.levels[level]
            start = len(mesh.verts)
            mesh.verts += [spot @ Vector(v) for v in verts]
            mesh.co += grain
            mesh.seed += [seed] * len(verts)
            for face in faces:
                order = list(reversed(face)) if flip else list(face)
                mesh.faces.append([start + i for i in order])
                mesh.paint.append(paint)
                mesh.key.append((colour, metal, rough))
                mesh.player.append(player)
                mesh.mark.append([mark(Vector(verts[i])) if mark else (0.0, 0.0) for i in order])

    def one_of(self, colours):
        return self.rng.choice(colours)


# --- shapes: (verts, faces), faces counter-clockwise from outside ---

def box(x, y, z, top=1.0, bottom=False, cap=True):
    """A box that stands on its place. `top` narrows its upper face."""
    a, b = x / 2, y / 2
    verts = [(-a, -b, 0), (a, -b, 0), (a, b, 0), (-a, b, 0)] + [(px * top, py * top, z) for px, py in ((-a, -b), (a, -b), (a, b), (-a, b))]
    faces = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    if cap:
        faces.append((4, 5, 6, 7))
    if bottom:
        faces.append((3, 2, 1, 0))
    return verts, faces


def chip(x, y, z, cut):
    """A block with its edges cut, around its centre: a stone, a beam, a shingle."""
    a, b, c = x / 2, y / 2, z / 2
    cut = min(cut, a * 0.9, b * 0.9, c * 0.9)
    verts, index = [], {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                for axis in range(3):
                    p = [sx * (a - cut), sy * (b - cut), sz * (c - cut)]
                    p[axis] = (sx * a, sy * b, sz * c)[axis]
                    index[sx, sy, sz, axis] = len(verts)
                    verts.append(tuple(p))
    faces = []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        for side in (-1, 1):
            ring = []
            for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                s = [0, 0, 0]
                s[axis], s[u], s[v] = side, su, sv
                ring.append(index[(*s, axis)])
            faces.append(tuple(ring if side > 0 else reversed(ring)))
        for su in (-1, 1):
            for sv in (-1, 1):
                lo, hi = [0, 0, 0], [0, 0, 0]
                lo[axis], lo[u], lo[v] = -1, su, sv
                hi[axis], hi[u], hi[v] = 1, su, sv
                quad = (index[(*lo, u)], index[(*hi, u)], index[(*hi, v)], index[(*lo, v)])
                faces.append(quad if su * sv < 0 else tuple(reversed(quad)))
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                tri = tuple(index[sx, sy, sz, k] for k in range(3))
                faces.append(tri if sx * sy * sz > 0 else tuple(reversed(tri)))
    return verts, faces


def hewn(rng, x, y, z, cut, off):
    """A block cut by hand: no corner is where it should be."""
    verts, faces = chip(x, y, z, cut)
    push = {(a, b, c): [rng.uniform(-off, off) for _ in range(3)] for a in (0, 1) for b in (0, 1) for c in (0, 1)}
    return [tuple(v + d for v, d in zip(p, push[p[0] > 0, p[1] > 0, p[2] > 0])) for p in verts], faces


def lathe(profile, n, cap=True, turn=0.0, squash=1.0):
    """A turned shape from (radius, height) points, bottom first."""
    verts, faces, rows = [], [], []
    for r, z in profile:
        if r <= 1e-6:
            rows.append([len(verts)] * n)
            verts.append((0, 0, z))
            continue
        rows.append(list(range(len(verts), len(verts) + n)))
        verts += [(r * math.cos(turn + TAU * i / n), r * squash * math.sin(turn + TAU * i / n), z) for i in range(n)]
    for low, high in zip(rows, rows[1:]):
        for i in range(n):
            j = (i + 1) % n
            face = [low[i], low[j], high[j], high[i]]
            face = [v for k, v in enumerate(face) if v != face[k - 1]]
            if len(face) > 2:
                faces.append(tuple(face))
    if cap and profile[-1][0] > 1e-6:
        faces.append(tuple(rows[-1]))
    return verts, faces


def ball(x, y, z, n, rings):
    """An egg around its centre."""
    profile = [(math.cos(-math.pi / 2 + math.pi * k / rings), math.sin(-math.pi / 2 + math.pi * k / rings)) for k in range(rings + 1)]
    profile[0], profile[-1] = (0, -1), (0, 1)
    verts, faces = lathe(profile, n, cap=False)
    return [(vx * x, vy * y, vz * z) for vx, vy, vz in verts], faces


def sheet(f, nu, nv, closed=False):
    """A surface from f(u, v), both from 0 to 1. Its front is where du x dv points."""
    cols = nu if closed else nu + 1
    verts = [tuple(f(i / nu, j / nv)) for j in range(nv + 1) for i in range(cols)]
    faces = []
    for j in range(nv):
        for i in range(nu):
            k = (i + 1) % cols
            faces.append((j * cols + i, j * cols + k, (j + 1) * cols + k, (j + 1) * cols + i))
    return verts, faces


def slab(f, nu, nv, thick, under=True, top_rim=False):
    """A surface with a thickness (straight down) and closed edges: a roof."""
    verts, faces = sheet(f, nu, nv)
    count, cols = len(verts), nu + 1
    verts = verts + [(x, y, z - thick) for x, y, z in verts]
    rim = [(i, i + 1) for i in range(nu)]
    rim += [(j * cols + nu, (j + 1) * cols + nu) for j in range(nv)]
    rim += [((j + 1) * cols, j * cols) for j in range(nv)]
    if top_rim:
        rim += [(nv * cols + i + 1, nv * cols + i) for i in range(nu)]
    faces += [(b, a, a + count, b + count) for a, b in rim]
    if under:
        faces += [tuple(i + count for i in reversed(face)) for face in faces[: nu * nv]]
    return verts, faces


def solid(outline, depth):
    """A flat outline (x, z), counter-clockwise from the front, pushed back along Y."""
    n = len(outline)
    verts = [(x, 0, z) for x, z in outline] + [(x, depth, z) for x, z in outline]
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    faces += [((i + 1) % n, i, i + n, (i + 1) % n + n) for i in range(n)]
    return verts, faces


def limb(points, n, squash=1.0):
    """A tube through (point, radius) pairs: an arm, a rope, a handle."""
    verts, faces = [], []
    centres = [Vector(p) for p, _ in points]
    for k, (centre, radius) in enumerate(zip(centres, (r for _, r in points))):
        ahead = (centres[min(k + 1, len(centres) - 1)] - centres[max(k - 1, 0)]).normalized()
        side = ahead.cross(Vector((0, 0, 1)) if abs(ahead.z) < 0.9 else Vector((0, 1, 0))).normalized()
        up = side.cross(ahead)
        verts += [tuple(centre + (side * math.cos(TAU * i / n) + up * math.sin(TAU * i / n) * squash) * radius) for i in range(n)]
    for k in range(len(points) - 1):
        for i in range(n):
            j = (i + 1) % n
            faces.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    faces.append(tuple(reversed(range(n))))
    faces.append(tuple(range((len(points) - 1) * n, len(points) * n)))
    return verts, [face[::-1] for face in faces]


# --- carved surfaces, only at level "h" ---

def frame_at(f, u, v, step=1e-3):
    """The place on a surface with X along u, Y along v and Z out of it."""
    here = Vector(f(u, v))
    du = Vector(f(min(u + step, 1), v)) - Vector(f(max(u - step, 0), v))
    dv = Vector(f(u, min(v + step, 1))) - Vector(f(u, max(v - step, 0)))
    x = du.normalized()
    z = x.cross(dv).normalized()
    y = z.cross(x)
    return Matrix.Translation(here) @ Matrix((x, y, z)).transposed().to_4x4()


def span(f, a, b):
    return (Vector(f(*b)) - Vector(f(*a))).length


def shingles(m, f, rows, width, mark=None, player=True, colours=("#e9e9e9",), thick=0.0085, vary=0.10, rough=0.75):
    """Rows of split shingles over a surface, each one a little out of place."""
    rng = m.rng
    for row in range(rows):
        v = (row + 0.5) / rows
        length = span(f, (0.5, row / rows), (0.5, (row + 1) / rows))
        around = sum(span(f, (k / 12, v), ((k + 1) / 12, v)) for k in range(12))
        n = max(3, round(around / width))
        cuts = [0.0]
        for _ in range(n):
            cuts.append(cuts[-1] + rng.uniform(0.75, 1.25))
        slip = rng.uniform(0, 0.5) if row % 2 else 0.0
        cuts = [min(1.0, max(0.0, (c + slip * 0.6) / cuts[-1])) for c in cuts]
        cuts[0], cuts[-1] = 0.0, 1.0
        for a, b in zip(cuts, cuts[1:]):
            if b - a < 1e-3:
                continue
            u = (a + b) / 2
            wide = around * (b - a)
            where = frame_at(f, u, v) @ at(0, 0, thick * 0.25 + rng.uniform(-0.0006, 0.0008), rx=-9, rz=rng.uniform(-3, 3), ry=rng.uniform(-3, 3))
            spot = (mark(u, v),) if mark else ((0.0, 0.0),)
            m.add("h", hewn(rng, wide * 0.95, length * (1.22 + rng.uniform(-0.06, 0.12)), thick, 0.0016, 0.0013), where, m.one_of(colours), vary, rough, player=player, mark=lambda _, spot=spot: spot[0])


def stones(m, f, course, long, colours, out=0.004, vary=0.22, gap=0.93, skip=None, player=False):
    """Courses of hewn stones over a surface: f(u, v) with v up."""
    rng = m.rng
    high = span(f, (0.5, 0), (0.5, 1))
    rows = max(1, round(high / course))
    for row in range(rows):
        v = (row + 0.5) / rows
        around = sum(span(f, (k / 12, v), ((k + 1) / 12, v)) for k in range(12))
        cuts = [0.0]
        first = 0.5 if row % 2 else 1.0
        while cuts[-1] < around:
            cuts.append(cuts[-1] + long * first * rng.uniform(0.7, 1.35))
            first = 1.0
        cuts = [c * around / cuts[-1] for c in cuts]
        for a, b in zip(cuts, cuts[1:]):
            u = (a + b) / 2 / around
            if skip and skip(u, v):
                continue
            where = frame_at(f, u, v) @ at(0, 0, rng.uniform(-0.0012, 0.0012), rz=rng.uniform(-1.6, 1.6), rx=rng.uniform(-3, 3), ry=rng.uniform(-3, 3))
            m.add("h", hewn(rng, (b - a) * gap, high / rows * gap, out * 2, 0.0028, 0.0017), where, m.one_of(colours), vary, 0.9, player=player)


def wall(x0, y0, x1, y1, z0, z1):
    """A flat upright surface from one corner to the next. Walk counter-clockwise around a building."""
    return lambda u, v: (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, z0 + (z1 - z0) * v)


def around(r, z0, z1, r1=None, turn=0.0):
    """The side of a round tower or of a cone."""
    r1 = r if r1 is None else r1
    return lambda u, v: ((r + (r1 - r) * v) * math.cos(turn + TAU * u), (r + (r1 - r) * v) * math.sin(turn + TAU * u), z0 + (z1 - z0) * v)


def spar(a, b, wide, deep):
    """A square beam from a to b: `deep` is its size up and down."""
    a, b = Vector(a), Vector(b)
    ahead = (b - a).normalized()
    side = ahead.cross(Vector((0, 0, 1))).normalized() if abs(ahead.z) < 0.99 else Vector((1, 0, 0))
    up = side.cross(ahead)
    ring = [side * x * wide / 2 + up * z * deep / 2 for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    verts = [tuple(e + r) for e in (a, b) for r in ring]
    faces = [(4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3), (0, 1, 2, 3), (7, 6, 5, 4)]
    return verts, faces
