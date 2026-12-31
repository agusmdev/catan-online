"""Where everything stands on the eight tiles. The ground under it is painted in grounds.py.

The measures are those of a terrain tile: free centre, corners, sides, and the low place at (-0.42, 0), where the
crews of the players can wait at a den. What is high stands at the back, so that nothing hides the sign in the centre.
Angles are in degrees, counterclockwise from +X; the back of the tile is at 90.
"""
import math
import random

import homes
import kit
from grounds import CHANNELS, shore
from layout import base, outer, room, scatter, soft
from mesh import LEVEL, Part, lathe
from shapes import TAU, ribbon


def polar(degrees, r):
    return r * math.cos(math.radians(degrees)), r * math.sin(math.radians(degrees))


def stand(part, thing, degrees, r, turn=0.0, z=0.0, **more):
    """At an angle and a distance from the centre. It faces the player, turned by `turn` degrees."""
    part.put(thing, *polar(degrees, r), z, turn=math.radians(turn), **more)


def channels(part, which, paint, z=0.007):
    """Water runs to the edge of the tile and no farther."""
    for points, widths in CHANNELS[which]:
        water = ribbon([clip(*p) for p in points], widths, z, paint)
        water.v = [(*clip(x, y, 0.834), h) for x, y, h in water.v]
        part.put(water)


def clip(x, y, edge=0.826):
    far = max(abs(x * math.cos(a) + y * math.sin(a)) for a in (0, math.pi / 3, 2 * math.pi / 3))
    k = min(1.0, edge / far)
    return x * k, y * k


def curve(a0, a1, n):
    return [a0 + (a1 - a0) * i / (n - 1) for i in range(n)]


# ---------------------------------------------------------------- the tiles

def uncharted():
    """Many of these lie on one table, so it is light, and it looks well turned by any sixth of a circle."""
    part = base("uncharted", "ground_uncharted", lambda x, y: 0.0)
    for i, (a, long, off) in enumerate(((90, 1.0, 0.03), (210, 0.90, -0.04), (330, 0.96, 0.05))):  # one side in two: the chart shows between
        turn = math.radians(a - 90)
        x, y = polar(a, 0.535)
        x, y = x + math.cos(turn) * off, y + math.sin(turn) * off
        part.put(homes.mist_bank(0.48, 0.022, "mist_low", i % 2), x, y, 0.0, turn=turn, size=(long, 1.0, 1.0))
        if not LEVEL["low"]:
            part.put(homes.mist_bank(0.33, 0.022, "mist", 2), x - math.sin(turn) * -0.050 + math.cos(turn) * 0.09, y + math.cos(turn) * -0.050 + math.sin(turn) * 0.09, 0.019, turn=turn, size=(long, 0.95, 1.0))
    return part


