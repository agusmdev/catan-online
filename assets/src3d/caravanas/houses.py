"""The six workshops, the water mill and the house of the free settlers.

A workshop is known by one large thing that no other building of the board has: a bottle kiln, a loom with
its cloth, an open book for a roof, a barrel to live in, a window of coloured glass, a chimney over a fire.
All stand on the same pale paving and none is white, so that nobody takes one for the piece of a player.
"""
import math

from kit import TAU, Model, at, ball, box, chip, hewn, lathe, limb, sheet, shingles, slab, solid, spar, stones
from paints import (CREAM, DARK, EMBER, FLAME, FRESH, GLASS, GOLD, GREY, GREYER, GREYS, INK, IRON, LAMP, MORTAR, OAK, OAKS, PALE, PINE, PLASTER,
                    ROCKS, SHAKES, SLATES, SOOTY, STRAW, TILES, WARM, WATER)
from shapes import SHINGLE, barrel, coat, door, gabled, lit, masonry, moved, placed, plinth, sack, striped, timbered, wheel, window

FLOOR = 0.020
W, D = 0.500, 0.325  # the paving under a workshop


def pot(m, where, r, high, colour, levels="m", sides=(7, 5), neck=0.55):
    """A jar of the potter."""
    profile = [(r * 0.55, 0), (r, high * 0.45), (r * neck, high * 0.82), (r * (neck + 0.18), high)]
    for level, n in zip("ml", sides):
        if level in levels:
            m.add(level, lathe(profile, n), where, colour)
    fine = [(r * 0.55, 0), (r * 0.80, high * 0.16), (r * 0.97, high * 0.36), (r, high * 0.48), (r * 0.90, high * 0.64), (r * (neck + 0.04), high * 0.80), (r * neck, high * 0.88), (r * (neck + 0.18), high), (r * (neck + 0.05), high * 0.99), (r * neck * 0.8, high * 0.9)]
    m.add("h", lathe(fine, 28), where, colour, rough=0.45)
    m.add("h", lathe([(r * 1.0, high * 0.40), (r * 1.03, high * 0.44), (r * 1.0, high * 0.50)], 28, cap=False), where, CREAM, rough=0.5)


def potter():
    """A bottle kiln: a round belly that draws in to a long neck. Jars dry on a board in front of it."""
    m = Model("workshop_1", 101)
    plinth(m, W, D)
    body = [(0.128, 0), (0.134, 0.075), (0.120, 0.170), (0.080, 0.270), (0.050, 0.350), (0.045, 0.455), (0.054, 0.462), (0.054, 0.482)]
    kiln = at(-0.095, 0.020, FLOOR)
    m.add("m", lathe(body, 16), kiln, TILES[0])
    m.add("l", lathe([body[i] for i in (0, 1, 3, 4, 7)], 9), kiln, TILES[0])
    m.add("h", lathe([(r * 0.975, z) for r, z in body], 48), kiln, MORTAR, rough=0.9)
    radius = lambda z: next(r0 + (r1 - r0) * (z - z0) / (z1 - z0) for (r0, z0), (r1, z1) in zip(body, body[1:]) if z <= z1 + 1e-9)
    with placed(m, kiln):
        side = lambda u, v: (radius(0.455 * v) * math.cos(TAU * u), radius(0.455 * v) * math.sin(TAU * u), 0.455 * v)
        mouth = lambda u, v: abs(u - 0.75) < 0.062 and v < 0.17
        stones(m, side, 0.033, 0.056, TILES, 0.0035, gap=0.87, skip=mouth)
        m.add("h", lathe([(0.048, 0.452), (0.056, 0.460), (0.056, 0.482), (0.040, 0.483), (0.040, 0.478)], 32, cap=False), colour=SOOTY[1])
        m.add("h", lathe([(0.041, 0.470), (0.041, 0.480)], 32), colour=INK, rough=1)
        for z in (0.105, 0.225, 0.335):  # iron bands hold the belly
            r = radius(z)
            m.add("h", lathe([(r + 0.002, z - 0.006), (r + 0.005, z), (r + 0.002, z + 0.006)], 48, cap=False), colour=IRON, metal=0.6, rough=0.5)
        # The fire hole, with its arch of bricks.
        m.add("hml", moved(box(0.088, 0.030, 0.062), y=-0.128), colour=SOOTY[0])
        m.add("h", solid([(-0.028, 0), (0.028, 0), (0.028, 0.026), (0.014, 0.046), (-0.014, 0.046), (-0.028, 0.026)], 0.01), at(0, -0.147, 0.002), EMBER)
        m.add("h", solid([(-0.018, 0), (0.018, 0), (0.008, 0.026), (-0.008, 0.022)], 0.01), at(0, -0.149, 0.002), FLAME)
        lit(m, [(-0.028, 0.002), (0.028, 0.002), (0.028, 0.028), (0.014, 0.048), (-0.014, 0.048), (-0.028, 0.028)], -0.1465)
    # The shed of the wheel, open to the front.
    shed = at(0.140, 0.055, FLOOR)
    with placed(m, shed):
        for x in (-0.078, 0.078):
            for y in (-0.080, 0.070):
                m.add("hm", box(0.014, 0.014, 0.160 if y < 0 else 0.205), at(x, y), DARK)
        roof = lambda u, v: (-0.098 + 0.196 * u, -0.105 + 0.195 * v, 0.166 + 0.055 * v)
        m.add("hml", slab(roof, 1, 1, 0.018), colour=TILES[2])
        shingles(m, roof, 5, 0.036, player=False, colours=TILES, thick=SHINGLE, vary=0.05)
        m.add("l", box(0.150, 0.130, 0.150), colour=DARK)
        m.add("m", box(0.150, 0.010, 0.170), at(0, 0.066), PLASTER)
        m.add("h", box(0.150, 0.010, 0.170), at(0, 0.066), PLASTER, rough=0.92)
        m.add("hm", box(0.130, 0.040, 0.008, bottom=True), at(0, -0.030, 0.062), OAK)
        for x, r, h, c in ((-0.045, 0.016, 0.034, "#3f7f86"), (0.0, 0.018, 0.042, "#d9a441"), (0.045, 0.015, 0.030, "#b4552f")):
            pot(m, at(x, -0.030, 0.070), r, h, c, sides=(6, 4))
    for x, y, r, h, c in ((0.055, -0.115, 0.034, 0.088, "#3f7f86"), (0.128, -0.122, 0.026, 0.060, "#c98242"), (0.192, -0.108, 0.036, 0.100, "#8f3f2a")):
        pot(m, at(x, y, FLOOR), r, h, c, "ml", (9, 5))
    return m


