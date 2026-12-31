"""What travels: the caravan, the wagon and its load, the rider, the raider, and the fair.

Whoever has a direction looks to +X. The raider and the fair look at the player.
"""
import math

from kit import TAU, Model, at, ball, box, chip, hewn, lathe, limb, sheet, slab, solid, spar
from paints import (CREAM, DARK, EMBER, FLAME, GOLD, GREYS, INK, IRON, LAMP, OAK, OAKS, PINE, ROCKS, STRAW, TIP)
from shapes import PLAIN, barrel, figure_limb, lantern, moved, pennant, placed, sack, striped, tent, wheel

WHITE, SHADE = "#ffffff", "#e4e4e4"
CLOTH = dict(rough=0.96, player=True)
BOARD = dict(rough=0.75, player=True)
MARK = lambda up: (lambda p: (p.x, p.z - up))


def both(m, shape, n, k, where=None, colour="#808080", fine=5, **paint):
    """shape(n, k) at three levels: n and k are (game, low), and the carved one has `fine` times more."""
    for level, a, b in (("m", n[0], k[0]), ("l", n[1], k[1]), ("h", n[0] * fine, k[0] * fine)):
        if a:
            m.add(level, shape(a, b), where, colour, **paint)


# ---- the beasts ----

def beast(m, hide, dark, long=0.075, wide=0.036, tall=0.150, neck=((0.055, 0, 0.140), (0.090, 0, 0.195), (0.102, 0, 0.215)), muzzle=(0.140, 0, 0.180), stout=1.0, low=True):
    """A horse or a mule that walks to +X, its feet on the ground and its back at `tall`."""
    body = lambda n, k: ball(long, wide, tall * 0.27, n, k)
    both(m, body, (9, 6 if low else 0), (5, 3), at(0, 0, tall * 0.76), hide, rough=0.9)
    r = 0.026 * stout
    figure_limb(m, [(neck[0], r * 1.05), (neck[1], r * 0.72), (neck[2], r * 0.62)], hide, (6, 4), "ml", 0.9)
    figure_limb(m, [(neck[2], r * 0.66), ((neck[2][0] * 0.5 + muzzle[0] * 0.5, 0, neck[2][2] * 0.55 + muzzle[2] * 0.45), r * 0.60), (muzzle, r * 0.40)], hide, (6, 4), "ml", 0.9)
    m.add("h", ball(r * 0.44, r * 0.42, r * 0.36, 16, 10), at(*muzzle), dark, rough=0.9)
    for s in (-1, 1):
        m.add("h", ball(0.0032, 0.0022, 0.0032, 10, 6), at(neck[2][0] + 0.012, s * r * 0.56, neck[2][2] - 0.004), INK, rough=0.3)
    steps = ((0.72, 0.016), (0.62, -0.014), (-0.66, 0.012), (-0.76, -0.016))
    for (x, step), s in zip(steps, (1, -1, 1, -1)):
        top, knee, foot = (x * long, s * wide * 0.55, tall * 0.66), (x * long + step * 0.4, s * wide * 0.55, tall * 0.34), (x * long + step, s * wide * 0.55, 0.004)
        for level, n in (("m", 4), ("h", 14), ("l", 3 if low else 0)):
            if n:
                m.add(level, limb([(top, 0.0135 * stout), (knee, 0.0080 * stout), (foot, 0.0085 * stout)] if level != "l" else [(top, 0.012), (foot, 0.008)], n), colour=hide, rough=0.9)
        m.add("h", lathe([(0.0105 * stout, 0), (0.0085 * stout, 0.012)], 14), at(*foot[:2], 0), dark, rough=0.8)


# ---- the wagon ----

FLOOR = 0.068  # where the load of a wagon stands


