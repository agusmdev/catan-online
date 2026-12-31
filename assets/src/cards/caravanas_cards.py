"""The chronicles: a green border and a calm band of vellum below the picture, where the interface lays the two dice.

No words: the interface writes the names. The band goes from -0.690 to -0.385, and nothing is drawn within 0.30 of its middle."""
import math

from development import SKIN, back, eye, tree
from kit import CARD, CREAM, CUT, GOLD, GOLD_DARK, INK, LEAF, PANEL, STEEL_LIT, TEAL, VELLUM, VERMILION, WALL, WALL_SHADE, WOOD, WOOD_DARK, arc, art, bands, circle, curve, paper, place, rect, scallop, star, straps
from shared.resources import sign

GREEN, NIGHT, WATER, FOAM, FLAME = "#1c5a4c", "#2b437f", "#36508c", "#a6d6d0", "#f3c64a"
LOW = -0.385
TOP = PANEL[3]


def chronicle(stripes, picture):
    def draw(p):
        paper(p, GREEN, VELLUM)
        window = (PANEL[0], LOW, PANEL[2], TOP)
        p.clip(rect(*window))
        bands(p, window, stripes)
        picture(p)
        p.end()
        p.fill(rect(PANEL[0], PANEL[1], PANEL[2], LOW), "#f4e4bc", 0)
        for s in (-1, 1):
            p.fill([(s * 0.358, -0.470), (s * 0.403, -0.5375), (s * 0.358, -0.605), (s * 0.313, -0.5375)], VERMILION, 0.014)
        p.line([(PANEL[0], LOW), (PANEL[2], LOW)], 0.036, round_ends=False)
        p.line([(PANEL[0], LOW), (PANEL[2], LOW)], 0.014, GOLD, round_ends=False)
        p.line(rect(*PANEL), 0.036, INK, True)
        p.line(rect(*PANEL), 0.014, GOLD, True)
    return draw


def swell(p, y, col=FOAM, w=0.024, phase=0.0, high=0.030):
    p.line([(-0.46 + 0.02 * i, y + high * abs(math.sin((0.02 * i + phase) * math.pi / 0.18))) for i in range(47)], w, col)


def curl(p, x, y, r, tail, col=CREAM, flip=1):
    """A breath of wind: a long line that rolls up at its end."""
    roll = [(x + (r - r * 0.72 * k / 22) * math.cos(-math.pi / 2 + 0.29 * k), y + r + flip * (r - r * 0.72 * k / 22) * math.sin(-math.pi / 2 + 0.29 * k) - (r if flip < 0 else 0) * 2) for k in range(23)]
    p.line([(x - tail, roll[0][1])] + roll, 0.050, INK)
    p.line([(x - tail, roll[0][1])] + roll, 0.024, col)


# ---- the pictures: from -0.385 to 0.690 ----
def fair_wind(p):
    """A ship from the side, with all the wind in its one sail."""
    curl(p, -0.02, 0.500, 0.070, 0.46)
    curl(p, -0.255, 0.335, 0.055, 0.25)
    straps(p, [[(-0.02, -0.16), (-0.02, 0.430)]], 0.030, WOOD_DARK)
    sail = curve([(-0.02, 0.400), (0.20, 0.350), (0.335, 0.150), (0.285, -0.060), (-0.02, -0.085), (0.085, 0.150)], 9)
    p.fill(sail, CREAM)
    p.clip(sail)
    for a in (0.27, 0.03):
        p.fill([(-0.1, a), (0.5, a - 0.045), (0.5, a - 0.125), (-0.1, a - 0.080)], VERMILION, 0)
    p.end()
    p.line(sail, closed=True)
    p.fill([(-0.02, 0.500), (0.150, 0.470), (-0.02, 0.425)], FLAME)
    hull = curve([(-0.345, -0.030), (-0.300, -0.190), (-0.120, -0.275), (0.140, -0.275), (0.300, -0.190), (0.390, -0.010)], 8, closed=False)
    p.fill(hull + [(0.285, -0.120), (-0.235, -0.120)], WOOD)
    p.line([(-0.300, -0.175), (0.300, -0.175)], 0.020, FLAME, round_ends=False)
    for x in (-0.14, 0.0, 0.14):
        p.disc(x, -0.222, 0.018, INK, 0)
    p.fill(rect(-0.5, -0.5, 0.5, -0.262), WATER, 0)
    swell(p, -0.268, INK, 0.044)
    swell(p, -0.268)
    swell(p, -0.345, "#5b78bd", 0.022, 0.09)


