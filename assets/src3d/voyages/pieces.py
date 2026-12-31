"""Pieces of the players, the cargo on deck, the raider and the fever. Each function gives one Part that stands on Z = 0.

The deck of `voyager` has three holds in a row. A thing of the cargo stands with its origin at a hold:

    hold   Blender (x, y, z)        file and game (x, y, z)
    1      ( 0.030, -0.018, 0.066)  ( 0.030, 0.066, 0.018)     before the mast, next to the bow
    2      (-0.055, -0.018, 0.066)  (-0.055, 0.066, 0.018)     amidships
    3      (-0.140, -0.018, 0.066)  (-0.140, 0.066, 0.018)     at the stern

`cargo_settlers` takes two holds: it stands in the middle between them, at x = -0.0125 (1 and 2) or -0.0975 (2 and 3).
Fill them from 1 to 3.

Each is also built for the low level, with fewer sides and the same outline: `few` says how many. The pieces of a player also have the plain blocks that the outline in the game goes around: `m.solid`, as in ../pieces.
"""
import math

import mesh
from mesh import LEVEL, Part, box, crown
from shapes import TAU, Piece, beam, extrude, hull, sheet, shell

DECK = 0.066
HOLDS = [(0.030, -0.018, DECK), (-0.055, -0.018, DECK), (-0.140, -0.018, DECK)]
PLAYER_HULL = ("player_hull", "player_beam", "player_beam", "player_deck")


def few(count, least=3):
    """How many sides or fields, on the level that is being built."""
    return max(least, round(count * 0.55)) if LEVEL["low"] else count


def lathe(profile, n, *rest, **more):
    return mesh.lathe(profile, few(n, 4), *rest, **more)


def tube(path, radii, n, *rest, **more):
    return mesh.tube(path, radii, few(n), *rest, **more)


def ball(*sizes, detail, **more):
    return mesh.ball(*sizes, detail=1 if LEVEL["low"] else detail, **more)


# ---------------------------------------------------------------- pieces of a player

def upright(m, x0, x1, z0, z1, near, far):
    m.solid([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], near, far)


def bar(m, a, b, thick, count):
    """The blocks along a beam from a up to b that also goes in depth: `count` short ones, or one would be a wall."""
    long = math.hypot(b[0] - a[0], b[2] - a[2])
    nx, nz = (b[2] - a[2]) / long * thick / 2, -(b[0] - a[0]) / long * thick / 2
    at = lambda k: tuple(p + (q - p) * k / count for p, q in zip(a, b))
    for k in range(count):
        p, q = at(k), at(k + 1)
        m.solid([(p[0] + nx, p[2] + nz), (q[0] + nx, q[2] + nz), (q[0] - nx, q[2] - nz), (p[0] - nx, p[2] - nz)],
                min(p[1], q[1]) - thick / 2, max(p[1], q[1]) + thick / 2)


