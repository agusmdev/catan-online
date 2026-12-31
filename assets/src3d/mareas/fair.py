"""The fair: market stalls and pennants on a paved green. Two tiles, `a` with three stalls and `b` with a round tent.

It keeps what docs/ART3D.md asks of a terrain: high things stand behind the number, and before it nothing is over 0.20.
"""

import kit
import numpy as np
from common import *
from common import ground
from mathutils import Matrix, Vector

MADDER, TEAL, OCHRE, CREAM = "#b8403a", "#1f7f86", "#d99a2b", "#f3e6c6"


STRIP = 0.060  # width of one strip of an awning


def paving(colour, height, at):
    """Round cobbles of plum and rose, worn pale where people walk, with grass between them at the edge."""
    x, y = at["x"], at["y"]
    rng = np.random.default_rng(at["seed"])
    n = 27  # stones in the length of the picture
    near, second, tone = np.full(x.shape, 9.0, np.float32), np.full(x.shape, 9.0, np.float32), np.zeros(x.shape, np.float32)
    jitter_, shade = rng.uniform(-0.30, 0.30, (n + 4, n + 4, 2)), rng.random((n + 4, n + 4))
    u, v = (x + 1) / 2 * n, (y + 1) / 2 * n
    i0, j0 = np.floor(u).astype(int), np.floor(v).astype(int)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            i, j = i0 + di, j0 + dj
            k = jitter_[j + 1, i + 1]
            d = np.hypot(u - i - 0.5 - k[..., 0], v - j - 0.5 - k[..., 1])
            closer = d < near
            second = np.where(closer, near, np.minimum(second, d))
            tone = np.where(closer, shade[j + 1, i + 1], tone)
            near = np.where(closer, d, near)
    joint = 1 - ground.step(second - near, 0.05, 0.22)
    stone_ = ground.mix(ground.rgb("#8c6c78"), ground.rgb("#b99a9c"), np.clip(tone * 0.75 + at["brush"] * 0.35, 0, 1))
    where = 1 - ground.step(at["border"] + at["wave"], 0.35, 0.70)
    walked = at["open"] * 0.55
    c = ground.mix(stone_, ground.rgb("#dcc3a4"), walked)
    c = ground.mix(c, ground.rgb("#58454a"), joint * 0.60)
    return ground.mix(colour, c, where), height + where * (1 - joint) * 0.010


_grounds = {}


def plate(v, low):
    if v not in _grounds:
        made = ground.picture({"a": 410, "b": 423}[v], tones=("#6c7a35", "#8d9a44", "#abb35a"), earth=("#a98a74", "#d2b79a"), verge="#a9a85c", worn=0.45, rut=0.35, extra=paving)
        _grounds[v] = ground.paint(f"ground_fair_{v}", *made)
    top, side = tile(_grounds[v], soil("#7a5a48"), rings=2 if low else 3)
    kit.spots(top)
    detail(top, 0.8), detail(side, 0.5)


# ---- the stalls ----


@once
def strip(colour, long, low):
    """One strip of an awning: it slopes to the player, bends over the bar and ends in a round tongue."""
    w = STRIP / 2
    line = [(0.0, 0.0), (-long, -0.050)]
    front = line[-1]
    rows = [[(-w, y, z), (w, y, z)] for y, z in [(front[0] - 0.006, front[1] - 0.044), front, line[0]]]
    o = kit.sheet(rows if low else [[(0, front[0] - 0.008, front[1] - 0.062)] * 2, *rows], kit.cloth(colour), 30, thick=0 if low else 0.008)
    return o


@once
def basket(colour):
    """Full to the brim: apples, onions, loaves."""
    o = lathe([(0.026, 0), (0.038, 0.030), (0.034, 0.030), (0.0, 0.026)], thatch("#a9793d"), 8)
    fruit = [move(blob(0.019, painted(colour), detail=1, rough=0.1, seed=i), 0.017 * math.cos(i * 2.1), 0.017 * math.sin(i * 2.1), 0.036) for i in range(3)]
    return join(o, *fruit)


@once
def heap(colour):
    """The same for the low level."""
    return lathe([(0.036, 0), (0.038, 0.030), (0.0, 0.055)], painted(colour), 6)


@once
def barrel():
    o = lathe([(0.030, 0), (0.038, 0.030), (0.038, 0.045), (0.030, 0.075), (0.0, 0.075)], wood("pine"), 9)
    return join(o, *(lathe([(r, z), (r + 0.0025, z + 0.005), (r, z + 0.010)], iron(), 9) for r, z in ((0.0345, 0.012), (0.0345, 0.053))))


