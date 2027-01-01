"""Parts that several models of this family share. Levels as in ../pieces/kit.py: h carved, m game, l low."""
import math
from contextlib import contextmanager

from kit import TAU, at, ball, box, chip, frame_at, hewn, lathe, limb, sheet, shingles, slab, solid, spar, stones, wall
from paints import DARK, FRESH, GOLD, INK, IRON, LAMP, MORTAR, OAK, OAKS, PINE, PLASTER, ROCKS, STRAW, WARM

PLAIN = lambda p: (0.0, 1.0)  # far from every mark of the player
SHINGLE = 0.0055  # thickness


@contextmanager
def placed(m, where):
    """Everything inside stands on `where`."""
    before = m.place
    m.place = before @ where
    yield
    m.place = before


def moved(shape, x=0.0, y=0.0, z=0.0):
    verts, faces = shape
    return [(a + x, b + y, c + z) for a, b, c in verts], faces


def coat(m, shape, levels="ml", colour="#808080", **more):
    """The game mesh of something whose picture comes from carved parts."""
    m.add(levels, shape, colour=colour, **more)


def plinth(m, w, d, high=0.020, colours=WARM, levels="ml"):
    """The paved ground that every workshop stands on."""
    a, b = w / 2, d / 2
    coat(m, box(w, d, high), levels)
    m.add("h", box(w - 0.006, d - 0.006, high - 0.003), colour=MORTAR, rough=0.9)
    stones(m, lambda u, v: (-a + w * u, -b + d * v, high - 0.004), 0.060, 0.078, colours, 0.004, gap=0.88)
    c = [(-a, -b), (a, -b), (a, b), (-a, b)]
    for i in range(4):
        stones(m, wall(*(0.985 * k for k in c[i]), *(0.985 * k for k in c[(i + 1) % 4]), 0, high), high, 0.07, colours, 0.003)


def masonry(m, w, d, z0, z1, colours=ROCKS, top=1.0, course=0.044, long=0.064, levels="ml", skip=None):
    """A block of hewn stones around the origin of m.place. `top` narrows it. skip(side, u, v): a hole."""
    a, b, tall = w / 2, d / 2, z1 - z0
    coat(m, moved(box(w, d, tall, top), z=z0), levels)
    m.add("h", moved(box(w * 0.975, d * 0.975, tall, top), z=z0), colour=MORTAR, rough=0.9)
    c = [(-a, -b), (a, -b), (a, b), (-a, b)]
    for i in range(4):
        (x0, y0), (x1, y1) = c[i], c[(i + 1) % 4]
        f = lambda u, v, x0=x0, y0=y0, x1=x1, y1=y1: ((x0 + (x1 - x0) * u) * (1 + (top - 1) * v), (y0 + (y1 - y0) * u) * (1 + (top - 1) * v), z0 + tall * v)
        stones(m, f, course, long, colours, 0.003, gap=0.87, skip=(lambda u, v, i=i: skip(i, u, v)) if skip else None)


def timbered(m, w, d, z0, z1, fill=PLASTER, beam=DARK, posts=3, levels="ml", gable=None):
    """Plaster between dark beams. gable: the height of a pointed front and back, with its ridge along Y."""
    a, b, tall = w / 2, d / 2, z1 - z0
    front = [(-a, z0), (a, z0), (a, z1), *([(0, gable)] if gable else []), (-a, z1)]
    coat(m, moved(solid(front, d), y=-b), levels)
    m.add("h", moved(solid([(x * 0.98, z) for x, z in front], d * 0.98), y=-b * 0.98), colour=fill, rough=0.92)
    for side in (-1, 1):
        for k in range(posts):
            x = (k / (posts - 1) - 0.5) * (w - 0.016)
            m.add("h", hewn(m.rng, 0.018, 0.010, tall, 0.002, 0.001), at(x, side * b * 0.985, z0 + tall / 2), beam)
        for z in (z0 + 0.008, z1 - 0.006):
            m.add("h", hewn(m.rng, w, 0.011, 0.017, 0.002, 0.001), at(0, side * b * 0.985, z), beam)
            m.add("h", hewn(m.rng, 0.011, d, 0.017, 0.002, 0.001), at(side * a * 0.985, 0, z), beam)
        for k in range(2):
            m.add("h", hewn(m.rng, 0.010, 0.018, tall, 0.002, 0.001), at(side * a * 0.985, (k - 0.5) * (d - 0.016), z0 + tall / 2), beam)
        m.add("h", spar((side * a * 0.985, -b * 0.8, z0 + 0.01), (side * a * 0.985, b * 0.1, z1 - 0.01), 0.010, 0.016), colour=beam)
        if gable:
            m.add("h", spar((0, side * b * 0.985, z1), (0, side * b * 0.985, gable - 0.01), 0.018, 0.010), colour=beam)


