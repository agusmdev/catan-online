"""Murallas y Estandartes: the cards of the goods, the backs of the three decks, the awards and what an action card is made of.

A good has the square initial of a resource and a border of gold with studs, because it is worth more. An action
card has the colour of its branch on the border and in its round initial, and the sign of the branch on a tab
below: the left third of a card in a fan shows all three. The pictures of the action cards are in murallas_actions.py.
"""
import math

from awards import BOX, tile
from development import back, rosette
from kit import CARD, CREAM, CUT, GOLD, GOLD_DARK, INK, PANEL, STEEL, STEEL_LIT, VELLUM, VERMILION, WALL, WALL_SHADE, WOOD, WOOD_DARK, arc, art, card, curve, place, rect, star, straps
from shared.murallas import AZURE, AZURE_DARK, BEER, BRANCHES, FOAM, GOODS, branch, good, landmark, raven
from shared.resources import sign

# Three colours far apart in lightness too, so that they hold without colour: middle, light, dark.
COLOUR = {"works": "#1f7a78", "fair": "#d98a1f", "watch": "#27325e"}
TAB = 0.345
YELLOW = "#f3c64a"


# ---- goods ----
def good_card(p, kind, stripes, scene):
    def picture(q):
        scene(q)
        x0, y1 = PANEL[0], PANEL[3]
        q.fill(rect(x0, y1 - TAB, x0 + TAB, y1), CREAM, 0.024)
        good(q, kind, x0 + TAB / 2, y1 - TAB / 2, 0.285)

    card(p, stripes, picture, "#f0c75e")
    for x in (-0.464, 0.464):  # studs on the gold
        for y in (-0.52, -0.26, 0, 0.26, 0.52):
            p.disc(x, y, 0.011, VERMILION, 0)


def azulejo(p, x, y, r, odd=False):
    """One glazed square tile with a flower of four petals, or its opposite."""
    ground, petal = (AZURE, FOAM) if odd else (FOAM, AZURE)
    p.fill(rect(x - r, y - r, x + r, y + r), ground, 0.014)
    for i in range(4):
        a = math.pi / 2 * i
        p.fill(place(curve([(0, 0.10), (0.24, 0.48), (0, 0.80), (-0.24, 0.48)], 4), x, y, r, a + math.pi / 4), petal, 0)
        p.fill(place([(0.90, 0.90), (0.48, 0.90), (0.90, 0.48)], x, y, r, a), BEER, 0)
    p.disc(x, y, r * 0.20, BEER, 0.010)


def tiles(p):
    """A wall of tiles that is nearly done. The last one lies ready on the pile."""
    p.fill(rect(-0.5, -0.30, 0.5, 0.72), AZURE_DARK, 0)
    for i, x in enumerate((-0.318, -0.082, 0.154, 0.390)):
        for j, y in enumerate((0.582, 0.346, 0.110, -0.126)):
            if (i, j) == (2, 3):
                p.fill(rect(x - 0.115, y - 0.115, x + 0.115, y + 0.115), WALL, 0.014)
                for k in range(3):
                    p.line([(x - 0.08, y - 0.06 + 0.06 * k), (x + 0.08, y - 0.04 + 0.06 * k)], 0.012, WALL_SHADE)
            else:
                azulejo(p, x, y, 0.115, (i + j) % 2 == 1)
    p.fill(rect(-0.50, -0.80, 0.50, -0.255), "#c9824a", 0)
    p.line([(-0.5, -0.255), (0.5, -0.255)], 0.022, round_ends=False)
    for k in range(4):  # a pile on the bench
        y = -0.600 + k * 0.062
        p.fill([(-0.40 + 0.012 * (k % 2), y), (-0.02 + 0.012 * (k % 2), y), (-0.02 + 0.012 * (k % 2), y + 0.062), (-0.40 + 0.012 * (k % 2), y + 0.062)], (FOAM, AZURE, FOAM, BEER)[k], 0.016)
    p.fill([(-0.39, -0.352), (-0.01, -0.352), (0.045, -0.265), (-0.335, -0.265)], FOAM, 0.016)
    p.fill([(-0.17, -0.340), (-0.075, -0.308), (-0.165, -0.276), (-0.260, -0.308)], AZURE, 0)
    p.fill([(0.115, -0.60), (0.345, -0.60), (0.365, -0.39), (0.095, -0.39)], AZURE, 0.020)  # pot of glaze and its brush
    p.fill([(0.105, -0.445), (0.355, -0.445), (0.365, -0.39), (0.095, -0.39)], FOAM, 0.016)
    straps(p, [[(0.255, -0.40), (0.365, -0.115)]], 0.026, "#d99a55", 0.014)
    p.fill(place(curve([(0, 0.075), (0.035, 0.0), (0.020, -0.05), (-0.020, -0.05), (-0.035, 0.0)], 5), 0.375, -0.085, 1.1, -0.37), AZURE_DARK, 0.014)