def weaver():
    """Tall poles with long dyed cloths hung out to dry, higher than the low house behind them."""
    m = Model("workshop_2", 102)
    plinth(m, W, D)
    with placed(m, at(0.0, 0.080, FLOOR, rz=90)):  # the house lies along the board: its ridge runs from left to right
        timbered(m, 0.140, 0.400, 0, 0.130)
        gabled(m, 0.090, 0.118, 0.215, -0.222, 0.222, ("#7a5a86", "#6b4d78", "#8a6a94"), 4, 0.022)
    dyes = ("#2f9a8f", "#e2a63a", "#b23a5c", "#5a4a9c")
    high = 0.455
    for x in (-0.222, 0.222):
        for lean in (-1, 1):
            m.add("hm", spar((x, -0.075 + 0.055 * lean, FLOOR), (x, -0.075 - 0.010 * lean, high + 0.030), 0.014, 0.014), colour=OAK)
        m.add("l", spar((x, -0.075, FLOOR), (x, -0.075, high + 0.030), 0.018, 0.018), colour=OAK)
    m.add("ml", limb([((-0.245, -0.075, high), 0.0095), ((0.245, -0.075, high), 0.0095)], 5), colour=PINE)
    m.add("h", limb([((-0.247, -0.075, high), 0.0095), ((0.247, -0.075, high), 0.0095)], 16), colour=PINE)
    for k, (x0, x1, foot, dye) in enumerate(((-0.200, -0.108, 0.120, 0), (-0.096, -0.004, 0.215, 1), (0.006, 0.098, 0.150, 2), (0.108, 0.200, 0.235, 3))):
        def cloth(u, v, front=1, x0=x0, x1=x1, foot=foot, k=k):
            """From the hem in front up over the pole."""
            sway = 0.010 * math.sin(TAU * (u * 1.0 + k * 0.3)) * (1 - v)
            return (x0 + (x1 - x0) * u, -0.075 - front * (0.012 + sway + 0.012 * (1 - v)), foot + (high + 0.008 - foot) * v)
        for levels, nu, nv in (("m", 4, 3), ("l", 1, 1), ("h", 30, 20)):
            m.add(levels, sheet(cloth, nu, nv), colour=dyes[dye], rough=0.96)
            m.add(levels, sheet(lambda u, v, c=cloth: c(1 - u, 0.45 + 0.55 * v, -1), nu, 1 if levels != "h" else 8), colour=dyes[dye], rough=0.96)
            m.add(levels, sheet(lambda u, v, c=cloth: (c(u, 1)[0], -0.087 + 0.024 * v, high + 0.008 + 0.005 * math.sin(math.pi * v)), nu, 1), colour=dyes[dye], rough=0.96)
        for v in (0.06, 0.13, 0.80):  # woven bands
            band = lambda u, w, v=v, c=cloth: (lambda p: (p[0], p[1] - 0.0012, p[2]))(c(u, v + 0.035 * w))
            m.add("h", sheet(band, 30, 2), colour=CREAM if k % 2 == 0 else "#7d2b45", rough=0.96)
    # Baskets with balls of wool.
    for x, y, dye in ((-0.165, -0.128, 1), (0.178, -0.125, 0)):
        m.add("ml", lathe([(0.026, 0), (0.036, 0.034)], 7), at(x, y, FLOOR), STRAW)
        m.add("h", lathe([(0.026, 0), (0.037, 0.034), (0.030, 0.034), (0.024, 0.020)], 30), at(x, y, FLOOR), STRAW)
        for dx, dy, j in ((-0.013, 0.004, 0), (0.013, -0.006, 1), (0.002, 0.014, 2)):
            m.add("hm", ball(0.015, 0.015, 0.014, 6, 4), at(x + dx, y + dy, FLOOR + 0.038), dyes[(dye + j) % 4], rough=0.96)
    door(m, 0.02, 0.080 - 0.070, 0.045, 0.085, FLOOR)
    return m