def gabled(m, half, eave, ridge, y0, y1, colours, rows=5, thick=0.026, levels="ml", width=0.046, cap=None, **paint):
    """Two slopes whose ridge runs along Y. Straw hangs in bundles, everything else lies in shingles."""
    long, straw = y1 - y0, colours[0] in (STRAW, FRESH[0])
    for side in (-1, 1):
        def f(u, v, side=side):
            along = u if side > 0 else 1 - u
            return (side * half * (1 - v), y0 + long * along, eave + (ridge - eave) * v)
        m.add(levels, slab(f, 1, 1, thick), colour=colours[0], **paint)
        m.add("h", slab(f, 4, 4, thick), colour=colours[1])
        # Thin and short: what stands out more than 0.009 is out of reach of the bake and leaves dark specks.
        shingles(m, f, rows, width, player=False, colours=colours, thick=0.0065 if straw else SHINGLE, vary=0.05)
    m.add("h", chip(0.030, long * 1.01, 0.018, 0.005), at(0, (y0 + y1) / 2, ridge - 0.003), cap or colours[0])


def door(m, x, y, wide, high, z=0.0, frame=OAK, leaf=DARK):
    m.add("h", box(wide + 0.022, 0.012, high + 0.012), at(x, y, z), frame)
    m.add("h", box(wide, 0.016, high), at(x, y, z), leaf)
    m.add("h", ball(0.004, 0.004, 0.004, 8, 5), at(x + wide * 0.32, y - 0.009, z + high * 0.5), GOLD, metal=1, rough=0.4)


def lit(m, points, y, levels="m"):
    """The face of something that burns, a hair before its wall. It is an island of its own in the atlas, so
    its light, whose picture is small, does not run over the wall. points: (x, z), counter-clockwise."""
    m.add(levels, ([(x, y, z) for x, z in points], [tuple(range(len(points)))]), colour=LAMP)


def window(m, x, y, wide, high, z, frame=OAK, light=LAMP):
    """It is lit by night."""
    m.add("h", box(wide + 0.018, 0.012, high + 0.018), at(x, y, z - 0.009), frame)
    m.add("h", box(wide, 0.015, high), at(x, y, z), light)
    m.add("h", box(0.006, 0.018, high), at(x, y, z), frame)
    m.add("h", box(wide, 0.018, 0.006), at(x, y, z + high / 2), frame)
    lit(m, [(x - wide / 2, z), (x + wide / 2, z), (x + wide / 2, z + high), (x - wide / 2, z + high)], y - 0.0035)


def wheel(m, where, r, thick=0.018, sides=(12, 7), spokes=8, wood=OAK, levels="ml"):
    """A cart wheel whose axle runs along Y, its outside to -Y."""
    turn = where @ at(rx=90)
    ring = lambda n: lathe([(r, -thick / 2), (r, thick / 2)], n)
    for level, n in zip("ml", sides):
        if level in levels:
            m.add(level, ring(n), turn, wood)
    m.add("h", lathe([(r * 0.86, -thick * 0.35), (r * 0.86, thick * 0.18)], 32), turn, INK, rough=1)
    m.add("h", lathe([(r * 0.80, -thick / 2), (r, -thick / 2), (r * 1.01, 0), (r, thick / 2), (r * 0.80, thick / 2), (r * 0.80, 0)], 40, cap=False), turn, wood)
    m.add("h", lathe([(r * 1.0, -thick * 0.3), (r * 1.03, -thick * 0.3), (r * 1.03, thick * 0.3), (r * 1.0, thick * 0.3)], 40, cap=False), turn, IRON, metal=0.6, rough=0.5)
    for k in range(spokes):
        m.add("h", chip(r * 0.84, r * 0.15, thick * 0.6, 0.002), turn @ at(rz=360 * k / spokes) @ at(r * 0.42, 0, thick * 0.2), wood)
    m.add("h", lathe([(r * 0.26, 0), (r * 0.24, thick * 0.55), (r * 0.12, thick * 0.75)], 16), turn, wood)