def wagon():
    """A stout cart with boards in the colour of its player. They lean far out, so that who looks from above
    sees them. The bed is open: its load stands in it."""
    m = Model("wagon", 111)
    long, a, foot, rim, low, out = 0.216, 0.108, 0.050, 0.082, 0.056, 0.134
    m.place = at(-0.024, 0, 0)
    tilt = math.degrees(math.atan2(rim - foot, out - low))
    leaning = lambda v: foot + (rim - foot) * v
    for side in (-1, 1):
        def panel(u, v, side=side, inner=0.0):
            return (-a + long * (u if side < 0 else 1 - u), side * (leaning(v) - inner), low + (out - low) * v)
        verts = [panel(0, 0), panel(1, 0), panel(1, 1), panel(0, 1)] + [panel(0, 0, inner=0.012), panel(1, 0, inner=0.012), panel(1, 1, inner=0.012), panel(0, 1, inner=0.012)]
        m.add("ml", (verts, [(0, 1, 2, 3)]), colour=WHITE, mark=MARK(0.095), **BOARD)
        rest = [(3, 2, 6, 7), (5, 4, 7, 6), (1, 5, 6, 2), (4, 0, 3, 7)]
        m.add("ml", (verts, rest), colour=WHITE, mark=PLAIN, **BOARD)
        m.add("h", (verts, [(0, 1, 2, 3), *rest]), colour="#b4b4b4", **BOARD)
        for k in range(3):  # three boards
            v = (k + 0.5) / 3
            m.add("h", hewn(m.rng, long, 0.0105, (out - low) / 3 * 1.02, 0.002, 0.0008), at(0, side * (leaning(v) - 0.0050), low + (out - low) * v, rx=-side * tilt), m.one_of((WHITE, "#f2f2f2", "#e8e8e8")), 0.03, **BOARD)
        for x in (-a + 0.010, a - 0.010):
            m.add("h", spar((x, side * (foot + 0.001), low - 0.002), (x, side * (rim + 0.002), out + 0.002), 0.012, 0.008), colour=WHITE, **BOARD)
    for end in (-1, 1):
        high = out + (0.014 if end > 0 else 0.0)
        shape = [(-foot, low), (foot, low), (rim, out), (0.034, high + 0.004), (-0.034, high + 0.004), (-rim, out)]
        where = at(end * (a - 0.006), 0, 0, rz=90) @ at(0, -0.006, 0)
        m.add("ml", solid(shape, 0.012), where, WHITE, mark=PLAIN, **BOARD)
        m.add("h", solid([(x * 0.99, z) for x, z in shape], 0.012), where, WHITE, **BOARD)
        for z in (0.082, 0.108):
            m.add("h", box(2 * foot, 0.0155, 0.002), where @ at(0, 0.006, z), "#9a9a9a", **BOARD)
    for level in "ml":
        m.add(level, box(long - 0.012, 2 * foot, FLOOR - 0.052, bottom=level == "m"), at(0, 0, 0.052), OAK)
    for k in range(6):
        m.add("h", hewn(m.rng, long - 0.012, 0.0165, 0.012, 0.0015, 0.0006), at(0, (k - 2.5) * 0.0172, FLOOR - 0.006), m.one_of(OAKS))
    for x, r in ((-0.068, 0.041), (0.070, 0.037)):
        m.add("m", spar((x, -0.066, r), (x, 0.066, r), 0.010, 0.010), colour=DARK)
        for side in (-1, 1):
            wheel(m, at(x, side * 0.070, r, rz=0 if side < 0 else 180), r, 0.014, (12, 6), 8, "#b98350")
    # The pole with its crossbar, resting on the ground.
    for level, n in (("m", 5), ("l", 3), ("h", 12)):
        m.add(level, limb([((a - 0.02, 0, 0.050), 0.0065), ((0.150, 0, 0.034), 0.005), ((0.172, 0, 0.030), 0.005)], n), colour=OAKS[2])
    m.add("hm", spar((0.166, -0.036, 0.032), (0.166, 0.036, 0.032), 0.008, 0.008), colour=DARK)
    m.place = at()
    m.solid([(-0.132, low), (0.084, low), (0.084, 0.146), (-0.132, 0.136)], -rim, rim)
    m.solid([(-0.133, 0.0), (0.083, 0.0), (0.083, 0.060), (-0.133, 0.066)], -0.076, 0.076)
    return m


def wagon_load():
    """A crate under a cloth, tied up and sealed. Two of them fit into the bed of a wagon."""
    m = Model("wagon_load", 112)
    w, d, h = 0.078, 0.080, 0.074
    m.add("ml", box(w, d, h), colour=PINE)
    m.add("h", box(w - 0.006, d - 0.006, h), colour=DARK)
    for side in range(4):
        with placed(m, at(rz=90 * side)):
            half, wide = (d / 2, w) if side % 2 == 0 else (w / 2, d)
            for k in range(3):
                m.add("h", hewn(m.rng, wide * 0.97, 0.006, h / 3 * 0.92, 0.0015, 0.0006), at(0, -half + 0.003, h * (k + 0.5) / 3), m.one_of((PINE, "#9c7044")))
            for x in (-0.42, 0.42):
                m.add("h", chip(0.010, 0.007, h * 0.98, 0.0015), at(x * wide, -half + 0.0015, h / 2), OAK)
    cover = lambda n, k: sheet(lambda u, v: ((u - 0.5) * (w + 0.008), (v - 0.5) * (d + 0.008), h + 0.004 + 0.006 * math.sin(math.pi * u) * math.sin(math.pi * v)), n, k)
    both(m, cover, (2, 1), (2, 1), None, CREAM, 12, rough=0.96)
    for side in range(4):
        with placed(m, at(rz=90 * side)):
            half, wide = (d / 2, w) if side % 2 == 0 else (w / 2, d)
            flap = lambda n, k, half=half, wide=wide: sheet(lambda u, v: ((u - 0.5) * (wide + 0.008), -half - 0.004 + 0.002 * math.sin(9 * u), h + 0.004 - (0.020 + 0.006 * math.sin(math.pi * 3 * u) ** 2) * (1 - v)), n, k)
            both(m, flap, (2, 1), (1, 1), None, CREAM, 14, rough=0.96)
    for turn in (0, 90):
        rope = [(-0.045, 0.030), (-0.045, h + 0.005), (0, h + 0.012), (0.045, h + 0.005), (0.045, 0.030)]
        m.add("h", limb([((x * 0.98, 0, z), 0.0034) for x, z in rope], 10), at(rz=turn), "#6e4527", rough=0.96)
    m.add("hm", lathe([(0.011, 0), (0.010, 0.006)], 7), at(0, 0, h + 0.010), GOLD, metal=1, rough=0.4)
    return m


# ---- the caravan of lanterns ----