def bookbinder():
    """A narrow house under a great open book, laid face down: the covers are its roof, the pages its gable."""
    m = Model("workshop_3", 103)
    plinth(m, W, D)
    leather, leaf = ("#2d6a5a", "#266052", "#357565"), "#efe2c2"
    with placed(m, at(0, 0.012, FLOOR)):
        masonry(m, 0.270, 0.215, 0, 0.055, WARM)
        timbered(m, 0.262, 0.207, 0.055, 0.255, fill="#d9b98a", posts=4)
        y0, y1 = -0.150, 0.140
        half, eave, ridge = 0.235, 0.262, 0.425
        for side in (-1, 1):
            # The pages: a thick block under each cover, curved as an open book lies.
            def page(u, v, side=side, sink=0.0):
                along = u if side > 0 else 1 - u
                bulge = 0.026 * math.sin(math.pi * min(1, v * 1.05))
                return (side * (half - 0.022) * (1 - v), y0 + 0.012 + (y1 - y0 - 0.024) * along, eave - 0.004 + (ridge - 0.030 - eave) * v + bulge - sink)
            def cover(u, v, side=side):
                x, y, z = page(u, v, side)
                along = u if side > 0 else 1 - u
                return (side * half * (1 - v), y0 + (y1 - y0) * along, z + 0.022 - 0.004 * (1 - v))
            for levels, nv in (("m", 5), ("l", 2)):
                m.add(levels, slab(cover, 1, nv, 0.014), colour=leather[0], rough=0.7)
                m.add(levels, slab(page, 1, nv, 0.044), colour=leaf)
            m.add("h", slab(cover, 24, 24, 0.014), colour=leather[0], rough=0.7)
            m.add("h", slab(page, 4, 24, 0.044), colour="#c7b48a")
            for k in range(8):  # sheets, one over the other
                m.add("h", slab(lambda u, v, k=k, side=side: (lambda p: (p[0], p[1] + (0.0025 if k % 2 else 0) * (1 if p[1] > 0 else -1), p[2]))(page(u, v, side, 0.0055 * k + 0.001)), 2, 24, 0.0036), colour=leaf if k % 2 else "#e0cfa4")
            # Tooled frame and corners in gold.
            def lifted(u, v, side=side):
                x, y, z = cover(u, v, side)
                return (x, y, z + 0.0022)
            gilt = lambda a, b, c, d, n=8: m.add("h", slab(lambda u, v, side=side: lifted(a + (b - a) * u, c + (d - c) * v, side), n, 10, 0.004), colour=GOLD, metal=1, rough=0.4)
            gilt(0.08, 0.92, 0.10, 0.135)
            gilt(0.08, 0.92, 0.80, 0.835)
            gilt(0.08, 0.105, 0.10, 0.835)
            gilt(0.895, 0.92, 0.10, 0.835)
            for u0, u1 in ((0, 0.16), (0.84, 1)):
                gilt(u0, u1, 0.0, 0.17)
            star = [((0.030 if k % 2 == 0 else 0.013) * math.cos(TAU * k / 8), (0.030 if k % 2 == 0 else 0.013) * math.sin(TAU * k / 8)) for k in range(8)]
            slope = lambda px, py, side=side: lifted(0.5 + px / (y1 - y0) * 1.0, 0.46 + py / 0.27, side)
            verts = [slope(0, 0), *(slope(px, py) for px, py in star)]
            m.add("h", ([(x, y, z + 0.0015) for x, y, z in verts], [(0, i + 1, (i + 1) % 8 + 1) for i in range(8)]), colour=GOLD, metal=1, rough=0.4)
        # The spine, with its raised bands.
        spine = [(0.026 * math.cos(math.pi * i / 6), ridge + 0.004 + 0.022 * math.sin(math.pi * i / 6)) for i in range(7)]
        m.add("m", moved(solid([(-0.026, ridge - 0.012), (0.026, ridge - 0.012), *spine], y1 - y0), y=y0), colour=leather[1], rough=0.7)
        m.add("l", moved(solid([(-0.026, ridge - 0.012), (0.026, ridge - 0.012), (0, ridge + 0.026)], y1 - y0), y=y0), colour=leather[1], rough=0.7)
        m.add("h", moved(solid([(-0.026, ridge - 0.012), (0.026, ridge - 0.012), *spine], y1 - y0), y=y0), colour=leather[1], rough=0.7)
        for k in range(5):
            y = y0 + (y1 - y0) * (k + 0.5) / 5
            m.add("h", moved(solid([(x * 1.08, z + 0.0035) for x, z in spine], 0.014), y=y - 0.007), colour=GOLD if k in (0, 4) else leather[2], rough=0.6, metal=1 if k in (0, 4) else 0)
        # A ribbon hangs out between the pages.
        ribbon = [(0.004, y0 - 0.001, ridge - 0.060), (0.010, y0 - 0.016, ridge - 0.110), (0.006, y0 - 0.014, ridge - 0.190), (0.014, y0 - 0.018, ridge - 0.235)]
        for a, b in zip(ribbon, ribbon[1:]):
            m.add("hm", spar(a, b, 0.020, 0.005), colour="#c2402e", rough=0.96)
        front = -0.1035
        door(m, -0.070, front, 0.052, 0.112, 0.0)
        window(m, 0.070, front, 0.062, 0.070, 0.110)
    # A press with a book in it, outside.
    with placed(m, at(0.165, -0.125, FLOOR)):
        m.add("hml", box(0.082, 0.046, 0.022), colour=OAK)
        for x in (-0.030, 0.030):
            m.add("hm", box(0.009, 0.009, 0.082), at(x, 0), DARK)
        m.add("hm", box(0.050, 0.036, 0.018), at(0, 0, 0.022), "#8f3040")
        m.add("hm", box(0.076, 0.042, 0.013, bottom=True), at(0, 0, 0.044), OAK)
        m.add("hm", limb([((0, 0, 0.056), 0.006), ((0, 0, 0.088), 0.006)], 5), colour=IRON, metal=0.6, rough=0.5)
    for k, (c, turn) in enumerate((("#8f3040", 8), ("#d59a35", -12), ("#3b5a8c", 4))):
        m.add("hm", box(0.058, 0.044, 0.014), at(-0.180, -0.120, FLOOR + 0.014 * k, rz=turn), c)
    return m