def wharf():
    """A small boathouse, a landing stage on piles and a tall derrick. Its outline is a gable with an arm beside
    it: neither the single roof of a settlement nor the teeth of a city."""
    m = Piece()
    # the stage
    m.put(box(0.300, 0.330, 0.030, "player_deck", z=0.052), 0.105, -0.030)
    if LEVEL["low"]:
        m.put(box(0.292, 0.344, 0.014, "player_beam", z=0.080), 0.1015, -0.028)
    for i in range(0 if LEVEL["low"] else 7):  # planks, a little uneven, that stick out to the front
        x = -0.026 + i * 0.0425
        m.put(box(0.0375, 0.338 + 0.012 * (i % 2), 0.014, "player_beam", z=0.080), x, -0.028)
    for x in (-0.028, 0.105, 0.236):
        for y in (-0.176, 0.116):
            m.put(lathe([(0.018, 0), (0.017, 0.070)], 6, "player_dark"), x, y)
    for x in (0.105, 0.236):  # mooring posts at the edge of the water
        post = [(0.020, 0.06), (0.024, 0.148), (0, 0.156)] if LEVEL["low"] else [(0.018, 0.06), (0.018, 0.128), (0.025, 0.134), (0.022, 0.150), (0, 0.156)]
        m.put(lathe(post, 7, "player_beam"), x, -0.180)
    # the boathouse: gable to the player, marks on both slopes
    x, w, d, h, rise = -0.128, 0.196, 0.262, 0.150, 0.150
    y0, y1 = -0.118, -0.118 + d
    m.put(extrude([(x - w / 2, 0), (x + w / 2, 0), (x + w / 2, h), (x, h + rise), (x - w / 2, h)], y0, y1, "player_wall"))
    m.put(extrude([(x - 0.050, 0), (x + 0.050, 0), (x + 0.050, 0.088), (x + 0.026, 0.122), (x - 0.026, 0.122), (x - 0.050, 0.088)], y0 - 0.006, y0 + 0.01, "player_dark"))
    m.put(extrude([(x - 0.062, 0.120), (x + 0.062, 0.120), (x + 0.062, 0.136), (x - 0.062, 0.136)], y0 - 0.012, y0 + 0.01, "player_beam"))
    slope, half, eave, ridge = 0.026, w / 2 + 0.014, h - 0.018, h + rise + 0.006
    tall, long = math.hypot(half, ridge - eave), d + 2 * slope
    for s in (-1, 1):
        def at(u, v, s=s):
            along = u if s > 0 else 1 - u
            return (x + s * half * (1 - v), y0 - slope + long * along, eave + (ridge - eave) * v)
        lift = 0.022
        n = (s * (ridge - eave) / tall * lift, half / tall * lift)
        verts = [at(0, 0), at(1, 0), at(1, 1), at(0, 1)]
        over = [(p[0] + n[0], p[1], p[2] + n[1]) for p in verts]
        over[2], over[3] = (x, over[2][1], ridge + 0.026), (x, over[3][1], ridge + 0.026)
        m.add(over, [(0, 1, 2, 3)], "player_roof", co=[(p[1], 0, k * tall) for p, k in zip(over, (0, 0, 1, 1))], marks=[(-long / 2, -0.44 * tall), (long / 2, -0.44 * tall), (long / 2, 0.56 * tall), (-long / 2, 0.56 * tall)])
        rim = [*verts, *over]
        m.add(rim, [(1, 0, 4, 5), (0, 3, 7, 4), (2, 1, 5, 6), (3, 2, 1, 0)], "player_beam")
    # the derrick: a stout mast, a boom that reaches over the water, and a bale on its rope
    mast, tip = (0.075, 0.052), (0.226, -0.056, 0.478)
    m.put(beam((*mast, 0.08), (*mast, 0.440), 0.040, "player_beam", part=Part()))
    m.put(box(0.062, 0.062, 0.022, "player_beam", z=0.432), *mast)
    m.put(beam((0.082, 0.046, 0.170), tip, 0.034, "player_beam", part=Part()))
    m.put(tube([(*mast, 0.448), tip], 0.0085, 4, "player"))
    m.put(tube([tip, (tip[0], tip[1], 0.285)], 0.0080, 4, "player"))
    m.put(box(0.074, 0.074, 0.068, "player_wall", z=0.216), tip[0] - 0.004, tip[1])
    m.put(box(0.080, 0.022, 0.074, "player_beam", z=0.213), tip[0] - 0.004, tip[1])
    wheel = Part().put(tube([(0, -0.017, 0), (0, 0.017, 0)], 0.062, 10, "player_beam", ends="player_wall"))  # the winch
    m.put(wheel, mast[0], mast[1] - 0.036, 0.168)
    m.put(tube([(mast[0], mast[1] - 0.062, 0.168), (mast[0], mast[1] - 0.040, 0.168)], 0.016, 6, "player_dark", ends="player_dark"))
    upright(m, -0.045, 0.256, 0, 0.094, -0.200, 0.135)
    m.solid([(x - w / 2, 0), (x + w / 2, 0), (x + w / 2, h), (x, h + rise), (x - w / 2, h)], y0, y1)
    m.solid([(x - 0.130, 0.132), (x + 0.130, 0.132), (x + 0.130, 0.146), (x, 0.332), (x - 0.130, 0.146)], y0 - slope, y1 + slope)
    upright(m, 0.053, 0.097, 0.09, 0.454, 0.030, 0.074)
    bar(m, (0.082, 0.046, 0.170), tip, 0.036, 3)
    upright(m, tip[0] - 0.044, tip[0] + 0.036, 0.213, 0.290, tip[1] - 0.037, tip[1] + 0.037)
    return m