def drop(p, x, y, s=1.0):
    p.fill(place(curve([(0, 0.072), (0.034, -0.008), (0, -0.040), (-0.034, -0.008)], 6), x, y, s), "#cfeaf0", 0.014)


def soft_rain(p):
    """A wide cloud, and under it wheat and a sheep that do not mind."""
    p.fill(curve([(-0.5, -0.06), (-0.2, 0.03), (0.15, -0.02), (0.5, 0.05), (0.5, -0.5), (-0.5, -0.5)], 8), "#a9c961")
    for x, h in ((-0.350, 0.33), (-0.225, 0.40), (-0.100, 0.34)):
        sign(p, "wheat", x, -0.150 + h * 0.10, h)
    sign(p, "wool", 0.195, -0.130, 0.370)
    cloud = scallop(0.0, 0.425, 0.340, 9, 0.11, 0.165)
    p.fill(cloud, "#eef3f6")
    p.clip(cloud)
    p.fill(scallop(0.05, 0.345, 0.360, 9, 0.11, 0.130), "#b9cbdb", 0)
    p.end()
    p.line(cloud, closed=True)
    for x, y in ((-0.29, 0.185), (-0.155, 0.115), (-0.02, 0.190), (0.115, 0.120), (0.250, 0.185), (0.365, 0.105), (-0.385, 0.090)):
        drop(p, x, y)


def deep_vein(p):
    """The hill cut open: a shaft with a lamp, and the vein that shines to its end."""
    hill = curve([(-0.60, 0.215), (-0.30, 0.330), (0.0, 0.400), (0.30, 0.320), (0.60, 0.205)], 8, closed=False) + [(0.6, -0.5), (-0.6, -0.5)]
    p.fill(hill, "#a8603c")
    p.clip(hill)
    for y, col in ((0.145, "#8d4a30"), (-0.090, "#6f3a2a"), (-0.270, "#523043")):
        p.fill(curve([(-0.6, y), (-0.25, y + 0.035), (0.10, y - 0.02), (0.6, y + 0.03)], 6, closed=False) + [(0.6, -0.5), (-0.6, -0.5)], col, 0.016)
    vein = [(-0.5, 0.030), (-0.335, 0.085), (-0.215, -0.010), (-0.060, 0.030), (0.080, -0.115), (0.235, -0.080), (0.330, -0.225), (0.5, -0.205), (0.5, -0.330), (0.300, -0.345), (0.205, -0.205), (0.050, -0.240), (-0.080, -0.095), (-0.235, -0.130), (-0.350, -0.030), (-0.5, -0.080)]
    p.fill(vein, "#5f77b0")
    for tri, col in (((0, 1, 2, 14), "#b9c8e8"), ((2, 3, 12, 13), "#8ea3d3"), ((3, 4, 12), "#e6edf8"), ((4, 5, 10, 11), "#b9c8e8"), ((6, 7, 8, 9), "#e6edf8")):
        p.fill([vein[i] for i in tri], col, 0.012)
    p.end()
    p.fill(rect(-0.075, 0.045, 0.075, 0.385), INK, 0)
    p.fill(rect(-0.058, 0.045, 0.058, 0.385), "#2a1a20", 0)
    straps(p, [[(-0.105, 0.030), (-0.105, 0.500)], [(0.105, 0.030), (0.105, 0.500)], [(-0.165, 0.495), (0.165, 0.495)]], 0.034, "#d99a55")
    p.disc(0, 0.500, 0.050, WOOD)
    p.disc(0, 0.500, 0.018, INK, 0)
    p.line([(0, 0.450), (0, 0.270)], 0.016, CREAM)
    p.disc(0, 0.195, 0.066, "#7a5a28", 0)
    p.fill([(-0.040, 0.255), (0.040, 0.255), (0.052, 0.145), (-0.052, 0.145)], FLAME)
    p.line([(-0.052, 0.255), (0.052, 0.255)], 0.026)
    tree(p, -0.330, 0.300, 0.9, VERMILION)
    tree(p, 0.330, 0.300, 0.75, TEAL)


