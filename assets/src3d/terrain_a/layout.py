"""Where everything stands on each tile."""
import math
import random

import kit
from common.ground import APOTHEM
from kit import TAU
from mesh import LEVEL, Part, Tile, kept, lathe, slab, wobble
from mesh import tuft as plain_tuft

tuft = kept(plain_tuft)

CORNERS = [(0.97 * math.cos(math.radians(30 + 60 * i)), 0.97 * math.sin(math.radians(30 + 60 * i))) for i in range(6)]
ROBBER = (-0.42, 0.0)


def rim(a):
    """Distance from the centre to the side of the tile in the direction a."""
    return APOTHEM / math.cos((a + math.pi / 6) % (math.pi / 3) - math.pi / 6)


def room(x, y):
    """How far a point is from everything that must stay free. Below 0 it is inside."""
    side = min(APOTHEM - 0.13 - (x * math.cos(a) + y * math.sin(a)) for a in (i * math.pi / 3 for i in range(6)))
    return min(side, math.hypot(x, y) - 0.31, *(math.hypot(x - cx, y - cy) - 0.24 for cx, cy in CORNERS))


def outer(a):
    """The farthest free place in the direction a."""
    r = 0.33
    while room(math.cos(a) * r, math.sin(a) * r) > 0 or r < 0.34:
        r += 0.004
    return r - 0.006


def height_limit(x, y):
    """Nothing hides the number in front of it, nor the road behind it."""
    if math.hypot(x - ROBBER[0], y - ROBBER[1]) < 0.17:
        return 0.115
    if y < -0.1 and abs(x) < 0.34:
        return max(0.05, (-0.25 - y) * 1.15)
    return min(0.55, max(0.12, (0.92 - y) * 1.15))


def base(terrain, name, relief, spokes=24, rings=(0.36, 0.52, 0.68, 0.84, 0.985)):
    """The tile itself: a top with soft relief and the cut sides."""
    if LEVEL["low"]:
        spokes, rings = 12, (0.40, 0.70, 0.985)
    part, verts, faces = Tile(), [(0, 0, 0)], []
    for t in rings:
        for j in range(spokes):
            a = math.radians(30) + TAU * j / spokes
            r = rim(a) * t
            x, y = r * math.cos(a), r * math.sin(a)
            verts.append((x, y, relief(x, y) if t < 0.95 else 0.0))
    for j in range(spokes):
        faces.append((0, 1 + j, 1 + (j + 1) % spokes))
    for i in range(len(rings) - 1):
        for j in range(spokes):
            a, b = 1 + i * spokes, 1 + (i + 1) * spokes
            j2 = (j + 1) % spokes
            faces.append((a + j, b + j, b + j2, a + j2))
    part.add(verts, faces, name, co=verts)
    n = min(spokes, 12)
    sv, sf, co = [], [], []
    for i in range(n + 1):  # the seam is open, so that the paint runs round without a jump
        a = math.radians(30) + TAU * i / n
        for t, z in ((0.985, 0.0), (1.0, -0.014), (1.0, -0.14)):
            r = rim(a) * t
            sv.append((r * math.cos(a), r * math.sin(a), z))
            co.append((i * 5.82 / n, 0.0, z))
    for i in range(n):
        for k in range(2):
            p = i * 3 + k
            sf.append((p, p + 1, p + 4, p + 3))
    return part.add(sv, sf, "side_" + terrain, co=co)


def soft(amount, seed, flat=()):
    """Gentle ups and downs. flat: (x, y, radius) of places that stay level, such as a pond."""
    def relief(x, y):
        free = max(0.0, min(1.0, room(x, y) / 0.08, *((math.hypot(x - px, y - py) - r) / 0.06 for px, py, r in flat)))
        return (wobble((x, y, 0), 1.0, 5, seed).x * 0.5 + 0.4) * amount * free
    return relief