def voyager():
    """The ship of a player: round and open, with one broad sail that hangs high over the cargo."""
    m = Piece()
    hull(0.400, 0.186, 0.112, PLAYER_HULL, n=10, deck=(DECK / 0.112), rise=0.42, part=m, thick=0.014, sheer=0)
    m.put(beam((0.176, 0, 0.112), (0.200, 0, 0.196), 0.024, "player_beam", part=Part()))  # the stem, higher than the stern
    m.put(box(0.018, 0.012, 0.110, "player_wall"), -0.194, 0, 0.012)
    m.put(tube([(-0.150, 0.040, 0.150), (-0.205, 0.012, 0.160)], 0.007, 4, "player_beam", ends="player_beam"))
    mx, my = 0.094, 0.030
    m.put(tube([(mx, my, 0.06), (mx, my, 0.402)], [0.0145, 0.0095], 6, "player_wall", ends="player_wall"))
    foot, head = 0.196, 0.372

    def sail(u, v):
        """The leech is at the stern. The cloth is full in its middle and comes towards the player."""
        x = mx - 0.004 - (0.252 - 0.070 * v ** 1.4) * (1 - u)
        z = foot + (head - foot) * v + 0.036 * (1 - u) * (v - 0.25)
        return (x, my - 0.012 - 0.034 * math.sin(math.pi * u) * math.sin(math.pi * (0.15 + 0.8 * v)), z)
    middle = ((sail(0, 0.5)[0] + mx) / 2, (foot + head) / 2 + 0.004)
    sheet(sail, few(6), few(4), "player", 0.012, "player_wall", marks=lambda q: (q.x - middle[0], q.z - middle[1]), part=m)
    a, b = sail(0, 0), sail(1, 0)
    m.put(tube([(a[0] - 0.012, a[1] + 0.006, a[2] - 0.004), (b[0] + 0.02, b[1] + 0.006, b[2] - 0.004)], 0.0095, 5, "player_beam", ends="player_beam"))
    a, b = sail(0, 1), sail(1, 1)
    m.put(tube([(a[0] - 0.014, a[1] + 0.006, a[2] + 0.004), (b[0] + 0.02, b[1] + 0.006, b[2] + 0.002)], 0.0095, 5, "player_beam", ends="player_beam"))
    m.put(tube([(mx, my, 0.385), (0.194, 0, 0.182)], 0.0042, 3, "player_beam"))
    m.add([(mx + 0.004, my, 0.414), (mx + 0.004, my, 0.384), (mx + 0.074, my - 0.004, 0.396)], [(0, 1, 2), (2, 1, 0)], "player")
    # The hull is a lens from above, so its blocks get narrower to both ends: x, half of its width and height there. They
    # are lower than the rail, and that of the sail begins above its foot, or their lines would fill the hold between them.
    ribs = [(-0.206, 0.030, 0.120), (-0.160, 0.066, 0.100), (-0.090, 0.095, 0.086), (0.090, 0.095, 0.086), (0.160, 0.066, 0.100), (0.206, 0.030, 0.120)]
    for (x0, w0, h0), (x1, w1, h1) in zip(ribs, ribs[1:]):
        wide = max(w0, w1) if min(w0, w1) > 0.09 else (w0 + w1) / 2 + 0.006
        m.solid([(x0, 0), (x1, 0), (x1, h1), (x0, h0)], -wide, wide)
    bar(m, (0.176, 0, 0.112), (0.201, 0, 0.198), 0.026, 1)
    m.solid([(-0.172, 0.212), (0.112, 0.222), (0.112, 0.384), (-0.108, 0.412)], my - 0.052, my + 0.008)
    return m


