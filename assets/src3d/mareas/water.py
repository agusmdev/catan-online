"""The shore of one land hex, and the fog over a hex that nobody has seen.

A shore is nothing but its distance from the hexagon: each ring falls by a little as it goes out. So where two
land hexes meet, the higher one of two shores is always that of the nearer hex, they cross along a clean line and
never lie in one plane. The painted pattern of a side is the same from both of its corners inwards, so it also
meets itself on that line.
"""

import bmesh
import kit
import numpy as np
from common import *
from common import ground
from mathutils import Vector

APOTHEM = math.sqrt(3) / 2
OUT = 0.47  # how far the shallows reach from the hexagon
# distance from the hexagon of side 1, height. The sea lies at -0.10, and every step goes down.
PROFILE = ((-0.06, -0.016), (0.06, -0.022), (0.17, -0.052), (0.255, -0.088), (0.36, -0.092), (OUT, -0.0965))
PROFILE_LOW = (PROFILE[0], PROFILE[1], PROFILE[3], PROFILE[5])
SIZE = 1024
SPAN = 1.5  # units of the picture along the side


def shore_picture():
    """One side of the hexagon, x from 0 to 1, and after it the round of one corner. y is the distance out."""
    x, d = np.meshgrid(np.linspace(0, SPAN, SIZE, dtype=np.float32), np.linspace(-0.08, 0.52, SIZE, dtype=np.float32))
    round_ = x > 1
    far = np.where(round_, np.hypot(x - 1, np.maximum(d, 0)), d)
    angle = np.where(round_, np.arctan2(np.maximum(d, 1e-4), x - 1), 0)  # pi / 2 at the side, pi / 6 at the end
    turn = np.clip((np.pi / 2 - angle) / (np.pi / 3), 0, 1) * round_  # 0 to 1 around the corner
    s = np.minimum(np.clip(x, 0, 1), 1 - np.clip(x, 0, 1))  # the same from both corners
    middle = ground.step(s, 0.27, 0.42) * ~round_  # where no other shore ever crosses this one

    # one wave of the shoreline: along the side, and around the corner it comes back to the same value
    along = 0.018 * np.cos(s * 2 * np.pi * 3.1) + 0.010 * np.cos(s * 2 * np.pi * 7.3 + 0.6)
    start = 0.018 + 0.010 * math.cos(0.6)
    bend = start + 0.022 * np.sin(turn * np.pi) + 0.010 * np.sin(turn * np.pi * 3)
    bay = 0.030 * np.sin((x - 0.27) / 0.46 * np.pi) * middle  # each side has one small bay, off its middle
    wave = np.where(round_, bend, along) - bay * (0.6 + 0.8 * (x > 0.52))
    grain = ground.fbm(x + 3, d + 3, 34, 71, 3)
    soft = ground.fbm(x + 7, d + 7, 7, 77, 3)
    e = far + wave  # the distance that the paint goes by

    c = ground.mix(ground.rgb("#e9cf95"), ground.rgb("#d5b173"), ground.step(soft, 0.35, 0.65))
    ripple = 0.5 + 0.5 * np.sin((e * 15 + 0.5 * soft) * 2 * np.pi)
    dry = 1 - ground.step(e, 0.15, 0.20)
    c = c * (0.90 + 0.10 * ripple * dry + 0.12 * (grain - 0.5))[..., None]
    turf = 1 - ground.step(far + 0.05 * (grain - 0.5), 0.015, 0.060)
    c = ground.mix(c, ground.mix(ground.rgb("#6b6a3a"), ground.rgb("#94904e"), grain), turf)
    c = ground.mix(c, ground.rgb("#a07b4c"), ground.step(e, 0.165, 0.215) * 0.9)
    rng = np.random.default_rng(5)
    for _ in range(26):  # pebbles and shells in the free middle of the side
        px, py, r = rng.uniform(0.28, 0.72), rng.uniform(0.07, 0.19), rng.uniform(0.007, 0.015)
        near = 1 - ground.step(np.hypot((x - px) * 0.8, d - py), r * 0.7, r)
        c = ground.mix(c, ground.rgb(("#f3ead4", "#8f8a80", "#c9a27c")[rng.integers(3)]), near)

    water = ground.step(e, 0.245, 0.262)
    deep = ground.mix(ground.rgb("#7fcab6"), ground.rgb("#3a918e"), ground.step(e + 0.05 * (soft - 0.5), 0.27, 0.37))
    deep = ground.mix(deep, ground.rgb("#1d5a69"), ground.step(e + 0.04 * (soft - 0.5), 0.35, 0.47))
    c = ground.mix(c, deep, water)
    # foam: a scalloped ribbon on the sand, and a thin one that has not arrived yet
    beat = np.where(round_, turn * 2, s * 6.0)
    scallop = np.abs(np.sin(np.pi * beat))
    first = np.exp(-(((e - 0.252 - 0.022 * scallop) / (0.013 + 0.012 * scallop)) ** 4))
    second = np.exp(-(((e - 0.342 - 0.020 * (1 - scallop)) / (0.0035 + 0.0060 * scallop)) ** 4)) * ground.step(scallop, 0.25, 0.60)
    foam = np.clip(first + second * 0.75, 0, 1)
    c = ground.mix(c, ground.mix(ground.rgb("#d3ebe2"), ground.rgb("#ffffff"), grain), foam)
    height = grain * 0.004 + ripple * dry * 0.003 + foam * 0.007 + turf * grain * 0.006
    return np.clip(c, 0, 1).astype(np.float32), height.astype(np.float32)