def road_crew(p):
    """A barrow with logs and bricks on a road half laid, and the tools beside it."""
    way = [(-0.5, -0.5), (-0.5, -0.170), (0.5, -0.060), (0.5, -0.5)]
    p.fill(way, "#d9b98a")
    p.clip(way)
    for r in range(4):
        for i in range(-1, 5):
            x, y = -0.48 + i * 0.165 + (0.08 if r % 2 else 0) - r * 0.03, -0.235 - r * 0.095
            p.fill([(x, y), (x + 0.150, y + 0.0165), (x + 0.150, y - 0.065), (x, y - 0.0815)], "#f4e2b4", 0.014)
    p.end()
    straps(p, [[(0.385, -0.100), (0.260, 0.480)]], 0.034, "#d99a55")
    p.fill(place([(-0.085, 0), (0.085, 0), (0.085, -0.05), (0.070, -0.135), (0, -0.190), (-0.070, -0.135), (-0.085, -0.05)], 0.392, -0.085, 1, 0.21), "#a9bbdf")
    straps(p, [[(-0.02, -0.020), (0.300, 0.115)]], 0.032, WOOD_DARK)
    for x, y in ((-0.170, 0.235), (-0.085, 0.330), (0.0, 0.235)):  # logs, their ends to us
        p.disc(x, y, 0.074, CUT)
        p.disc(x, y, 0.030, None, 0.014, line=WOOD)
    for x, y in ((-0.350, 0.165), (-0.350, 0.245), (-0.310, 0.325)):
        p.fill(rect(x, y, x + 0.120, y + 0.080), "#c9402a", 0.016)
    p.fill([(-0.400, 0.170), (0.120, 0.170), (0.060, -0.075), (-0.330, -0.075)], WOOD)
    for y in (0.090, 0.008):
        p.line([(-0.375, y), (0.095, y)], 0.014, WOOD_DARK, round_ends=False)
    p.disc(-0.180, -0.120, 0.120, "#d99a55")
    for k in range(3):
        a = math.pi * k / 3 + 0.4
        p.line([(-0.180 - 0.11 * math.cos(a), -0.120 - 0.11 * math.sin(a)), (-0.180 + 0.11 * math.cos(a), -0.120 + 0.11 * math.sin(a))], 0.018)
    p.disc(-0.180, -0.120, 0.034, GOLD, 0.016)


def merchantmen(p):
    """Two ships at the quay with their sails furled, and the crane that unloads them."""
    for x, y, s, col in ((-0.215, 0.030, 0.80, TEAL), (0.130, -0.030, 1.0, VERMILION)):
        at = lambda q: place(q, x, y, s)
        straps(p, [at([(0, 0), (0, 0.560)])], 0.026 * s, WOOD_DARK)
        p.fill(at([(0, 0.620), (0.150, 0.585), (0, 0.545)]), col, 0.018)
        p.line(at([(0, 0.52), (-0.245, 0.04)]), 0.012)
        p.line(at([(0, 0.52), (0.245, 0.04)]), 0.012)
        p.fill(at(curve([(-0.190, 0.390), (0.0, 0.360), (0.190, 0.390), (0.180, 0.450), (0.0, 0.435), (-0.180, 0.450)], 5)), CREAM, 0.018)
        for k in (-0.115, 0.115):
            p.line(at([(k, 0.365), (k, 0.450)]), 0.014)
        hull = curve([(-0.300, 0.105), (-0.255, -0.060), (-0.110, -0.130), (0.110, -0.130), (0.255, -0.060), (0.300, 0.105)], 7, closed=False)
        p.fill(at(hull + [(0.215, 0.035), (-0.215, 0.035)]), WOOD)
        p.line(at([(-0.262, -0.020), (0.262, -0.020)]), 0.022, col, round_ends=False)
    p.fill(rect(-0.5, -0.5, 0.5, -0.115), WATER, 0)
    swell(p, -0.118, INK, 0.040)
    swell(p, -0.118)
    p.fill(rect(-0.5, -0.5, 0.5, -0.225), WALL)
    for i in range(6):
        p.line([(-0.40 + 0.165 * i, -0.225), (-0.40 + 0.165 * i, -0.300)], 0.014, "#8a6a3c", round_ends=False)
    p.line([(-0.5, -0.300), (0.5, -0.300)], 0.014, "#8a6a3c", round_ends=False)
    p.fill(rect(-0.395, -0.225, -0.235, -0.075), "#d99a55")
    p.line([(-0.395, -0.225), (-0.235, -0.075)], 0.016, WOOD_DARK)
    p.line([(-0.395, -0.075), (-0.235, -0.225)], 0.016, WOOD_DARK)
    p.fill(curve([(-0.170, -0.225), (-0.195, -0.150), (-0.150, -0.095), (-0.105, -0.095), (-0.060, -0.150), (-0.085, -0.225)], 5), CREAM)
    p.line([(-0.155, -0.112), (-0.100, -0.112)], 0.022, VERMILION)
    for x in (0.235, 0.355):
        p.fill(curve([(x - 0.050, -0.225), (x - 0.062, -0.150), (x - 0.050, -0.075), (x + 0.050, -0.075), (x + 0.062, -0.150), (x + 0.050, -0.225)], 5), WOOD)
        for y in (-0.115, -0.185):
            p.line([(x - 0.056, y), (x + 0.056, y)], 0.016, STEEL_LIT, round_ends=False)


