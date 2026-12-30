"""Playing pieces, tokens, ports and dice. Style differences come in through `look`."""
import math

from .kit import Builder, foil, hexagon, mix, ngon, offset
from .terrain import arch, sheaf, sheep, logs, bricks, boulder

# Each player also has a mark cut into the roads, so colour is never the only signal.
MARKS = {"red": "line", "blue": "bars", "white": "dots", "gold": "chevrons"}


def road(b, who, look, length=0.66, w=0.135, h=0.10):
    c, mark = look["players"][who], look["marks"][who]
    a, y, k = length / 2, w / 2, 0.035
    b.prism([(-a + k, -y), (a - k, -y), (a, -y + k), (a, y - k), (a - k, y), (-a + k, y), (-a, y - k), (-a, -y + k)], 0, h, c, "piece", inset=0.018)
    z0, z1 = h - 0.004, h + 0.006
    if MARKS[who] == "line":
        b.prism([(-a * 0.74, -0.016), (a * 0.74, -0.016), (a * 0.74, 0.016), (-a * 0.74, 0.016)], z0, z1, mark, "mark")
    elif MARKS[who] == "bars":
        for x in (-0.2, -0.07, 0.07, 0.2):
            b.at(x, 0).prism([(-0.017, -0.045), (0.017, -0.045), (0.017, 0.045), (-0.017, 0.045)], z0, z1, mark, "mark")
    elif MARKS[who] == "dots":
        for x in (-0.21, -0.07, 0.07, 0.21):
            b.at(x, 0).prism(ngon(12, 0.028), z0, z1, mark, "mark")
    else:
        for x in (-0.2, -0.07, 0.07, 0.2):
            b.at(x, 0).prism([(-0.03, -0.045), (-0.002, -0.045), (0.032, 0), (-0.002, 0.045), (-0.03, 0.045), (0.002, 0)], z0, z1, mark, "mark")


def house(b, w, length, wall, roof, c, look):
    """Walls and a steep roof with its gable towards the camera."""
    b.box(length, w, wall, look["wall_of"](c), "piece", base=0)
    b.gable(w, length, roof, c, "piece", base=wall, over=0.032, thick=0.022)
    # Ridge beam and a course of tiles, so the roof reads as a roof from above.
    a, half = length / 2 + 0.032, w / 2 + 0.032
    b.at(0, 0, wall + roof - 0.010).box(2 * a + 0.012, 0.030, 0.024, look["trim"](c), "mark")
    for side in (-1, 1):
        for t in (0.55,):
            p = b.at(0, side * half * t, wall + roof * (1 - t), rx=-side * math.atan2(roof, half))
            p.box(2 * a, 0.014, 0.011, look["course"](c), "piece", base=-0.003)


def front(b, w, h, look):
    """Door or window standing on a wall that faces the camera."""
    b.at(rx=math.pi / 2).prism(arch(w, h), -0.004, 0.008, look["dark"], "dark")


def settlement(b, who, look):
    c = look["players"][who]
    b.prism(offset(ngon(4, 0.235, math.pi / 4), 0), 0, 0.035, look["foot"](c), "piece", inset=0.012)
    h = b.at(0, 0, 0.03, math.pi / 2)
    house(h, 0.25, 0.27, 0.13, 0.17, c, look)
    b.at(0.075, 0.05, 0.20).box(0.05, 0.05, 0.13, look["wall_of"](c), "piece")
    front(b.at(0, -0.135, 0.035), 0.033, 0.055, look)


def city(b, who, look):
    """A long hall beside a tall keep: two clear masses, so it never reads as a settlement."""
    c = look["players"][who]
    b.prism([(-0.30, -0.19), (0.29, -0.19), (0.33, -0.15), (0.33, 0.15), (0.29, 0.19), (-0.30, 0.19), (-0.34, 0.15), (-0.34, -0.15)], 0, 0.04, look["foot"](c), "piece", inset=0.014)
    house(b.at(0.125, 0.0, 0.035), 0.25, 0.30, 0.13, 0.15, c, look)
    front(b.at(0.10, -0.125, 0.04), 0.030, 0.05, look)
    front(b.at(0.20, -0.125, 0.06), 0.018, 0.035, look)
    t = b.at(-0.175, 0.0, 0.035)
    t.box(0.21, 0.21, 0.36, look["wall_of"](c), "piece")
    t.at(0, 0, 0.36).box(0.262, 0.262, 0.035, look["trim"](c), "mark")
    if look.get("dome"):
        t.at(0, 0, 0.395).lathe([(0.118, 0), (0.128, 0.05), (0.095, 0.13), (0.035, 0.18), (0.012, 0.23), (0, 0.24)], c, 24, "piece")
    else:
        t.at(0, 0, 0.395, math.pi / 4).lathe([(0.178, 0), (0, 0.24)], c, 4, "piece", smooth=False)
    t.at(0, 0, 0.625).ball(0.026, look["finial"], 12, "gold")
    front(t.at(0, -0.105, 0.18), 0.030, 0.06, look)


