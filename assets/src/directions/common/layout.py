"""One frozen, legal base-game position. Every direction renders exactly this.

Pointy-top hexes with circumradius 1, land tops at z = 0. Tiles use axial (q, r); r grows downwards.
Corners use integer keys (x * 2 / sqrt(3), y * 2), so equal corners of different tiles compare equal.
"""
import math

S3 = math.sqrt(3)

TILES = [  # (q, r), terrain, number
    ((0, -2), "mountains", 3), ((1, -2), "forest", 12), ((2, -2), "fields", 4),
    ((-1, -1), "forest", 9), ((0, -1), "fields", 11), ((1, -1), "pasture", 2), ((2, -1), "hills", 3),
    ((-2, 0), "pasture", 5), ((-1, 0), "mountains", 8), ((0, 0), "hills", 5), ((1, 0), "mountains", 9),
    ((2, 0), "fields", 6),
    ((-2, 1), "forest", 10), ((-1, 1), "pasture", 11), ((0, 1), "fields", 4), ((1, 1), "forest", 10),
    ((-2, 2), "hills", 8), ((-1, 2), "desert", None), ((0, 2), "pasture", 6),
]
ROBBER = (-1, 1)
SETTLEMENTS = {(-2, -4): "red", (0, -2): "white", (3, 1): "white", (3, -5): "gold", (0, 8): "blue", (1, -5): "blue"}
CITIES = {(-3, 1): "red", (2, 4): "gold", (-2, 4): "blue"}
ROADS = {
    ((-4, 2), (-3, 1)): "red", ((-5, 1), (-4, 2)): "red", ((-3, -5), (-2, -4)): "red",
    ((-1, -1), (0, -2)): "white", ((-1, -1), (-1, 1)): "white", ((2, 2), (3, 1)): "white",
    ((1, 5), (2, 4)): "gold", ((3, -5), (4, -4)): "gold", ((4, -4), (4, -2)): "gold",
    ((-2, 4), (-1, 5)): "blue", ((-1, 5), (-1, 7)): "blue", ((-1, 7), (0, 8)): "blue",
    ((1, -7), (1, -5)): "blue", ((1, -7), (2, -8)): "blue",
}
PORT_KINDS = ["any", "wool", "any", "ore", "any", "grain", "brick", "any", "wood"]

# Where the number token sits inside a tile. The space above it belongs to the terrain.
TOKEN = (0.0, -0.30)
# Where the robber stands inside a tile: beside the token, never on the number.
ROBBER_SPOT = (0.47, -0.05)


def centre(t):
    return S3 * (t[0] + t[1] / 2), -1.5 * t[1]


def point(k):
    return k[0] * S3 / 2, k[1] / 2


def corners(t):
    x, y = centre(t)
    ring = [(x + math.cos(math.radians(30 + 60 * i)), y + math.sin(math.radians(30 + 60 * i))) for i in range(6)]
    return [(round(a * 2 / S3), round(b * 2)) for a, b in ring]


def edge(a, b):
    return tuple(sorted((a, b)))


def edges():
    out = {}
    for t, _, _ in TILES:
        c = corners(t)
        for i in range(6):
            out.setdefault(edge(c[i], c[(i + 1) % 6]), []).append(t)
    return out


def ports():
    """Nine (kind, midpoint, outward angle, corner a, corner b) spread over the 30 coast edges."""
    coast = []
    for (a, b), ts in edges().items():
        if len(ts) == 1:
            (ax, ay), (bx, by), (cx, cy) = point(a), point(b), centre(ts[0])
            mx, my = (ax + bx) / 2, (ay + by) / 2
            coast.append((math.atan2(my, mx), (mx, my), math.atan2(my - cy, mx - cx), a, b))
    coast.sort()
    best = None
    for start in range(30):
        i, picks = start, []
        for step in (3, 3, 4) * 3:
            picks.append(coast[i % 30])
            i += step
        # Ports far to the left or right would leave a phone screen, so keep the row narrow.
        reach = max(abs(m[0] + 0.62 * math.cos(o)) for _, m, o, _, _ in picks)
        if best is None or reach < best[0] - 1e-6:
            best = (reach, picks)
    return [(k, m, o, point(a), point(b)) for k, (_, m, o, a, b) in zip(PORT_KINDS, best[1])]


def variant(i):
    """Index of tile i among the tiles of its terrain, so equal terrains look different."""
    return sum(1 for t in TILES[:i] if t[1] == TILES[i][1])


def check():
    from collections import Counter

    es, numbers = edges(), {t: n for t, _, n in TILES}
    assert Counter(t[1] for t in TILES) == dict(forest=4, pasture=4, fields=4, hills=3, mountains=3, desert=1)
    assert sorted(n for n in numbers.values() if n) == sorted([2, 12] + [3, 4, 5, 6, 8, 9, 10, 11] * 2)
    assert len(es) == 72 and len({c for e in es for c in e}) == 54
    for ts in es.values():
        assert not (len(ts) == 2 and all(numbers[t] in (6, 8) for t in ts)), "6 and 8 may not touch"
    built = {**SETTLEMENTS, **CITIES}
    assert len(built) == len(SETTLEMENTS) + len(CITIES)
    for a, b in es:
        assert not (a in built and b in built), "buildings need a free corner between them"
    for (a, b), who in ROADS.items():
        assert edge(a, b) in es
        seen, todo = set(), [a, b]
        while todo:  # every road reaches a building of its owner
            c = todo.pop()
            if c not in seen:
                seen.add(c)
                assert built.get(c, who) == who
                todo += [x for e, p in ROADS.items() if p == who and c in e for x in e]
        assert any(built.get(c) == who for c in seen)
    assert len(ROADS) == 14 and len(ports()) == 9


check()