def den():
    rng = random.Random(5)
    part = base("den", "ground_den", soft(0.018, 5, [(0.40, -0.62, 0.26)]))
    channels(part, "den", "deep_water")
    # two arms of rock hold the cove, and a wall of it stands at the back
    back = [(60, 0.590, 0.220, 0.29), (80, 0.600, 0.250, 0.40), (99, 0.585, 0.240, 0.30), (117, 0.600, 0.215, 0.43), (42, 0.575, 0.190, 0.21), (133, 0.605, 0.160, 0.24)]
    for i, (a, r, w, h) in enumerate(back):
        stand(part, homes.crag(0.20, 0.30, i % 3), a, r, rng.uniform(0, 360), size=(w / 0.20, w / 0.20, h / 0.30), tint=rng.uniform(0.86, 1.0))
    for i, (a, r, w, h) in enumerate(((329, 0.590, 0.160, 0.170), (346, 0.600, 0.200, 0.260), (4, 0.590, 0.190, 0.215), (20, 0.585, 0.150, 0.150), (274, 0.590, 0.150, 0.130), (262, 0.620, 0.100, 0.080))):
        stand(part, homes.crag(0.14, 0.18, 3 + i % 2, "crag2"), a, r, rng.uniform(0, 360), size=(w / 0.14, w / 0.14, h / 0.18), tint=rng.uniform(0.84, 1.0))
    stand(part, homes.lookout(0.42), 69, 0.470, 8, size=(1.5, 1.5, 1.22))
    stand(part, homes.hull_hut(), 142, 0.565, -36, size=1.14)
    stand(part, homes.watchfire(1.9), 250, 0.470)
    stand(part, homes.loot(), 24, 0.430, -28, size=1.40)
    stand(part, homes.stakes(6, 0.036, 0.118, 1), 229, 0.600, -38, size=1.30)
    stand(part, homes.stakes(4, 0.036, 0.105, 2), 206, 0.610, -66, size=1.30)
    stand(part, homes.skiff("rag2"), 304, 0.570, 118, z=0.004, size=1.30)
    keep = [(*polar(a, r), 0.10) for a, r, *_ in back] + [(*polar(147, 0.525), 0.15), (*polar(258, 0.485), 0.08), (*polar(31, 0.45), 0.09), (*polar(236, 0.56), 0.11), (*polar(307, 0.6), 0.22)]
    scatter(part, lambda i: kit.rock(0.026, i % 2, paint="crag2"), 6, rng, 0.03, keep)
    scatter(part, lambda i: kit.bush(0.040, 30, i % 2, "scrub"), 5, rng, 0.045, keep)
    return part


def grove():
    rng = random.Random(8)
    part = base("grove", "ground_grove", soft(0.022, 8, [(*polar(152, 0.54), 0.17)]))
    for a, r, k, turn in ((63, 0.525, 1.26, 20), (30, 0.550, 1.10, 160), (118, 0.530, 1.16, 250)):
        stand(part, homes.willow(), a, r, turn, size=k, tint=(1.0, 1.0, 1.0) if a == 66 else (0.90, 0.97, 1.0))
    stand(part, homes.moon_gate(), 91, 0.500, 0, size=1.45)
    pool = lathe([(1.0, 0.002), (0.96, 0.012), (0.84, 0.012), (0.80, 0.006), (0, 0.006)], 9 if LEVEL["low"] else 16, ["cream_stone", "cream_stone", "cream_stone", "moon_water"], jitter=0.025, seed=2)
    stand(part, Part().put(pool, size=(0.150, 0.110, 1)), 152, 0.540, 30)
    blooms = [(-2, 0.55, 1.50, 0.130), (-27, 0.57, 1.20, 0.090), (-49, 0.49, 1.45, 0.065), (-72, 0.58, 1.20, 0.050), (-94, 0.470, 1.50, 0.050), (-116, 0.575, 1.20, 0.050),
              (-139, 0.490, 1.45, 0.065), (-163, 0.58, 1.20, 0.080), (176, 0.480, 0.90, 0.060), (130, 0.400, 0.90, 0.080), (62, 0.400, 0.95, 0.090)]
    for i, (a, r, k, tall) in enumerate(blooms):
        x, y = polar(a, r)
        part.put(homes.moonbloom(), x, y, -0.010, turn=rng.uniform(0, TAU), size=(k, k, tall / 0.075), tilt=(0.30, 0.0) if i % 2 else (0.20, 0.10))
    keep = [(*polar(a, r), 0.055) for a, r, *_ in blooms] + [(*polar(152, 0.54), 0.16), (*polar(90, 0.47), 0.10)]
    scatter(part, lambda i: homes.carpet(i % 2), 11, rng, 0.045, keep)
    scatter(part, lambda i: homes.night_tuft(i % 2), 9, rng, 0.03, keep)
    return part