def robber(b, look):
    seg, rnd = (28, True) if look["round"] else (9, False)
    c = look["robber"]
    b.lathe([(0.17, 0), (0.18, 0.03), (0.165, 0.06), (0.13, 0.17), (0.105, 0.33), (0.115, 0.38), (0.07, 0.44), (0, 0.45)], c, seg, "robber", rnd)
    b.at(0, 0.012, 0.49, rx=0.22).lathe([(0.075, -0.09), (0.115, -0.03), (0.115, 0.04), (0.075, 0.12), (0.025, 0.185), (0, 0.20)], mix(c, look["robber_trim"], 0.10), seg, "robber", rnd)
    b.at(0, -0.075, 0.485).ball((0.066, 0.05, 0.075), look["dark"], 14, "dark")
    for x in (-0.024, 0.024):
        b.at(x, -0.122, 0.495).ball(0.0115, look["finial"], 8, "gold")
    b.at(0, 0, 0.055).lathe([(0.170, 0), (0.178, 0.012), (0.170, 0.024)], look["finial"], seg, "gold", rnd)
    b.at(-0.03, -0.155, 0.17, rx=0.25).box(0.03, 0.02, 0.17, look["finial"], "gold")  # knife under the cloak
    b.at(-0.03, -0.128, 0.30, rx=0.25).box(0.085, 0.024, 0.02, look["finial"], "gold")


def pips(b, n, z, y, col, mat, r=0.019, gap=0.052, depth=0.006):
    k = 6 - abs(7 - n)
    for i in range(k):
        b.at((i - (k - 1) / 2) * gap, y, z).prism(ngon(10, r), -0.004, depth, col, mat)


ICONS = ("wood", "brick", "wool", "grain", "ore")


def icon3d(b, kind, look, rng):
    """Small sculpted goods, used as cargo."""
    if kind == "wood":
        logs(b.at(0, 0, 0, math.pi / 2 - 0.35, 1.15), look, rng)
    elif kind == "brick":
        bricks(b.at(0, 0, 0, 0.2, 0.95), look, rng, (3, 2, 1))
    elif kind == "wool":
        sheep(b.at(-0.02, 0, 0, 0.3), 0.36, look, rng)
    elif kind == "grain":
        for x, y in ((-0.10, 0.03), (0.10, 0.03), (0, -0.06)):
            sheaf(b.at(x, y), 0.27, look, rng)
    elif kind == "ore":
        for x, y, r in ((-0.09, 0.0, 0.10), (0.09, 0.03, 0.10), (0.0, -0.08, 0.085), (0.0, 0.03, 0.13)):
            boulder(b.at(x, y, 0.02), r, look, rng, look["ore"])


def die(b, faces, look, size=0.36):
    """faces: values on top, front (towards camera) and right."""
    s = size / 2
    b.box(size, size, size, look["die"], "piece")
    spots = {1: [(0, 0)], 2: [(-1, 1), (1, -1)], 3: [(-1, 1), (0, 0), (1, -1)], 4: [(-1, 1), (1, 1), (-1, -1), (1, -1)]}
    spots[5] = spots[4] + [(0, 0)]
    spots[6] = spots[4] + [(-1, 0), (1, 0)]
    sides = [b.at(0, 0, size), b.at(0, -s, s, rx=math.pi / 2), b.at(s, 0, s, math.pi / 2, rx=math.pi / 2)]
    for side, value in zip(sides, faces):
        for x, y in spots[value]:
            side.at(x * s * 0.52, y * s * 0.52).prism(ngon(14, size * 0.085), -0.004, 0.002, look["die_pip"], "mark")


__all__ = ["Builder", "foil", "hexagon", "road", "settlement", "city", "robber", "pips", "icon3d", "die"]