def crew_marker():
    """One of a crew: a broad hat, a long coat, and an oar as tall as they are."""
    m, low = Piece(), LEVEL["low"]
    foot = [(0.049, 0), (0.047, 0.012), (0, 0.014)] if low else [(0.049, 0), (0.049, 0.010), (0.040, 0.014), (0, 0.014)]
    m.put(lathe(foot, 12, "player_wall"), -0.008, 0)
    m.put(lathe([(0.038, 0.010), (0.031, 0.060), (0.026, 0.074), (0.034, 0.108), (0.026, 0.124), (0.012, 0.130)], 10, ["player_wall", "player_wall", "player_beam", "player", "player"], oval=0.82), -0.010, 0)
    m.put(ball(0.0215, 0.0215, 0.024, "player_wall", detail=2), -0.010, -0.002, 0.145)
    m.put(lathe([(0.021, 0.158), (0.041, 0.153), (0.041, 0.160), (0.024, 0.166), (0.020, 0.183), (0, 0.188)], 11, ["player_dark", "player_beam", "player", "player", "player"]), -0.010, 0)
    if not low:  # the arms are a pixel there
        m.put(tube([(-0.036, -0.004, 0.112), (-0.046, -0.022, 0.080), (-0.024, -0.034, 0.068)], [0.0125, 0.0115, 0.010], 5, "player_beam", ends="player_beam"))
        m.put(tube([(0.018, -0.004, 0.112), (0.034, -0.020, 0.096), (0.045, -0.014, 0.112)], [0.0125, 0.0115, 0.010], 5, "player_beam", ends="player_beam"))
    m.put(tube([(0.045, -0.012, 0.0), (0.045, -0.012, 0.150)], 0.0062, 5, "player_beam"))
    m.put(box(0.028, 0.009, 0.062, "player", taper=0.72), 0.045, -0.012, 0.138)
    m.solid([(-0.052, 0), (0.034, 0), (0.026, 0.128), (-0.046, 0.128)], -0.036, 0.036)
    m.solid([(-0.034, 0.120), (0.014, 0.120), (0.031, 0.153), (0.031, 0.162), (0.010, 0.188), (-0.030, 0.188), (-0.051, 0.162), (-0.051, 0.153)], -0.040, 0.040)
    upright(m, 0.030, 0.060, 0, 0.200, -0.019, -0.005)
    return m


# ---------------------------------------------------------------- cargo

def person(coat, hat=None, skin="skin", height=0.078, cape=None):
    """A figure of three shapes. At this size only the colours and the head count."""
    part, k = Part(), height / 0.078
    part.put(lathe([(0.0185, 0), (0.0130, 0.030), (0.0155, 0.046), (0.0060, 0.055)], 7, [coat, coat, cape or coat]), size=k)
    part.put(ball(0.0115, 0.0115, 0.0125, skin, detail=1), 0, 0, 0.064 * k, size=k)
    if hat:
        part.put(lathe([(0.0125, 0.066), (0.0135, 0.071), (0.0, 0.084)], 7, hat), size=k)
    return part


def cargo_settlers():
    """Two people and the first house of a new coast, ready to be put up. Two holds."""
    part = Part()
    part.put(box(0.074, 0.074, 0.034, "white_wall"), 0.034, 0.006)
    part.put(shell([(-0.046, 0.028), (0, 0.084), (0.046, 0.028)], -0.040, 0.048, 0.010, "straw_hive"), 0.034, 0.006)
    part.put(extrude([(-0.037, 0.034), (0.037, 0.034), (0, 0.078)], -0.031, 0.043, "white_wall"), 0.034, 0.006)
    part.put(box(0.022, 0.006, 0.030, "beam"), 0.034, -0.033)
    part.put(person("teal", "linen", height=0.086), -0.030, -0.020)
    part.put(person("ochre", None, "skin2", height=0.074), -0.062, 0.014)
    part.put(ball(0.012, 0.012, 0.010, "soot", detail=1), -0.062, 0.016, 0.066)
    part.put(box(0.030, 0.022, 0.020, "rust"), -0.062, -0.026, turn=0.2)
    return part


def cargo_crew():
    """A hand with a red coat behind a round shield, and a boathook held high."""
    part = Part()
    part.put(person("rust", "indigo", height=0.098), 0.004, 0.008)
    part.put(tube([(-0.026, 0.004, 0), (-0.026, 0.004, 0.118)], 0.0044, 4, "boards_pale"))
    part.put(tube([(-0.026, 0.004, 0.108), (-0.010, 0.002, 0.120), (-0.012, 0.002, 0.100)], 0.0045, 4, "iron", ends="iron"))
    part.put(tube([(0.012, -0.024, 0.030), (0.012, -0.017, 0.031)], 0.0245, 10, "brass", ends="linen"))
    part.put(tube([(0.012, -0.029, 0.030), (0.012, -0.022, 0.030)], 0.0085, 6, "brass", ends="brass"))
    return part


def cargo_crate():
    """A square box of pale wood with a rope tied over it."""
    part = Part()
    part.put(box(0.070, 0.066, 0.056, "box_wood"))
    for x in (-0.0215, 0.0215):  # not at the corners: bake.py asks there whether a side can be seen
        part.put(box(0.0095, 0.071, 0.060, "beam"), x, 0)
    part.put(box(0.076, 0.010, 0.0625, "rope"), 0, 0)
    part.put(box(0.012, 0.074, 0.0625, "rope"), 0, 0)
    part.put(ball(0.012, 0.009, 0.008, "rope", detail=1), 0, 0, 0.066)
    return part


