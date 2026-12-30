"""Direction 2, "Beato": a page of a Mozarabic manuscript. Pigment, quill lines and burnished gold on vellum."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

from common import board, flat, layout, pieces, stage
from common.flat import INK, STAND, WHITE, Page
from common.kit import Builder, fbm, hexagon, lin, mix, ngon, offset
from common.shading import Nodes, light, world

FONT = "GrenzeGotisch-Bold.ttf"
PLAYERS = dict(red="#cf2a1e", blue="#2152b4", white="#fdf8ea", gold="#f6b91f")
LAPIS = "#1d3f8f"
LOOK = dict(
    round=False, pines=["#2f6b45"], pine_tip="#a8c060", trunk="#8c3b22", cut="#dba85c", wool="#fdf8ea", skin="#3a2a30", bush="#4d7a35",
    sheaf="#efb63a", band="#b8321f", bricks=["#b8402a", "#cf6240", "#a5341f"], rock=["#5b6b96", "#8d9bc0"], ore="#7c8cb8", stone="#e8d8b0",
    dark=INK, players=PLAYERS, marks=dict(red=WHITE, blue=WHITE, white=INK, gold="#8c2415"), piece_scale=1.22,
    wall_of=lambda c: "#fbf1d8" if c != PLAYERS["white"] else "#9fb0d0",
    trim=lambda c: WHITE if c != PLAYERS["white"] else INK, course=lambda c: mix(c, "#1a0d14", 0.26 if c != PLAYERS["white"] else 0.18),
    foot=lambda c: c, finial="#e0a63a", robber="#3b2f4a", robber_trim="#c9b8e0", die="#fbf1d8", die_pip="#b8321f",
)


def materials():
    m = {}

    def pigment(name, glow=0.22):
        """Mineral paint: the tone drifts with the load of the brush, and grains show."""
        g = Nodes(name)
        v = g.coords()
        wash, grain = g.noise(v, 2.6, 5, 0.6, 0.4), g.noise(v, 42, 3, 0.7)
        base = g.attr()
        col = g.mix(g.ramp(wash, 0.35, 0.72, 0.0, 0.42), base, g.mix(0.7, base, base, "MULTIPLY"))
        col = g.mix(g.ramp(wash, 0.48, 0.25, 0.0, 0.06), col, "#fff3d6")
        col = g.mix(g.ramp(grain, 0.52, 0.72, 0.0, 0.17), col, "#4a3320")
        rubbed = g.ramp(g.noise(v, 6.5, 7, 0.75), 0.74, 0.77)
        col = g.mix(g.math("MULTIPLY", rubbed, 0.13), col, "#ecd9ae")
        return g.surface(col, 0.85, normal=g.bump(grain, 0.12, 0.01), Emission_Color=col, Emission_Strength=glow)

    m["paint"] = pigment("pigment")
    m["piece"] = pigment("piece pigment", 0.30)
    m["mark"] = m["piece"]
    m["robber"] = m["piece"]

    g = Nodes("iron gall ink")
    n = g.noise(g.coords(), 9, 4)
    m["ink"] = g.surface(g.mix(n, "#120c14", "#3a2420"), 0.75)
    m["dark"] = m["ink"]
    g = Nodes("contour")  # only the far side of the hull is drawn, so it reads as a pen line
    back = g.node("NewGeometry").outputs["Backfacing"]
    ink = g.node("Emission", {"Color": "#1d1420", "Strength": 1.0}).outputs[0]
    m["contour"] = g.out(g.node("MixShader", {0: back, 1: ink, 2: g.node("BsdfTransparent").outputs[0]}).outputs[0])

    g = Nodes("burnished gold")
    v = g.coords()
    n, lay = g.noise(v, 5, 6, 0.65), g.noise(v, 22, 3)
    crack = g.ramp(g.cells(v, 5, "DISTANCE_TO_EDGE"), 0.012, 0.004)
    worn = g.math("MAXIMUM", g.math("MULTIPLY", crack, 0.3), g.ramp(n, 0.72, 0.76))
    col = g.mix(worn, g.mix(n, "#d9942a", "#ffd467"), "#9c3018")
    m["gold"] = g.surface(col, g.ramp(lay, 0.3, 0.7, 0.20, 0.36), g.math("SUBTRACT", 1.0, g.math("MULTIPLY", worn, 0.8)), g.bump(n, 0.30, 0.03), Emission_Color=col, Emission_Strength=0.22)

    g = Nodes("vellum")
    v = g.coords(per_object=False)
    big, mid, hair = g.noise(v, 0.32, 6, 0.6), g.noise(v, 2.2, 6, 0.65), g.noise(v, 30, 4, 0.75)
    col = g.mix(g.ramp(big, 0.3, 0.7), "#dcc08a", "#f1e1b9")
    col = g.mix(g.ramp(mid, 0.55, 0.8, 0.0, 0.35), col, "#c79f63")
    col = g.mix(g.ramp(hair, 0.60, 0.72, 0.0, 0.25), col, "#a67c48")
    col = g.mix(0.75, col, g.attr(), "MULTIPLY")
    m["vellum"] = g.surface(col, 0.7, normal=g.bump(mid, 0.12, 0.05), Emission_Color=col, Emission_Strength=0.08)

    g = Nodes("desk")
    v = g.coords()
    warp = g.noise(g.node("Mapping", {"Vector": v, "Scale": (0.35, 3.2, 3)}).outputs[0], 1.4, 6, 0.6, 1.3)
    m["table"] = g.surface(g.mix(g.ramp(warp, 0.3, 0.7), "#22130c", "#4b2c19"), 0.5, normal=g.bump(warp, 0.3, 0.03))
    return m


GROUND = {  # two bands of colour behind each motif, as in the Beatus books
    "forest": ("#3f7a4a", "#2c5f45"), "pasture": ("#c6d078", "#a3bd5c"), "fields": ("#fbe7ae", "#e2a23a"),
    "hills": ("#eda56a", "#d67a45"), "mountains": ("#c9d0e2", "#a4aecb"), "desert": ("#f4e2b4", "#e9cd92"),
}


def tile(p, kind, v):
    top, low = GROUND[kind]
    top, low = (mix(top, low, 0.25 * (v % 2)), low)
    p.b.prism(hexagon(0.982), -0.03, 0.0, "#f3e3b8", "paint")
    inner = hexagon(0.872)
    p.fill(inner, low, ink=0)
    # Upper band with a wavy lower edge.
    edge_y = (0.02, -0.08, 0.10, -0.02)[v]
    lim = 0.862 * math.sqrt(3) / 2
    wave = [(x, edge_y + 0.035 * math.sin(x * 9 + v * 2)) for x in np.linspace(-lim, lim, 40)]
    p.fill(wave + [(lim, 0.431), (0, 0.862), (-lim, 0.431)], top, ink=0)
    p.line(wave, 0.012, WHITE)
    draw = globals()["draw_" + kind]
    draw(p, v)
    p.line(inner, 0.026, INK, True)
    p.line(hexagon(0.842), 0.026, "#e0a63a", True, mat="gold")
    p.line(hexagon(0.822), 0.008, INK, True)


def draw_forest(p, v):
    a, b, c = "#8db85a", "#3f9a86", "#c3cf6a"
    if v == 0:
        for i, (x, y) in enumerate([(-0.42, 0.18), (-0.14, 0.24), (0.14, 0.24), (0.42, 0.18), (-0.29, 0.06), (0.0, 0.08), (0.29, 0.06), (-0.55, -0.14), (0.55, -0.14)]):
            flat.leaf_tree(p, x, y, 0.42 if y > 0 else 0.36, (a, b, c)[i % 3])
    elif v == 1:
        for x, y, h, i in ((-0.33, 0.10, 0.56, 0), (0.33, 0.10, 0.56, 1), (0.0, 0.06, 0.66, 2), (-0.55, -0.20, 0.32, 1), (0.55, -0.20, 0.32, 0)):
            flat.cloud_tree(p, x, y, h, (a, b, c)[i], (b, c, a)[i])
    elif v == 2:
        flat.cloud_tree(p, 0.0, 0.08, 0.68, c, b)
        for i, (x, y) in enumerate([(-0.52, 0.06), (-0.30, 0.10), (0.30, 0.10), (0.52, 0.06), (-0.55, -0.22), (0.55, -0.22)]):
            flat.leaf_tree(p, x, y, 0.50 if y > 0 else 0.34, (b, a)[i % 2])
    else:
        for i, (x, y, h) in enumerate([(-0.44, 0.13, 0.46), (0.0, 0.22, 0.46), (0.44, 0.13, 0.46)]):
            flat.leaf_tree(p, x, y, h, (c, a, b)[i])
        flat.cloud_tree(p, -0.22, 0.02, 0.48, b, a)
        flat.cloud_tree(p, 0.22, 0.02, 0.48, a, c)
        flat.leaf_tree(p, -0.56, -0.20, 0.32, a)
        flat.leaf_tree(p, 0.56, -0.20, 0.32, b)


def draw_pasture(p, v):
    flock = [
        [(-0.28, 0.20, 0.50, 1, 0), (0.27, 0.38, 0.44, -1, 0)],
        [(-0.34, 0.26, 0.44, 1, 0), (0.30, 0.14, 0.50, -1, 1), (0.10, 0.52, 0.36, 1, 0)],
        [(-0.34, 0.12, 0.42, 1, 0), (0.0, 0.42, 0.42, 1, 0), (0.36, 0.12, 0.42, -1, 0)],
        [(0.05, 0.18, 0.66, 1, 0), (-0.42, 0.34, 0.34, 1, 1)],
    ][v]
    spots = [(-0.60, -0.02), (0.60, 0.0), (-0.10, 0.58), (0.52, 0.30), (-0.52, -0.30), (0.52, -0.30), (0.22, -0.68), (-0.24, -0.68), (0.02, 0.24), (-0.56, 0.26)]
    for i, (x, y) in enumerate(spots):
        if all(math.hypot(x - f[0], y - f[1] - 0.12) > 0.27 for f in flock):
            (flat.flower if (i + v) % 3 == 0 else flat.tuft)(p, x, y, 0.024 if (i + v) % 3 == 0 else 1.1)
    for x, y, s, f, dark in sorted(flock, key=lambda q: -q[1]):
        flat.sheep(p, x, y, s, "#5a4638" if dark else WHITE, "#3a2a30" if not dark else "#1d1420", f)


def draw_fields(p, v):
    turn = (0.10, -0.12, 0.0, 0.16)[v]
    for k in range(5):
        y = 0.12 - k * 0.17
        pts = [(x, y + turn * x + 0.02 * math.sin(6 * x + k)) for x in np.linspace(-0.70, 0.70, 14)]
        pts = [q for q in pts if abs(q[0]) < 0.72 and abs(q[1]) + abs(q[0]) * 0.577 < 0.80]
        if len(pts) > 2:
            p.line(pts, 0.026, "#b56f1e", taper=True)
    rows = [
        [(-0.48, 0.12), (-0.24, 0.12), (0.0, 0.12), (0.24, 0.12), (0.48, 0.12)],
        [(-0.36, 0.04), (0.0, 0.10), (0.36, 0.04), (-0.18, 0.24), (0.18, 0.24)],
        [(-0.40, 0.08), (-0.27, 0.10), (-0.14, 0.08), (0.14, 0.08), (0.27, 0.10), (0.40, 0.08)],
        [(-0.45, 0.02), (-0.15, 0.06), (0.15, 0.10), (0.45, 0.14)],
    ][v]
    for i, (x, y) in enumerate(sorted(rows, key=lambda q: -q[1])):
        lean = (0.0, 0.0, -x * 0.7, 0.18)[v]
        flat.wheat(p, x, y, (0.50, 0.52, 0.50, 0.56)[v], lean)
    if v == 2:
        for x in (-0.27, 0.27):
            p.fill([(x - 0.17, 0.20), (x + 0.17, 0.20), (x + 0.17, 0.27), (x - 0.17, 0.27)], "#c8321f", ink=0.014)


def draw_hills(p, v):
    reds = ["#b03a24", "#dd7a48", "#8f2c1e"]
    if v == 0:
        flat.lump(p, 0.32, 0.02, 0.34, 0.42, reds, 0)
        flat.lump(p, -0.28, 0.0, 0.38, 0.56, ["#c9562f", "#f0a868", "#b03a24"], 0)
        flat.lump(p, 0.56, -0.18, 0.17, 0.20, reds[:2], 0, False)
    elif v == 1:
        flat.scales(p, 0.0, 0.02, 0.62, 5, 6, "#c9562f", "#a8361f")
    else:
        flat.lump(p, 0.0, 0.10, 0.42, 0.58, ["#a8361f", "#e08a52", "#c9562f"], 0)
        flat.lump(p, -0.42, 0.0, 0.26, 0.34, reds, 0)
        flat.lump(p, 0.42, 0.0, 0.26, 0.34, reds, 0)
    for x, y in ((-0.60, -0.22), (0.58, -0.30), (-0.3, -0.66), (0.28, -0.67)):
        flat.tuft(p, x, y, 0.9, "#7a3a1c")


def draw_mountains(p, v):
    a = ["#4d5f94", "#f7f3e8", "#8796c4", "#4d5f94"]
    b = ["#7484b4", "#f7f3e8", "#5a4a86"]
    if v == 0:
        flat.lump(p, -0.40, 0.02, 0.32, 0.44, b)
        flat.lump(p, 0.40, 0.02, 0.32, 0.44, b)
        flat.lump(p, 0.0, 0.0, 0.44, 0.74, a)
    elif v == 1:
        flat.lump(p, 0.26, 0.04, 0.40, 0.62, b)
        flat.lump(p, -0.24, 0.0, 0.44, 0.66, a)
    else:
        flat.lump(p, 0.0, 0.18, 0.34, 0.54, b)
        flat.lump(p, 0.36, 0.0, 0.34, 0.60, a)
        flat.lump(p, -0.36, 0.0, 0.34, 0.50, a)
    for x, y in ((-0.60, -0.26), (0.60, -0.26), (-0.30, -0.68), (0.30, -0.68)):
        flat.lump(p, x, y, 0.09, 0.09, ["#7484b4"], 1, False)


def draw_desert(p, v):
    for k in range(4):
        y = -0.60 + k * 0.17
        w = 0.72 - abs(y + 0.05) * 0.45
        crest = [(x, y + 0.075 * abs(math.sin(x * 4.2 + k * 1.3))) for x in np.linspace(-w, w, 34)]
        p.fill(crest + [(w, y - 0.09), (-w, y - 0.09)], ("#e2b66e", "#efcf92")[k % 2], ink=0)
        p.line(crest, 0.015, "#8c4a22")
    x, y, r = 0.0, 0.36, 0.185
    for i in range(12):
        a = math.pi * i / 6
        ray = [(x + (r + 0.02) * math.cos(a - 0.17), y + (r + 0.02) * STAND * math.sin(a - 0.17)), (x + (r + 0.15) * math.cos(a), y + (r + 0.15) * STAND * math.sin(a)), (x + (r + 0.02) * math.cos(a + 0.17), y + (r + 0.02) * STAND * math.sin(a + 0.17))]
        p.fill(ray, "#c8321f" if i % 2 else "#efb63a", ink=0.011)
    disc = [(x + r * math.cos(t), y + r * STAND * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 41)[:-1]]
    p.gold(disc, 0.016, 0.016)
    p.z += 0.0168
    for s in (-1, 1):  # a face, as medieval suns have
        p.line([(x + s * 0.10, y + 0.055), (x + s * 0.06, y + 0.075), (x + s * 0.03, y + 0.055)], 0.012)
        p.dot(x + s * 0.063, y + 0.035, 0.014, INK, "ink")
    p.line([(x + 0.0, y + 0.05), (x - 0.018, y - 0.03), (x + 0.012, y - 0.035)], 0.010)
    p.line([(x - 0.05, y - 0.085), (x, y - 0.105), (x + 0.05, y - 0.085)], 0.014)


def shield(r):
    """Heater shield, point towards the player."""
    right = [(0.0, -1.12), (0.42, -0.80), (0.74, -0.36), (0.88, 0.14), (0.90, 0.86)]
    pts = flat.smooth(right, 6, closed=False)
    return [(x * r, y * r * 1.06) for x, y in pts + [(-x, y) for x, y in reversed(pts[1:])]]


def token(b, n):
    hot = n in (6, 8)
    s = shield(0.365 if hot else 0.325)
    p = Page(b, 0.034)
    b.prism(offset(s, 0.016), 0, 0.028, INK, "ink")
    if hot:
        b.prism(s, 0.02, 0.040, "#c8261a", "piece", inset=0.008)
        p.z = 0.0405
        ring = offset(s, -0.022)
        p.line(ring, 0.026, "#e0a63a", True, mat="gold")
    else:
        b.prism(s, 0.02, 0.034, "#fbf1d8", "piece", inset=0.006)
        p.line(offset(s, -0.028), 0.011, "#2152b4", True)
    z = p.z + 0.001
    b.at(0, 0.045 if hot else 0.04).text(str(n), 0.345 if hot else 0.30, FONT, "#fff6dc" if hot else INK, "piece" if hot else "ink", z, 0.004)
    k = 6 - abs(7 - n)
    for i in range(k):  # the row bends with the point of the shield
        u = i - (k - 1) / 2
        p.dot(u * 0.058, -0.205 + 0.016 * abs(u) ** 1.3, 0.0235, "#ffd76a" if hot else INK, "piece" if hot else "ink")


def port(b, kind, corners, rng):
    p = Page(b, -0.02)
    for x, y in corners:
        n = math.hypot(x, y)
        ux, uy = x / n, y / n
        rail = [(ux * t, uy * t) for t in np.linspace(0.2, n - 0.11, 8)]
        p.line(rail, 0.125, INK)
        p.line(rail, 0.092, "#d59a52")
        for t in np.arange(0.24, n - 0.12, 0.062):
            p.line([(ux * t - uy * 0.05, uy * t + ux * 0.05), (ux * t + uy * 0.05, uy * t - ux * 0.05)], 0.012)
    # A ship seen from the side, sail towards the reader.
    hull = flat.smooth([(-0.40, -0.10), (-0.30, -0.235), (0.0, -0.275), (0.30, -0.235), (0.42, -0.08)], 6, closed=False)
    deck = flat.smooth([(0.42, -0.08), (0.30, -0.135), (0.0, -0.16), (-0.28, -0.14), (-0.40, -0.10)], 6, closed=False)
    b.at(0, 0, 0).prism(hull + deck[1:-1], -0.02, 0.012, "#b8402a", "paint")
    p.z = 0.013
    p.fill(hull + deck[1:-1], "#b8402a", ink=0.022)
    p.line([(x * 0.93, y + 0.052) for x, y in hull[3:-3]], 0.016, "#f3c64a")
    for x in (-0.2, -0.07, 0.07, 0.2):
        p.dot(x, -0.203, 0.017, WHITE, ink=0.008)
    p.line([(0, -0.14), (0, 0.33)], 0.034, "#8c3b22")
    sail = flat.smooth([(-0.27, 0.275), (0.0, 0.30), (0.27, 0.275), (0.315, 0.08), (0.28, -0.105), (0.0, -0.085), (-0.28, -0.105), (-0.315, 0.08)][::-1], 5)
    p.fill(sail, "#fdf5df", ink=0.022)
    if kind == "any":
        for s in (-1, 1):
            p.line([(s * 0.245, 0.235), (s * 0.27, 0.08), (s * 0.245, -0.07)], 0.022, "#c8321f")
        b.at(0, 0.095).text("3:1", 0.215, FONT, INK, "ink", p.z + 0.001, 0.003)
    else:
        icon(p, kind, 0.0, 0.135)
        b.at(0, -0.012).text("2:1", 0.14, FONT, INK, "ink", p.z + 0.004, 0.003)
    p.fill([(0.0, 0.325), (0.17, 0.365), (0.0, 0.41)], "#c8321f", ink=0.012)


def icon(p, kind, x, y):
    if kind == "wood":
        for dx, dy in ((-0.07, 0), (0.07, 0), (0, 0.082)):
            p.fill([(x + dx - 0.10, y + dy - 0.022), (x + dx + 0.10, y + dy - 0.022), (x + dx + 0.10, y + dy + 0.05), (x + dx - 0.10, y + dy + 0.05)], "#a9653a", ink=0.012)
            p.dot(x + dx + 0.10, y + dy + 0.014, 0.036, "#efc988", ink=0.010)
    elif kind == "brick":
        for dx, dy in ((-0.085, 0), (0.085, 0), (0.0, 0.085)):
            p.fill([(x + dx - 0.08, y + dy - 0.03), (x + dx + 0.08, y + dy - 0.03), (x + dx + 0.08, y + dy + 0.045), (x + dx - 0.08, y + dy + 0.045)], "#c4482c", ink=0.012)
    elif kind == "wool":
        flat.sheep(p, x - 0.03, y - 0.025, 0.30)
    elif kind == "grain":
        for dx, l in ((-0.09, -0.2), (0.0, 0), (0.09, 0.2)):
            flat.wheat(p, x + dx, y - 0.045, 0.20, l)
    else:
        flat.lump(p, x - 0.07, y - 0.035, 0.12, 0.13, ["#7484b4", "#f7f3e8"], 1, False)
        flat.lump(p, x + 0.08, y - 0.035, 0.11, 0.11, ["#4d5f94", "#c9d0e2"], 1, False)


SEA = (5.42, 4.95)


def rect(w, h):
    return [(-w, -h), (w, -h), (w, h), (-w, h)]


def sea(m, phone):
    w, h = SEA
    b = Builder()
    p = Page(b, 0.0, 0.0004)
    p.fill(rect(w, h), LAPIS, ink=0)
    shore = lambda x, y: min(-float(np.max([(x - cx) * math.cos(math.radians(60 * i)) + (y - cy) * math.sin(math.radians(60 * i)) for i in range(6)]) * -1 + math.sqrt(3) / 2) for cx, cy in map(layout.centre, (t[0] for t in layout.TILES)))
    # Rows of pen waves, broken where a fish swims.
    school = [(-4.55, 3.55, 0.95, "#e8b23a", 1, 0.15), (4.45, 3.6, 0.85, "#8fc0b0", -1, -0.1), (-4.5, -3.35, 0.9, "#8fc0b0", 1, -0.2), (4.5, -3.45, 1.0, "#e8b23a", -1, 0.12), (4.85, 2.05, 0.5, "#e98a6a", -1, 0.3), (-4.9, 1.9, 0.5, "#e98a6a", 1, 0.2), (-3.2, -4.35, 0.5, "#e98a6a", -1, 0.0), (3.1, 4.35, 0.5, "#e98a6a", 1, 0.0)]
    if phone:  # the sides are cropped, so the fish swim above and below the island
        school = [(-3.75, 3.75, 0.72, "#e8b23a", 1, 0.15), (3.75, 3.75, 0.72, "#8fc0b0", -1, -0.1), (-3.7, -3.7, 0.72, "#8fc0b0", 1, -0.2), (3.7, -3.75, 0.76, "#e8b23a", -1, 0.12)]
    rows = int(2 * h / 0.235)
    for r in range(rows):
        y0 = -h + 0.13 + r * 0.235
        run = []
        for x in np.arange(-w + 0.08, w - 0.05, 0.045):
            y = y0 + 0.055 * abs(math.sin((x + 0.18 * (r % 2)) * math.pi / 0.36))
            free = shore(x, y) > 0.10 and all(abs(x - f[0]) > 0.62 * f[2] or abs(y - f[1]) > 0.30 * f[2] for f in school)
            if free:
                run.append((x, y))
            if (not free or x > w - 0.10) and run:
                if len(run) > 3:
                    p.line(run, 0.020, ("#7fa6d8", "#4f7cc4", "#b8d0e8")[r % 3])
                run = []
    for f in school:
        flat.fish(p, f[0], f[1], f[2], f[3], f[4], f[5])
    # Vellum shore under the tiles, with an ink contour.
    for t, _, _ in layout.TILES:
        x, y = layout.centre(t)
        b.at(x, y).prism(hexagon(1.055), 0.0, 0.014, "#7fc0c0", "paint")
    for t, _, _ in layout.TILES:
        x, y = layout.centre(t)
        b.at(x, y).prism(hexagon(1.0), 0.0, 0.0165, INK, "ink")
    b.build("sea", m, (0, 0, -0.045))

    f = Builder()
    q = Page(f, 0.0, 0.0006)

    def band(o0, o1, col, mat, z0, z1):
        for (ax, ay), (bx, by), (cx, cy), (dx, dy) in zip(rect(w + o0, h + o0), rect(w + o0, h + o0)[1:] + rect(w + o0, h + o0)[:1], rect(w + o1, h + o1)[1:] + rect(w + o1, h + o1)[:1], rect(w + o1, h + o1)):
            f.prism([(ax, ay), (dx, dy), (cx, cy), (bx, by)], z0, z1, col, mat)

    band(-0.02, 0.02, INK, "ink", -0.01, 0.012)
    band(0.02, 0.10, "#e0a63a", "gold", -0.01, 0.026)
    band(0.10, 0.12, INK, "ink", -0.01, 0.014)
    band(0.12, 0.44, "#a8281c", "paint", -0.01, 0.012)
    band(0.44, 0.46, INK, "ink", -0.01, 0.014)
    band(0.46, 0.54, "#e0a63a", "gold", -0.01, 0.026)
    band(0.54, 0.565, INK, "ink", -0.01, 0.012)
    # Interlace: two ribbons that cross over and under.
    q.z = 0.0125
    c = 0.28
    for (x0, y0, x1, y1) in ((-w, h + c, w, h + c), (-w, -h - c, w, -h - c), (-w - c, -h, -w - c, h), (w + c, -h, w + c, h)):
        long = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / long, (y1 - y0) / long
        waves = round(long / 0.62)
        at = lambda s, k: (x0 + ux * s - uy * 0.095 * k * math.sin(math.pi * waves * s / long), y0 + uy * s + ux * 0.095 * k * math.sin(math.pi * waves * s / long))
        for cell in range(waves * 2):
            order = (1, -1) if cell % 4 in (0, 3) else (-1, 1)
            s0, s1 = long * cell / (waves * 2), long * (cell + 1) / (waves * 2)
            for k in order:
                pts = [at(s, k) for s in np.linspace(s0 - 0.004, s1 + 0.004, 9)]
                q.line(pts, 0.088, INK)
                q.line(pts, 0.060, "#f3dfae" if k > 0 else "#5fa3b0")
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (w + c), sy * (h + c)
            f.at(x, y).prism(foil_ring(0.40), 0.0, 0.050, INK, "ink")
            f.at(x, y).prism(foil_ring(0.375), 0.02, 0.060, "#e0a63a", "gold", inset=0.012)
            r = Page(f.at(x, y), 0.061)
            r.fill(ngon(32, 0.235), LAPIS, ink=0.022)
            for i, (a, d) in enumerate(ngon(8, 0.135)):
                r.dot(a, d / STAND * 1.0, 0.052, "#c8321f" if i % 2 else WHITE, ink=0.010)
            r.dot(0, 0, 0.06, "#f3c64a", ink=0.012)
    f.build("sea.frame", m, (0, 0, -0.045))


def foil_ring(r):
    from common.kit import foil

    return foil(8, r, 0.12, 96)


def page(m, phone):
    # One sheet of vellum. Its edge is not quite straight and the skin darkens towards it.
    w, h, n = (7.45, 5.93, 90) if not phone else (7.2, 19.0, 90)
    b = Builder()
    vs, cols = [], []
    for i in range(n + 1):
        for j in range(n + 1):
            u, v = j / n * 2 - 1, i / n * 2 - 1
            x = u * w + 0.05 * float(fbm(np.array(v * 5.0), np.array(3.0 + u), 8, 3)) * abs(u) ** 6
            y = v * h + 0.05 * float(fbm(np.array(u * 6.0), np.array(9.0 + v), 9, 3)) * abs(v) ** 6
            e = min(w - abs(x), h - abs(y))
            vs.append((x, y, 0.10 * max(0, abs(u) - 0.93) * 6 * (0.5 + 0.5 * math.sin(v * 7))))
            k = 0.62 + 0.38 * min(1, max(0, e) / 0.55) ** 0.6
            cols.append(lin((1.0 * k**0.35, 0.97 * k**0.7, 0.90 * k)))
    fs = [(i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j) for i in range(n) for j in range(n)]
    b.add(vs, fs, cols, "vellum", True)
    o = b.build("page", m, (0, 0, -0.062))
    mod = o.modifiers.new("sheet", "SOLIDIFY")
    mod.thickness = 0.03
    for i in range(-6, 7):
        t = Builder()
        t.box(60, 2.35, 0.3, "#3a2010", "table")
        t.build(f"table.plank.{i}", m, (i * 1.7, i * 2.4, -0.50), bevel=0.03)

    d = Builder()
    p = Page(d, 0.0, 0.0005)
    if not phone:
        for x in (-6.72, 6.72):  # vine scrolls in both margins
            s = 1 if x > 0 else -1
            stem = [(x + 0.20 * math.sin(t * 1.9), t) for t in np.linspace(-5.0, 5.0, 120)]
            p.line(stem, 0.105, INK)
            p.line(stem, 0.074, "#3f7a4a")
            p.line(stem, 0.014, WHITE)
            for i in range(6):
                y = -4.15 + i * 1.65
                hand = 1 if i % 2 else -1
                cx = x + 0.12 * hand
                flat.volute(p, cx, y, 0.40, -math.pi / 2 if hand > 0 else math.pi / 2, hand, ("#3f7a4a", "#2152b4", "#3f7a4a")[i % 3], ("#c8321f", "#e98a6a", "#2152b4")[i % 3])
                for k, (dx, dy, turn) in enumerate(((0.30 * hand, 0.62, 0.9 * hand), (-0.26 * hand, 0.86, math.pi - 0.7 * hand))):
                    if y + dy < 5.0:
                        bx = x + 0.20 * math.sin((y + dy) * 1.9)
                        flat.vine_leaf(p, bx, y + dy, 0.40, turn if hand * (1 if k == 0 else -1) > 0 else math.pi - turn, ("#c8321f", "#2152b4", "#e8b23a")[(i + k) % 3])
                p.gold([(x - 0.42 * hand + 0.055 * a, y + 0.42 + 0.055 * c) for a, c in ngon(14, 1)], 0.02, 0.010)
    else:
        for y in list(np.arange(-17.7, -6.0, 0.42)) + list(np.arange(6.4, 13, 0.42)):  # ruled lines, ready for text
            p.line([(x, y) for x in np.linspace(-4.35, 4.35, 8)], 0.012, "#c98f6a")
        for x in (-4.35, 4.35):
            for y0, y1 in ((-18, -5.6), (5.6, 13)):
                p.line([(x, y) for y in np.linspace(y0, y1, 12)], 0.012, "#c98f6a")
        y = 6.15
        stem = [(t, y + 0.16 * math.sin(t * 2.2)) for t in np.linspace(-4.1, 4.1, 100)]
        p.line(stem, 0.095, INK)
        p.line(stem, 0.066, "#3f7a4a")
        p.line(stem, 0.013, WHITE)
        for i in range(6):
            x = -3.55 + i * 1.42
            up = 1 if i % 2 else -1
            flat.volute(p, x, y + 0.22 * up, 0.33, 0 if up > 0 else math.pi, up, ("#3f7a4a", "#2152b4", "#3f7a4a")[i % 3], ("#c8321f", "#e98a6a", "#2152b4")[i % 3])
            flat.vine_leaf(p, x + 0.62, y + 0.1 * up, 0.36, 1.2 * up, ("#c8321f", "#2152b4", "#e8b23a")[i % 3])
    d.build("page.margin", m, (0, 0, -0.045))


def main():
    a = stage.args()
    stage.reset()
    m = materials()
    for i, (t, kind, _) in enumerate(layout.TILES):
        b = Builder()
        tile(Page(b), kind, layout.variant(i))
        b.build(f"tile.{kind}.{layout.variant(i)}", m, (*layout.centre(t), 0))
    board.tokens(token, m, 0.02)
    board.put_pieces(LOOK, m, 0.0, ink=0.012)
    board.put_ports(port, m, 0.58)
    sea(m, a.view == "phone")
    page(m, a.view == "phone")
    world("#e9eef5", "#8a6a48", 0.75)
    light("AREA", "north window", (-7, 8, 12), 900, "#fff3df", 3.0)
    light("AREA", "gold glint", (3, 14, 9), 420, "#fff0d0", 5.0)
    stage.shoot("beato", a, 24, exposure=0.0, transform="Standard")


main()