def infirmary():
    rng = random.Random(12)
    part = base("infirmary", "ground_infirmary", soft(0.012, 12))
    n = 12 if LEVEL["low"] else 36  # the sea around the islet
    ring, co = [], []
    for i in range(n + 1):
        d = 30 + 360 * i / n
        a = math.radians(d)
        far = 0.832 / math.cos((a + math.pi / 6) % (math.pi / 3) - math.pi / 6)
        for r in (shore(d) + 0.010, far):
            ring.append((r * math.cos(a), r * math.sin(a), 0.007))
            co.append((r * math.cos(a), 0.3, r * math.sin(a)))
    part.add(ring, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)], "sea_water", co=co)
    stand(part, homes.healing_house(), 90, 0.538, 0, size=1.24)
    stand(part, homes.linen_line(0.21), 13, 0.530, -14, size=1.36)
    stand(part, homes.spring(), 166, 0.500, 0, size=1.45)
    stand(part, homes.herb_bed("lavender"), 210, 0.490, -50, size=1.35)
    stand(part, homes.herb_bed("cabbage"), 240, 0.480, -22, size=1.35)
    stand(part, homes.herb_bed("lavender"), 270, 0.470, 4, size=1.35)
    stand(part, homes.landing(), 304, 0.480, 34, z=0.004, size=(1.45, 1.30, 1.0))
    stand(part, homes.fruit_tree(0.24, 0.090, 3), 137, 0.590, 20, size=1.25)
    stand(part, homes.fruit_tree(0.24, 0.090, 3), 43, 0.590, 200, size=1.20)
    stand(part, homes.moonbloom(), 340, 0.500, 40, size=1.05, z=-0.012)
    stand(part, homes.moonbloom(), 322, 0.440, 200, size=0.90, z=-0.012)
    if not LEVEL["low"]:
        for a, r, k in ((8, 0.72, 1.2), (187, 0.715, 1.0), (232, 0.70, 1.3), (322, 0.715, 1.0), (71, 0.735, 1.1)):
            stand(part, kit.rock(0.022, 1, paint="cream_stone"), a, r, a, size=k)
    keep = [(*polar(a, r), k) for a, r, k in ((90, 0.505, 0.25), (26, 0.505, 0.13), (160, 0.51, 0.09), (214, 0.50, 0.09), (243, 0.475, 0.09), (270, 0.46, 0.09), (304, 0.55, 0.13), (137, 0.59, 0.08), (352, 0.47, 0.05), (335, 0.50, 0.05))]
    scatter(part, lambda i: kit.flowers(("white", "violet")[i % 2], i % 2, 5), 6, rng, 0.03, keep)
    return part


def nerevi():
    rng = random.Random(21)
    part = base("nerevi", "ground_nerevi", soft(0.010, 21, [(*polar(a, 0.53), 0.12) for a in range(0, 360, 30)]))
    channels(part, "nerevi", "sea_water")
    stand(part, homes.pilot_house(), 95, 0.520, 4, size=1.42)
    stand(part, homes.pilot_house(), 47, 0.560, -24, size=1.22)
    stand(part, homes.pilot_house(), 145, 0.555, 26, size=1.06)
    stand(part, homes.tide_wheel(), 6, 0.545, -24, size=1.14)
    for a, r, h, colour, turn in ((69, 0.590, 1.60, "coral", -14), (24, 0.560, 1.30, "ochre", -28), (120, 0.590, 1.50, "ochre", 6), (336, 0.500, 0.90, "coral", -20), (236, 0.560, 0.62, "coral", -8), (288, 0.550, 0.62, "ochre", 10)):
        stand(part, homes.current_pole(0.26, colour), a, r, turn, size=(1.55, 1.55, h))
    stand(part, homes.skiff("coral"), 262, 0.500, 4, z=0.004, size=1.50)
    stand(part, homes.skiff("ochre"), 314, 0.545, 38, z=0.004, size=1.45)
    stand(part, homes.skiff("teal"), 168, 0.590, 22, z=0.004, size=1.0)
    if not LEVEL["low"]:
        for i in range(16):  # stones that turn the water
            a, r = rng.choice(((rng.uniform(205, 345), 0.40), (rng.uniform(205, 330), 0.610), (rng.uniform(20, 150), 0.405)))
            x, y = polar(a, r)
            if room(x, y) > 0.02:
                part.put(kit.rock(rng.uniform(0.016, 0.026), i % 2, paint=("cream_stone", "stone")[i % 2]), x, y, 0, turn=rng.uniform(0, 6))
    return part