def pilgrim(p, x, y, s, cloak, hood, staff=1):
    """Seen from the front, on the way: a long cloak, a round hood, and a staff with a gourd."""
    at = lambda pts: place([(a * staff, b) for a, b in pts], x, y, s)
    dot = lambda a, b, r, col, ink=0: p.disc(*at([(a, b)])[0], r * s, col, ink)
    straps(p, [at([(0.170, -0.030), (0.170, 0.560)])], 0.026 * s, "#d99a55")
    p.fill(at(curve([(0.170, 0.500), (0.196, 0.470), (0.184, 0.446), (0.204, 0.408), (0.170, 0.376), (0.136, 0.408), (0.156, 0.446), (0.144, 0.470)], 5)), GOLD, 0.016)
    for f in (-0.052, 0.048):
        p.fill(at(curve([(f - 0.040, 0.010), (f + 0.036, 0.010), (f + 0.040, -0.038), (f - 0.048, -0.038)], 5)), WOOD_DARK, 0.016)
    p.fill(at(curve([(-0.140, 0.0), (0.140, 0.0), (0.108, 0.180), (0.074, 0.330), (-0.074, 0.330), (-0.108, 0.180)], 7)), cloak)
    for f in (-0.050, 0.050):
        p.line(at([(f, 0.020), (f * 0.75, 0.130)]), 0.016)
    p.fill(at([(0.066, 0.255), (0.182, 0.282), (0.182, 0.226), (0.080, 0.178)]), cloak, 0.018)
    dot(0.172, 0.254, 0.028, SKIN, 0.016)
    p.fill(at(curve([(-0.112, 0.245), (0.0, 0.215), (0.112, 0.245), (0.094, 0.360), (0.066, 0.440), (0.0, 0.470), (-0.066, 0.440), (-0.094, 0.360)], 6)), hood)
    dot(0, 0.352, 0.064, SKIN, 0.018)
    for f in (-0.023, 0.023):
        dot(f, 0.354, 0.0085, INK)
    p.line(at(arc(0, 0.340, 0.022, 200, 340, 8)), 0.012)


def parcel(p, x, y, s=1.0):
    """What they bring, held before the breast in both hands."""
    p.fill(place(rect(-0.062, -0.046, 0.062, 0.046), x, y, s), GOLD, 0.020)
    p.line(place([(0, -0.046), (0, 0.046)], x, y, s), 0.020, VERMILION, round_ends=False)
    p.line(place([(-0.062, 0), (0.062, 0)], x, y, s), 0.020, VERMILION, round_ends=False)
    p.disc(x - 0.062 * s, y - 0.020 * s, 0.024 * s, SKIN, 0.016)