_kept = {}


def shore_paint():
    if "shore" not in _kept:
        _kept["shore"] = ground.paint("shore_picture", *shore_picture())
    return _kept["shore"]


@once
def sixth(low):
    """One side of the hexagon and the round of the corner after it, on the side that looks to +Y. Six make a shore."""
    profile, round_steps, side_steps = (PROFILE_LOW, 2, 1) if low else (PROFILE, 4, 6)
    bm = bmesh.new()
    fit = bm.verts.layers.float_vector.new("spot")

    def vertex(along, d, z):
        """along: 0 to 1 on the side, then 1 to 2 around the corner."""
        if along <= 1:
            x, y = 0.5 - along, APOTHEM + d
            at = (along, d)
        else:
            a = (along - 1) * math.pi / 3
            x, y = -0.5 - d * math.sin(a), APOTHEM + d * math.cos(a)
            at = (1 + d * math.sin(a), d * math.cos(a))
        v = bm.verts.new((x, y, z))
        v[fit] = (at[0] / SPAN * 2 - 1, (at[1] + 0.08) / 0.60 * 2 - 1, 0)
        return v

    plain = [0.0, 1.0] + [1 + (i + 1) / round_steps for i in range(round_steps)]
    rows = []
    for k, (d, z) in enumerate(profile):
        last = k == len(profile) - 1
        if d < 0:  # under the tile, where the hexagon has a corner and no round
            rows.append([vertex(-d / math.sqrt(3), d, z), vertex(1 + d / math.sqrt(3), d, z)])
        elif last and side_steps > 1:  # the edge of the shallows is cut in scallops, alike from both corners
            row = []
            for i in range(side_steps + 1):
                q = i / side_steps
                row.append(vertex(q, d - 0.022 * (0.5 + 0.5 * math.cos(q * 2 * math.pi * 3)), z))
            rows.append(row + [vertex(1 + (i + 1) / round_steps, d - 0.022 * (1 if i % 2 else 0.2), z) for i in range(round_steps)])
        else:
            rows.append([vertex(a, d, z) for a in plain])
    for inner, outer in zip(rows, rows[1:]):
        if len(inner) == 2:
            bm.faces.new((inner[0], outer[0], outer[1], inner[1]))
            for a, b in zip(outer[1:], outer[2:]):
                bm.faces.new((inner[1], a, b))
        elif len(inner) == len(outer):
            for i in range(len(inner) - 1):
                bm.faces.new((inner[i], outer[i], outer[i + 1], inner[i + 1]))
        else:  # the straight side meets the scallops
            half = side_steps // 2
            for i in range(side_steps):
                bm.faces.new((inner[0] if i < half else inner[1], outer[i], outer[i + 1]))
            bm.faces.new((inner[0], outer[half], inner[1]))
            for i in range(round_steps):
                bm.faces.new((inner[1 + i], outer[side_steps + i], outer[side_steps + i + 1], inner[2 + i]))
    return kit.sheet_of(bm, shore_paint(), 60)


def shore(low=False):
    copies(sixth(low), [(0, 0, 0, 30 + 60 * i, 1) for i in range(6)])


# ---- fog ----

# The lumps of the bank: x, y, radius, height. The highest stand behind, so that the bank looks to the player.
LUMPS = [(0.02, 0.10, 0.34, 0.335), (-0.36, 0.30, 0.28, 0.290), (0.38, 0.34, 0.27, 0.300), (0.03, 0.62, 0.25, 0.245), (-0.56, -0.06, 0.25, 0.235), (0.57, -0.04, 0.25, 0.225),
         (-0.27, -0.33, 0.29, 0.250), (0.30, -0.34, 0.28, 0.265), (0.0, -0.66, 0.24, 0.180), (-0.58, -0.40, 0.17, 0.150), (0.60, -0.40, 0.17, 0.155), (-0.62, 0.42, 0.18, 0.160), (0.64, 0.36, 0.16, 0.150)]
