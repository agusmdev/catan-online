"""What lies where a road lies: the bridge, the paving, and the road of the free settlers."""
import math

from kit import Model, at, ball, box, chip, frame_at, hewn, limb, sheet, solid, stones
from paints import GREY, GREYER, GREYS, KERB
from shapes import PLAIN, moved

A, B = 0.415, 0.075  # half of a road, along and across
PAINTED = 0.75
WHITES = ("#ffffff", "#ededed", "#e2e2e2", "#f7f7f7", "#d9d9d9")
WALLS, JOINT = ("#e6e6e6", "#ececec", "#dedede", "#f0f0f0", "#dadada"), "#9a9a9a"


def crown(x):
    """Height of the way over the bridge: a road at its ends, higher in the middle."""
    return 0.086 + 0.034 * math.cos(math.pi * x / (2 * A)) ** 1.3 if abs(x) < A else 0.086


def bridge():
    """Three arches of dressed stone with a parapet on both sides. The marks lie on the way, as on a road."""
    m = Model("bridge", 91)
    arches = ((-0.262, 0.078, 0.050), (0.0, 0.098, 0.076), (0.262, 0.078, 0.050))

    def outline(n, k):
        """Counter-clockwise from the front: feet and arches from left to right, then the way back."""
        out = [(-A, 0)]
        for x, r, high in arches if k else ():
            out += [(x - r * math.cos(math.pi * i / k), max(0, high * math.sin(math.pi * i / k))) for i in range(k + 1)]
        out.append((A, 0))
        return out + [(A - 2 * A * i / n, crown(A - 2 * A * i / n) - 0.001) for i in range(n + 1)]
    stone = dict(rough=0.9, player=True, mark=PLAIN)
    for level, n, k in (("m", 8, 6), ("l", 4, 0)):
        m.add(level, moved(solid(outline(n, k), 2 * B), y=-B), colour=WALLS[0], **stone)
    m.add("h", moved(solid([(x * 0.996, z) for x, z in outline(40, 24)], 2 * B - 0.006), y=-B + 0.003), colour=JOINT, **stone)
    way = lambda u, v: (-A + 2 * A * u, -B + 2 * B * v, crown(-A + 2 * A * u))
    for level, n in (("m", 8), ("l", 4)):
        m.add(level, sheet(way, n, 1), colour="#ffffff", rough=0.9, player=True, mark=lambda p: (p.x, p.y))
    stones(m, way, 0.042, 0.060, WHITES, 0.004, player=True)

    def hole(x, z, more=0.0):
        return any(abs(x - c) < r + more and z < (high + more) * math.sqrt(max(0.0, 1 - ((x - c) / (r + more)) ** 2)) for c, r, high in arches)
    for side in (-1, 1):
        for row in range(4):  # the wall between the arches
            x = -A + m.rng.uniform(0, 0.02)
            while x < A - 0.02:
                long = min(m.rng.uniform(0.036, 0.062), A - x)
                mid, z = x + long / 2, 0.013 + 0.026 * row
                if z < crown(mid) - 0.014 and not hole(mid, z - 0.004, 0.014):
                    m.add("h", hewn(m.rng, long * 0.93, 0.008, 0.024, 0.0026, 0.001), at(mid, side * (B - 0.002), z), m.one_of(WALLS), 0.05, 0.9, player=True)
                x += long
        for c, r, high in arches:  # the wedge stones around each arch
            count = 9
            for i in range(count):
                a = math.pi * (i + 0.5) / count
                px, pz = c - (r + 0.007) * math.cos(a), (high + 0.007) * math.sin(a)
                m.add("h", hewn(m.rng, math.pi * (r + high) / 2 / count * 0.95, 0.011, 0.018, 0.0025, 0.0008), at(px, side * (B - 0.0015), pz, ry=math.degrees(a) - 90), "#ffffff", 0.03, 0.9, player=True)
        # The parapet: one long coping on the game mesh, single stones on the carved one.
        rail = 0.013
        for level, n in (("m", 8), ("l", 4)):
            y0, y1 = sorted((side * (B - 0.001), side * (B - 0.020)))
            xs = [-A + 2 * A * i / n for i in range(n + 1)]
            verts = [(x, y, crown(x) + dz) for x in xs for y, dz in ((y0, -0.004), (y0, rail), (y1, rail), (y1, -0.004))]
            faces = [(4 * i + j, 4 * i + j + 4, 4 * i + j + 5, 4 * i + j + 1) for i in range(n) for j in range(3)]
            m.add(level, (verts, faces + [(0, 1, 2, 3), (4 * n + 3, 4 * n + 2, 4 * n + 1, 4 * n)]), colour="#ffffff", **stone)
        for i in range(15):
            x = -A + 2 * A * (i + 0.5) / 15
            tilt = -math.degrees(math.atan2(crown(x + 0.01) - crown(x - 0.01), 0.02))
            m.add("h", hewn(m.rng, 0.0525, 0.021, 0.018, 0.003, 0.0012), at(x, side * (B - 0.0105), crown(x) + rail - 0.0085, ry=tilt), m.one_of(WHITES), 0.03, 0.9, player=True)
    m.solid([(-A, 0), (A, 0)] + [(A - 2 * A * i / 6, crown(A - 2 * A * i / 6) + 0.012) for i in range(7)], -B, B)
    return m