def cooper():
    """He lives in his best barrel. It lies on its side, with a door in its lid and a chimney."""
    m = Model("workshop_4", 104)
    plinth(m, W, D)
    r, long, z = 0.150, 0.270, FLOOR + 0.166
    belly = lambda v: r * (0.86 + 0.14 * math.sin(math.pi * v))
    lie = at(-0.060, 0.135, z, rx=90)  # its axle runs to the player, its lid looks at them
    for level, n, rows in (("m", 18, (0, 0.25, 0.5, 0.75, 1)), ("l", 10, (0, 0.5, 1))):
        m.add(level, lathe([(belly(v), long * v) for v in rows], n, turn=math.pi / n), lie, OAK)
    m.add("h", lathe([(belly(v / 10) * 0.97, long * v / 10) for v in range(11)], 60), lie, DARK)
    staves = 26
    for k in range(staves):
        f = lambda u, v, k=k: (belly(v) * math.cos(TAU * (k + 0.03 + 0.94 * u) / staves), belly(v) * math.sin(TAU * (k + 0.03 + 0.94 * u) / staves), long * v + 0.001)
        m.add("h", sheet(f, 4, 16), lie, m.one_of(OAKS))
    for v in (0.045, 0.22, 0.78, 0.955):
        hoop = [(belly(v - 0.035) + 0.001, long * (v - 0.035)), (belly(v) + 0.005, long * v - 0.007), (belly(v) + 0.005, long * v + 0.007), (belly(v + 0.035) + 0.001, long * (v + 0.035))]
        m.add("h", lathe(hoop, 60, cap=False), lie, IRON, metal=0.6, rough=0.5)
    # The lid: boards inside a rim, the door, a round window and a lamp.
    with placed(m, at(-0.060, 0.135 - long, z)):
        R = belly(1)
        m.add("h", lathe([(R, -0.004), (R, 0.005), (R * 0.93, 0.005), (R * 0.93, -0.004)], 60, cap=False), at(rx=90), OAKS[1])
        for k in range(9):
            x = (k - 4) * R * 0.206
            tall = math.sqrt(max(0.0, (R * 0.93) ** 2 - (abs(x) - (0.012 if k != 4 else 0)) ** 2))
            m.add("h", hewn(m.rng, R * 0.197, 0.008, 2 * tall, 0.002, 0.001), at(x, 0.001, 0), m.one_of(OAKS))
        arch = lambda w, h: [(-w, 0), (w, 0), *((w * math.cos(math.pi * i / 10), h + w * math.sin(math.pi * i / 10)) for i in range(11))]
        m.add("h", solid(arch(0.040, 0.085), 0.010), at(-0.030, -0.007, -0.122), PINE)
        m.add("h", solid(arch(0.031, 0.083), 0.010), at(-0.030, -0.009, -0.120), "#2d5f57")
        m.add("h", ball(0.005, 0.004, 0.005, 10, 6), at(-0.012, -0.012, -0.070), GOLD, metal=1, rough=0.4)
        m.add("h", lathe([(0.027, -0.004), (0.027, 0.007), (0.020, 0.007)], 24), at(0.066, 0, -0.002, rx=90), PINE)
        m.add("h", lathe([(0.020, 0), (0.020, 0.0085)], 24), at(0.066, 0, -0.002, rx=90), LAMP)
        lit(m, [(0.066 + 0.021 * math.cos(TAU * k / 8), -0.002 + 0.021 * math.sin(TAU * k / 8)) for k in range(8)], -0.0065)
        for turn in (0, 90):
            m.add("h", box(0.004, 0.012, 0.040), at(0.066, -0.004, -0.002) @ at(ry=turn) @ at(0, 0, -0.020), PINE)
    for y in (-0.095, 0.100):  # the cradle
        m.add("hm", moved(solid([(-0.120, 0), (0.120, 0), (0.105, 0.052), (0.050, 0.020), (-0.050, 0.020), (-0.105, 0.052)], 0.026), y=-0.013), at(-0.060, y, FLOOR), DARK)
        m.add("l", box(0.220, 0.026, 0.040), at(-0.060, y, FLOOR), DARK)
    # The chimney comes out of the staves.
    with placed(m, at(-0.010, 0.060, FLOOR + 0.300)):
        masonry(m, 0.052, 0.052, 0, 0.125, ROCKS, course=0.022, long=0.034)
        m.add("hml", box(0.064, 0.064, 0.014, bottom=True), at(0, 0, 0.125), SOOTY[1])
        m.add("h", box(0.036, 0.036, 0.004), at(0, 0, 0.138), INK, rough=1)
    # What he sells: barrels, a stack of staves and hoops.
    barrel(m, at(0.150, 0.055, FLOOR), 0.056, 0.125, (10, 6))
    barrel(m, at(0.200, -0.060, FLOOR), 0.044, 0.094, (9, 5))
    barrel(m, at(0.130, 0.055, FLOOR + 0.126), 0.036, 0.074, (8, 5))
    for k, tilt in enumerate((66, 58)):  # hoops lean on them
        r, where = 0.043 - 0.007 * k, at(0.120 + 0.016 * k, -0.105 - 0.016 * k, FLOOR + 0.040 - 0.006 * k, rx=tilt, rz=14)
        for levels, n in (("m", 14), ("h", 48)):
            m.add(levels, lathe([(r - 0.009, 0.005), (r - 0.009, -0.005), (r, -0.005), (r, 0.005), (r - 0.009, 0.005)], n, cap=False), where, IRON, metal=0.6, rough=0.5)
    return m