def oskani():
    rng = random.Random(33)
    part = base("oskani", "ground_oskani", soft(0.010, 33))
    stand(part, homes.weavers_hall(), 90, 0.510, 0, size=(0.92, 1.15, 1.40))
    stand(part, homes.great_loom(), 154, 0.560, 24, size=1.25)
    stand(part, homes.store(), 20, 0.560, -32, size=1.30)
    stand(part, homes.crates(0, 2), 341, 0.560, -52, size=1.30)
    stand(part, homes.crates(1, 1), 316, 0.570, 30, size=1.25)
    for a, cloth, turn in ((270, "cloth_blue", 0), (233, "cloth_gold", -30)):
        stand(part, homes.cloth_rack(cloth), a, 0.500, turn, size=1.30)
    stand(part, homes.cloth_rack("cloth_oskani"), 199, 0.570, -66, size=1.20)
    if not LEVEL["low"]:
        for a, r, paint in ((294, 0.460, "indigo"), (302, 0.540, "madder"), (291, 0.575, "ochre")):  # vats of dye
            stand(part, dye_vat(paint), a, r, size=1.45)
    keep = [(*polar(a, r), k) for a, r, k in ((92, 0.545, 0.30), (158, 0.56, 0.13), (20, 0.555, 0.14), (338, 0.56, 0.11), (312, 0.56, 0.09), (270, 0.5, 0.11), (233, 0.5, 0.11), (200, 0.565, 0.10), (292, 0.52, 0.09))]
    scatter(part, lambda i: homes.night_tuft(i % 2, "dry"), 8, rng, 0.03, keep)
    return part


def dye_vat(paint):
    return lathe([(0.026, 0), (0.031, 0.030), (0.026, 0.032), (0.024, 0.024), (0, 0.024)], 9, ["boards", "boards_pale", "boards_pale", paint])


def garden_step(a0, a1, inner, gap, z0, z1, seed):
    """A terrace of garden between two directions, with round ends."""
    n = 6 if LEVEL["low"] else 12
    near, far = [], []
    for i, d in enumerate(curve(a0, a1, n)):
        end = math.sin(math.pi * i / (n - 1)) ** 0.35 if 0 < i < n - 1 else 0.0
        r1 = outer(math.radians(d)) - gap
        mid = (inner + r1) / 2
        near.append(polar(d, mid + (inner - mid) * (0.35 + 0.65 * end)))
        far.append(polar(d, mid + (r1 - mid) * (0.35 + 0.65 * end)))
    return homes.step_of_garden(far + near[::-1], z0, z1, seed)