def flower(r, stem="cabbage", petals=6, tall=0.0, lean=0.35):
    """A moonbloom, open to the sky. r: its radius. Its petals are cups with a bright tip."""
    part = Part()
    if tall:
        part.put(tube([(0, 0, 0), (0.004, 0.002, tall)], [r * 0.10, r * 0.08], 4, stem))
    for ring, (count, size, up) in enumerate(((petals, 1.0, lean), (petals - 2, 0.62, lean + 0.45))):
        for i in range(count):
            a = TAU * (i + 0.5 * ring) / count
            c, s = math.cos(a), math.sin(a)
            at = lambda out, side, high: (c * out - s * side, s * out + c * side, tall + high)
            q, w = r * size, r * size * 0.36
            part.add([at(q * 0.10, 0, 0), at(q * 0.62, w, q * up * 0.55), at(q, 0, q * up), at(q * 0.62, -w, q * up * 0.55), at(q * 0.55, 0, q * up * 0.22)],
                     [(0, 4, 1), (4, 2, 1), (4, 3, 2), (0, 3, 4)], "petal", (0.0, 0.8, 1.0, 0.8, 0.35))
    part.put(ball(r * 0.20, r * 0.20, r * 0.16, "heart", detail=1), 0, 0, tall + r * 0.16)
    return part


def cargo_bloom():
    """A moonbloom in a blue pot."""
    part = lathe([(0.018, 0), (0.028, 0.022), (0.022, 0.036), (0.027, 0.041), (0.020, 0.041), (0, 0.036)], 9, ["pot", "pot", "brass", "brass", "bed"])
    part.put(flower(0.044, petals=6, lean=0.42), 0, 0, 0.050)
    for a in (0.5, 2.6, 4.4):
        part.put(ball(0.016, 0.008, 0.004, "cabbage", detail=1), math.cos(a) * 0.022, math.sin(a) * 0.022, 0.044, turn=a)
    return part


# ---------------------------------------------------------------- the raider