def scatter(part, make, count, rng, size=0.03, keep=(), low=0.0):
    """Small things on the free ring, away from what already stands."""
    done, tries = 0, 0
    if LEVEL["low"]:
        return
    while done < count and tries < 4000:
        tries += 1
        a, r = rng.uniform(0, TAU), rng.uniform(0.33, 0.72)
        x, y = r * math.cos(a), r * math.sin(a)
        if room(x, y) < size or any(math.hypot(x - kx, y - ky) < kr + size for kx, ky, kr in keep):
            continue
        if abs(y - 0.0) < 0.075 and x < 0:
            continue
        part.put(make(done), x, y, low, turn=rng.uniform(0, TAU))
        keep = [*keep, (x, y, size)]
        done += 1


# ---------------------------------------------------------------- forest

def forest(name, seed, placed, trees, broad, keep):
    rng = random.Random(seed)
    part = base("forest", name, soft(0.020, seed))
    for thing, x, y, turn in placed:
        part.put(thing, x, y, 0.0, turn=turn)
    # five kinds of tree, used again and again: the tall ones find their place first, the small ones fill the gaps
    tall = [(kit.conifer(0.50, 0.115, 5, 7, 1), 0.50, 0.115), (kit.conifer(0.43, 0.108, 4, 7, 2, "needles2"), 0.43, 0.108)]
    small = [(kit.conifer(0.30, 0.082, 3, 7, 3), 0.30, 0.082), (kit.conifer(0.36, 0.090, 4, 6, 6), 0.36, 0.090), (kit.conifer(0.26, 0.078, 3, 6, 7, "needles2"), 0.26, 0.078)]
    oaks = [(kit.broadleaf(0.42, 0.150, 150, 4), 0.42, 0.150), (kit.broadleaf(0.35, 0.125, 130, 5, "leaves2"), 0.35, 0.125)]
    standing = []

    def grow(kinds, count, near):
        done = 0
        for _ in range(9000):
            if done >= count:
                break
            a, r = rng.uniform(0, TAU), rng.uniform(0.37, 0.71)
            x, y = r * math.cos(a), r * math.sin(a)
            tree, h, w = rng.choice(kinds)
            k = min(rng.uniform(0.92, 1.10), height_limit(x, y) / h)
            w *= k * 1.06
            if k < 0.34 or room(x, y) < w:
                continue
            if math.hypot(x - ROBBER[0], y) < 0.17 + w or any(math.hypot(x - kx, y - ky) < kr + w * 0.8 for kx, ky, kr in keep):
                continue
            if any(math.hypot(x - sx, y - sy) < (w + sw) * near for sx, sy, sw in standing):
                continue
            standing.append((x, y, w))
            part.put(tree, x, y, 0, turn=rng.uniform(0, TAU), size=k, tilt=(rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04)),
                     tint=(v := rng.uniform(0.70, 1.0), v, v * rng.uniform(0.85, 1.0)))
            done += 1
        return done
    n = grow(oaks, broad, 0.75), grow(tall, trees // 2, 0.50), grow(small, trees - trees // 2, 0.44)
    print("trees", name, n)
    # depth: the conifers with the most neighbours stand in the shade of the others
    first = len(part.stands) - len(standing)
    crowd = [sum(math.hypot(x - a, y - b) < 0.24 for a, b, _ in standing) if i >= n[0] else 0 for i, (x, y, _) in enumerate(standing)]
    for i in sorted(range(len(standing)), key=lambda i: (-crowd[i], i))[:4]:
        tree, where, _ = part.stands[first + i]
        part.stands[first + i] = (tree, where, (0.42, 0.46, 0.52))
    full = [*keep, *((x, y, w * 0.5) for x, y, w in standing)]
    scatter(part, lambda i: kit.fern(1), 9, rng, 0.045, full)
    scatter(part, lambda i: kit.mushroom(size=0.8 + 0.4 * (i % 3) / 2), 5, rng, 0.02, full)
    scatter(part, lambda i: kit.rock(0.022, i % 2), 5, rng, 0.03, full)
    return part


def forest_a():
    placed = [(kit.log_pile((4, 3, 2), 0.21, 0.027, 1), -0.22, -0.50, 0.12), (kit.axe_block(), 0.10, -0.52, 0.3),
              (kit.stump(5), -0.40, -0.13, 0.4), (kit.stump(6, 0.045, 0.032), 0.30, -0.36, 2.0), (kit.stump(5, 0.055, 0.038), -0.50, 0.11, 1.1)]
    return forest("ground_forest_a", 11, placed, 36, 5, [(-0.22, -0.50, 0.15), (0.10, -0.52, 0.12), (-0.40, -0.13, 0.05), (0.30, -0.36, 0.05), (-0.50, 0.11, 0.05)])


def forest_b():
    fallen = Part().put(kit.log(0.30, 0.030, 8, 5 if LEVEL["low"] else 9), 0, 0, 0.0)
    for i, x in enumerate(() if LEVEL["low"] else (-0.05, 0.02, 0.08)):
        fallen.put(kit.mushroom(size=0.9 - i * 0.15), x, 0.004, 0.052)
    placed = [(kit.sawhorse(), 0.20, -0.50, 0.25), (kit.log_pile((3, 2, 1), 0.17, 0.027, 21), 0.42, -0.36, 1.2), (fallen, -0.16, -0.54, -0.12),
              (kit.stump(5), -0.42, 0.13, 0.4), (kit.axe_block(), -0.36, -0.36, 0.9), (kit.stump(6, 0.045, 0.032), -0.52, -0.10, 2.0)]
    return forest("ground_forest_b", 23, placed, 34, 6, [(0.20, -0.50, 0.12), (0.42, -0.36, 0.12), (-0.16, -0.54, 0.14), (-0.42, 0.13, 0.05), (-0.36, -0.36, 0.11), (-0.52, -0.10, 0.05)])


# ---------------------------------------------------------------- hills

def terrace(a0, a1, inner, gap, z0, z1, seed, n=11):
    """A step of the clay pit between two directions, in degrees."""
    rng, inside, outside = random.Random(seed), [], []
    for i in range(n):
        a = math.radians(a0 + (a1 - a0) * i / (n - 1))
        end = math.sin(math.pi * i / (n - 1)) ** 0.35 if 0 < i < n - 1 else 0.0
        far = outer(a) - gap
        mid = (inner + far) / 2
        ri = mid + (inner - mid) * (0.35 + 0.65 * end) + rng.uniform(-0.012, 0.022)
        ro = mid + (far - mid) * (0.35 + 0.65 * end) - rng.uniform(0, 0.020)
        ri = max(ri, 0.322)
        inside.append((ri * math.cos(a), ri * math.sin(a)))
        outside.append((ro * math.cos(a), ro * math.sin(a)))
    return slab(outside + inside[::-1], z0, z1, "strata", "claytop", lean=0.016, jitter=0.005, seed=seed)


def hills(name, seed, steps, kiln_at, stacks, cart_at, extra):
    rng = random.Random(seed)
    part = base("hills", name, soft(0.014, seed))
    tops = []
    for i, (a0, a1, inner, gap, z0, z1) in enumerate(steps):
        part.put(terrace(a0, a1, inner, gap, z0, z1, seed + i, max(6, round((a1 - a0) / 12))))
        tops.append((a0, a1, inner, gap, z1))
    kx, ky, turn, size = kiln_at
    part.put(kit.kiln(seed), kx, ky, 0, turn=turn, size=size)
    part.put(kit.smoke(3), kx + 0.004, ky, 0.270 * size, size=1.45)
    for i, (x, y, turn, nx, layers, missing) in enumerate(stacks):
        part.put(kit.bricks(nx, 2 if nx > 1 else 1, layers, layers, missing), x, y, 0, turn=turn, size=1.42)
    x, y, turn = cart_at
    part.put(kit.cart(2), x, y, 0, turn=turn, size=1.15)
    for thing, x, y, z, turn in extra:
        part.put(thing, x, y, z, turn=turn)
    if LEVEL["low"]:
        return part
    # dry grass on the steps, at their outer half
    for a0, a1, inner, gap, z in tops:
        for i in range(max(2, round((a1 - a0) / 15))):
            a = math.radians(rng.uniform(a0 + 9, a1 - 9))
            r = outer(a) - gap - rng.uniform(0.045, 0.07)
            if any(b0 + 2 < math.degrees(a) < b1 - 2 and z2 > z and r > inner2 - 0.02 for b0, b1, inner2, g2, z2 in tops):
                continue
            part.put(tuft(6, 0.055, 0.035, "dry", i % 2), r * math.cos(a), r * math.sin(a), z - 0.004)
    keep = [(kx, ky, 0.15 * size), (cart_at[0], cart_at[1], 0.10), *((s[0], s[1], 0.08) for s in stacks), *((e[1], e[2], 0.05) for e in extra)]
    keep += [(0.52 * math.cos(math.radians(d)), 0.52 * math.sin(math.radians(d)), 0.16) for d in range(int(steps[0][0]), int(steps[0][1]), 12)]
    scatter(part, lambda i: tuft(6, 0.055, 0.035, "dry", i % 2), 8, rng, 0.03, keep)
    scatter(part, lambda i: kit.rock(0.020, i % 2, paint="clay"), 6, rng, 0.03, keep)
    return part


def hills_a():
    steps = [(24, 162, 0.350, 0.0, 0.0, 0.115), (40, 152, 0.430, 0.012, 0.10, 0.245), (52, 100, 0.500, 0.026, 0.23, 0.365)]
    stacks = [(0.22, -0.52, 0.12, 2, 5, 2), (0.40, -0.40, -0.45, 2, 4, 1), (0.02, -0.57, -0.1, 2, 2, 3)]
    return hills("ground_hills_a", 5, steps, (0.535, -0.055, -0.15, 0.95), stacks, (-0.32, -0.42, 0.5), [(kit.spade(), -0.14, -0.55, 0.0, 0.3), (kit.ladder(), -0.075, 0.313, 0.0, 0.22), (kit.pots(), -0.30, 0.30, 0.0, 0.0)])


def hills_b():
    steps = [(18, 96, 0.350, 0.0, 0.0, 0.130), (28, 84, 0.430, 0.012, 0.115, 0.255), (100, 160, 0.36, 0.0, 0.0, 0.09), (34, 60, 0.500, 0.026, 0.24, 0.375)]
    stacks = [(-0.36, -0.36, 0.5, 2, 5, 2), (-0.18, -0.53, 0.1, 2, 2, 3), (0.02, -0.56, -0.05, 2, 4, 1)]
    return hills("ground_hills_b", 9, steps, (0.42, -0.35, 0.35, 0.95), stacks, (0.545, 0.01, 1.4), [(kit.spade(), -0.30, 0.42, 0.085, 0.3), (kit.ladder(), 0.225, 0.230, 0.0, -0.78), (kit.pots(), -0.24, 0.335, 0.0, 0.4)])


# ---------------------------------------------------------------- pasture

def pieces(part, path, long, make):
    """The same pieces of wall or fence along a line, made a little longer or shorter to meet."""
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(path, path[1:])):
        part.put(make(i), x0, y0, 0, turn=math.atan2(y1 - y0, x1 - x0), size=(math.hypot(x1 - x0, y1 - y0) / long, 1, 1))