def caravan():
    """A long wagon with a vaulted roof, lit by a string of lanterns, and the mule that draws it."""
    m = Model("caravan", 113)
    plum, plum2 = "#5d3563", "#734478"
    with placed(m, at(-0.105, 0, 0)):
        a, b, sill = 0.128, 0.066, 0.066
        tub = [(-a + 0.012, sill), (a - 0.012, sill), (a, 0.150), (-a, 0.150)]
        m.add("ml", moved(solid(tub, 2 * b), y=-b), colour=plum)
        m.add("h", moved(solid([(x * 0.985, z) for x, z in tub], 2 * b * 0.985), y=-b * 0.985), colour=INK)
        for side in (-1, 1):
            for k in range(8):  # upright boards, painted in turn
                x = (k - 3.5) * 0.0305
                m.add("h", hewn(m.rng, 0.0290, 0.007, 0.080, 0.002, 0.0006), at(x, side * (b - 0.001), 0.108), plum if k % 2 else plum2, rough=0.7)
            for z in (0.074, 0.146):
                m.add("h", hewn(m.rng, 2 * a + 0.006, 0.009, 0.011, 0.002, 0.0006), at(0, side * b, z), GOLD, metal=1, rough=0.4)
            for k in range(3):  # a row of painted suns
                x = (k - 1) * 0.080
                m.add("h", lathe([(0.0165, 0), (0.0165, 0.0035)], 20), at(x, side * (b + 0.0025), 0.111, rx=90 * -side), GOLD, metal=1, rough=0.4)
                m.add("h", lathe([(0.009, 0), (0.009, 0.0055)], 16), at(x, side * (b + 0.0025), 0.111, rx=90 * -side), "#c2402e")
        # The vault: striped cloth over hoops, with a hem.
        def vault(u, v, grow=0.0):
            t = math.pi * v
            r = b + 0.012 + grow
            return (-a - 0.012 + (2 * a + 0.024) * u, -r * math.cos(t), 0.150 + (0.118 + grow) * math.sin(t) ** 0.85)
        for level, nu, nv in (("m", 2, 9), ("l", 1, 5)):
            m.add(level, slab(lambda u, v: vault(u, v), nu, nv, 0.006, under=level == "m"), colour=CREAM, rough=0.96)
        striped(m, lambda u, v: vault(u, v, 0.0015 * math.cos(TAU * u * 4.5)), 9, (CREAM, "#d9912f"), 6, 40)
        m.add("h", slab(lambda u, v: vault(u, v, -0.004), 4, 30, 0.003), colour=INK, rough=1)
        for x in (-a - 0.010, a + 0.010):
            hoop = [(x, y, z) for _, y, z in (vault(0, k / 12, 0.002) for k in range(13))]
            m.add("h", limb([(p, 0.0045) for p in hoop], 10), colour=DARK)
        for end in (-1, 1):  # the cloth that closes it, a curtain at the front
            face = [(y * 0.94, z - 0.004) for _, y, z in (vault(0, k / 10) for k in range(11))]
            shape = [(-b, 0.130), (b, 0.130), *face[::-1]]
            m.add("ml", solid(shape, 0.004), at(end * (a - 0.004), 0, 0, rz=90 * end), CREAM)
            m.add("h", solid(shape, 0.004), at(end * (a - 0.004), 0, 0, rz=90 * end), "#b87a2c" if end > 0 else CREAM, rough=0.96)
        for x, r in ((-0.078, 0.056), (0.078, 0.046)):
            m.add("m", spar((x, -0.074, r), (x, 0.074, r), 0.011, 0.011), colour=DARK)
            for side in (-1, 1):
                wheel(m, at(x, side * 0.081, r, rz=0 if side < 0 else 180), r, 0.015, (12, 6), 8)
    # Poles before and behind, a rope between them, and the lanterns on it.
    back, fore = (-0.236, 0, 0.422), (0.050, 0, 0.410)
    for foot, top in (((-0.238, 0, 0.120), back), ((0.034, 0, 0.120), fore)):
        both(m, lambda n, k, f=foot, t=top: limb([(f, 0.0065), (((f[0] + t[0]) / 2, 0, (f[2] + t[2]) / 2), 0.0055), (t, 0.0045)], n), (4, 3), (0, 0), None, OAKS[2], 3)
        m.add("hm", ball(0.009, 0.009, 0.009, 5, 3), at(*top), GOLD, metal=1, rough=0.4)
    hang = lambda t: (back[0] + (fore[0] - back[0]) * t, 0, back[2] + (fore[2] - back[2]) * t - 0.030 * math.sin(math.pi * t))
    m.add("hm", limb([(hang(k / 5), 0.0028) for k in range(6)], 3), colour=INK)
    for k, t in enumerate((0.14, 0.38, 0.62, 0.86)):
        lantern(m, at(*hang(t)), 1.12, "ml", light=(LAMP, FLAME)[k % 2])
    for t in (0.26, 0.5, 0.74):
        x, _, z = hang(t)
        pennant(m, at(x, 0, z, ry=90), ("#c2402e", "#2f8f86", "#c2402e")[round(t * 4) - 1], 0.030, 0.022, "h")
    # The driver, under a straw hat.
    with placed(m, at(0.046, 0, 0.142)):
        both(m, lambda n, k: lathe([(0.028, -0.014), (0.026, 0.020), (0.014, 0.052)], n), (7, 4), (0, 0), None, "#2f6f6a", 4, rough=0.96)
        both(m, lambda n, k: ball(0.013, 0.013, 0.015, n, k), (6, 0), (4, 0), at(0.004, 0, 0.064), "#c98f66", 4)
        both(m, lambda n, k: lathe([(0.032, 0.066), (0.013, 0.074), (0.004, 0.090)], n), (8, 5), (0, 0), at(0.004, 0, 0), STRAW, 4)
        for s in (-1, 1):
            m.add("hm", limb([((0.006, s * 0.020, 0.040), 0.0075), ((0.034, s * 0.012, 0.022), 0.006)], 4), colour="#2f6f6a", rough=0.96)
    # The mule, its saddle cloth and shafts.
    with placed(m, at(0.150, 0, 0)):
        beast(m, "#7a5c46", "#3a2a22", 0.062, 0.033, 0.142, ((0.044, 0, 0.128), (0.068, 0, 0.168), (0.074, 0, 0.186)), (0.093, 0, 0.158), 0.92)
        for s in (-1, 1):
            m.add("hml", limb([((0.066, s * 0.009, 0.192), 0.0062), ((0.060, s * 0.017, 0.226), 0.0018)], 3), colour="#7a5c46", rough=0.9)
            m.add("hm", spar((-0.120, s * 0.040, 0.090), (0.040, s * 0.038, 0.096), 0.007, 0.007), colour=DARK)
        def cloth(u, v, grow=0.0):
            t = math.pi * (0.10 + 0.80 * v)
            return (-0.034 + 0.058 * u, -(0.036 + grow) * math.cos(t) * 1.04, 0.108 + (0.042 + grow) * math.sin(t))
        both(m, lambda n, k: sheet(cloth, n, k), (1, 1), (6, 3), None, "#c2402e", 8, rough=0.96)
        m.add("h", sheet(lambda u, v: cloth(0.1 + 0.8 * u, v, 0.0012), 6, 30), colour="#d9912f", rough=0.96)
        m.add("h", sheet(lambda u, v: cloth(0.25 + 0.5 * u, v, 0.0024), 6, 30), colour="#5d3563", rough=0.96)
        m.add("hm", limb([((-0.060, 0, 0.122), 0.005), ((-0.070, 0, 0.070), 0.007)], 4), colour="#3a2a22", rough=0.95)
    return m