def barrel(p, x, y, w, h):
    side = [(w / 2 * (1 - 0.20 * (2 * t - 1) ** 2), (t - 0.5) * h) for t in [i / 12 for i in range(13)]]
    p.fill([(x + a, y + b) for a, b in side] + [(x - a, y + b) for a, b in reversed(side)], WOOD, 0.022)
    for k in (-0.28, 0, 0.28):
        p.line([(x + k * w * (1 - 0.20 * (2 * t - 1) ** 2), y + (t - 0.5) * h) for t in [i / 8 for i in range(9)]], 0.013, WOOD_DARK, round_ends=False)
    for t in (0.17, 0.83):
        half = w / 2 * (1 - 0.20 * (2 * t - 1) ** 2)
        p.fill(rect(x - half, y + (t - 0.5) * h - 0.030, x + half, y + (t - 0.5) * h + 0.030), STEEL, 0.016)


def hop(p, x, y, s):
    for k, w in enumerate((0.05, 0.085, 0.095, 0.075)):
        for d in (-1, 1):
            p.fill(place(curve([(0, 0.05), (0.05, 0), (0, -0.06), (-0.05, 0)], 4), x + d * w * 0.5 * s, y + (k * 0.062 - 0.10) * s, s, d * 0.4), "#9dbd5e", 0.011)
    p.fill(place(curve([(0, 0.08), (0.05, 0), (0, -0.06), (-0.05, 0)], 4), x, y + 0.13 * s, s), "#8cba5c", 0.011)


def ale(p):
    vine = curve([(-0.06, 0.70), (0.05, 0.60), (0.16, 0.645), (0.30, 0.56), (0.47, 0.60)], 8, closed=False)
    p.line(vine, 0.020, "#3f7d4e")
    for x, y, s in ((0.045, 0.500, 0.95), (0.190, 0.530, 0.95), (0.345, 0.455, 1.0)):
        hop(p, x, y, s)
    barrel(p, -0.185, -0.075, 0.430, 0.560)
    p.fill(rect(-0.5, -0.80, 0.5, -0.415), "#8f4e26", 0)
    p.line([(-0.5, -0.415), (0.5, -0.415)], 0.022, round_ends=False)
    p.line([(-0.42, -0.60), (-0.10, -0.60)], 0.014, "#5f3015")
    p.line([(0.02, -0.53), (0.34, -0.53)], 0.014, "#5f3015")
    straps(p, [[(-0.185, -0.235), (-0.185, -0.325)]], 0.046, GOLD, 0.016)
    p.fill(rect(-0.235, -0.245, -0.135, -0.200), GOLD, 0.016)
    good(p, "ale", 0.175, -0.205, 0.560)
    for x, y in ((0.02, -0.28), (0.10, -0.20), (0.17, -0.27)):
        p.disc(x, y, 0.016, "#fbe3a4", 0)