def pasture(name, seed, flock, wall_path, fences, hut_at, pond_at):
    rng = random.Random(seed)
    part = base("pasture", name, soft(0.024, seed, [(pond_at[0], pond_at[1], 0.30)]))
    pieces(part, wall_path, 0.215, lambda i: kit.wall(((0, 0), (0.215, 0)), 0.080, 1 + i % 2))
    for f in fences:
        pieces(part, f, 0.265, lambda i: kit.wattle(((0, 0), (0.265, 0)), 0.080, 1))
    x, y, turn = hut_at
    part.put(kit.hut(), x, y, 0, turn=turn, size=1.12)
    px, py, rx, ry, turn = pond_at
    pond = Part().put(lathe([(1.0, 0.004), (0.90, 0.010), (0, 0.010)], 8 if LEVEL["low"] else 14, ["stone2", "water"], jitter=0.05, seed=seed), size=(rx, ry, 1))
    for i in range(9):
        a = TAU * (i + 0.3) / 9
        if i in (6, 7) or LEVEL["low"]:
            continue
        pond.put(kit.rock(rng.uniform(0.017, 0.026), i % 4, paint=("stone", "stone2")[i % 2]), math.cos(a) * rx, math.sin(a) * ry, 0)
    for a in (0.8, 1.2, 2.4) if not LEVEL["low"] else ():
        pond.put(tuft(5, 0.085, 0.030, "reed", 3), math.cos(a) * rx * 0.95, math.sin(a) * ry * 0.95, 0)
    part.put(pond, px, py, 0.002, turn=turn)
    for i, (pose, wool, x, y, turn, size) in enumerate(flock):
        part.put(kit.sheep(pose, wool, "face", 1), x, y, 0.004, turn=math.radians(turn), size=size * 1.22)
    keep = [(px, py, max(rx, ry)), (hut_at[0], hut_at[1], 0.14), *((s[2], s[3], 0.08) for s in flock)]
    keep += [(x, y, 0.05) for x, y in wall_path]
    colours = ("gold", "violet", "white", "poppy")
    scatter(part, lambda i: kit.flowers(colours[i % 4], i % 4, 5), 11, rng, 0.035, keep)
    scatter(part, lambda i: tuft(6, 0.042, 0.032, "grass", i % 2), 11, rng, 0.03, keep)
    return part