def paving():
    """Sandy kerb stones along both sides of a road, and a flag at each end. Its middle stays free: there lie the marks."""
    m = Model("paving", 92)
    top, half, slope = 0.088, 0.415, 0.012
    y0, y1 = 0.0425, 0.0640
    for side in (-1, 1):
        cuts = [-half + slope]
        while cuts[-1] < half - slope - 0.07:
            cuts.append(min(half - slope, cuts[-1] + m.rng.uniform(0.112, 0.150)))
        cuts[-1] = half - slope
        for a, b in zip(cuts, cuts[1:]):
            rise = m.rng.uniform(0.008, 0.012)
            inner = y0 + m.rng.uniform(-0.003, 0.003)
            size, mid = b - a, (a + b) / 2
            where = at(mid, side * (inner + y1) / 2, top - 0.003)
            m.add("m", box(size * 0.97, y1 - inner, rise + 0.003, 0.96), where, KERB[0])
            m.add("h", hewn(m.rng, size * 0.94, y1 - inner - 0.001, rise + 0.004, 0.004, 0.0012), where @ at(0, 0, rise / 2 + 0.001), m.one_of(KERB), 0.05)
        m.add("l", box(2 * (half - slope), y1 - y0, 0.012, 0.98), at(0, side * (y0 + y1) / 2, top - 0.003), KERB[0])
        for level, long in (("m", 0.050), ("l", 0.050), ("h", 0.049)):  # beyond the last mark
            shape = box(long, 2 * y0 - 0.006, 0.012, 0.96) if level != "h" else hewn(m.rng, long, 2 * y0 - 0.008, 0.013, 0.004, 0.0012)
            m.add(level, shape, at(side * 0.377, 0, top - (0.003 if level != "h" else -0.0025)), KERB[1])
    return m


def settler_road():
    """Split trunks side by side over two rails: nobody has painted them."""
    m = Model("settler_road", 93)
    count = 13
    step = 2 * A / count
    m.add("l", box(2 * A, 2 * B, 0.084, 0.98), colour=GREY)
    for side in (-1, 1):
        m.add("m", box(2 * A - 0.02, 0.022, 0.052), at(0, side * 0.048), GREYER)
        m.add("h", limb([((-A + 0.004, side * 0.048, 0.030), 0.024), ((A - 0.004, side * 0.048, 0.030), 0.023)], 20), colour=GREYER)
    for k in range(count):
        x, half = -A + step * (k + 0.5), B - m.rng.uniform(0, 0.010)
        r, off = step * 0.49, m.rng.uniform(-0.004, 0.004)
        z = 0.046 + m.rng.uniform(-0.002, 0.002)
        log = [(-r, 0), (r, 0), (r * 0.62, 0.036), (-r * 0.62, 0.036)]
        m.add("m", moved(solid(log, 2 * half), y=-half + off), at(x, 0, z), GREY)
        round_ = [(r * math.cos(math.pi * i / 14), 0.0375 * math.sin(math.pi * i / 14) ** 0.8) for i in range(15)]
        m.add("h", moved(solid(round_, 2 * half - 0.002), y=-half + off + 0.001), at(x, 0, z, rz=m.rng.uniform(-1.2, 1.2)), m.one_of(GREYS))
    m.solid([(-A, 0), (A, 0), (A - 0.012, 0.084), (-A + 0.012, 0.084)], -B, B)
    return m


MODELS = {"bridge": bridge, "paving": paving, "settler_road": settler_road}
