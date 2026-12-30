"""The six players: a shield and a round seal of enamel in a gilded frame, each with the mark of its roads."""

import math

from kit import *  # noqa: F403

PICTURES = {}
# field, a deeper tone for the engraving, mark. The fields are the player colours of tokens.css.
PLAYERS = {
    "blue": ("#1450e0", "#0e3ca8", "#fff6dc"),
    "red": ("#c60b26", "#97081c", "#fff6dc"),
    "orange": ("#ff8f00", "#db7400", "#22131a"),
    "white": ("#ffffff", "#d3cfd6", "#22131a"),
    "green": ("#03a68b", "#027d68", "#22131a"),
    "brown": ("#290c03", "#1b0702", "#fff6dc"),
}


def heater(w, top, bottom):
    side = [(0, top), (w * 0.5, top), (w, top), (w, 0.30), (w * 0.97, 0.0), (w * 0.84, -0.34), (w * 0.52, bottom * 0.78), (0, bottom)]
    pts = [side[0], side[2]] + [tuple(q[:2]) for q in smooth_path(side[3:], 8)]
    return mirror(pts)


def mark(who, s, lift):
    """The same sign as on the roads: bars, a line, a chevron, a dot, a diamond, a cross. Thick: it must read at 16 px."""
    m = paint(PLAYERS[who][2], "gloss", rough=0.3, uneven=0.12, wash=0.3, edge=0.35)
    if who == "blue":
        for x in (-0.36, 0, 0.36):
            with at(x * s, 0, 0):
                slab([(-0.115 * s, -0.42 * s), (0.115 * s, -0.42 * s), (0.115 * s, 0.42 * s), (-0.115 * s, 0.42 * s)], 0.10, m, 0.025, dome=lift(x * s))
    elif who == "red":
        # From edge to edge: a short bar is a road sign.
        slab([(-0.72 * s, -0.18 * s), (0.72 * s, -0.18 * s), (0.72 * s, 0.18 * s), (-0.72 * s, 0.18 * s)], 0.10, m, 0.025, dome=lift(0))
    elif who == "orange":
        slab([(-0.56 * s, -0.38 * s), (-0.56 * s, -0.02 * s), (0, 0.46 * s), (0.56 * s, -0.02 * s), (0.56 * s, -0.38 * s), (0, 0.10 * s)], 0.10, m, 0.025, dome=lift(0))
    elif who == "green":
        slab([(0, -0.50 * s), (0.44 * s, 0), (0, 0.50 * s), (-0.44 * s, 0)], 0.10, m, 0.025, dome=lift(0))
    elif who == "brown":
        a, b = 0.46 * s, 0.17 * s
        arms = [(0, b), (a - b, a), (a, a - b), (b, 0), (a, b - a), (a - b, -a), (0, -b), (b - a, -a), (-a, b - a), (-b, 0), (-a, a - b), (b - a, a)]
        slab(arms[::-1], 0.10, m, 0.025, dome=lift(0))
    else:
        slab(ring(0.40 * s, 40), 0.10, m, 0.03, dome=lift(0))


def field(outline, who, dome):
    body, deep, _ = PLAYERS[who]
    slab(outline, 0.10, paint(body, "gloss", rough=0.18, uneven=0.35, wash=0.7, edge=0.15), 0.01, dome=dome)


def shield(who):
    w, top, bottom = 0.80, 0.92, -0.98

    def dome(x, y):
        return 0.26 * (1 - (x / 0.86) ** 2) + 0.05 * (1 - y * y)

    outline = heater(w, top, bottom)
    g = paint(GOLD, "metal", metallic=0.6, rough=0.3)
    field(outline, who, dome)
    # The rim follows the bend of the shield.
    rim = [(x, y, dome(x, y) + 0.03) for x, y in outline]
    dense = []
    for a, b in zip(rim, rim[1:] + rim[:1]):
        k = max(1, int(math.dist(a, b) / 0.10))
        dense += [tuple(a[i] + (b[i] - a[i]) * j / k for i in range(3)) for j in range(k)]
    tube(dense, 0.088, g, closed=True, steps=1)
    for x, y in ((-0.80, 0.92), (0.80, 0.92), (0, -0.97)):
        ball(0.125, g, x, y, dome(x, y) + 0.04)
    with at(0, 0.10, 0.06):
        mark(who, 0.98, lambda dx: lambda x, y: dome(x + dx, y + 0.10))


def seal(who):
    def dome(x, y):
        return 0.20 * (1 - (x * x + y * y) / 0.75)

    g = paint(GOLD, "metal", metallic=0.6, rough=0.3)
    n = 14
    scallops = [((0.91 + 0.055 * math.cos(n * a)) * math.cos(a), (0.91 + 0.055 * math.cos(n * a)) * math.sin(a)) for a in [2 * math.pi * i / 168 for i in range(168)]]
    slab(scallops, 0.16, g, 0.04)
    tube([(*q, 0.10) for q in ring(0.77, 32)], 0.075, g, closed=True, steps=2)
    with at(0, 0, 0.06):
        field(ring(0.74, 56), who, dome)
        with at(0, 0, 0.06):
            mark(who, 1.0, lambda dx: lambda x, y: dome(x + dx, y))


for _who in PLAYERS:
    PICTURES[f"shield-{_who}"] = (lambda who=_who: shield(who), {"tilt": 4, "half": 1.12})
    PICTURES[f"seal-{_who}"] = (lambda who=_who: seal(who), {"tilt": 4, "half": 1.04})