# ---- the rider ----

def rider():
    """A scout in a long cloak. Horse cloth, cloak and flag have the colour of the player."""
    m = Model("rider", 114)
    m.place = at(-0.006, 0, 0)
    beast(m, "#5a3d2a", "#231812", 0.082, 0.034, 0.176, ((0.056, 0, 0.158), (0.088, 0, 0.228), (0.098, 0, 0.262)), (0.134, 0, 0.222), 1.0, low=False)

    def cloth(u, v):
        """The horse cloth: from the hem up to the back, round about the beast."""
        a = TAU * u - math.pi / 2
        fold = 0.0035 * (1 - v) * math.sin(TAU * u * 11)
        grow = 1 - 0.16 * v
        flat = lambda c, k: math.copysign(abs(c) ** k, c)
        return (0.104 * grow * flat(math.cos(a), 0.75) + fold * math.cos(a) - 0.002, (0.048 * grow - 0.004 * v) * flat(math.sin(a), 0.62) + fold * math.sin(a), 0.066 + 0.118 * v + 0.016 * (1 - v) * abs(math.cos(a)) ** 3)
    # On the flanks the marks lie in the middle, on the round ends there is only the colour.
    flank = lambda p: (p.x, p.z - 0.122) if abs(p.x) < 0.08 else (0.075, p.z - 0.122)
    for level, n, k in (("m", 16, 2), ("l", 8, 1)):
        m.add(level, sheet(cloth, n, k, closed=True), colour=WHITE, mark=flank, **CLOTH)
    m.add("h", sheet(cloth, 200, 24, closed=True), colour=WHITE, **CLOTH)
    m.add("h", sheet(lambda u, v: tuple(c * (1.012 if i < 2 else 1) for i, c in enumerate(cloth(u, 0.02 + 0.09 * v))), 200, 2, closed=True), colour="#c9c9c9", **CLOTH)
    back = lambda n: lathe([(1, 0), (0.55, 0.012), (0, 0.016)], n, squash=1.0)
    for level, n in (("m", 12), ("l", 6), ("h", 60)):
        verts, faces = back(n)
        m.add(level, ([(x * 0.088, y * 0.037, z) for x, y, z in verts], faces), at(-0.002, 0, 0.183), WHITE, mark=PLAIN, **CLOTH)
    # Neck and brow under the same cloth.
    both(m, lambda n, k: limb([((0.052, 0, 0.176), 0.034), ((0.080, 0, 0.226), 0.0245), ((0.093, 0, 0.258), 0.0205), ((0.098, 0, 0.276), 0.012)], n), (7, 5), (0, 0), None, WHITE, 5, mark=PLAIN, **CLOTH)
    for s in (-1, 1):
        m.add("hm", limb([((0.094, s * 0.009, 0.270), 0.0062), ((0.092, s * 0.013, 0.294), 0.0016)], 3), colour="#5a3d2a", rough=0.9)
    m.add("l", limb([((0.098, 0, 0.260), 0.018), ((0.136, 0, 0.221), 0.010)], 4), colour="#5a3d2a", rough=0.9)
    for s in (-1, 1):
        for x in (-0.055, 0.052):
            m.add("l", box(0.018, 0.016, 0.085), at(x, s * 0.018), "#5a3d2a")
    m.add("hm", limb([((-0.098, 0, 0.165), 0.007), ((-0.120, 0, 0.130), 0.010), ((-0.122, 0, 0.075), 0.003)], 5), colour="#231812", rough=0.95)
    # The rider: a cloak that falls over the back of the horse, a hood thrown back, an iron cap.
    def cloak(u, v):
        a = TAU * u - math.pi / 2
        z = 0.186 + 0.128 * v
        r = 0.030 + 0.030 * (1 - v) ** 1.3
        fold = 1 + 0.07 * (1 - v) * math.sin(TAU * u * 9)
        return (r * fold * math.cos(a) * 1.12 - 0.020 * (1 - v) - 0.014, r * fold * math.sin(a) * 0.86, z)
    for level, n, k in (("m", 9, 2), ("l", 5, 1)):
        m.add(level, sheet(cloak, n, k, closed=True), colour=WHITE, mark=PLAIN, **CLOTH)
    m.add("h", sheet(cloak, 140, 30, closed=True), colour=WHITE, **CLOTH)
    both(m, lambda n, k: lathe([(0.032, 0), (0.026, 0.014), (0.010, 0.018)], n), (8, 5), (0, 0), at(-0.014, 0, 0.312), SHADE, 5, mark=PLAIN, **CLOTH)
    m.add("m", ball(0.0165, 0.0165, 0.019, 7, 4), at(-0.012, 0, 0.342), "#c08a62")
    m.add("h", ball(0.0165, 0.0165, 0.019, 30, 18), at(-0.012, 0, 0.342), "#c08a62")
    both(m, lambda n, k: lathe([(0.024, 0), (0.020, 0.004), (0.0185, 0.014), (0.010, 0.026), (0, 0.030)], n), (8, 5), (0, 0), at(-0.012, 0, 0.345), IRON, 5, metal=0.7, rough=0.4)
    # What is not of the player parts the colour into horse and rider: a pelt at the neck, a pale hem, a saddle.
    both(m, lambda n, k: lathe([(0.036, 0), (0.033, 0.013), (0.017, 0.021)], n), (9, 5), (0, 0), at(-0.014, 0, 0.300), CREAM, 5, rough=1)
    m.add("h", sheet(lambda u, v: ((0.038 + 0.003 * math.sin(TAU * u * 15)) * math.cos(TAU * u) - 0.014, (0.038 + 0.003 * math.sin(TAU * u * 15)) * math.sin(TAU * u), 0.299 + 0.014 * v), 120, 4, closed=True), colour=CREAM, rough=1)
    hem = lambda u, v: tuple(c * (1.025 if i < 2 else 1) for i, c in enumerate(cloth(u, 0.15 * v)))
    for level, n in (("m", 16), ("l", 8), ("h", 200)):
        m.add(level, sheet(hem, n, 1, closed=True), colour=CREAM, rough=0.96)
    m.add("hm", moved(solid([(-0.066, 0.190), (-0.048, 0.190), (-0.046, 0.222), (-0.060, 0.226)], 0.060), y=-0.030), at(-0.006, 0, 0), "#6e4527")
    m.add("hm", limb([((0.030, 0, 0.190), 0.010), ((0.034, 0, 0.218), 0.008)], 5), colour="#6e4527")
    for s in (-1, 1):  # reins
        m.add("hm", limb([((0.126, s * 0.013, 0.232), 0.0028), ((0.088, s * 0.026, 0.236), 0.0028), ((0.054, s * 0.012, 0.254), 0.0028)], 3), colour="#6e4527")
    # One hand on the reins, one with the flag, which flies behind his head.
    m.add("hm", limb([((0.002, -0.026, 0.292), 0.010), ((0.034, -0.026, 0.262), 0.0085), ((0.056, -0.010, 0.258), 0.0065)], 5), colour=SHADE, mark=PLAIN, **CLOTH)
    m.add("hm", limb([((-0.012, 0.026, 0.296), 0.010), ((0.010, 0.044, 0.284), 0.0085), ((0.024, 0.046, 0.292), 0.0065)], 5), colour=SHADE, mark=PLAIN, **CLOTH)
    both(m, lambda n, k: limb([((0.030, 0.046, 0.200), 0.0042), ((0.022, 0.046, 0.419), 0.0036)], n), (4, 3), (0, 0), None, PINE, 4)
    flag = [(0, -0.062), (0, 0), (-0.098, -0.008), (-0.072, -0.033), (-0.102, -0.056)]  # counter-clockwise from the front
    m.add("hml", moved(solid(flag, 0.005), y=-0.0025), at(0.021, 0.046, 0.416), WHITE, mark=PLAIN, **CLOTH)
    m.place = at()
    m.solid([(-0.112, 0.0), (0.100, 0.0), (0.104, 0.180), (0.070, 0.200), (-0.085, 0.200), (-0.112, 0.170)], -0.050, 0.050)
    m.solid([(0.040, 0.150), (0.118, 0.200), (0.134, 0.225), (0.104, 0.282), (0.082, 0.282), (0.046, 0.236)], -0.028, 0.028)
    m.solid([(-0.078, 0.186), (0.026, 0.186), (0.010, 0.330), (-0.004, 0.374), (-0.034, 0.374), (-0.048, 0.330)], -0.042, 0.042)
    m.solid([(-0.087, 0.356), (0.015, 0.352), (0.015, 0.418), (-0.083, 0.410)], 0.042, 0.050)
    return m