@once
def crate():
    o = box(0.075, 0.060, 0.050, wood("pine"))
    return join(o, *(move(box(0.080, 0.065, 0.010, wood("oak")), 0, 0, z) for z in (0.002, 0.040)))


@once
def sack():
    o = blob(0.034, kit.cloth("#c9ab78"), detail=1, rough=0.25, seed=4, squash=1.1)
    return join(move(o, 0, 0, 0.034), move(cylinder(0.012, 0.022, kit.cloth("#c9ab78"), top=0.018, sides=6), 0, 0, 0.062))


def at(x, y, turn):
    """Local places of a thing that stands at x, y and is turned."""
    a = math.radians(turn)
    return lambda u, v: (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a))


def stall(x, y, turn, colour, wares, low=False, strips=5, high=0.265):
    """A counter under a striped awning. The front looks to -Y before the turn."""
    place = at(x, y, turn)
    wide, deep = STRIP * strips, 0.176
    for i in range(strips):
        px, py = place((i - (strips - 1) / 2) * STRIP, deep * 0.52)
        move(strip(colour if i % 2 == 0 else CREAM, deep, low), px, py, high, turn)
    for sx in (-1, 1):
        for sy, h in ((-1, high - 0.050), (1, high - 0.004)):
            if low and sy > 0:
                continue
            px, py = place(sx * (wide / 2 - 0.014), sy * deep * 0.44)
            move(box(0.015, 0.015, h, wood("oak_dark")), px, py, 0, turn)
    move(box(wide - 0.036, 0.074, 0.088, wood("oak")), *place(0, -0.018), 0, turn)
    if low:
        for i, c in enumerate(wares[:2]):
            move(heap(c), *place((i - 0.5) * 0.10, -0.030), 0.086, turn)
        return
    move(box(wide - 0.014, 0.092, 0.012, wood("pine")), *place(0, -0.020), 0.086, turn)
    for i, c in enumerate(wares):
        move(basket(c), *place((i - (len(wares) - 1) / 2) * 0.078, -0.028), 0.096, turn + i * 40)


def pennants(a, b, colours, low=False, sag=0.045, count=5, size=0.072):
    """A line from a to b with small flags that hang from it."""
    a, b = Vector(a), Vector(b)

    def along(t):
        return a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t)))

    if not low:
        tube([along(i / 6) for i in range(7)], 0.0035, wood("oak_dark"), 3)
    flat = (b - a).normalized()
    count = 3 if low else count
    size = size * 1.5 if low else size
    for i in range(count):
        p = along((i + 0.5) / count)
        w = flat * size * 0.42
        foot = p - Vector((0, 0, size * 1.25)) + Vector((0, -0.012, 0))
        rows = [[foot, foot], [p - w, p + w]] if flat.x > 0 else [[foot, foot], [p + w, p - w]]
        kit.sheet(rows, kit.cloth(colours[i % len(colours)], 0.2), 30, thick=0.005)


def pole(x, y, high, colour, low=False):
    """A mast with a long streamer."""
    kit.bar((x, y, 0), (x, y, high), 0.011, wood("pine"), 4 if low else 6, 0.008)
    n = 2 if low else 5
    rows = [[(x + 0.150 * i / n, y - 0.014 * math.sin(i / n * 5), high - 0.012 - (0.062 - 0.050 * (i / n)) * (1 - j) - 0.018 * i / n) for i in range(n + 1)] for j in (0, 1)]
    kit.sheet(rows, kit.cloth(colour, 0.2), 60, thick=0.007)
    if not low:
        move(blob(0.014, gold(), detail=1, rough=0), x, y, high + 0.008)