def pasture_a():
    wall_path = ((-0.55, 0.24), (-0.44, 0.42), (-0.28, 0.55), (-0.08, 0.60), (0.14, 0.60))
    flock = [("graze", "wool", -0.24, 0.40, 200, 1.15), ("stand", "wool", 0.02, 0.46, -20, 1.2), ("look", "black", 0.52, -0.02, 200, 1.2),
             ("graze", "wool", 0.40, -0.18, 100, 1.1), ("lie", "wool", 0.16, -0.46, 160, 1.1), ("graze", "wool", 0.32, -0.42, 20, 1.15), ("stand", "wool", 0.57, 0.12, 80, 0.85)]
    return pasture("ground_pasture_a", 31, flock, wall_path, [((0.02, -0.63), (0.28, -0.585)), ((0.29, -0.58), (0.52, -0.42))], (0.40, 0.37, -0.30), (-0.31, -0.42, 0.175, 0.110, 0.55))


def pasture_b():
    wall_path = ((0.60, 0.16), (0.50, 0.38), (0.32, 0.54), (0.10, 0.60))
    flock = [("look", "wool", 0.30, 0.36, 180, 1.2), ("graze", "wool", 0.52, 0.03, 150, 1.15), ("lie", "wool", 0.44, 0.19, 230, 1.05),
             ("stand", "black", -0.30, -0.42, 10, 1.2), ("graze", "wool", -0.12, -0.50, 190, 1.15), ("graze", "wool", -0.08, 0.45, 210, 1.1)]
    return pasture("ground_pasture_b", 47, flock, wall_path, [((-0.52, -0.42), (-0.28, -0.585)), ((-0.27, -0.59), (-0.02, -0.63))], (-0.35, 0.40, 0.30), (0.32, -0.43, 0.175, 0.110, -0.55))


TILES = {"terrain_forest_a": forest_a, "terrain_forest_b": forest_b, "terrain_hills_a": hills_a, "terrain_hills_b": hills_b,
         "terrain_pasture_a": pasture_a, "terrain_pasture_b": pasture_b}