def lantern(m, where, s=1.0, levels="ml", sides=(8, 5), light=LAMP):
    """A globe of oiled paper on hoops. Its handle is at the origin and it hangs down 0.062 times s. It is round
    and not capped, because the player looks at it from above: that of the robber has a roof and a frame."""
    where = where @ at(0, 0, -0.034 * s, s=s)
    for level, n, k in zip("ml", sides, (5, 3)):
        if level in levels:
            m.add(level, ball(0.0265, 0.0265, 0.0275, n, k), where, light)
    m.add("h", ball(0.0262, 0.0262, 0.0272, 40, 26), where, light)
    for z in (-0.0140, 0.0, 0.0140):  # the hoops under the paper, as broad as a pixel
        r = 0.0265 * math.sqrt(1 - (z / 0.0275) ** 2)
        m.add("h", lathe([(r - 0.001, z - 0.0019), (r + 0.0008, z), (r - 0.001, z + 0.0019)], 40, cap=False), where, "#c4701c")
    m.add("h", lathe([(0.0075, 0.0255), (0.0065, 0.031), (0.002, 0.034)], 14), where, IRON, metal=0.6, rough=0.5)
    m.add("h", lathe([(0.004, -0.030), (0.007, -0.026)], 12), where, IRON, metal=0.6, rough=0.5)


def barrel(m, where, r, long, sides=(9, 5), levels="ml", staves=14, wood=OAKS, hoop=IRON):
    """Standing on its place."""
    belly = lambda v: r * (0.84 + 0.16 * math.sin(math.pi * v))
    for level, n in zip("ml", sides):
        if level in levels:
            rows = (0, 0.5, 1) if level == "m" else (0, 1)
            m.add(level, lathe([(belly(v) if level == "m" else r * 0.95, long * v) for v in rows], n), where, OAK)
    m.add("h", lathe([(belly(v / 8) * 0.96, long * v / 8 * 0.985) for v in range(9)], 40), where, DARK)
    for k in range(staves):
        f = lambda u, v, k=k: (belly(v) * math.cos(TAU * (k + 0.04 + 0.92 * u) / staves), belly(v) * math.sin(TAU * (k + 0.04 + 0.92 * u) / staves), long * v)
        m.add("h", sheet(f, 4, 10), where, m.one_of(wood))
    m.add("h", lathe([(belly(1) * 0.9, long * 0.985), (belly(1) * 0.9, long * 0.990)], 32), where, m.one_of(wood))
    for v in (0.10, 0.30, 0.70, 0.90):
        m.add("h", lathe([(belly(v - 0.03) + 0.001, long * (v - 0.03)), (belly(v) + 0.003, long * v), (belly(v + 0.03) + 0.001, long * (v + 0.03))], 40, cap=False), where, hoop, metal=0.6, rough=0.5)


def sack(m, where, s=1.0, colour="#c9ab78", levels="m"):
    def bag(n, k, lumps=0.0):
        verts, faces = ball(0.030 * s, 0.026 * s, 0.036 * s, n, k)
        return [(x * (1 + lumps * math.sin(x * 160 + z * 90)), y * (1 + lumps * math.sin(y * 140)), max(z, -0.026 * s)) for x, y, z in verts], faces
    m.add(levels, bag(6, 4), where @ at(0, 0, 0.026 * s), colour)
    m.add("h", bag(32, 20, 0.05), where @ at(0, 0, 0.026 * s), colour, rough=1)
    m.add("h", lathe([(0.008 * s, 0), (0.014 * s, 0.012 * s)], 12), where @ at(0, 0, 0.057 * s), colour, rough=1)