def tent(x, y, low=False):
    """A round pavilion in gores of two colours, with a gold ball."""
    n = 8 if low else 12
    r, eave, top = 0.150, 0.195, 0.395
    for i in range(n):
        a, b = 2 * math.pi * i / n + 0.13, 2 * math.pi * (i + 1) / n + 0.13
        rim = [(x + r * math.cos(q), y + r * math.sin(q)) for q in (a, b)]
        out = [(x + r * 1.16 * math.cos(q), y + r * 1.16 * math.sin(q)) for q in (a, b)]
        mid = [(x + r * 0.46 * math.cos(q), y + r * 0.46 * math.sin(q)) for q in (a, b)]
        colour = kit.cloth(TEAL if i % 2 else CREAM)
        roof = [[(*out[0], eave), (*out[1], eave)], [(*mid[0], eave + 0.090), (*mid[1], eave + 0.090)], [(x, y, top), (x, y, top)]]
        kit.sheet(roof, colour, 30)
        door = i == round((1.5 * math.pi - 0.13) / (2 * math.pi) * n - 0.5)
        wall = painted("#33262c") if door else kit.cloth(CREAM if i % 2 else TEAL)
        kit.sheet([[(*rim[0], 0), (*rim[1], 0)], [(*rim[0], eave + 0.012), (*rim[1], eave + 0.012)]], wall, 30)
        if not low:  # the valance
            tip = ((out[0][0] + out[1][0]) / 2, (out[0][1] + out[1][1]) / 2, eave - 0.040)
            kit.sheet([[tip, tip], [(*out[0], eave + 0.002), (*out[1], eave + 0.002)]], kit.cloth(MADDER), 30, thick=0.005)
    if not low:
        move(blob(0.017, gold(), detail=1, rough=0), x, y, top + 0.008)


def handcart(x, y, turn, low=False):
    place = at(x, y, turn)
    move(box(0.150, 0.088, 0.030, wood("oak")), *place(0, 0), 0.046, turn)
    for s in (-1, 1):
        o = move(cylinder(0.040, 0.012, wood("oak_dark"), sides=6 if low else 12), 0, 0, 0)
        o.data.transform(Matrix.Rotation(math.radians(90), 4, "X"))
        px, py = place(0.010, s * 0.050 + 0.006)
        move(o, px, py, 0.040, turn)
        if not low:
            a, b = place(-0.070, s * 0.034), place(-0.155, s * 0.030)
            kit.bar((*a, 0.062), (*b, 0.030), 0.006, wood("pine"), 4)
    for i, c in enumerate(("#d9742a", "#93a83a", "#b8403a")[: 2 if low else 3]):
        move((heap if low else basket)(c), *place(-0.045 + 0.045 * i, 0.004 * (-1) ** i), 0.074, turn + 50 * i)


def goods(places, low=False):
    for make, x, y, turn, *z in places:
        if low and make is sack:
            continue
        o = heap("#b8905f") if low else make()
        move(o, x, y, z[0] if z else 0, turn, scale=1.25)


def fair_a(low=False):
    plate("a", low)
    stall(-0.285, 0.465, 24, MADDER, ("#d9742a", "#93a83a", "#e8c24a"), low)
    stall(0.285, 0.465, -24, TEAL, ("#b8403a", "#efe2c2", "#8d5a9a"), low)
    stall(0.555, -0.005, -58, OCHRE, ("#8aa53c", "#c9643a"), low, 4, 0.235)
    pole(0.0, 0.585, 0.530, MADDER, low)
    pennants((-0.005, 0.580, 0.415), (-0.330, 0.545, 0.285), (OCHRE, TEAL, CREAM), low)
    pennants((0.005, 0.580, 0.415), (0.330, 0.545, 0.285), (MADDER, CREAM, OCHRE), low)
    handcart(-0.285, -0.480, 20, low)
    goods([(barrel, 0.245, -0.440, 0), (barrel, 0.325, -0.455, 40), (crate, 0.265, -0.530, 18), (sack, 0.350, -0.375, 0), (sack, -0.150, -0.520, 30)], low)


def fair_b(low=False):
    plate("b", low)
    tent(0.275, 0.455, low)
    stall(-0.290, 0.460, 26, OCHRE, ("#b8403a", "#93a83a", "#efe2c2"), low)
    stall(0.560, -0.030, -52, MADDER, ("#8d5a9a", "#e8c24a"), low, 4, 0.235)
    pole(-0.010, 0.610, 0.500, TEAL, low)
    pennants((0.010, 0.605, 0.430), (0.265, 0.470, 0.392), (MADDER, OCHRE), low, 0.020, 3, 0.056)
    pennants((-0.012, 0.605, 0.430), (-0.345, 0.530, 0.285), (TEAL, CREAM, MADDER), low)
    handcart(0.290, -0.470, 158, low)
    goods([(crate, -0.250, -0.455, -14), (crate, -0.335, -0.445, 8), (crate, -0.290, -0.450, 30, 0.064), (barrel, -0.270, -0.540, 0), (sack, -0.360, -0.370, 0), (sack, 0.165, -0.525, 0)], low)