def steel(p):
    p.fill([(-0.50, 0.33), (-0.02, 0.33), (0.06, -0.06), (-0.50, -0.06)], "#7a4a3a", 0.022)  # forge and its hood
    p.fill([(-0.50, 0.75), (-0.17, 0.75), (-0.17, 0.52), (-0.02, 0.33), (-0.50, 0.33)], "#a8402a", 0.022)
    p.fill([(-0.42, -0.06), (-0.42, 0.10)] + arc(-0.235, 0.10, 0.185, 180, 0, 16, 0.15) + [(-0.05, -0.06)], INK, 0)
    for x, h, w in ((-0.315, 0.16, 0.06), (-0.155, 0.15, 0.06), (-0.235, 0.24, 0.085)):
        p.fill([(x - w, -0.05), (x + w, -0.05), (x + w * 0.7, -0.05 + h * 0.45), (x, -0.05 + h), (x - w * 0.8, -0.05 + h * 0.4)], VERMILION, 0)
        p.fill([(x - w * 0.5, -0.05), (x + w * 0.5, -0.05), (x, -0.05 + h * 0.62)], YELLOW, 0)
    p.fill(rect(-0.50, -0.60, 0.50, -0.80), "#3a4468", 0)
    p.fill([(-0.155, -0.72), (0.275, -0.72), (0.245, -0.44), (-0.125, -0.44)], WOOD, 0.022)
    p.line([(-0.13, -0.53), (0.25, -0.53)], 0.030, WOOD_DARK, round_ends=False)
    good(p, "steel", 0.060, -0.250, 0.700)
    p.fill([(-0.16, -0.010), (0.30, -0.010), (0.30, 0.038), (-0.16, 0.038)], "#f08a3c", 0.016)  # the glowing bar
    p.fill(rect(-0.05, 0.000, 0.20, 0.028), "#ffe08a", 0)
    straps(p, [[(0.455, 0.44), (0.180, 0.205)]], 0.036, "#d99a55")
    p.fill(place(rect(-0.075, -0.115, 0.075, 0.115), 0.165, 0.185, 1, math.radians(-50)), STEEL_LIT, 0.020)
    for x, y, r in ((-0.03, 0.14, 0.034), (0.05, 0.33, 0.030), (0.36, 0.13, 0.036), (0.27, 0.47, 0.026), (0.41, 0.60, 0.028), (0.12, 0.55, 0.024)):
        p.fill(star(x, y, r, 4, 0.36), YELLOW, 0)


P = PANEL[3]
GOOD_CARDS = {
    "tile": ([("#f3d9a8", P), ("#e6bd7c", 0.0)], tiles),
    "ale": ([("#d9e6b0", P), ("#e9c46e", 0.24), ("#d99a35", -0.20)], ale),
    "steel": ([("#8b96b8", P), ("#69759c", 0.22), ("#4a5680", -0.16)], steel),
}
for kind in GOODS:
    art(f"murallas/good-{kind}", CARD)(lambda p, kind=kind: good_card(p, kind, *GOOD_CARDS[kind]))


# ---- action cards ----
def action(name, kind, stripes, draw_sign):
    """The picture under the initial and the tab of its branch. draw_sign gets the middle and the free radius."""

    def register(picture):
        def draw(p):
            def scene(q):
                picture(q)
                x, y = PANEL[0] + 0.196, PANEL[3] - 0.196
                x0, y1 = PANEL[0], y - 0.170
                q.fill([(x0, y1), (x0 + 0.200, y1), (x0 + 0.200, y1 - 0.160), (x0 + 0.100, y1 - 0.225), (x0, y1 - 0.160)], COLOUR[kind], 0.022)
                branch(q, kind, x0 + 0.104, y1 - 0.105, 0.150)
                q.disc(x, y, 0.176, GOLD, 0.022)
                q.disc(x, y, 0.144, COLOUR[kind], 0.018)
                draw_sign(q, x, y)

            card(p, [(c, P if i == 0 else t) for i, (c, t) in enumerate(stripes)], scene, COLOUR[kind], edge=VELLUM)

        art(f"murallas/action-{name}", CARD)(draw)
        return picture

    return register


# ---- backs ----
def back_works(p):
    """A star of eight, as in the tiles of a floor."""
    for turn in (0, math.pi / 4):
        p.fill(place(rect(-0.275, -0.275, 0.275, 0.275), 0, 0, 1, turn), GOLD, 0.022)
    for turn in (0, math.pi / 4):
        p.fill(place(rect(-0.232, -0.232, 0.232, 0.232), 0, 0, 1, turn), CREAM, 0)
    p.disc(0, 0, 0.212, COLOUR["works"], 0.020)
    branch(p, "works", 0, 0.005, 0.300)


def back_fair(p):
    """A round of coins."""
    for i in range(12):
        a = 2 * math.pi * i / 12
        x, y = 0.330 * math.sin(a), 0.330 * math.cos(a)
        p.disc(x, y, 0.070, YELLOW, 0.018)
        p.disc(x, y, 0.036, None, 0.012, line=GOLD_DARK)
    p.disc(0, 0, 0.258, CREAM, 0.022)
    p.disc(0, 0, 0.218, "#8a3a1c", 0.018)
    branch(p, "fair", 0, 0.005, 0.330)