def pilgrims(p):
    """Two on a long way at sunrise, each with a parcel, and on the hill the house where they were let in."""
    p.disc(-0.130, 0.330, 0.150, FLAME)
    for i in range(11):
        a = math.pi * (i - 0.5) / 9
        p.line([(-0.130 + 0.195 * math.cos(a), 0.330 + 0.195 * math.sin(a)), (-0.130 + 0.285 * math.cos(a), 0.330 + 0.285 * math.sin(a))], 0.022, FLAME)
    p.fill(curve([(-0.60, 0.200), (-0.25, 0.270), (0.05, 0.250), (0.27, 0.340), (0.60, 0.260), (0.6, -0.5), (-0.6, -0.5)], 8), "#6fa06a")
    p.fill(rect(0.170, 0.310, 0.350, 0.440), WALL, 0.020)
    p.fill([(0.130, 0.430), (0.390, 0.430), (0.260, 0.570)], VERMILION, 0.020)
    p.fill(rect(0.232, 0.310, 0.288, 0.395), FLAME, 0.016)
    p.fill(curve([(-0.60, 0.020), (-0.20, 0.090), (0.20, 0.080), (0.60, 0.010), (0.6, -0.5), (-0.6, -0.5)], 8), LEAF)
    p.fill(curve([(0.225, 0.312), (0.295, 0.312), (0.190, 0.210), (0.120, 0.080), (0.220, -0.120), (0.420, -0.520), (-0.420, -0.520), (-0.230, -0.120), (-0.040, 0.080), (0.060, 0.200)], 7), "#f4e2b4")
    pilgrim(p, 0.180, -0.215, 1.05, TEAL, NIGHT, 1)
    pilgrim(p, -0.165, -0.300, 1.20, "#8d5a3a", VERMILION, -1)
    parcel(p, 0.165, 0.005, 0.90)
    parcel(p, -0.140, -0.045, 1.10)


def open_hand(p):
    """A hand held out, as large as the picture, with goods above it."""
    for i in range(12):
        a = 2 * math.pi * i / 12
        p.fill([(0.12 * math.cos(a - 0.13), 0.31 + 0.12 * math.sin(a - 0.13)), (0.75 * math.cos(a - 0.085), 0.31 + 0.75 * math.sin(a - 0.085)), (0.75 * math.cos(a + 0.085), 0.31 + 0.75 * math.sin(a + 0.085)), (0.12 * math.cos(a + 0.13), 0.31 + 0.12 * math.sin(a + 0.13))], "#f4cf72", 0)
    sleeve = [(-0.5, -0.270), (-0.270, -0.170), (-0.215, -0.330), (-0.330, -0.5), (-0.5, -0.5)]
    hand = curve([(-0.300, -0.190), (-0.130, -0.075), (0.020, -0.070), (0.170, -0.030), (0.360, 0.055), (0.405, 0.020), (0.375, -0.030), (0.255, -0.100), (0.390, -0.075), (0.420, -0.115), (0.385, -0.150), (0.250, -0.180), (0.355, -0.185), (0.370, -0.230), (0.325, -0.255), (0.150, -0.285), (-0.080, -0.345), (-0.235, -0.330)], 6)
    p.fill(hand, SKIN)
    p.line(curve([(0.020, -0.165), (0.140, -0.135), (0.255, -0.100)], 6, closed=False), 0.017)
    p.line(curve([(0.030, -0.215), (0.140, -0.200), (0.250, -0.180)], 6, closed=False), 0.017)
    thumb = curve([(-0.170, -0.120), (-0.150, -0.020), (-0.080, 0.075), (-0.020, 0.080), (-0.015, 0.030), (-0.055, -0.040), (-0.040, -0.115)], 6)
    p.fill(thumb, SKIN)
    p.fill([(-0.155, -0.125), (-0.045, -0.120), (-0.05, -0.160), (-0.150, -0.170)], SKIN, 0)
    p.fill(sleeve, VERMILION)
    p.line([(-0.305, -0.185), (-0.250, -0.345)], 0.052)
    p.line([(-0.305, -0.185), (-0.250, -0.345)], 0.024, GOLD)
    sign(p, "wood", -0.205, 0.300, 0.250)
    sign(p, "wheat", 0.030, 0.400, 0.320)
    sign(p, "brick", 0.250, 0.275, 0.250)