def glazier():
    """A pointed window of coloured glass, as tall as the house whose front it is. By night it shines."""
    m = Model("workshop_5", 105)
    plinth(m, W, D)
    names = list(GLASS)
    with placed(m, at(-0.030, 0.060, FLOOR)):
        masonry(m, 0.215, 0.170, 0, 0.200, WARM, levels="ml")
        gabled(m, 0.130, 0.190, 0.360, -0.075, 0.100, SLATES, 5, 0.022)
        m.add("ml", moved(solid([(-0.105, 0.195), (0.105, 0.195), (0, 0.335)], 0.165), y=-0.080), colour=WARM[0])
        m.add("h", moved(solid([(-0.105, 0.195), (0.105, 0.195), (0, 0.335)], 0.165), y=-0.080), colour=WARM[1])

        def lancet(half, spring, n=8):
            """A pointed arch: two arcs, each with its centre at the foot of the other."""
            right = [(-half + 2 * half * math.cos(a), spring + 2 * half * math.sin(a)) for a in (math.pi / 3 * i / n for i in range(n + 1))]
            return [(-half, 0), (half, 0), *right, *[(-x, z) for x, z in reversed(right[:-1])]]
        # Its front, taller than the roof behind it.
        front = -0.118
        outer = lancet(0.112, 0.250, 5)
        m.add("m", solid(outer, 0.040), at(0, front, 0), WARM[2])
        m.add("l", solid(lancet(0.112, 0.250, 2), 0.040), at(0, front, 0), WARM[2])
        m.add("h", solid(lancet(0.110, 0.249, 12), 0.040), at(0, front + 0.003, 0), MORTAR)
        frame, count = lancet(0.099, 0.252, 12), 0
        for (x0, z0), (x1, z1) in zip(frame[1:], frame[2:] + frame[:1]):
            pieces = max(1, round(math.hypot(x1 - x0, z1 - z0) / 0.045))
            for i in range(pieces):
                x, z = x0 + (x1 - x0) * (i + 0.5) / pieces, z0 + (z1 - z0) * (i + 0.5) / pieces
                turn = -math.degrees(math.atan2(z1 - z0, x1 - x0))
                m.add("h", hewn(m.rng, math.hypot(x1 - x0, z1 - z0) / pieces * 0.95, 0.046, 0.026, 0.003, 0.001), at(x, front + 0.021, z, ry=turn), m.one_of(WARM))
                count += 1
        glass = lancet(0.078, 0.262, 12)
        m.add("h", solid(glass, 0.03), at(0, front + 0.001, 0.018), INK)
        lit(m, [(x, z + 0.018) for x, z in lancet(0.077, 0.262, 3)], front - 0.003, "ml")
        inside = lambda x, z: z > 0.018 and (abs(x) < 0.074 if z < 0.280 else math.hypot(abs(x) + 0.074, z - 0.280) < 0.148)

        def pane(points, colour, sink=0.0):
            verts = [(x, front - 0.0015 + sink, z) for x, z in points]
            m.add("h", (verts, [tuple(range(len(verts)))]), colour=colour)
        # A sun over waves, large enough to read as colour from far away.
        sun = (0.0, 0.292)
        for k in range(12):
            a0, a1 = TAU * (k + 0.06) / 12, TAU * (k + 0.94) / 12
            ring = lambda r, a: (sun[0] + r * math.cos(a), sun[1] + r * math.sin(a))
            pane([ring(0.026, a0), ring(0.055, a0), ring(0.055, a1), ring(0.026, a1)], names[1] if k % 2 else names[0])
        pane([(sun[0] + 0.022 * math.cos(TAU * k / 16), sun[1] + 0.022 * math.sin(TAU * k / 16)) for k in range(16)], names[1])
        step = 0.0375
        for row in range(11):
            for col in range(-2, 2):
                x0, z0 = col * step + 0.002, 0.020 + row * step + 0.002
                x1, z1 = x0 + step - 0.004, z0 + step - 0.004
                middle = ((x0 + x1) / 2, (z0 + z1) / 2)
                if math.hypot(middle[0] - sun[0], middle[1] - sun[1]) < 0.066 or not inside(*middle):
                    continue
                clip = [(max(-0.073, min(0.073, x)), z) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
                colour = names[2] if row < 2 else names[3] if row < 5 else names[4]
                if (row + col) % 4 == 3:
                    colour = names[(names.index(colour) + 1) % 5]
                pane(clip, colour, 0.0004)
        m.add("hm", limb([((0, front + 0.020, 0.440), 0.006), ((0, front + 0.020, 0.500), 0.004)], 4), colour=GOLD, metal=1, rough=0.4)
        m.add("hm", ball(0.012, 0.012, 0.012, 6, 4), at(0, front + 0.020, 0.492), GOLD, metal=1, rough=0.4)
    # The furnace: a dome with a glowing eye.
    with placed(m, at(0.170, 0.020, FLOOR)):
        dome = [(0.070, 0), (0.072, 0.050), (0.056, 0.105), (0.026, 0.138), (0.022, 0.175)]
        m.add("m", lathe(dome, 10), colour=PLASTER)
        m.add("l", lathe(dome[::2], 6), colour=PLASTER)
        m.add("h", lathe([(0.071, 0), (0.0725, 0.030), (0.071, 0.056), (0.057, 0.104), (0.040, 0.126), (0.027, 0.138), (0.024, 0.175), (0.016, 0.175)], 40), colour=PLASTER)
        m.add("h", lathe([(0.030, -0.002), (0.030, 0.010), (0.021, 0.010)], 24), at(0, -0.067, 0.050, rx=84), SOOTY[0])
        m.add("h", lathe([(0.021, 0), (0.021, 0.0115)], 24), at(0, -0.067, 0.050, rx=84), EMBER)
        m.add("h", lathe([(0.012, 0), (0.012, 0.0125)], 24), at(0, -0.067, 0.047, rx=84), FLAME)
        lit(m, [(0.022 * math.cos(TAU * k / 8), 0.050 + 0.022 * math.sin(TAU * k / 8)) for k in range(8)], -0.0785)
    # Bottles on a bench.
    m.add("hml", box(0.120, 0.040, 0.034), at(0.165, -0.125, FLOOR), OAK)
    for x, c, h in ((-0.040, "#3a9a74", 0.040), (-0.008, "#e2ad42", 0.050), (0.026, "#3a6cb8", 0.036), (0.048, "#cf4a36", 0.044)):  # these do not burn
        shape = [(0.012, 0), (0.012, h * 0.5), (0.005, h * 0.72), (0.006, h)]
        m.add("m", lathe(shape, 5), at(0.165 + x, -0.125, FLOOR + 0.034), c)
        m.add("h", lathe(shape, 20), at(0.165 + x, -0.125, FLOOR + 0.034), c, rough=0.3)
    return m


def smith():
    """A broad chimney over an open fire, a roof that leans on it, and the anvil in front."""
    m = Model("workshop_6", 106)
    plinth(m, W, D)
    hood = at(-0.115, 0.040, FLOOR)
    with placed(m, hood):
        hole = lambda i, u, v: i == 0 and abs(u - 0.5) < 0.34 and v < 0.80
        masonry(m, 0.220, 0.190, 0, 0.130, SOOTY, skip=hole, course=0.032, long=0.05)
        with placed(m, at(0, 0, 0.130)):
            masonry(m, 0.234, 0.202, 0, 0.165, SOOTY, top=0.46, course=0.033, long=0.05)
        with placed(m, at(0, 0, 0.294)):
            masonry(m, 0.108, 0.094, 0, 0.106, SOOTY, course=0.030, long=0.044)
            m.add("hml", box(0.128, 0.114, 0.022, bottom=True), at(0, 0, 0.106), ROCKS[2])
            m.add("h", box(0.084, 0.070, 0.004), at(0, 0, 0.1255), EMBER)
            for x, y, z, r in ((0.004, 0.0, 0.142, 0.026), (0.026, 0.010, 0.176, 0.032), (0.052, 0.020, 0.210, 0.030)):  # smoke
                puff = lambda n, k, lumps=0.0, r=r: (lambda s: ([(a * (1 + lumps * math.sin(a * 190 + c * 130)), b * (1 + lumps * math.sin(b * 170)), c * (1 + lumps * math.sin(c * 160 + a * 90))) for a, b, c in s[0]], s[1]))(ball(r, r * 0.92, r * 0.84, n, k))
                m.add("m", puff(8, 5), at(x, y, z), "#ded9d2")
                m.add("l", puff(5, 3), at(x, y, z), "#ded9d2")
                m.add("h", puff(40, 26, 0.09), at(x, y, z), "#ded9d2", rough=1)
        # The fire.
        front = -0.095
        m.add("h", box(0.148, 0.012, 0.102), at(0, front + 0.003, 0), INK, rough=1)
        m.add("h", box(0.166, 0.016, 0.016), at(0, front, 0.100), IRON, metal=0.6, rough=0.5)
        for k in range(16):
            x = m.rng.uniform(-0.060, 0.060)
            m.add("h", ball(0.014, 0.007, 0.010, 10, 6), at(x, front - 0.003, 0.008 + 0.016 * m.rng.random() * (1 - abs(x) / 0.09)), EMBER if k % 3 else SOOTY[1])
        lit(m, [(-0.072, 0.002), (0.072, 0.002), (0.072, 0.092), (-0.072, 0.092)], front - 0.0045, "ml")
        for x, h in ((-0.036, 0.050), (-0.012, 0.074), (0.014, 0.060), (0.038, 0.042)):
            m.add("h", solid([(-0.013, 0), (0.013, 0), (0.008, h * 0.5), (0, h), (-0.009, h * 0.45)], 0.008), at(x, front - 0.004, 0.014), FLAME)
    # The lean-to on the right, with its roof of slates.
    with placed(m, at(0.118, 0.045, FLOOR)):
        for x in (-0.010, 0.104):
            m.add("hm", box(0.016, 0.016, 0.170), at(x, -0.085), DARK)
        m.add("hm", box(0.236, 0.012, 0.200), at(0, 0.090), DARK)
        m.add("l", box(0.225, 0.150, 0.165), at(0, 0.02), DARK)
        roof = lambda u, v: (-0.118 + 0.244 * u, -0.112 + 0.222 * v, 0.172 + 0.085 * v)
        m.add("hml", slab(roof, 1, 1, 0.018), colour=SLATES[1])
        shingles(m, roof, 6, 0.044, player=False, colours=SLATES, thick=SHINGLE, vary=0.05)
        for x in (0.030, 0.062, 0.088):  # tools hang under the roof
            m.add("h", chip(0.006, 0.005, 0.070, 0.001), at(x, 0.080, 0.120), IRON, metal=0.6, rough=0.5)
        barrel(m, at(0.072, 0.010, 0), 0.036, 0.066, (8, 4), levels="m")
    # The anvil on its stump, a hammer on it.
    with placed(m, at(0.052, -0.106, FLOOR)):
        m.add("ml", lathe([(0.036, 0), (0.032, 0.052)], 8), colour=OAKS[2])
        m.add("h", lathe([(0.036, 0), (0.033, 0.026), (0.032, 0.052)], 28), colour=OAKS[2])
        shape = [(-0.024, 0), (0.024, 0), (0.014, 0.016), (0.018, 0.026), (0.036, 0.030), (0.036, 0.044), (-0.034, 0.044), (-0.066, 0.038), (-0.030, 0.026), (-0.012, 0.016)]
        m.add("hm", moved(solid(shape, 0.028), y=-0.014), at(0, 0, 0.052), IRON, metal=0.7, rough=0.4)
        m.add("l", box(0.080, 0.028, 0.044), at(0, 0, 0.052), IRON, metal=0.7, rough=0.4)
        m.add("hm", box(0.026, 0.013, 0.013, bottom=True), at(0.006, 0, 0.0965, rz=30), SOOTY[0])
        m.add("hm", spar((0.006, 0, 0.103), (0.044, 0.026, 0.103), 0.006, 0.006), colour=PINE)
    # A trough to quench the iron, and horseshoes' worth of bars.
    with placed(m, at(0.180, -0.112, FLOOR)):
        m.add("ml", box(0.096, 0.050, 0.036), colour=OAK)
        m.add("h", box(0.096, 0.050, 0.034), colour=OAK)
        m.add("h", box(0.080, 0.036, 0.0365), colour="#3c6f80", rough=0.2)
    return m


def mill():
    """Small on purpose: it stands beside a house and must not hide it. It is all wheel: pale wood, larger than
    its walls, and turned to the player. Its roof and its walls are pale too, for it often stands before trees."""
    m = Model("mill", 107)
    a, b = 0.078, 0.052
    with placed(m, at(0.024, 0.052, 0)):
        masonry(m, 2 * a, 2 * b, 0, 0.070, PALE, course=0.034, long=0.048)
        timbered(m, 2 * a - 0.004, 2 * b - 0.004, 0.070, 0.176, fill="#f7edd6")
        with placed(m, at(rz=90)):  # the ridge runs from left to right, so the roof shows its slope
            gabled(m, 0.076, 0.166, 0.268, -0.096, 0.096, FRESH, 4, 0.022, width=0.0125)
            for side in (-1, 1):
                m.add("ml", moved(solid([(-0.050, 0.172), (0.050, 0.172), (0, 0.244)], 0.004), y=-0.002), at(0, side * (a - 0.004), 0), PLASTER)
                m.add("h", moved(solid([(-0.052, 0.170), (0.052, 0.170), (0, 0.248)], 0.006), y=-0.003), at(0, side * (a - 0.004), 0), PLASTER)
        window(m, 0.054, -b, 0.026, 0.032, 0.118)
        door(m, 0.056, -b, 0.032, 0.066, 0.0)
    # The wheel over its race.
    r = 0.098
    with placed(m, at(-0.018, -0.036, 0.113, rx=90)):
        for z in (-0.019, 0.019):
            ring = [(r * 0.82, z + 0.004), (r * 0.82, z - 0.004), (r, z - 0.004), (r, z + 0.004), (r * 0.82, z + 0.004)]
            for levels, n in (("m", 16), ("h", 48)):
                m.add(levels, lathe(ring, n, cap=False), colour="#d8ab6c")
        m.add("l", lathe([(r, -0.018), (r, 0.022)], 9), colour="#d8ab6c")
        for k in range(12):  # the boards that the water pushes
            m.add("hm", box(0.030, 0.007, 0.046), at(rz=30 * k) @ at(r * 0.97, 0, -0.023), PINE)
        for k in range(6):
            m.add("hm", box(r * 0.86, 0.013, 0.010), at(rz=60 * k) @ at(r * 0.43, 0, 0.012), "#e6bf84")
        m.add("hm", lathe([(0.018, -0.028), (0.018, 0.028), (0.010, 0.034)], 8), colour=DARK)
        m.add("h", lathe([(r * 0.86, -0.024), (r * 0.86, -0.021)], 32), colour="#5b4630", rough=1)  # shade behind the spokes
    # The race: water between two walls of stone.
    m.add("hml", box(0.222, 0.062, 0.012), at(0.0, -0.046), WATER)
    m.add("h", box(0.070, 0.056, 0.0135), at(-0.052, -0.046), "#d5ece2", rough=0.3)  # white water under the wheel
    for y in (-0.082, -0.010):
        m.add("ml", box(0.226, 0.014, 0.028), at(0, y), PALE[1])
        for k in range(6):
            m.add("h", hewn(m.rng, 0.036, 0.0145, 0.029, 0.003, 0.0012), at(-0.094 + 0.0376 * k, y, 0.014), m.one_of(PALE))
    sack(m, at(0.096, 0.004, 0.0), 0.72)
    return m


def settler_settlement():
    """A cabin of round logs under grey boards, with a chimney of field stones. Its gable looks at the player,
    as the house of a player does, but no part of it is painted."""
    m = Model("settler_settlement", 108)
    a, b, wall_top, gable = 0.150, 0.138, 0.190, 0.330
    front = [(-a, 0), (a, 0), (a, wall_top), (0, gable), (-a, wall_top)]
    m.add("ml", moved(solid(front, 2 * b), y=-b), colour=GREYER)
    m.add("h", moved(solid([(x * 0.97, z * 0.99) for x, z in front], 2 * b * 0.97), y=-b * 0.97), colour=INK, rough=1)
    r = 0.0165
    rows = 11
    for k in range(rows):
        z = r * 0.95 + k * (gable - 0.03) / rows
        half = a if z < wall_top else a * (gable - z) / (gable - wall_top)
        if half < 0.02:
            continue
        for side in (-1, 1):  # the logs of the front pass the corner, those of the sides lie between them
            end = 0.018 if z < wall_top else -0.004
            m.add("h", limb([((-half - end, side * (b - 0.010), z), r * 0.93), ((half + end, side * (b - 0.010), z), r * 0.93)], 14), colour=m.one_of(GREYS))
            if z < wall_top - 0.01:
                m.add("h", limb([((side * (a - 0.010), -b - 0.016, z + r * 0.8), r * 0.9), ((side * (a - 0.010), b + 0.016, z + r * 0.8), r * 0.9)], 14), colour=m.one_of(GREYS))
    for sx in (-1, 1):  # the corners, where the ends of the logs cross
        for sy in (-1, 1):
            m.add("ml", box(0.034, 0.034, wall_top - 0.006), at(sx * (a - 0.004), sy * (b - 0.003)), GREY)
    door(m, 0.0, -b - 0.004, 0.074, 0.124, frame=GREYS[2], leaf="#6a645a")
    m.add("h", box(0.040, 0.014, 0.036), at(0, -b - 0.004, 0.212), INK, rough=1)
    gabled(m, 0.186, 0.160, 0.362, -0.162, 0.150, SHAKES, 6, 0.026, width=0.044)
    for side in (-1, 1):  # crossed boards over the gable: the sign of a house without a master
        m.add("hml", spar((-side * 0.180, -0.163, 0.160), (side * 0.040, -0.163 - 0.004 * side, 0.402), 0.011, 0.024), colour=GREYS[2])
    with placed(m, at(0.112, 0.070, 0.0)):
        masonry(m, 0.066, 0.066, 0.200, 0.372, ROCKS, course=0.028, long=0.036)
        m.add("h", box(0.040, 0.040, 0.003), at(0, 0, 0.371), INK, rough=1)
    m.solid(front, -b, b)
    m.solid([(-0.186, 0.134), (0.186, 0.134), (0.186, 0.164), (0, 0.366), (-0.186, 0.164)], -0.162, 0.150)
    m.solid([(0.079, 0.200), (0.145, 0.200), (0.145, 0.372), (0.079, 0.372)], 0.037, 0.103)
    return m


MODELS = {"workshop_1": potter, "workshop_2": weaver, "workshop_3": bookbinder, "workshop_4": cooper, "workshop_5": glazier, "workshop_6": smith, "mill": mill, "settler_settlement": settler_settlement}