def back_watch(p):
    """A shield before two crossed spears."""
    for s in (-1, 1):
        straps(p, [[(-s * 0.30, -0.40), (s * 0.27, 0.36)]], 0.030, "#d99a55", 0.016)
        p.fill(place([(0, 0.10), (0.045, 0), (0, -0.05), (-0.045, 0)], s * 0.285, 0.385, 1, -s * 0.64), STEEL_LIT, 0.016)
    shape = lambda k: [(k * x, k * y + 0.0) for x, y in [(-0.27, 0.27), (0.27, 0.27), (0.27, 0.02), (0.20, -0.16), (0, -0.34), (-0.20, -0.16), (-0.27, 0.02)]]
    p.fill(shape(1.0), GOLD, 0.022)
    p.fill(shape(0.85), "#a8322a", 0.018)
    branch(p, "watch", 0, 0.000, 0.330)


art("murallas/back-works", CARD)(lambda p: back(p, "#2f9490", COLOUR["works"], "#27325e", back_works, VELLUM))
art("murallas/back-fair", CARD)(lambda p: back(p, "#c4581f", COLOUR["fair"], "#8a2f22", back_fair, VELLUM))
art("murallas/back-watch", CARD)(lambda p: back(p, "#3f4f8c", COLOUR["watch"], "#8a2f22", back_watch, VELLUM))


# ---- awards ----
def hill(p, col, y=-0.27):
    p.fill([(-0.5, -0.5)] + curve([(-0.5, y - 0.05), (-0.2, y + 0.01), (0.15, y + 0.015), (0.5, y - 0.06)], 8, closed=False) + [(0.5, -0.5)], col, 0.018)


def award_landmark(p, kind):
    for x, y, r in ((-0.27, 0.25, 0.030), (0.28, 0.27, 0.030), (-0.32, 0.02, 0.022), (0.32, 0.03, 0.022)):
        p.fill(star(x, y, r, 4, 0.38), YELLOW, 0)
    hill(p, "#8fb457")
    landmark(p, kind, 0, -0.27, 0.62, 0.020, 0.018)
    for s in (-1, 1):  # two houses at its foot give the size
        x = s * 0.285
        p.fill(rect(x - 0.060, -0.31, x + 0.060, -0.20), WALL, 0.017)
        p.fill([(x - 0.085, -0.205), (x + 0.085, -0.205), (x, -0.105)], VERMILION, 0.017)


def laurel(p):
    for s in (-1, 1):
        stem = [(s * 0.285 * math.sin(math.radians(a)), -0.015 - 0.285 * math.cos(math.radians(a))) for a in range(4, 153, 8)]
        p.line(stem, 0.024, "#2c5f45")
        for i, a in enumerate(range(16, 160, 23)):
            x, y = s * 0.285 * math.sin(math.radians(a)), -0.015 - 0.285 * math.cos(math.radians(a))
            for out in (-1, 1):
                p.fill(place(curve([(0, 0), (0.042, 0.065), (0, 0.140), (-0.042, 0.065)], 5), x, y, 1, s * (math.radians(a) - math.pi / 2 - out * 0.62)), "#8cba5c" if out > 0 else "#5c9a62", 0.014)
    p.fill([(-0.075, -0.295), (0.075, -0.295), (0.125, -0.385), (0.045, -0.365), (0, -0.325), (-0.045, -0.365), (-0.125, -0.385)], VERMILION, 0.016)
    branch(p, "watch", 0, 0.005, 0.285, STEEL_LIT, YELLOW)


SKY = {"works": [("#7fc3bd", 0.405), ("#4ba391", 0.05)], "fair": [("#f2c879", 0.405), ("#e59a4c", 0.05)], "watch": [("#7c8cc4", 0.405), ("#4c5b98", 0.05)]}
for kind in BRANCHES:
    art(f"murallas/award-{kind}", BOX)(lambda p, kind=kind: tile(p, SKY[kind], lambda q: award_landmark(q, kind)))
art("murallas/award-laurel", BOX)(lambda p: tile(p, [("#b3352a", 0.405), ("#8d2a22", 0.0)], laurel))

import murallas_actions  # noqa: E402,F401  (last: it needs what is above)