def raider():
    """Long, low and tarred, with a beak to board with, two masts that lean back and sails in rags."""
    part = Part()
    hull(0.540, 0.176, 0.078, ("tar", "tar", "beam", "tar_deck"), n=10, deck=0.62, blunt=1.9, rise=0.55, stern=0.75, part=part, thick=0.012)
    # the high stern, with a lamp that promises nothing good
    part.put(box(0.095, 0.128, 0.056, "tar", taper=1.10), -0.196, 0, 0.082)
    part.put(box(0.112, 0.146, 0.010, "beam"), -0.196, 0, 0.137)
    for y in (-0.028, 0.028):
        part.put(box(0.004, 0.024, 0.022, "lamp"), -0.2465, y, 0.103)
    for x in (-0.222, -0.170):
        part.put(box(0.026, 0.004, 0.020, "lamp"), x, -0.0665, 0.102)
    part.put(tube([(-0.246, 0, 0.14), (-0.252, 0, 0.196)], 0.006, 4, "iron"))
    part.put(lathe([(0.012, 0.190), (0.017, 0.196), (0.017, 0.222), (0.020, 0.224), (0, 0.242)], 6, ["iron", "lamp", "iron", "iron"]), -0.252, 0)
    # the beak: a boarding plank that is pulled up, with iron teeth
    part.put(beam((0.190, 0, 0.098), (0.272, 0, 0.226), 0.034, "tar"))
    for k, s in ((0.0, 1), (0.5, 1), (1.0, 1)):
        x, z = 0.226 + 0.046 * k, 0.154 + 0.072 * k
        part.put(lathe([(0.011, 0), (0, 0.042)], 4, "iron"), x - 0.004, 0, z, tilt=(0, 0.95))
    for s in (-1, 1):  # shields of boards along the side
        for i in range(4):
            part.put(box(0.046, 0.007, 0.046, ("rag2", "beam")[i % 2], taper=0.8), -0.085 + i * 0.066, s * 0.0855, 0.050, tilt=(s * -0.10, 0))
    # masts and yards
    lean = -0.16
    masts = [(0.088, 0.395, 0.190), (-0.076, 0.470, 0.235)]
    for i, (x, top, wide) in enumerate(masts):
        at = lambda z, x=x: x + (z - 0.05) * lean
        part.put(tube([(x, 0, 0.045), (at(top), 0, top)], [0.0125, 0.0070], 5, "tar", ends="tar"))
        z1, z0 = top - 0.045, 0.165 + 0.028 * i
        tear = [0.0, 0.62, 0.12, 0.88, 0.30, 0.70, 0.05][i:] + [0.4]

        def sail(u, v, at=at, wide=wide, z0=z0, z1=z1, tear=tear, i=i):
            """Turned a little to the player, so that its rags show against the water."""
            k = round(u * 6)
            z = z0 + (z1 - z0) * v + (tear[k] * 0.066 if v == 0 else tear[(k + 3) % 7] * 0.020 * (1 - v))
            s = (u - 0.5) * wide * (1.0 - 0.16 * v)
            belly = 0.020 * math.sin(math.pi * u) * (1 - 0.5 * v)
            return (at(z) + s * 0.90, -0.016 - s * 0.36 - belly, z)
        holes = ((1, 1), (4, 2)) if i == 0 else ((4, 1), (2, 2), (5, 0))
        sheet(sail, 6, few(4), ("rag2", "rag")[i], 0.006, ("rag2", "rag")[i], holes=() if LEVEL["low"] else holes, part=part)
        a, b = sail(0, 1), sail(1, 1)
        grow = lambda p, q, k: tuple(m + (n - m) * k for m, n in zip(p, q))
        part.put(tube([grow(a, b, -0.10), grow(a, b, 1.10)], 0.0085, 4, "beam", ends="beam"))
        part.put(lathe([(0.0055, 0), (0, 0.022)], 4, "iron"), at(top), 0, top - 0.004)
    part.add([(-0.142, 0, 0.462), (-0.140, 0, 0.436), (-0.222, -0.010, 0.462), (-0.196, -0.006, 0.448), (-0.228, -0.012, 0.434)], [(0, 1, 3), (3, 2, 0), (1, 4, 3), (3, 1, 0), (0, 2, 3), (3, 4, 1)], "rag2")
    part.put(tube([(0.074, 0, 0.372), (0.262, 0, 0.206)], 0.0036, 3, "beam"))
    return part


# ---------------------------------------------------------------- the fever

def fever():
    """A brazier on three legs. Its smoke has the colour of sickness, arches to the left, away from the number, and sinks
    to the field. It has to come down again: smoke that stays up over the bowl looks like a tree in bloom from far away,
    and an upright column like somebody in a cloak."""
    part, low = Part(), LEVEL["low"]
    for i in range(3):
        a = TAU * (i + 0.25) / 3
        c, s = math.cos(a), math.sin(a)
        part.put(tube([(c * 0.108, s * 0.108, 0), (c * 0.060, s * 0.060, 0.090)], [0.0125, 0.0105], 5, "iron"))
    bowl = [(0.030, 0.056), (0.082, 0.082), (0.108, 0.128), (0.108, 0.148), (0, 0.136)] if low else [(0.030, 0.056), (0.082, 0.082), (0.096, 0.122), (0.110, 0.126), (0.110, 0.146), (0.088, 0.146), (0, 0.136)]
    part.put(lathe(bowl, 11, ["brass"] * (len(bowl) - 2) + ["ember"]))
    plume = [(0.012, 0.0, 0.172, 0.060), (0.030, 0.0, 0.236, 0.062), (-0.004, 0.010, 0.300, 0.070), (-0.074, -0.008, 0.326, 0.062), (-0.136, 0.010, 0.290, 0.066), (-0.178, -0.010, 0.226, 0.052),
             (-0.196, 0.0, 0.160, 0.050), (-0.200, -0.010, 0.098, 0.042), (-0.176, -0.030, 0.050, 0.046), (-0.120, -0.062, 0.034, 0.034)]
    smoke = crown(plume, "fever_smoke", 96 if low else 240, voxel=0.013, lump=0.011, seed=3)
    smoke.v = [(x, y, max(z, 0.0)) for x, y, z in smoke.v]
    part.put(smoke)
    return part


PIECES = {"wharf": wharf, "voyager": voyager, "crew_marker": crew_marker, "cargo_settlers": cargo_settlers, "cargo_crew": cargo_crew,
          "cargo_crate": cargo_crate, "cargo_bloom": cargo_bloom, "raider": raider, "fever": fever}