def crate(m, w, d, h):
    """A box of three rows of boards with a batten at each corner. Its lid is for who uses it."""
    m.add("ml", box(w, d, h), colour=PINE)
    m.add("h", box(w - 0.006, d - 0.006, h), colour=DARK)
    for side in range(4):
        with placed(m, at(rz=90 * side)):
            half, wide = (d / 2, w) if side % 2 == 0 else (w / 2, d)
            for k in range(3):
                m.add("h", hewn(m.rng, wide * 0.97, 0.006, h / 3 * 0.92, 0.0015, 0.0006), at(0, -half + 0.003, h * (k + 0.5) / 3), m.one_of((PINE, "#9c7044")))
            for x in (-0.42, 0.42):
                m.add("h", chip(0.010, 0.007, h * 0.98, 0.0015), at(x * wide, -half + 0.0015, h / 2), OAK)


def striped(m, f, bands, colours, nu=4, nv=8, **paint):
    """A cloth f(u, v) in bands along u, carved only."""
    for k in range(bands):
        m.add("h", sheet(lambda u, v, k=k: f((k + u) / bands, v), nu, nv), colour=colours[k % len(colours)], rough=0.96, **paint)


def tent(m, where, r, eave, top, sides, colours, bands=12, wide=1.12, flag=None, door_at=-90):
    """A round tent: a wall, and a roof that hangs over it. sides: of the game mesh and of the low one."""
    for level, n in zip("ml", sides):
        turn = math.radians(door_at) + math.pi / n
        m.add(level, lathe([(r, 0), (r * 0.94, eave)], n, cap=False, turn=turn), where, colours[0])
        m.add(level, lathe([(r * wide, eave - 0.012), (r * wide * 0.42, eave + (top - eave) * 0.42), (0, top)], n, turn=turn), where, colours[0])
    cloth = lambda u, v: ((r * (1 - 0.06 * v) + 0.002 * math.cos(TAU * u * bands)) * math.cos(TAU * u), (r * (1 - 0.06 * v) + 0.002 * math.cos(TAU * u * bands)) * math.sin(TAU * u), eave * v)
    def roof(u, v):
        ring = r * wide * (1 - v) * (1 - 0.32 * math.sin(math.pi * v)) + 0.003
        z = eave - 0.012 + (top - eave + 0.012) * v
        return (ring * math.cos(TAU * u), ring * math.sin(TAU * u), z)
    fringe = lambda u, v: (r * wide * 1.004 * math.cos(TAU * u), r * wide * 1.004 * math.sin(TAU * u), eave - 0.012 - 0.010 * (1 - v) * abs(math.sin(TAU * u * bands / 2)) + 0.012 * v)
    with placed(m, where):
        striped(m, cloth, bands, colours)
        striped(m, roof, bands, colours)
        striped(m, fringe, bands, colours[::-1], 6, 2)
        a = math.radians(door_at)
        m.add("h", solid([(-0.030, 0), (0.030, 0), (0.004, eave * 0.86), (-0.004, eave * 0.86)], 0.012), at(r * 0.985 * math.cos(a), r * 0.985 * math.sin(a), 0, rz=door_at + 90) @ at(0, -0.004, 0), INK, rough=1)
        m.add("hm", limb([((0, 0, top - 0.02), 0.005), ((0, 0, top + 0.055), 0.003)], 4), colour=OAK)
        if flag:
            pennant(m, at(0, 0, top + 0.052), flag)


def pennant(m, where, colour, long=0.075, high=0.034, levels="hm"):
    """A pointed flag that blows to +X. It has a thickness, so it shows from both sides."""
    m.add(levels, moved(solid([(0, -high), (long * 0.55, -high * 0.72), (long, -high * 0.45), (long * 0.55, -high * 0.2), (0, 0)], 0.005), y=-0.0025), where, colour, rough=0.96)


def figure_limb(m, points, colour, sides=(6, 4), levels="ml", rough=0.96):
    """An arm or a leg at every level."""
    for level, n in zip("ml", sides):
        if level in levels:
            m.add(level, limb(points, n), colour=colour)
    m.add("h", limb(points, 24), colour=colour, rough=rough)


__all__ = [n for n in dir() if not n.startswith("_")]