# ---- the raider ----

def raider():
    """Short and broad, his torch held high. The robber is tall, dark and bent: nobody takes one for the other.
    Charcoal with a white pelt and a red shield, so that he shows on wheat, grass, clay and rock alike."""
    m = Model("coast_raider", 115)
    m.place = at(0.006, 0.004, 0)
    coal, bone, skin, beard, red = "#2f2d38", "#f3ead6", "#cf9468", "#c0561f", "#d8391c"
    for s in (-1, 1):
        m.add("m", box(0.028, 0.034, 0.046, 0.9), at(s * 0.025, -0.006), "#6a4a34")
        m.add("h", limb([((s * 0.025, -0.002, 0.004), 0.0155), ((s * 0.025, 0, 0.052), 0.0145)], 16), colour="#6a4a34", rough=0.96)
        m.add("h", ball(0.015, 0.024, 0.012, 16, 8), at(s * 0.025, -0.012, 0.009), "#3d2a1f")
    m.add("l", box(0.074, 0.036, 0.040), at(0, -0.006), "#6a4a34")
    def tunic(u, v):
        a = TAU * u - math.pi / 2
        r = 0.060 - 0.016 * v + 0.003 * (1 - v) * math.sin(TAU * u * 8)
        return (r * math.cos(a), r * 0.78 * math.sin(a), 0.034 + 0.132 * v)
    for level, n in (("m", 10), ("l", 6)):
        m.add(level, sheet(tunic, n, 1, closed=True), colour=coal, rough=0.96)
    m.add("h", sheet(tunic, 120, 30, closed=True), colour=coal, rough=0.96)
    for v0, v1, colour, out in ((0.0, 0.13, bone, 1.015), (0.20, 0.26, bone, 1.01), (0.44, 0.56, "#6a4527", 1.03)):  # hem, stripe, belt
        m.add("h", sheet(lambda u, v, a=v0, b=v1, k=out: tuple(c * (k if i < 2 else 1) for i, c in enumerate(tunic(u, a + (b - a) * v))), 120, 3, closed=True), colour=colour, rough=0.96)
    m.add("h", ball(0.012, 0.005, 0.010, 14, 8), at(0, -0.043, 0.100), GOLD, metal=1, rough=0.4)
    # A white pelt over the shoulders, short, so that nobody takes him for a sheep.
    def pelt(u, v, wild=0.0):
        a = TAU * u - math.pi / 2
        tuft = wild * (0.5 + 0.5 * math.sin(TAU * u * 15)) * (1 - v)
        r = 0.064 - 0.035 * v**1.5 + 0.004 * tuft
        return (r * math.cos(a), r * 0.82 * math.sin(a), 0.152 + 0.038 * v - 0.012 * tuft)
    for level, n, k in (("m", 10, 2), ("l", 6, 1)):
        m.add(level, sheet(pelt, n, k, closed=True), colour=bone, rough=0.96)
    m.add("h", sheet(lambda u, v: pelt(u, v, 1.0), 170, 10, closed=True), colour=bone, rough=1)
    head = at(0, -0.008, 0.212)
    m.add("m", ball(0.030, 0.029, 0.031, 8, 5), head, skin)
    m.add("l", ball(0.032, 0.030, 0.034, 5, 3), head, beard)
    m.add("h", ball(0.029, 0.028, 0.031, 40, 24), head, skin)
    # His beard is the most of his face.
    m.add("hm", ([(-0.028, -0.016, 0.214), (0, -0.041, 0.208), (0.028, -0.016, 0.214), (0.016, -0.037, 0.172), (-0.016, -0.037, 0.172), (0, -0.036, 0.152)], [(0, 4, 1), (1, 4, 3), (1, 3, 2), (4, 5, 3)]), colour=beard, rough=1)
    m.add("h", ball(0.006, 0.007, 0.006, 10, 6), at(0, -0.037, 0.217), skin)
    for s in (-1, 1):
        m.add("h", ball(0.0040, 0.0025, 0.0040, 10, 6), at(s * 0.011, -0.0340, 0.221), INK, rough=0.3)
    cap = [(0.035, 0), (0.033, 0.014), (0.020, 0.032), (0, 0.042)]
    both(m, lambda n, k: lathe(cap, n), (9, 5), (0, 0), at(0, -0.006, 0.224), "#c08a3e", 5, metal=0.6, rough=0.45)  # bronze: the robber has none
    m.add("h", lathe([(0.0355, -0.002), (0.0375, 0.003), (0.0355, 0.008)], 40, cap=False), at(0, -0.006, 0.224), IRON, metal=0.7, rough=0.4)
    for turn in (0, 90):
        m.add("h", limb([((0.0345 * math.cos(math.pi * k / 10), 0, 0.0015 + 0.0415 * math.sin(math.pi * k / 10)), 0.003) for k in range(11)], 8), at(0, -0.006, 0.224, rz=turn), IRON, metal=0.7, rough=0.4)
    m.add("h", box(0.008, 0.010, 0.020), at(0, -0.037, 0.207), IRON, metal=0.7, rough=0.45)
    # The torch in his right hand, on the left of the picture, higher than his head.
    arm = [((-0.046, 0.000, 0.168), 0.0175), ((-0.071, -0.008, 0.170), 0.0145), ((-0.070, -0.018, 0.208), 0.0120)]
    for level, n, points in (("m", 6, arm), ("l", 3, [arm[0], arm[2]]), ("h", 20, arm)):
        m.add(level, limb(points, n), colour=coal, rough=0.96)
    m.add("h", ball(0.0125, 0.0125, 0.0125, 14, 8), at(-0.070, -0.019, 0.216), skin)
    for level, n in (("m", 4), ("l", 3), ("h", 12)):
        m.add(level, limb([((-0.069, -0.017, 0.178), 0.0060), ((-0.072, -0.022, 0.262), 0.0085)], n), colour=OAK)
    m.add("hm", lathe([(0.010, 0), (0.0175, 0.012), (0.0165, 0.020)], 7), at(-0.072, -0.022, 0.246), IRON, metal=0.6)
    fire = [(0.013, 0), (0.0255, 0.020), (0.0180, 0.046), (0, 0.078)]
    for level, n, shape in (("m", 7, fire), ("l", 4, [fire[1], fire[3]])):
        m.add(level, lathe(shape, n), at(-0.072, -0.022, 0.260 if level == "m" else 0.256), FLAME)
    def flame(u, v):
        a = TAU * u
        r = 0.0255 * math.sin(math.pi * min(1, 0.20 + v * 0.80)) ** 1.1 * (1 + 0.14 * math.sin(3 * a + 5 * v))
        return (-0.072 + r * math.cos(a) + 0.002 * v, -0.022 + r * math.sin(a), 0.260 + 0.078 * v)
    m.add("h", sheet(lambda u, v: flame(u, v * 0.58), 40, 14, closed=True), colour=FLAME)
    m.add("h", sheet(lambda u, v: flame(u, 0.58 + v * 0.42), 40, 12, closed=True), colour=TIP)
    # The round shield on the other arm, turned up to who looks from above.
    shield, R = at(0.042, -0.046, 0.098, rx=58, rz=20), 0.046
    for level, n in (("m", 12), ("l", 6)):
        m.add(level, lathe([(R, 0), (R, 0.006), (0, 0.014)], n), shield, red)
    for k in range(4):
        wedge = lambda u, v, k=k: (R * (1 - v) * math.cos(TAU * (k + u) / 4 + 0.3), R * (1 - v) * math.sin(TAU * (k + u) / 4 + 0.3), 0.006 + 0.008 * v)
        m.add("h", sheet(wedge, 10, 6), shield, bone if k % 2 else red, rough=0.7)
    m.add("h", lathe([(R + 0.001, -0.001), (R + 0.001, 0.008), (R - 0.004, 0.0088)], 40, cap=False), shield, IRON, metal=0.6, rough=0.5)
    m.add("h", ball(0.012, 0.012, 0.008, 18, 10), shield @ at(0, 0, 0.012), IRON, metal=0.6, rough=0.4)
    other = limb([((0.048, 0.002, 0.164), 0.0165), ((0.060, -0.022, 0.118), 0.0135)], 5)
    m.add("hm", other, colour=coal, rough=0.96)
    return m


