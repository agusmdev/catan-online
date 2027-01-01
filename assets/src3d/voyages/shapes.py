"""Shapes that the ships, the pieces and the homes share, on top of the carving tools of terrain_a."""
import math

from mathutils import Vector

from mesh import LEVEL, Part, box, tube

TAU = math.tau
PLAIN = (0.0, 1.0)  # far from every mark of the player: only the colour


class Piece(Part):
    """A part that also knows where each corner lies in the pattern of the player: (level, up), in units."""

    def __init__(self):
        super().__init__()
        self.marks = []
        self.solids = []  # what the outline in the game goes around

    def solid(self, front, near, far):
        """A block for the outline: a convex front (x, z), counter-clockwise, from y = near to y = far."""
        self.solids.append((front, near, far))

    def add(self, verts, *rest, marks=None, **more):
        super().add(verts, *rest, **more)
        self.marks += list(marks) if marks else [PLAIN] * (len(self.v) - len(self.marks))
        return self

    def put(self, other, *rest, **more):
        super().put(other, *rest, **more)
        first = len(self.marks) - len(other.v)
        if hasattr(other, "marks"):
            self.marks[first:] = other.marks
        return self


def extrude(outline, y0, y1, side, cap=None, back=True, grain="along", part=None):
    """An outline (x, z), counterclockwise as the player sees it, pulled from y0 to y1. grain: the paint runs
    "along" Y or "across" it, up the outline."""
    n = len(outline)
    verts = [(x, y0, z) for x, z in outline] + [(x, y1, z) for x, z in outline]
    faces = [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    paints = [side] * n if isinstance(side, str) else list(side)
    cap = cap or paints[0]
    faces.append(tuple(range(n)))
    paints.append(cap)
    if back:
        faces.append(tuple(range(2 * n - 1, n - 1, -1)))
        paints.append(cap)
    gone, arc = 0.0, []
    for i, p in enumerate(outline):
        gone += math.dist(p, outline[i - 1]) if i else 0
        arc.append(gone)
    co = [(a, 0.0, y) if grain == "along" else (y, 0.0, a) for y in (y0, y1) for a in arc]
    return (part or Part()).add(verts, faces, paints, co=co)


def shell(profile, y0, y1, thick, paint, cap=None, grain="across"):
    """A roof: a line of points (x, z) from left to right, made thick and pulled from y0 to y1."""
    top = []
    for i, p in enumerate(profile):
        a, b = profile[max(i - 1, 0)], profile[min(i + 1, len(profile) - 1)]
        d = Vector((b[0] - a[0], b[1] - a[1])).normalized()
        top.append((p[0] - d.y * thick, p[1] + d.x * thick))
    return extrude(list(profile) + top[::-1], y0, y1, paint, cap, grain=grain)


def arc(half, foot, rise, n):
    """A round roof line from (-half, foot) to (half, foot)."""
    n = 4 if LEVEL["low"] else n
    return [(-half * math.cos(math.pi * i / n), foot + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]


def sheet(at, nu, nv, paint, thick=0.0, back=None, marks=None, holes=(), part=None, co=None):
    """A cloth: at(u, v) gives a point, u from left to right and v from the foot to the top, seen from -Y.
    It gets a back when `thick` is not 0. holes: the fields (i, j) that are torn out."""
    part = part or Part()
    p = [[Vector(at(i / nu, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
    size = (nu + 1) * (nv + 1)
    fields = [(i, j) for j in range(nv) for i in range(nu) if (i, j) not in holes]
    quad = lambda i, j: (j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i)
    verts = [q for row in p for q in row]
    paints_at = [co(i / nu, j / nv) if co else (q.x, q.y, q.z) for j, row in enumerate(p) for i, q in enumerate(row)]
    put = (lambda v, f, c: part.add(v, f, c, co=paints_at, marks=[marks(q) for q in v] if marks else None)) if isinstance(part, Piece) else (lambda v, f, c: part.add(v, f, c, co=paints_at))
    put(verts, [quad(*f) for f in fields], paint)
    if thick:
        put([q + Vector((0, thick, 0)) for q in verts], [tuple(reversed(quad(*f))) for f in fields], back or paint)
    assert size == len(verts)
    return part


def ribbon(points, widths, z, paint, steps=3):
    """Flat water along a line of points, smooth, a little above the ground."""
    pts, n = [Vector((*p, 0)) for p in points], len(points)
    steps = 1 if LEVEL["low"] else steps
    line = []
    for i in range(n - 1):
        a, b, c, d = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)]
        for k in range(steps):
            t = k / steps
            q = 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3)
            line.append((q, widths[i] + (widths[i + 1] - widths[i]) * t))
    line.append((pts[-1], widths[-1]))
    verts, co, gone = [], [], 0.0
    for i, (q, w) in enumerate(line):
        ahead = (line[min(i + 1, len(line) - 1)][0] - line[max(i - 1, 0)][0]).normalized()
        gone += (q - line[i - 1][0]).length if i else 0
        side = Vector((-ahead.y, ahead.x, 0)) * w
        verts += [q + side + Vector((0, 0, z)), q - side + Vector((0, 0, z))]
        co += [(w, 0, gone * 0.6), (-w, 0, gone * 0.6)]
    return Part().add(verts, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(line) - 1)], paint, co=co)


def beam(a, b, thick, paint, sides=4, part=None):
    """A square timber from a to b."""
    return (part or Part()).put(tube([a, b], [thick * 0.71] * 2, sides, paint, ends=paint, turn=math.pi / 4))


def hull(long, wide, high, paints, n=9, foot=0.0, deck=0.5, blunt=2.6, rise=0.35, stern=0.0, part=None, thick=0.012, sheer=0.8):
    """A hull along X with its bow at +X, that stands on `foot`. paints: (planks, strake, rail, deck). high: its side
    in the middle. rise: how much higher the ends are; stern: more for the back. deck: its height as a share of
    `high`, None for an open boat seen from outside. sheer: how much of the rise the deck takes, 0 for a flat one. Returns (part, z of the deck)."""
    part, low = part if part is not None else Part(), LEVEL["low"]
    n = 5 if low else n
    planks, strake, rail, floor = paints
    ts = [-1 + 2 * i / n for i in range(n + 1)]
    half = lambda t: wide / 2 * max(0.0, 1 - abs(t) ** blunt) ** 0.62 + 0.006
    top = lambda t: foot + high * (1 + rise * abs(t) ** 2.2 + (stern * max(0, -t) ** 2.5))
    end = lambda t, k: t * long / 2 * (0.80 + 0.20 * k ** 0.7)
    levels = [(0.0, 0.42), (0.38, 0.88), (0.70, 1.0), (1.0, 0.97)]
    level_paint = [planks, planks, strake]
    for s in (-1, 1):
        rows = [[(end(t, k), s * half(t) * w, foot + (top(t) - foot) * k) for t in ts] for k, w in levels]
        for r in range(len(rows) - 1):
            verts = rows[r] + rows[r + 1]
            m = n + 1
            quads = [(i, i + 1, m + i + 1, m + i) for i in range(n)]
            if s > 0:
                quads = [q[::-1] for q in quads]
            part.add(verts, quads, level_paint[r], co=[(p[2] * 1.0, 0.0, p[0]) for p in verts])
        lift = (deck or 0) * high
        inner = [(end(t, 0.9), s * max(0.002, half(t) * 0.97 - thick), foot + lift + (top(t) - foot - high) * sheer) for t in ts]
        verts, m = rows[-1] + inner, n + 1
        quads = [(i, i + 1, m + i + 1, m + i) for i in range(n)]
        part.add(verts, quads if s < 0 else [q[::-1] for q in quads], strake, co=[(p[2], 0.0, p[0]) for p in verts])
        edge = [(end(t, 1), s * half(t) * 0.96, top(t) + 0.002) for t in ts]
        part.put(tube(edge, 0.010 * (wide / 0.2) ** 0.5, 3 if low else 4, rail, turn=math.pi / 4, ends=rail))
    lift = (deck or 0) * high
    boards = [[(end(t, 0.9), s * max(0.002, half(t) * 0.97 - thick), foot + lift + (top(t) - foot - high) * sheer) for t in ts] for s in (-1, 1)]
    verts, m = boards[0] + boards[1], n + 1
    part.add(verts, [(i, i + 1, m + i + 1, m + i) for i in range(n)], floor, co=[(p[1], 0.0, p[0]) for p in verts])
    return part, foot + lift


def gable(w, d, h, rise, wall, roof, over=0.024, thick=0.018, trim=None, door=True):
    """A house with its gable to the player."""
    part = Part()
    part.put(extrude([(-w / 2, 0), (w / 2, 0), (w / 2, h), (0, h + rise), (-w / 2, h)], -d / 2, d / 2, wall))
    k = (w / 2 + over) / (w / 2)
    part.put(shell([(-w / 2 * k, h - rise * (k - 1)), (0, h + rise), (w / 2 * k, h - rise * (k - 1))], -d / 2 - over, d / 2 + over, thick, roof, trim))
    if door:
        part.put(box(w * 0.26, 0.010, h * 0.80, "soot"), 0, -d / 2 - 0.002)
    return part