def veluma():
    rng = random.Random(41)
    part = base("veluma", "ground_veluma", soft(0.012, 41))
    steps = [(22, 156, 0.350, 0.0, 0.0, 0.070), (34, 140, 0.445, 0.010, 0.062, 0.140), (46, 122, 0.545, 0.018, 0.130, 0.215)]
    for i, s in enumerate(steps):
        part.put(garden_step(*s, 41 + i))
    # one kind on each step, so that the hill is striped from far away
    for kind, r, z, angles, size in (("cabbage", 0.395, 0.068, (38, 64, 90, 116, 142), 1.45), ("squash", 0.492, 0.138, (46, 68, 90, 130), 1.45), ("bean", 0.620, 0.213, (60, 80), 1.25)):
        for a in angles:
            stand(part, homes.row(kind, 3), a, r, a - 90, z=z, size=size)
    stand(part, homes.garden_house(), 106, 0.585, 10, z=0.200, size=1.05)
    stand(part, homes.garden_house(), 3, 0.550, -20, size=1.24)
    stand(part, homes.garden_house(), 208, 0.590, 34, size=1.02)
    stand(part, homes.fruit_tree(), 34, 0.600, 0, z=0.060, size=1.15)
    stand(part, homes.fruit_tree(), 332, 0.590, 90, size=0.95)
    channels(part, "veluma", "sea_water", 0.008)
    stand(part, homes.row("squash", 3), 270, 0.430, 0, size=1.5)
    stand(part, homes.row("cabbage", 3), 270, 0.540, 0, size=1.5)
    stand(part, homes.row("lavender", 3), 301, 0.470, 32, size=1.5)
    stand(part, homes.row("squash", 3), 302, 0.575, 32, size=1.4)
    stand(part, homes.skep(), 185, 0.620, 20, size=1.35)
    stand(part, homes.skep(), 171, 0.590, 5, size=1.35)
    keep = [(*polar(a, r), k) for a, r, k in ((3, 0.555, 0.14), (213, 0.565, 0.11), (270, 0.5, 0.13), (303, 0.53, 0.10), (328, 0.585, 0.08), (187, 0.62, 0.05), (175, 0.6, 0.05))]
    keep += [(*polar(a, 0.53), 0.19) for a in range(26, 156, 12)] + [(x, y, 0.05) for x, y in CHANNELS["veluma"][0][0]]
    scatter(part, lambda i: kit.flowers(("gold", "white", "poppy")[i % 3], i % 2, 5), 7, rng, 0.035, keep)
    return part


def tirrun():
    rng = random.Random(55)
    part = base("tirrun", "ground_tirrun", soft(0.022, 55))
    towers = [(97, 0.570, 0.545), (50, 0.580, 0.470), (147, 0.585, 0.400)]
    for i, (a, r, h) in enumerate(towers):
        stand(part, homes.watchtower(), a, r, 0, size=(1.60, 1.60, h / 0.50))
    for (a, r, h), (b, q, k) in ((towers[2], towers[0]), (towers[0], towers[1])):  # cloths from tower to tower
        p, t = polar(a, r), polar(b, q)
        z0, z1 = h * 0.80, k * 0.80
        long, flat = math.dist((*p, z0), (*t, z1)), math.dist(p, t)
        part.put(homes.signal_line(0.42), *p, z0, turn=math.atan2(t[1] - p[1], t[0] - p[0]), size=(long / 0.42, 1, 1), tilt=(0, -math.atan2(z1 - z0, flat)))
    stand(part, homes.stone_house(), 73, 0.520, 6, size=1.40)
    stand(part, homes.stone_house(), 122, 0.500, -10, size=1.30)
    stand(part, homes.stone_house(), 12, 0.550, -22, size=1.44)
    stand(part, homes.spyglass(), 300, 0.520, 0, size=1.70)
    stand(part, homes.stone_house(), 220, 0.560, 24, size=1.36)
    for a, r, k in ((262, 0.560, 1.7), (340, 0.600, 1.8), (252, 0.450, 1.2), (190, 0.600, 1.6)):
        stand(part, kit.rock(0.034, 1, paint="stone2"), a, r, a, size=k)
    keep = [(*polar(a, r), k) for a, r, k in ((97, 0.59, 0.08), (52, 0.59, 0.08), (146, 0.585, 0.08), (74, 0.51, 0.09), (121, 0.485, 0.09), (14, 0.56, 0.11), (305, 0.52, 0.08), (223, 0.56, 0.10), (262, 0.56, 0.05), (340, 0.6, 0.05))]
    if LEVEL["low"]:
        for a, r in ((278, 0.50), (322, 0.60), (178, 0.47), (240, 0.44)):
            stand(part, homes.heath(0), a, r)
    scatter(part, lambda i: homes.heath(i % 2), 11, rng, 0.050, keep)
    return part


TILES = {"tile_uncharted": uncharted, "tile_den": den, "tile_grove": grove, "tile_infirmary": infirmary, "tile_village_nerevi": nerevi,
         "tile_village_oskani": oskani, "tile_village_veluma": veluma, "tile_village_tirrun": tirrun}