# ---- the beacon ----

def beacon():
    """A fire basket on a pole, with the banner of who lit it. Its light is seen from everywhere."""
    m = Model("beacon", 117)
    # Three stays and a ring of stones hold the pole.
    for k in range(3):
        a = TAU * k / 3 + math.pi / 6
        m.add("hm", spar((0.078 * math.cos(a), 0.078 * math.sin(a), 0.004), (0.006 * math.cos(a), 0.006 * math.sin(a), 0.125), 0.011, 0.011), colour=OAKS[2])
    for k in range(7):
        a = TAU * k / 7 + 0.2
        size = m.rng.uniform(0.026, 0.034)
        where = at(0.068 * math.cos(a), 0.068 * math.sin(a), 0, rz=math.degrees(a) + 90)
        m.add("m", box(size * 1.2, size * 0.85, size * 0.75, 0.62), where, ROCKS[0])
        m.add("h", hewn(m.rng, size * 1.15, size * 0.82, size * 0.76, size * 0.2, size * 0.05), where @ at(0, 0, size * 0.36), m.one_of(ROCKS))
    m.add("l", lathe([(0.080, 0), (0.050, 0.022)], 6), colour=ROCKS[0])
    both(m, lambda n, k: limb([((0, 0, 0), 0.0105), ((0, 0, 0.245), 0.0085)], n), (6, 4), (0, 0), None, OAK, 3)
    # The basket: bars of iron, the glow between them, and the painted rim.
    cup = [(0.014, 0.244), (0.036, 0.268), (0.049, 0.304)]
    both(m, lambda n, k: lathe(cup, n), (10, 5), (0, 0), None, IRON, 4, metal=0.7, rough=0.5)
    m.add("h", lathe([(r + 0.0015, z) for r, z in cup], 40, cap=False), colour=EMBER)
    for k in range(10):
        a = TAU * k / 10
        m.add("h", limb([((r * 1.05 * math.cos(a), r * 1.05 * math.sin(a), z), 0.0050) for r, z in cup], 8), colour=IRON, metal=0.7, rough=0.5)
    m.add("h", lathe([(0.041, 0.266), (0.044, 0.270), (0.043, 0.276)], 40, cap=False), colour=IRON, metal=0.7, rough=0.5)
    ring = [(0.049, 0.298), (0.058, 0.303), (0.058, 0.318), (0.046, 0.321), (0.043, 0.308)]
    both(m, lambda n, k: lathe(ring, n, cap=False), (10, 6), (0, 0), None, WHITE, 5, mark=PLAIN, **BOARD)
    # Coals and flames.
    both(m, lambda n, k: lathe([(0.046, 0.308), (0.026, 0.322), (0, 0.327)], n), (8, 5), (0, 0), None, EMBER, 4)
    for _ in range(26):
        a, r = m.rng.uniform(0, TAU), 0.040 * math.sqrt(m.rng.random())
        size = m.rng.uniform(0.006, 0.010)
        m.add("h", ball(size, size * 0.8, size * 0.7, 9, 6), at(r * math.cos(a), r * math.sin(a), 0.326 - 0.30 * r), EMBER if m.rng.random() < 0.6 else INK)
    for x, y, r, high, turn in ((0.0, 0.004, 0.029, 0.100, 0.0), (-0.021, -0.012, 0.018, 0.062, 1.0), (0.022, -0.010, 0.019, 0.070, 2.2)):
        tongue = lambda u, v, x=x, y=y, r=r, high=high, turn=turn: (
            x + r * math.sin(math.pi * min(1.0, 0.20 + 0.80 * v)) ** 1.1 * (1 + 0.12 * math.sin(3 * TAU * u + 4 * v)) * math.cos(TAU * u) + 0.10 * high * v * math.sin(3 * v + turn),
            y + r * math.sin(math.pi * min(1.0, 0.20 + 0.80 * v)) ** 1.1 * math.sin(TAU * u), 0.318 + high * v)
        m.add("m", sheet(tongue, 6 if r > 0.02 else 4, 3 if r > 0.02 else 2, closed=True), colour=FLAME)
        if r > 0.02:
            m.add("l", sheet(tongue, 4, 2, closed=True), colour=FLAME)
        m.add("h", sheet(lambda u, v, t=tongue: t(u, 0.5 * v), 40, 12, closed=True), colour=FLAME)
        m.add("h", sheet(lambda u, v, t=tongue: t(u, 0.5 + 0.5 * v), 40, 12, closed=True), colour=TIP)
    # The banner hangs before the pole from a short yard.
    x0, x1, top, foot = -0.041, 0.041, 0.216, 0.100
    m.add("hm", limb([((x0 - 0.008, -0.018, top + 0.002), 0.0046), ((x1 + 0.008, -0.018, top + 0.002), 0.0046)], 4), colour=DARK)
    shape = [(0, foot), (x1, 0.150), (x1, top), (x0, top), (x0, 0.150)]
    m.add("ml", moved(solid(shape, 0.006), y=-0.024), colour=WHITE, mark=lambda p: (p.x, p.z - 0.172), **CLOTH)
    wave = lambda u, v: (x0 + (x1 - x0) * u, -0.0245 - 0.0018 * math.sin(TAU * u * 1.5), foot + 0.050 * abs(2 * u - 1) + (top - foot - 0.050 * abs(2 * u - 1)) * v)
    m.add("h", sheet(wave, 40, 16), colour=WHITE, **CLOTH)
    m.add("h", moved(solid(shape, 0.005), y=-0.0235), colour="#d0d0d0", **CLOTH)
    m.solid([(-0.018, 0.262), (0.018, 0.262), (0.052, 0.306), (0.052, 0.320), (-0.052, 0.320), (-0.052, 0.306)], -0.036, 0.036)
    m.solid(shape, -0.024, -0.018)
    return m