def quiet(p):
    """Night over a village where nothing happens."""
    p.disc(0.155, 0.420, 0.155, FLAME)
    p.disc(0.215, 0.455, 0.125, NIGHT, 0)
    p.line(arc(0.215, 0.455, 0.125, 118, 278, 16), 0.0205)
    eye_y = 0.415
    p.line(arc(0.075, eye_y + 0.012, 0.026, 200, 340, 8), 0.016)
    for x, y, r in ((-0.300, 0.560, 0.040), (-0.100, 0.440, 0.028), (-0.330, 0.330, 0.026), (0.350, 0.285, 0.026), (-0.080, 0.610, 0.022), (0.375, 0.600, 0.026)):
        p.fill(star(x, y, r, 4, 0.36), CREAM, 0)
    p.fill(curve([(-0.6, 0.060), (-0.25, 0.185), (0.10, 0.085), (0.40, 0.165), (0.6, 0.10), (0.6, -0.5), (-0.6, -0.5)], 8), "#2f6a5a")
    for x, y, s, lit in ((-0.265, 0.000, 1.05, False), (0.000, -0.085, 1.35, True), (0.285, 0.005, 1.0, False)):
        at = lambda q: place(q, x, y, s)
        p.fill(at(rect(-0.100, -0.10, 0.100, 0.055)), "#c9c0b4")
        p.fill(at(rect(0.040, -0.09, 0.092, 0.050)), "#988fa0", 0)
        p.fill(at([(-0.145, 0.045), (0.145, 0.045), (0, 0.185)]), "#7a2f38")
        p.fill(at(rect(-0.028, -0.050, 0.028, 0.012)), FLAME if lit else INK, 0.014)
        if lit:
            p.fill(at(rect(0.055, 0.090, 0.095, 0.185)), "#c9c0b4", 0.018)
    p.line(curve([(0.105, 0.185), (0.075, 0.245), (0.130, 0.290), (0.095, 0.345)], 6, closed=False), 0.022, "#8ea3d3")
    p.fill(curve([(-0.6, -0.225), (-0.1, -0.190), (0.6, -0.245), (0.6, -0.5), (-0.6, -0.5)], 8), "#1f4c44")
    for x, y in ((-0.300, -0.270), (-0.130, -0.315), (0.250, -0.300)):  # sheep asleep
        p.fill(scallop(x, y, 0.066, 7, 0.10, 0.044), CREAM, 0.016)
        p.disc(x + 0.060, y - 0.008, 0.024, INK, 0, 0.019)


def book(p):
    """The back: the open chronicle, with a sun on one page and a moon on the other."""
    for i in range(12):
        a = 2 * math.pi * i / 12
        p.fill(place([(-0.034, 0.285), (0.034, 0.285), (0, 0.400)], 0, 0, 1, a), FLAME if i % 2 else CREAM, 0.015)
    p.disc(0, 0, 0.300, GOLD)
    p.disc(0, 0, 0.262, NIGHT, 0.018)
    p.fill([(0, -0.165), (0.240, -0.115), (0.240, 0.125), (0, 0.085), (-0.240, 0.125), (-0.240, -0.115)], "#a8322a")
    for s in (-1, 1):
        p.fill(curve([(0, -0.135), (s * 0.11, -0.085), (s * 0.215, -0.095)], 5, closed=False) + curve([(s * 0.215, 0.140), (s * 0.11, 0.150), (0, 0.100)], 5, closed=False), CREAM)
    p.disc(-0.112, 0.030, 0.045, "#f0a92c", 0.014)
    for i in range(8):
        a = math.pi * i / 4
        p.line([(-0.112 + 0.060 * math.cos(a), 0.030 + 0.060 * math.sin(a)), (-0.112 + 0.078 * math.cos(a), 0.030 + 0.078 * math.sin(a))], 0.014, "#c77a1c")
    p.disc(0.112, 0.030, 0.052, TEAL, 0.014)
    p.disc(0.134, 0.042, 0.042, CREAM, 0)


SKY, DAWN = "#a9d3e8", "#f2d58e"
for name, stripes, picture in (
    ("fair-wind", (("#8fcfd0", TOP), ("#6db5c4", 0.250)), fair_wind),
    ("soft-rain", (("#8fb3cc", TOP), ("#b7d2dc", 0.270)), soft_rain),
    ("deep-vein", ((SKY, TOP), ("#d6e6e2", 0.440)), deep_vein),
    ("road-crew", ((DAWN, TOP), ("#a9c961", 0.100)), road_crew),
    ("merchantmen", (("#f0b887", TOP), ("#f6d9a8", 0.330)), merchantmen),
    ("pilgrims", (("#f0b887", TOP), ("#f6d9a8", 0.420)), pilgrims),
    ("open-hand", (("#e7b548", TOP),), open_hand),
    ("quiet", ((NIGHT, TOP),), quiet),
):
    art(f"cards/chronicle-{name}", CARD)(chronicle(stripes, picture))
art("cards/back-chronicle", CARD)(lambda p: back(p, GREEN, "#a8322a", NIGHT, book, VELLUM))