# and small ones all along the edge, so that its outline is that of a cloud
LUMPS += [((0.86 if i % 2 else 0.75) * math.cos(a), (0.86 if i % 2 else 0.75) * math.sin(a), 0.180 + 0.012 * (i % 3), 0.165 + 0.02 * (i % 2)) for i, a in ((i, math.radians(30 * i)) for i in range(12))]
FLOOR = 0.045  # the lowest of the bank, between two lumps


def bank(x, y):
    """Height of the fog at points, which lump is on top there, and how far it is from the next one."""
    tops = []
    for a, b, r, h in LUMPS:
        q = np.clip(1 - (np.hypot(x - a, y - b) / r) ** 2, 0, None)
        tops.append(FLOOR + (h - FLOOR) * q ** 0.5)
    tops = np.array(tops)
    order = np.sort(tops, axis=0)
    return order[-1], np.argmax(tops, axis=0), order[-1] - order[-2]


def fog_picture():
    """Curls of a carver on each lump, as clouds have in an old book, with blue shade in the folds."""
    s = np.linspace(-1.04, 1.04, SIZE, dtype=np.float32)
    x, y = np.meshgrid(s, s)
    z, which, gap = bank(x, y)
    a, b, r, h = (np.array(LUMPS, np.float32)[:, k][which] for k in range(4))
    px, py = x - a, y - b
    hand = np.where(which % 2 == 0, 1.0, -1.0)
    far = np.hypot(px, py) / r
    angle = np.arctan2(py, px) * hand + which * 1.7
    coil = (far * 1.7 - angle / (2 * np.pi)) % 1  # one spiral line that runs inwards
    line = np.exp(-(((coil - 0.5) / 0.115) ** 2)) * ground.step(far, 0.08, 0.20) * (1 - ground.step(far, 0.74, 0.90)) * (r > 0.2)
    fold = 1 - ground.step(gap, 0.0, 0.055)
    low = 1 - ground.step(z, FLOOR, 0.15)
    soft = ground.fbm(x + 4, y + 4, 5, 90, 3)
    grain = ground.fbm(x + 4, y + 4, 30, 95, 3)
    c = ground.mix(ground.rgb("#9fb3c6"), ground.rgb("#eef0ec"), ground.step(z + 0.05 * (soft - 0.5), 0.09, 0.27))
    c = ground.mix(c, ground.rgb("#6f88a3"), np.clip(fold * 0.80 + low * 0.35, 0, 0.9))
    c = ground.mix(c, ground.rgb("#6f8ba8"), line * 0.90)
    c = c * (0.94 + 0.12 * grain)[..., None]
    return np.clip(c, 0, 1).astype(np.float32), (grain * 0.003 - line * 0.014 - fold * 0.006).astype(np.float32)


def fog(low=False):
    """A bank of carved cloud that fills its hexagon to the edge, and nothing of the land under it."""
    rings = 4 if low else 8
    if "fog" not in _kept:
        _kept["fog"] = ground.paint("fog_picture", *fog_picture())
    bm = bmesh.new()
    side = 0.955
    a, b = Vector((APOTHEM, 0.5)) * side / rings, Vector((0, 1)) * side / rings
    at = {}
    for i in range(-rings, rings + 1):
        for j in range(max(-rings, -i - rings), min(rings, -i + rings) + 1):
            x, y = a * i + b * j
            z = float(bank(np.array([x]), np.array([y]))[0][0])
            edge = max(abs(i), abs(j), abs(i + j)) == rings
            at[i, j] = bm.verts.new((x, y, min(z, 0.150) if edge else z))
    for (i, j), v in at.items():
        for p, q in (((i + 1, j), (i, j + 1)), ((i + 1, j - 1), (i + 1, j))):
            if p in at and q in at:
                bm.faces.new((v, at[p], at[q]))
    # the side swells out to the hexagon, and goes down under the water
    rim = sorted((v for k, v in at.items() if max(abs(k[0]), abs(k[1]), abs(k[0] + k[1])) == rings), key=lambda v: math.atan2(v.co.y, v.co.x))
    loops = [rim]
    for k, z in ((1.0 / side, 0.025), (0.95 / side, -0.13)):
        loop = []
        for v in rim:  # it swells under each lump and draws back between two
            full = min(1.0, max(0.0, (v.co.z - 0.05) / 0.09))
            if v.co.length > 0.93 * side:  # a corner would be a spike
                full = min(full, 0.35)
            loop.append(bm.verts.new((v.co.x * k * (0.93 + 0.07 * full), v.co.y * k * (0.93 + 0.07 * full), z)))
        loops.append(loop)
    for up, down in zip(loops, loops[1:]):
        for i in range(len(rim)):
            j = (i + 1) % len(rim)
            bm.faces.new((down[i], down[j], up[j], up[i]))
    o = kit.sheet_of(bm, _kept["fog"], 80)
    kit.spots(o, lambda co: (co.x / 1.04, co.y / 1.04))
    detail(o, 0.8)
