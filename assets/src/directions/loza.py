"""Direction 3, "Loza": glazed earthenware and gold lustre on a pale stone table, in morning sun."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

from common import board, layout, pieces, stage
from common.kit import Builder, edge_distance, fbm, foil, lin, mix, ngon, offset, smoothstep
from common.shading import Nodes, light, world

FONT = "Caudex-Bold.ttf"
PLAYERS = dict(red="#c4212b", blue="#1f55b8", white="#fbf7ec", gold="#f5b21a")
COBALT, TIN = "#17357e", "#f8f4e9"
LOOK = dict(
    round=True, dome=True,
    pines=["#1f7a5c", "#2f8f63", "#186a5c"], pine_tip="#b9d98a", oaks=["#4f9a4a", "#6aa84a", "#3f8c56"],
    forest=["#2c6e50", "#4b8f63"], trunk="#7a4b2c", cut="#e8c793",
    pasture=["#9ccb7c", "#c2e09a"], bush="#5fae5e", bank="#f1e3bd", water="#3fb0c4", wool="#fffaf0", skin="#3b3230",
    fields=["#f0ad2c", "#f7c552", "#e89a1c"], furrow="#b86a12", track="#dca043", sheaf="#ffd569", band="#c4532a",
    hills=["#c0613c", "#d0744a", "#dd8a5c", "#e8a273", "#f0b88c"], bricks=["#b8452c", "#cf6040", "#a23a28"],
    rock=["#48629a", "#8fa6cf"], snow="#ffffff", ore="#7f8fb0", stone="#f4e6cd",
    desert=["#e3c08a", "#f7e4bd"], dark="#2a2422", wall="#fbf6e8", mill_roof="#c4532a", sail="#ffffff",
    players=PLAYERS, marks=dict(red="#fff3d8", blue="#fff3d8", white=COBALT, gold="#7a2a14"),
    wall_of=lambda c: "#fbf6ea" if c != PLAYERS["white"] else "#8f9bb4",
    trim=lambda c: "#fff6e2" if c != PLAYERS["white"] else COBALT, course=lambda c: mix(c, "#1a0d14", 0.26 if c != PLAYERS["white"] else 0.18),
    foot=lambda c: c, finial="#e8b23a", robber="#24222a", robber_trim="#8a84a0", die="#fdf9ef", die_pip=COBALT,
)


def materials():
    m = {}

    def glaze(name, gloss=0.10, breaks=0.8, bare=False):
        """Glaze thins to pale clay on edges and pools darker in the hollows."""
        g = Nodes(name)
        v = g.coords()
        n = g.noise(v, 3.2, 4, 0.55)
        base = g.attr()
        deep = g.mix(0.85, base, base, "MULTIPLY")
        col = g.mix(g.ramp(n, 0.35, 0.75, 0.0, 0.35), base, deep)
        col = g.mix(g.ramp(g.hollow(0.13), 0.8, 0.2, 0.0, 0.85), col, deep)
        col = g.mix(g.math("MULTIPLY", g.edges(0.022, 5.0), breaks, clamp=True), col, g.mix(0.6, base, "#fff1d6"))
        specks = g.math("MULTIPLY", g.ramp(g.cells(v, 34), 0.13, 0.08), g.ramp(g.noise(v, 9, 2), 0.5, 0.6))
        col = g.mix(g.math("MULTIPLY", specks, 0.5), col, "#5a3418")
        rough = gloss
        if bare:  # the foot of each tile is raw biscuit
            pz = g.node("SeparateXYZ", {0: g.node("TexCoord").outputs["Object"]}).outputs[2]
            foot = g.ramp(g.math("ADD", pz, g.math("MULTIPLY", n, 0.05)), -0.055, -0.085)
            col = g.mix(foot, col, "#d9a878")
            rough = g.math("ADD", gloss, g.math("MULTIPLY", foot, 0.6))
        nor = g.bump(n, 0.10, 0.06)
        return g.surface(col, rough, normal=nor, Coat_Weight=0.6, Coat_Roughness=0.04, Subsurface_Weight=0.05, Subsurface_Radius=(0.04, 0.03, 0.02))

    m["tile"] = glaze("glazed relief", 0.24, 0.6, True)
    m["paint"] = glaze("glaze", 0.16)
    m["piece"] = glaze("piece glaze", 0.07, 0.35)
    m["mark"] = glaze("overglaze", 0.12, 0.0)
    m["robber"] = glaze("tenmoku", 0.10, 0.5)
    m["sea"] = glaze("sea glaze", 0.14, 0.0)
    m["dark"] = Nodes("shadow").surface("#2a2422", 0.5)

    g = Nodes("lustre")
    v = g.coords()
    n = g.noise(v, 6, 4)
    m["gold"] = g.surface(g.mix(n, "#d1882a", "#f7cf6e"), g.ramp(n, 0.3, 0.7, 0.16, 0.30), 1.0)

    g = Nodes("limestone")
    v = g.coords(per_object=False)
    big, fine = g.noise(v, 0.35, 6, 0.6), g.noise(v, 7, 8, 0.7)
    col = g.mix(g.ramp(big, 0.35, 0.7), "#d8cbb5", "#ece3d2")
    col = g.mix(g.ramp(fine, 0.55, 0.75, 0.0, 0.3), col, "#b9a688")
    pits = g.ramp(g.cells(v, 5.5), 0.10, 0.04)
    col = g.mix(g.math("MULTIPLY", pits, 0.35), col, "#a08c6c")
    m["table"] = g.surface(col, 0.62, normal=g.bump(fine, 0.12, 0.02))

    g = Nodes("linen")
    v = g.coords(per_object=False)
    wx = g.node("TexWave", {"Vector": v, "Scale": 22.0, "Distortion": 0.6, "Detail": 2.0}, bands_direction="X").outputs[1]
    wy = g.node("TexWave", {"Vector": v, "Scale": 22.0, "Distortion": 0.6, "Detail": 2.0}, bands_direction="Y").outputs[1]
    weave = g.math("MULTIPLY", wx, wy)
    m["linen"] = g.surface(g.mix(weave, g.mix(0.35, g.attr(), "#8d8672", "MULTIPLY"), g.attr()), 0.9, normal=g.bump(weave, 0.35, 0.02))
    return m


def token(b, n):
    hot = n in (6, 8)
    r, ground, figure = (0.36, "#17357e", "#ffffff") if hot else (0.32, "#fbf7ec", "#17357e")
    ring = foil(4, r, 0.13, 96, math.pi / 4)
    b.prism(ring, 0.0, 0.050, "#e8b23a", "gold", inset=0.014)
    b.prism(offset(ring, -0.030 if hot else -0.020), 0.03, 0.064, ground, "piece", inset=0.012)
    b.at(0, 0.045).text(str(n), 0.32 if hot else 0.28, FONT, figure, "mark", 0.063, 0.006)
    pieces.pips(b, n, 0.063, -0.165 if hot else -0.15, "#ffd36a" if hot else figure, "mark", 0.0245, 0.058, 0.006)


def port(b, kind, corners, rng):
    """A thrown dish as a boat, joined to its two corners by a line of white beads."""
    z = -0.10
    for x, y in corners:
        n = math.hypot(x, y)
        for i in range(12):
            t = 0.27 + i * 0.088
            if t < n - 0.13:
                b.at(x / n * t, y / n * t, z).ball((0.036, 0.036, 0.03), TIN, 14)
    hull = [(0.40 * math.copysign(abs(math.cos(a)) ** 0.8, math.cos(a)), 0.02 + 0.255 * math.sin(a)) for a in [2 * math.pi * i / 48 for i in range(48)]]
    b.prism(offset(hull, -0.04), z - 0.03, z + 0.05, "#d9a878", "paint")
    b.prism(hull, z + 0.02, z + 0.09, "#e8b23a", "gold", inset=0.012)
    b.prism(offset(hull, -0.025), z + 0.06, z + 0.10, TIN, "piece", inset=0.01)
    d = b.at(0, 0, z + 0.10)
    if kind == "any":
        d.at(0, 0.02).text("3:1", 0.225, FONT, COBALT, "mark", 0.001, 0.006)
    else:
        pieces.icon3d(d.at(0, 0.15, 0, 0, 0.95), kind, LOOK, rng)
        d.at(0, -0.095).text("2:1", 0.175, FONT, COBALT, "mark", 0.001, 0.006)


def plate(m):
    """The sea is one great dish. White lines echo the coast, as on old charts."""
    seg, rings = 720, 230
    r = np.linspace(0, 5.17, rings)
    a = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    rr, aa = np.meshgrid(r, a, indexing="ij")
    x, y = rr * np.cos(aa), rr * np.sin(aa)
    shore = np.min([-edge_distance(x - layout.centre(t)[0], y - layout.centre(t)[1]) for t, _, _ in layout.TILES], axis=0)
    wob = shore + 0.05 * fbm(x * 1.3, y * 1.3, 4, 3)
    c = [np.array(lin(k)) for k in ("#58bcc6", "#1f63ad", "#142f7a", "#eef6f2")]
    t1, t2 = smoothstep(0.0, 0.5, wob)[..., None], smoothstep(0.4, 1.25, wob)[..., None]
    col = c[0] + (c[1] - c[0]) * t1
    col = col + (c[2] - col) * t2
    for k, at in enumerate((0.17, 0.33, 0.52, 0.75, 1.02)):
        dash = smoothstep(-0.55, -0.25, fbm(aa * 9 + k * 7, rr * 0.7 + k, 9 + k, 2))
        line = smoothstep(0.020 - 0.002 * k, 0.006, np.abs(wob - at)) * (0.85 - 0.13 * k) * dash
        col = col + (c[3] - col) * line[..., None]
    z = 0.012 * np.sin(rr * 21) + 0.02 * fbm(x, y, 3, 2) + 0.17 * smoothstep(4.9, 5.17, rr)
    vs = np.c_[x.ravel(), y.ravel(), z.ravel()]
    fs = [(i * seg + j, (i + 1) * seg + j, (i + 1) * seg + (j + 1) % seg, i * seg + (j + 1) % seg) for i in range(rings - 1) for j in range(seg)]
    b = Builder()
    b.add([tuple(map(float, v)) for v in vs], fs, [tuple(k) for k in col.reshape(-1, 3)], "sea", True)
    b.build("sea", m, (0, 0, -0.17))

    f = Builder()
    f.lathe([(4.6, -0.52), (5.15, -0.50), (5.79, -0.06), (5.86, -0.01), (5.83, 0.045), (5.76, 0.055), (5.26, 0.02), (5.17, 0.0), (5.14, -0.06)], TIN, 200, "piece", cap=False)
    f.lathe([(5.76, 0.050), (5.79, 0.066), (5.84, 0.056), (5.87, 0.0)], "#e8b23a", 200, "gold", cap=False)
    f.lathe([(5.145, -0.03), (5.155, 0.012), (5.19, 0.024), (5.23, 0.014)], "#e8b23a", 200, "gold", cap=False)
    # Painted border: cobalt leaves along a lustre stem.
    mid, n = 5.50, 36
    f.stroke([((mid + 0.085 * math.sin(n / 2 * t)) * math.cos(t), (mid + 0.085 * math.sin(n / 2 * t)) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 900, endpoint=False)], 0.050, 0.030, COBALT, True, mat="mark")
    leaf = [(0.0, 0.0), (0.05, 0.055), (0.13, 0.075), (0.22, 0.045), (0.29, 0.0), (0.22, -0.045), (0.13, -0.075), (0.05, -0.055)][::-1]
    for i in range(n):
        t = 2 * math.pi * (i + 0.5) / n
        s = 1 if i % 2 else -1
        x, y = (mid - s * 0.13) * math.cos(t), (mid - s * 0.13) * math.sin(t)
        p = f.at(x, y, 0.0, t + math.pi / 2, 1.3)
        if i % 3 == 0:
            p.prism(ngon(20, 0.075), 0.03, 0.056, "#e8b23a", "gold", inset=0.008)
            for k in range(6):
                p.at(0.115 * math.cos(k * math.pi / 3), 0.115 * math.sin(k * math.pi / 3)).prism(ngon(10, 0.022), 0.03, 0.054, COBALT, "mark")
        else:
            for turn in (0.0, math.pi):
                p.at(rz=turn + s * 0.25).prism(leaf, 0.03, 0.054, COBALT if i % 3 == 1 else "#2f86b5", "mark")
    f.build("sea.dish", m)


def table(m, phone):
    b = Builder()
    b.box(60, 60, 0.4, "#e6dccb", "table")
    b.build("table", m, (0, 0, -0.92))
    z = -0.52
    # Linen runner under the dish, with a woven stripe.
    w, n = (4.6, 60) if not phone else (4.0, 60)
    c = Builder()
    vs, cols, fs = [], [], []
    cols_n = 81
    for i in range(n + 1):
        for j in range(cols_n):
            u, v = j / (cols_n - 1) * 2 - 1, i / n * 2 - 1
            x, y = (v * 14, u * w) if not phone else (u * w, v * 24)
            vs.append((x + 0.03 * math.sin(y * 3), y + 0.05 * math.sin(x * 1.3), 0.012 + 0.018 * (1 + float(fbm(np.array(x * 0.7), np.array(y * 0.7), 77, 2)))))
            stripe = 0.80 < abs(u) < 0.835 or 0.86 < abs(u) < 0.875
            cols.append(lin("#4a6fae" if stripe else "#f3ecdc"))
    for i in range(n):
        for j in range(cols_n - 1):
            a = i * cols_n + j
            q = (a, a + 1, a + 1 + cols_n, a + cols_n)
            fs.append(q[::-1] if not phone else q)
    c.add(vs, fs, cols, "linen", True)
    c.build("linen", m, (0, 0, z))

    def bowl(x, y, r, fill, i):
        b = Builder()
        b.lathe([(r * 0.45, 0), (r * 0.5, 0.04), (r * 0.95, r * 0.62), (r, r * 0.68), (r * 0.93, r * 0.68), (r * 0.80, r * 0.42)], TIN, 48, "piece")
        b.lathe([(r * 0.965, r * 0.672), (r * 0.985, r * 0.705), (r * 0.95, r * 0.705), (r * 0.93, r * 0.68)], "#e8b23a", 48, "gold", cap=False)
        b.at(0, 0, r * 0.42).lathe([(r * 0.82, 0), (r * 0.4, 0.05), (0, 0.06)], fill, 40, "paint")
        rng = np.random.default_rng(i)
        for k in range(16):
            a, q = rng.uniform(0, 6.28), r * 0.62 * math.sqrt(rng.random())
            b.at(q * math.cos(a), q * math.sin(a), r * 0.42 + 0.09, a).ball((0.11, 0.085, 0.085), mix(fill, "#2a3a14", rng.random() * 0.45), 14, "paint")
        b.build(f"bowl.{i}", m, (x, y, z + 0.03))

    def dice(x, y):
        for j, (dx, dy, a, f) in enumerate(((0, 0, 0.3, (5, 3, 1)), (0.56, 0.2, -0.45, (3, 6, 2)))):
            b = Builder()
            pieces.die(b.at(rz=a), f, LOOK, 0.38)
            b.build(f"die.{j}", m, (x + dx, y + dy, z + 0.045), bevel=0.06, segments=4)

    if phone:
        bowl(-3.35, 7.1, 0.75, "#8ea32e", 0)
        dice(2.7, -6.1)
    else:
        bowl(-6.75, 3.95, 0.82, "#8ea32e", 0)
        dice(6.35, -4.3)

    # An olive branch outside the window: only its shadow is seen.
    sun = np.array((-6.5, 6.0, 9.5))
    g = Builder()
    rng = np.random.default_rng(5)
    twigs = [((-9.5, 1.5), (-5.2, -4.6)), ((9.5, 6.2), (5.9, 1.2)), ((-10, 7.2), (-4.6, 5.8))] if not phone else [((-7, -4), (-1.0, -8.6)), ((6.5, 10), (1.5, 6.8))]
    for (x0, y0), (x1, y1) in twigs:
        g.stroke([(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + 0.4 * math.sin(3 * t)) for t in np.linspace(0, 1, 20)], 0, 0.10, "#000000", mat="dark")
        for t in np.linspace(0.05, 1, 17):
            for s in (-1, 1):
                a = math.atan2(y1 - y0, x1 - x0) + s * rng.uniform(0.5, 1.1)
                p = g.at(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + 0.4 * math.sin(3 * t), 0, a, 4.0 * rng.uniform(0.8, 1.15))
                p.shape([(0, 0), (0.07, -0.032), (0.18, -0.036), (0.29, 0), (0.18, 0.036), (0.07, 0.032)], 0, "#000000", "dark")
    h = 4.0
    o = g.build("branch", m, tuple(sun / sun[2] * (h - z)) [:2] + (h,))
    o.visible_camera = o.visible_glossy = o.visible_diffuse = False


def main():
    a = stage.args()
    stage.reset()
    m = materials()
    board.sculpted_tiles(LOOK, m, n=72, r=0.972, depth=0.17, round_edge=0.06)
    board.tokens(token, m, 0.012)
    board.put_pieces(LOOK, m, 0.0, bevel=0.018, segments=3)
    board.put_ports(port, m)
    plate(m)
    table(m, a.view == "phone")
    world("#cfe2f7", "#fff4e2", 0.62)
    light("SUN", "morning sun", (-6.5, 6.0, 9.5), 3.6, "#fff0d6", 0.035)
    light("AREA", "window", (-9, 7, 10), 380, "#eaf3ff", 5.0)
    stage.shoot("loza", a, 32, exposure=-0.12, look="AgX - Medium High Contrast")


main()
