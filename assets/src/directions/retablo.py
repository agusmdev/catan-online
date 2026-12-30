"""Direction 1, "Retablo": a carved and painted limewood altarpiece, lit by candles."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

from common import board, kit, pieces, stage
from common.kit import Builder, fbm, lin, mix, ngon, offset, smoothstep
from common.shading import Nodes, light, world

FONT = "Texturina-ExtraBold.ttf"
PLAYERS = dict(red="#b81d22", blue="#1c4fa8", white="#f3ead2", gold="#f0ab1c")
LOOK = dict(
    round=False,
    pines=["#1f4a2c", "#2a5a33", "#174030"], pine_tip="#7f9a4a", oaks=["#4d6b26", "#5f7a2a", "#3f5e2a"],
    forest=["#2c4424", "#48602c"], trunk="#5b3a20", cut="#c79a5e",
    pasture=["#6f9a3a", "#93b84c"], bush="#4c7a30", bank="#b99a5a", water="#2c7f9c", wool="#f4ecd8", skin="#2c2119",
    fields=["#d99a22", "#e8b53a", "#c98a1e"], furrow="#8a5716", track="#a9762c", sheaf="#ffd568", band="#9c3a1c",
    hills=["#8e4a2a", "#a8502a", "#bd6233", "#cf7a42", "#dc9358"], bricks=["#a63d22", "#bf5430", "#8f3420"],
    rock=["#4d5563", "#8d95a1"], snow="#f3f1ea", ore="#6d7788", stone="#c9b792",
    desert=["#c99a5a", "#ecd09a"], dark="#17100b", wall="#e9dcbc", mill_roof="#8c3522", sail="#f0e6cc",
    players=PLAYERS, marks=dict(red="#f3dfae", blue="#e9dcb4", white="#5a3a1c", gold="#5a2c10"),
    wall_of=lambda c: "#e6d3a8" if c != PLAYERS["white"] else "#6e4a2a",
    trim=lambda c: "#f0d9a0" if c != PLAYERS["white"] else "#6e4a2a", course=lambda c: mix(c, "#1a0d14", 0.26 if c != PLAYERS["white"] else 0.18),
    foot=lambda c: mix(c, "#1a0d06", 0.25), finial="#e7b23c", robber="#2b2530", robber_trim="#8a76a0",
    die="#ead9b0", die_pip="#4a1712",
)


def materials():
    m = {}

    def painted(name, bare_sides=False, wear=1.0, gloss=0.5):
        """Gesso and tempera over limewood: worn at the edges, darkened in the hollows."""
        g = Nodes(name)
        v = g.coords()
        grain = g.noise(g.node("Mapping", {"Vector": v, "Scale": (3, 26, 26)}).outputs[0], 1.6, 5, 0.6, 0.6)
        wood = g.mix(grain, "#8a5a2e", "#d2a468")
        brush = g.noise(g.node("Mapping", {"Vector": v, "Scale": (4, 13, 6)}).outputs[0], 2.2, 5, 0.65)
        col = g.attr()
        col = g.mix(g.ramp(brush, 0.3, 0.75, 0.0, 0.38), col, g.mix(0.5, col, "#1a0d06", "MULTIPLY"))
        col = g.mix(g.ramp(brush, 0.52, 0.8, 0.0, 0.22), col, "#ffe9bd", "SOFT_LIGHT")
        chip = g.math("MULTIPLY", g.edges(0.012, 6.0), g.ramp(g.noise(v, 13, 3), 0.42, 0.62), clamp=True)
        col = g.mix(g.math("MULTIPLY", chip, 0.75 * wear), col, wood)
        if bare_sides:
            z = g.node("SeparateXYZ", {0: g.node("NewGeometry").outputs["Normal"]}).outputs[2]
            pz = g.node("SeparateXYZ", {0: g.node("TexCoord").outputs["Object"]}).outputs[2]
            side = g.math("MULTIPLY", g.ramp(z, 0.35, 0.15), g.ramp(pz, 0.0, -0.03))
            col = g.mix(side, col, wood)
        ao = g.hollow(0.10)
        col = g.mix(g.ramp(ao, 0.75, 0.15, 0.0, 0.72), col, g.mix(1.0, col, "#4a2612", "MULTIPLY"))
        # Knife facets plus fine grain.
        knife = g.cells(g.node("Mapping", {"Vector": v, "Scale": (1, 1.7, 1.4)}).outputs[0], 15, "SMOOTH_F1")
        nor = g.bump(knife, 0.42, 0.035)
        nor = g.bump(grain, 0.16, 0.012, nor)
        return g.surface(col, g.ramp(brush, 0.2, 0.8, gloss, gloss + 0.18), normal=nor, Coat_Weight=0.12, Coat_Roughness=0.35)

    m["tile"] = painted("painted relief", True)
    m["paint"] = painted("painted wood")
    m["piece"] = painted("piece lacquer", wear=0.45, gloss=0.36)
    m["mark"] = painted("inlay", wear=0.0)
    m["robber"] = painted("ebonised wood", wear=0.35, gloss=0.3)

    g = Nodes("shadow")
    m["dark"] = g.surface("#120b07", 0.7)

    g = Nodes("water gilding")
    v = g.coords()
    n = g.noise(v, 9, 5, 0.6)
    worn = g.math("MULTIPLY", g.edges(0.012, 5), g.ramp(n, 0.45, 0.62), clamp=True)
    col = g.mix(worn, g.mix(n, "#c98a22", "#ffd56a"), "#7c2413")
    m["gold"] = g.surface(col, g.ramp(n, 0.3, 0.7, 0.24, 0.42), g.math("SUBTRACT", 1.0, worn), g.bump(n, 0.25, 0.02))

    g = Nodes("wax")
    v = g.coords()
    n = g.noise(v, 5, 4)
    m["wax"] = g.surface(g.mix(n, "#8f0f12", "#c4211d"), 0.28, normal=g.bump(n, 0.25, 0.05), Subsurface_Weight=0.15, Subsurface_Radius=(0.05, 0.01, 0.01), Coat_Weight=0.3)

    def timber(name, a, b, scale=1.0, rough=0.42):
        g = Nodes(name)
        v = g.coords()
        warp = g.noise(g.node("Mapping", {"Vector": v, "Scale": (0.5 * scale, 5 * scale, 5 * scale)}).outputs[0], 1.4, 6, 0.6, 1.2)
        fine = g.noise(g.node("Mapping", {"Vector": v, "Scale": (3 * scale, 60 * scale, 60 * scale)}).outputs[0], 1.0, 3, 0.6)
        r = g.node("ObjectInfo").outputs["Random"]
        col = g.mix(g.ramp(warp, 0.3, 0.7), a, b)
        col = g.mix(g.ramp(fine, 0.35, 0.6, 0.45, 0.0), col, "#0c0603")
        col = g.mix(g.math("MULTIPLY", r, 0.35), col, "#120804")
        nor = g.bump(warp, 0.3, 0.02, g.bump(fine, 0.2, 0.006))
        return g.surface(col, g.ramp(warp, 0.3, 0.7, rough, rough + 0.15), normal=nor, Specular_IOR_Level=0.3)

    m["walnut"] = timber("walnut", "#2e180c", "#5a341a", 1.6)
    m["table"] = timber("oak table", "#23150d", "#46301f", 0.55, 0.5)
    m["frame"] = timber("carved frame", "#4a2812", "#86512a", 1.2, 0.36)

    g = Nodes("sea")
    v = g.coords(per_object=False)
    b1 = g.noise(g.node("Mapping", {"Vector": v, "Scale": (1, 3, 1)}).outputs[0], 3, 5, 0.6)
    col = g.mix(g.ramp(b1, 0.3, 0.7), g.attr(), g.mix(1.0, g.attr(), "#5f8f98", "MULTIPLY"))
    chips = g.ramp(g.noise(v, 7, 6, 0.7), 0.66, 0.72)
    col = g.mix(g.math("MULTIPLY", chips, 0.55), col, "#a87a48")
    knife = g.cells(g.node("Mapping", {"Vector": v, "Scale": (1, 1.8, 1)}).outputs[0], 7, "SMOOTH_F1")
    m["sea"] = g.surface(col, 0.36, normal=g.bump(knife, 0.35, 0.05), Coat_Weight=0.25, Coat_Roughness=0.25)

    g = Nodes("tallow")
    m["tallow"] = g.surface("#f0dcae", 0.45, Subsurface_Weight=0.6, Subsurface_Radius=(0.5, 0.25, 0.1), Emission_Color="#ff9a3c", Emission_Strength=0.10)
    g = Nodes("flame")
    m["flame"] = g.out(g.node("Emission", {"Color": "#ffb347", "Strength": 14.0}).outputs[0])
    g = Nodes("parchment")
    v = g.coords()
    n = g.noise(v, 4, 6, 0.65)
    m["parchment"] = g.surface(g.mix(n, "#c9a86c", "#f0dcae"), 0.75, normal=g.bump(n, 0.2, 0.02))
    return m


def token(b, n):
    hot = n in (6, 8)
    if hot:  # wax seal with a pressed, gilded numeral
        rng = np.random.default_rng(n)
        k = rng.uniform(-1, 1, 5)
        rim = [(r * (1 + 0.014 * sum(k[j] * math.sin((j + 2) * a + k[j] * 9) for j in range(5))),) for a in [2 * math.pi * i / 72 for i in range(72)] for r in [0.345]]
        ring = [(rim[i][0] * math.cos(2 * math.pi * i / 72), rim[i][0] * math.sin(2 * math.pi * i / 72)) for i in range(72)]
        vs, fs = [], []
        for d, z in ((0.012, 0.0), (0.0, 0.035), (-0.018, 0.062), (-0.045, 0.07), (-0.068, 0.058), (-0.075, 0.042)):
            vs += [(x, y, z) for x, y in offset(ring, d)]
        for r in range(5):
            fs += [(r * 72 + i, r * 72 + (i + 1) % 72, (r + 1) * 72 + (i + 1) % 72, (r + 1) * 72 + i) for i in range(72)]
        fs.append(tuple(range(5 * 72, 6 * 72)))
        b.add(vs, fs, "#a51518", "wax", True)
        b.at(0, 0.05).text(str(n), 0.33, FONT, "#fff3d6", "bone", 0.040, 0.022)
        pieces.pips(b, n, 0.044, -0.185, "#fff3d6", "bone", 0.022, 0.058, 0.014)
    else:  # turned walnut disc with bone inlay
        b.lathe([(0.31, 0), (0.32, 0.012), (0.32, 0.04), (0.305, 0.055), (0.282, 0.055)], "#4a2a14", 48, "walnut")
        b.lathe([(0.284, 0.03), (0.284, 0.059), (0.264, 0.059), (0.264, 0.03)], "#e7b23c", 48, "gold")
        b.at(0, 0.04).text(str(n), 0.275, FONT, "#fff3d6", "bone", 0.048, 0.016)
        pieces.pips(b, n, 0.052, -0.165, "#fff3d6", "bone", 0.0215, 0.055, 0.008)


def port(b, kind, corners, rng):
    """A moored barge: goods on deck and the rate on a parchment label."""
    for x, y in corners:
        n = math.hypot(x, y)
        a = math.atan2(y, x)
        reach = n - 0.12
        for i in range(int(reach / 0.075)):
            t = 0.20 + i * 0.075
            if t < reach:
                b.at(t * math.cos(a), t * math.sin(a), -0.075, a + 0.05 * math.sin(i * 5)).box(0.06, 0.13, 0.025, "#a9793f")
        for t in (0.34, reach - 0.02):
            for s in (-0.06, 0.06):
                b.at(t * math.cos(a) - s * math.sin(a), t * math.sin(a) + s * math.cos(a), -0.14).lathe([(0.017, 0), (0.017, 0.13)], "#6b4422", 7, smooth=False)
    hull = [(0.40, 0.02), (0.30, 0.17), (0.12, 0.215), (-0.18, 0.21), (-0.34, 0.15), (-0.36, 0.02), (-0.34, -0.12), (-0.18, -0.18), (0.12, -0.185), (0.30, -0.14)]
    z = -0.135
    b.prism(offset(hull, -0.05), z, z + 0.04, "#7a4a24")
    b.prism(hull, z + 0.03, z + 0.11, "#8c4a22", inset=0.012)
    b.prism(offset(hull, -0.035), z + 0.105, z + 0.113, "#c79a5e")
    d = b.at(0, 0, z + 0.113)
    d.at(-0.305, 0.02).lathe([(0.018, 0), (0.015, 0.34)], "#5b3a20", 7, smooth=False)
    d.at(-0.305, 0.02, 0.24).prism([(0, 0), (0, 0.10), (-0.20, 0.05)], -0.006, 0.006, "#b81d22")
    if kind == "any":
        d.at(0.02, 0.02, 0.0).prism([(-0.235, -0.15), (0.235, -0.15), (0.235, 0.15), (-0.235, 0.15)], 0, 0.03, "#f0dcae", "parchment", inset=0.008)
        d.at(0.02, 0.02).text("3:1", 0.20, FONT, "#2a1408", "ink", 0.031, 0.004)
    else:
        pieces.icon3d(d.at(0.0, 0.085, 0, 0, 1.12), kind, LOOK, rng)
        d.at(0.0, -0.165, 0.02).prism([(-0.21, -0.115), (0.21, -0.115), (0.21, 0.095), (-0.21, 0.095)], 0, 0.03, "#f0dcae", "parchment", inset=0.008)
        d.at(0.0, -0.175, 0.02).text("2:1", 0.155, FONT, "#2a1408", "ink", 0.031, 0.004)


def sea(m):
    """One big hexagonal panel cut into rows of scalloped waves, in a gilded frame."""
    R = 5.72
    turn = lambda r: ngon(6, r)

    def h(x, y):
        x, y = x + 0.05 * fbm(x, y, 5, 2), y + 0.07 * fbm(x * 0.8, y * 0.8, 6, 2)
        row = np.floor(y / 0.30)
        u = (x / 0.62 + 0.5 * (row % 2)) % 1 - 0.5
        v = y / 0.30 - row
        arc = v - (0.32 + 0.62 * np.sqrt(np.maximum(0, 1 - (2 * u) ** 2)) * 0.95)
        crest = smoothstep(-0.30, -0.02, arc) * smoothstep(0.09, 0.0, arc)
        tone = 0.5 + 0.5 * fbm(x * 0.7, y * 0.7, 8, 3)
        a, b, c = (np.array(lin(k)) for k in ("#0f4a63", "#1d7185", "#bfd8c4"))
        base = a + (b - a) * tone[..., None]
        return 0.045 * crest, base + (c - base) * (0.44 * smoothstep(0.55, 1.0, crest))[..., None]

    b = Builder()
    kit.relief(b, h, n=190, r=R, depth=0.25, round_edge=0.02, mat="sea")
    b.build("sea", m, (0, 0, -0.17)).rotation_euler.z = math.pi / 6  # flat sides up and down, like the land
    f = Builder()
    ring = lambda r0, r1, z0, z1, mat, col: [
        f.add([(*p, z) for z in (z0, z1) for r in (r0, r1) for p in turn(r)],
              [(12 + i, 18 + i, 18 + (i + 1) % 6, 12 + (i + 1) % 6) for i in range(6)]
              + [(6 + i, 6 + (i + 1) % 6, 18 + (i + 1) % 6, 18 + i) for i in range(6)]
              + [(i, 12 + i, 12 + (i + 1) % 6, (i + 1) % 6) for i in range(6)], col, mat)]
    ring(5.70, 5.80, -0.4, 0.02, "gold", "#e7b23c")
    ring(5.78, 6.20, -0.4, 0.06, "frame", "#5a3418")
    ring(6.12, 6.32, -0.4, 0.00, "frame", "#5a3418")
    # Carved beads and lozenges along the frame.
    hx = turn(5.99)
    for i in range(6):
        (ax, ay), (bx, by) = hx[i], hx[(i + 1) % 6]
        ang = math.atan2(by - ay, bx - ax)
        for k in range(1, 24):
            t = k / 24
            p = f.at(ax + (bx - ax) * t, ay + (by - ay) * t, 0.055, ang)
            if k % 2:
                p.prism([(-0.155, 0), (0, -0.13), (0.155, 0), (0, 0.13)], 0, 0.045, "#e7b23c", "gold", inset=0.03)
            else:
                p.at(0, 0, 0.0).ball((0.065, 0.065, 0.05), "#7a1c18", 10, "paint")
        f.at(ax, ay, 0.05).lathe([(0.17, 0), (0.16, 0.05), (0.10, 0.075), (0.09, 0.055), (0, 0.10)], "#e7b23c", 20, "gold")
    f.build("sea.frame", m, bevel=0.012)


def table(m, phone):
    for i in range(-9, 10):
        b = Builder()
        L0 = 40
        rng = np.random.default_rng(i + 50)
        w = 1.55
        b.at(rng.uniform(-3, 3), 0, 0).box(L0, w - 0.03, 0.4, "#3a2010", "table")
        b.build(f"table.plank.{i}", m, (0, i * w, -0.82 + rng.uniform(-0.012, 0.012)), bevel=0.03)
    z = -0.41

    def candle(x, y, h, r, i):
        b = Builder()
        b.lathe([(r * 2.1, 0), (r * 2.2, 0.05), (r * 2.0, 0.09), (r * 1.2, 0.10), (r * 1.15, 0.2), (r * 1.5, 0.24), (r * 1.5, 0.28)], "#e7b23c", 40, "gold")
        b.at(0, 0, 0.26).lathe([(r, 0), (r * 0.98, h - 0.05), (r * 1.02, h), (r * 0.8, h - 0.02), (0, h - 0.07)], "#f0dcae", 28, "tallow", wobble=lambda a, zz: 1 + 0.03 * math.sin(3 * a + i))
        for a, k in ((0.4, 0.5), (2.2, 0.75), (4.4, 0.35), (5.3, 0.6)):
            b.at(r * 0.97 * math.cos(a), r * 0.97 * math.sin(a), 0.26 + h - 0.02).tube([(0, 0, 0), (0.01, 0, -h * k * 0.5), (0, 0, -h * k)], [0.035, 0.03, 0.045], "#f0dcae", "tallow")
        b.at(0, 0, 0.26 + h - 0.08).tube([(0, 0, 0), (0.01, 0, 0.12)], 0.012, "#120b07", "dark")
        fl = Builder()
        fl.lathe([(0, 0), (0.045, 0.05), (0.055, 0.11), (0.03, 0.2), (0, 0.30)], "#ffffff", 16, "flame")
        o = b.build(f"candle.{i}", m, (x, y, z))
        f = fl.build(f"flame.{i}", m, (0, 0, 0.26 + h), parent=o)
        f.visible_shadow = False
        light("POINT", f"candle light {i}", (x, y, z + h + 0.6), 95, "#ff9a45", 0.09)

    def coins(x, y, i):
        rng = np.random.default_rng(i)
        for k in range(7):
            c = Builder()
            c.lathe([(0.15, 0), (0.155, 0.01), (0.155, 0.025), (0.14, 0.032), (0.125, 0.026), (0, 0.026)], "#e7b23c", 28, "gold")
            stack = k < 4
            px, py = (0.02 * rng.uniform(-1, 1), 0.02 * rng.uniform(-1, 1)) if stack else (rng.uniform(-0.55, 0.55), rng.uniform(-0.5, -0.2))
            c.build(f"coin.{i}.{k}", m, (x + px, y + py, z + (k * 0.034 if stack else 0)))

    def dice(x, y):
        for j, (dx, dy, a, f) in enumerate(((0, 0, 0.35, (5, 3, 1)), (0.55, 0.16, -0.5, (3, 6, 2)))):
            b = Builder()
            pieces.die(b.at(rz=a), f, LOOK)
            b.build(f"die.{j}", m, (x + dx, y + dy, z), bevel=0.035, segments=3)

    if phone:
        candle(-3.75, 6.55, 0.9, 0.20, 0)
        candle(-3.05, 6.95, 0.55, 0.17, 1)
        dice(2.9, -5.75)
        coins(3.6, 6.3, 1)
    else:
        candle(-7.15, 3.95, 1.0, 0.22, 0)
        candle(-6.45, 4.55, 0.6, 0.18, 1)
        candle(7.25, 4.45, 0.75, 0.2, 2)
        dice(6.55, -4.35)
        coins(-6.95, -4.0, 1)


def main():
    a = stage.args()
    stage.reset()
    m = materials()
    m["bone"] = m["ink"] = None
    g = Nodes("bone")
    m["bone"] = g.surface("#fff3d6", 0.35, Emission_Color="#fff0d0", Emission_Strength=0.12)
    g = Nodes("ink")
    m["ink"] = g.surface("#2a1408", 0.6)
    board.sculpted_tiles(LOOK, m, n=60, r=0.968, depth=0.2, round_edge=0.035)
    board.tokens(token, m, 0.004)
    board.put_pieces(LOOK, m, -0.004, bevel=0.008)
    board.put_ports(port, m)
    sea(m)
    table(m, a.view == "phone")
    world("#27324a", "#4a3626", 0.55)
    light("AREA", "candle glow", (-7.5, 7.0, 7.5), 1250, "#ffb066", 1.6)
    light("AREA", "window dusk", (9, -3, 11), 650, "#8fb0e8", 6.0)
    light("AREA", "bounce", (0, -9, 9), 330, "#ffcf98", 7.0)
    stage.shoot("retablo", a, 32, exposure=1.15 if a.view == "phone" else 1.0, look="AgX - Medium High Contrast")


main()