# ---- the fair ----

def stall(m, x, y, turn, colours, goods):
    """A counter under a striped awning."""
    with placed(m, at(x, y, 0, rz=turn)):
        for sx in (-0.080, 0.080):
            m.add("hm", box(0.010, 0.010, 0.150), at(sx, -0.050), OAK)
            m.add("hm", box(0.010, 0.010, 0.195), at(sx, 0.045), OAK)
        roof = lambda u, v: (-0.098 + 0.196 * u, -0.078 + 0.140 * v, 0.146 + 0.058 * v - 0.008 * math.sin(math.pi * v))
        for level, k in (("m", 2), ("l", 1)):
            m.add(level, slab(roof, 1, k, 0.010, under=level == "m"), colour=colours[0])
        striped(m, roof, 7, colours, 3, 10)
        m.add("h", slab(lambda u, v: tuple(c - (0.002 if i == 2 else 0) for i, c in enumerate(roof(u, v))), 2, 6, 0.007), colour=colours[0], rough=0.96)
        for k in range(7):  # the scalloped hem
            m.add("h", sheet(lambda u, v, k=k: (-0.098 + 0.028 * (k + u), -0.0790, 0.146 - 0.014 * (1 - v) * math.sin(math.pi * u) ** 0.5), 8, 2), colour=colours[(k + 1) % len(colours)], rough=0.96)
        m.add("m", moved(solid([(-0.098, 0.134), (0.098, 0.134), (0.098, 0.147), (-0.098, 0.147)], 0.002), y=-0.079), colour=colours[0])
        m.add("hml", box(0.165, 0.050, 0.058), at(0, -0.018), OAKS[1])
        for k, colour in enumerate(goods):
            m.add("hm", ball(0.0135, 0.0125, 0.0115, 5, 3), at((k - (len(goods) - 1) / 2) * 0.030, -0.022, 0.066), colour)


def bunting(m, a, b, sag, colours, count):
    """Small flags on a rope."""
    point = lambda t: tuple(a[i] + (b[i] - a[i]) * t - (sag * math.sin(math.pi * t) if i == 2 else 0) for i in range(3))
    m.add("hm", limb([(point(k / 5), 0.0026) for k in range(6)], 3), colour=INK)
    for k in range(count):
        x, y, z = point((k + 0.5) / count)
        m.add("hm", moved(solid([(-0.013, 0), (0, -0.034), (0.013, 0)], 0.004), y=-0.002), at(x, y, z), colours[k % len(colours)], rough=0.96)


def fair():
    """Tents on the five free places of a tile, the low ones in front. The middle, the corners, the sides and
    the place of the robber stay empty. Its cloth is bright, so it shows between trees and rocks."""
    m = Model("fair", 116)
    teal, saffron, plum, coral = "#25877f", "#e3a22e", "#7b4486", "#cf5236"
    tent(m, at(0.268, -0.505, 0), 0.136, 0.140, 0.335, (12, 7), (CREAM, coral), 12, flag=saffron)
    tent(m, at(-0.268, -0.505, 0), 0.130, 0.135, 0.315, (12, 7), (CREAM, teal), 12, flag=coral)
    tent(m, at(0.555, -0.020, 0), 0.098, 0.150, 0.330, (10, 6), (saffron, plum), 10, flag=teal, door_at=-120)
    tent(m, at(0.300, 0.505, 0), 0.094, 0.230, 0.440, (10, 6), (CREAM, plum), 10, flag=saffron)
    tent(m, at(-0.300, 0.505, 0), 0.094, 0.215, 0.420, (10, 6), (CREAM, saffron), 10, flag=coral)
    stall(m, 0.0, -0.585, 0, (saffron, CREAM), ("#c2402e", "#d9a441", "#6f9a3e", "#c2402e", "#8a4fb0"))
    bunting(m, (-0.250, -0.575, 0.262), (0.0, -0.560, 0.212), 0.018, (coral, saffron, plum), 6)
    bunting(m, (0.0, -0.560, 0.212), (0.250, -0.575, 0.282), 0.018, (teal, coral, saffron), 6)
    for x, y, r, h in ((0.150, -0.655, 0.022, 0.050), (0.560, -0.180, 0.024, 0.054)):
        barrel(m, at(x, y, 0), r, h, (7, 4))
    for x, y, s in ((-0.150, -0.655, 0.95), (-0.076, -0.660, 0.8), (0.520, 0.135, 1.0), (0.408, -0.470, 0.8)):
        sack(m, at(x, y, 0), s)
    # Lamps for the night, one on each side of the counter and one at the tent on the right.
    for x, y in ((0.112, -0.640), (-0.112, -0.640), (0.445, -0.130)):
        m.add("hm", limb([((x, y, 0), 0.0060), ((x, y, 0.180), 0.005), ((x, y - 0.030, 0.196), 0.004)], 4), colour=DARK)
        lantern(m, at(x, y - 0.030, 0.196), 1.0, "m", (7, 4))
    return m


MODELS = {"wagon": wagon, "wagon_load": wagon_load, "caravan": caravan, "rider": rider, "coast_raider": raider, "beacon": beacon, "fair": fair}
