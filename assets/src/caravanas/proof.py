# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow==12.0.0", "numpy==2.3.5"]
# ///
"""Every scenario of Caravanas y Fronteras in the middle of a game, on the small board, at the sizes players see.

    uv run --script assets/src/caravanas/proof.py [--sprites DIR] [--out DIR]

Writes caravanas-<scenario>-<360|1440> to assets/proof/, and checks that nothing covers a shield. Run manifest.py first.
"""
import functools
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shared import compose as c
from shared import spec

CARAVANAS = (Path(c.root).parent / "contracts/caravanas.md").read_text()
PLACE = c.B["caravanas"]
line = lambda rule: next(x for x in CARAVANAS.splitlines() if rule in x)
numbers = lambda text: [int(n) for n in text.split()]
RIVER = [numbers(x) for x in re.findall(r"`([\d ]+)`", line("CF-MILL-1").split("On the large")[0])]
SHOPS = numbers(re.search(r"`([\d ]+)`", line("CF-SHOP-1"))[1])
RING = numbers(re.search(r"`([\d ]+)`", line("CF-FAIR-4"))[1])
MOST = 0.5  # %, the limit of compose.py
edge = lambda a, b: tuple(sorted((a, b)))
WET = [edge(a, b) for arm in RIVER for a, b in zip(arm, arm[1:])]


def at_corner(name, corner, off=(0, 0), layer="piece", lift=0.0):
    x, y = c.CORNER[corner]
    return (layer, y + off[1] + lift, f"caravanas/{name}", x + off[0], y + off[1], 1)


def on_edge(name, e, layer="road", order=0.0):
    return (layer, order, f"caravanas/{name}-{c.run_of(e)}", *c.middle(e), 1)


def on_hex(name, h):
    x, y = c.HEX[h]
    return ("piece", y + PLACE["onTile"][name.split("-")[0]], f"caravanas/{name}", x, y, 1)


def side(corner):
    """Where the upright edge of a corner is."""
    h = next(h for h in c.GEO["hexes"] if corner in h["corners"])
    return "below" if h["corners"].index(corner) % 2 else "above"


def rider(who, e, chosen=False):
    (x, y), (dx, dy) = c.middle(e), PLACE["rider"][c.run_of(e)]
    out = [("piece", y + dy, f"caravanas/rider-{who}", x + dx, y + dy, 1)]
    return ([("piece", y + dy - 1e-6, "caravanas/rider-selected", x + dx, y + dy, 1)] if chosen else []) + out


@functools.cache
def scenarios():
    """{name: a position of compose.py, with what the expansion adds as `more`}"""
    base, busy = c.fixed(), c.crowded()
    towns = {k: v for k, v in busy["built"].items()}
    out = {"open-road": busy}

    # duel: two players and the free settlers
    two = {k: v for k, v in towns.items() if v[0] in ("white", "brown")}
    free = [k for k in c.CORNER if len(c.LINKS[k]) == 3 and k not in two and not any(n in two for n in c.LINKS[k])][:3]
    ways = {e: p for e, p in busy["roads"].items() if p in ("white", "brown")}
    more = [at_corner("settler-settlement", k) for k in free]
    for k in free:
        more += [on_edge("settler-road", e) for e in [e for e in c.EDGES if k in e and e not in ways][:2]]
    out["duel"] = dict(base, built=two, roads=ways, robber=4, more=more)

    out["fair"] = dict(busy, robber=RING[0], more=[on_hex("fair", RING[0]), on_hex("fair", RING[3])])

    # river: no road on it, bridges in every colour, mills beside houses and cities
    bridges = dict(zip(WET[::2], spec.PLAYERS))
    dry = {e: p for e, p in busy["roads"].items() if e not in WET}
    banks = {k for e in WET for k in e}
    more = [on_edge("river-bank", e, "bank") for e in WET] + [on_edge("river", e, "river") for e in WET]
    more += [on_edge(f"bridge-{p}", e) for e, p in bridges.items()]
    more += [at_corner("mill", k, PLACE["mill"][side(k)], lift=0.02) for k in towns if k in banks]
    more += [("tile", c.HEX[i][1], "caravanas/lake", *c.HEX[i], 1) for i, (kind, _) in enumerate(busy["land"]) if kind == "desert"]  # over the desert
    out["river-mills"] = dict(busy, roads=dry, more=more)

    # lanterns: beside a house, beside a city on the other kind of corner, and chosen on a free corner
    house = next(k for k, v in towns.items() if v[1] == "settlement" and len(c.LINKS[k]) == 3 and side(k) == "above")
    town = next(k for k, v in towns.items() if v[1] == "city" and len(c.LINKS[k]) == 3 and side(k) == "below")
    bare = next(k for k in c.CORNER if len(c.LINKS[k]) == 3 and k not in towns and min(c.math.dist(c.CORNER[k], c.CORNER[o]) for o in (house, town)) > 1)
    more = [at_corner("caravan", k, PLACE["caravan"][at], lift=0.02) for k, at in ((house, "above"), (town, "below"), (bare, "free"))]
    more.append(at_corner("caravan-selected", bare, PLACE["caravan"]["free"], lift=0.019))
    out["lanterns"] = dict(busy, more=more)

    coast = [e for e in c.EDGES if sum(set(e) <= set(h["corners"]) for h in c.GEO["hexes"]) == 1]
    hexes = [i for i, h in enumerate(c.GEO["hexes"]) if any(set(e) <= set(h["corners"]) for e in coast) and base["land"][i][0] != "desert"]
    more = [on_hex(f"raiders-{i % 2 + 1}", h) for i, h in enumerate(hexes[::3])]
    more += [on_hex(f"beacon-{who}", h) for who, h in zip(spec.PLAYERS, hexes[1::3] + hexes[2::3])]
    ways = list(busy["roads"])[1::4] + [e for e in c.EDGES if e not in busy["roads"]][::11]
    for i, e in enumerate(ways):
        more += rider(list(spec.PLAYERS)[i % 6], e, i == 3)
    out["coast-fires"] = dict(busy, more=more)

    clear = {k: v for k, v in towns.items() if k not in SHOPS}
    more = [at_corner(f"workshop-{i + 1}", k) for i, k in enumerate(SHOPS)]
    more.append(at_corner("workshop-6", next(k for k in c.CORNER if k not in clear and k not in SHOPS and len(c.LINKS[k]) == 3)))
    more += [on_edge("paving", e, order=1) for e in list(busy["roads"])[::2]]
    spots = [SHOPS[2]] * 6 + [SHOPS[0]] * 2 + [SHOPS[3]] + list(clear)[:6:2]
    seen = {}
    for i, k in enumerate(spots):
        n = seen[k] = seen.get(k, -1) + 1
        more.append(at_corner(f"wagon-{list(spec.PLAYERS)[i % 6]}", k, PLACE["wagons"][side(k)][n], lift=0.02))
    more.append(at_corner("wagon-selected", SHOPS[0], PLACE["wagons"][side(SHOPS[0])][0], lift=0.019))
    out["workshops"] = dict(busy, built=clear, more=more)
    return out


def covered():
    """Worst share of a shield, in %, hidden by a new piece on the tile, on any corner or on any edge around it."""
    W, n, worst = 160, 480, {}

    def alpha(name, x, y):
        im = Image.new("RGBA", (n, n))
        c.paste(im, name, n / 2 + x * W, n / 2 + y * W, W)
        return np.asarray(im.getchannel("A"), float) / 255

    corners = c.B["hex"]
    edges = [(corners[i], corners[(i + 1) % 6]) for i in range(6)]
    around = lambda places: [(x + p[0], y + p[1]) for i, (x, y) in enumerate(corners) for p in places["below" if i % 2 else "above"]]
    spots = {k: corners for k in ("settler-settlement", *(f"workshop-{i}" for i in range(1, 7)))}
    spots |= {k: [(0, 0)] for k in ("fair", "raiders-1", "raiders-2", "beacon-red")}
    beside = {at: [places] for at, places in PLACE["caravan"].items()}
    spots["caravan"] = around(beside) + around({at: beside["free"] for at in ("above", "below")})
    spots["mill"] = around({at: [place] for at, place in PLACE["mill"].items()})
    spots["wagon-red"] = around(PLACE["wagons"])
    spots["rider-red"] = []
    for (ax, ay), (bx, by) in edges:
        run = "v" if abs(ax - bx) < 0.01 else "up" if (by - ay) * (bx - ax) < 0 else "down"
        mid, (dx, dy) = ((ax + bx) / 2, (ay + by) / 2), PLACE["rider"][run]
        spots["rider-red"].append((mid[0] + dx, mid[1] + dy))
        for kind in ("bridge-red", "paving", "settler-road", "river"):
            spots.setdefault(f"{kind}-{run}", []).append(mid)
    robber = alpha("pieces/robber", *c.B["robber"])
    for hot in ("tokens/shield-10", "tokens/shield-8"):
        shield = alpha(hot, 0, 0)
        for name, places in spots.items():
            hidden = [alpha(f"caravanas/{name}", x, y) for x, y in places]
            parts = [((h * shield).sum() / shield.sum() * 100, (round(x, 3), round(y, 3))) for h, (x, y) in zip(hidden, places)]
            worst[name] = max(worst.get(name, (0, (0, 0))), *parts)
            if name[:4] in ("fair", "raid", "beac"):
                worst[name + " under the robber"] = ((hidden[0] * robber).sum() / robber.sum() * 100, (0, 0))
    return worst


def draw(name):
    """One scenario at both sizes. Gives back the board of the phone."""
    pos = scenarios()[name]
    boards = {w: c.board(pos, w, SCREENS[w][0], *c.fit(pos, w, *SCREENS[w])) for w in SCREENS}
    for w, im in boards.items():
        c.save(im, f"caravanas-{name}-{w}")
    return boards[360].crop((0, 90, 360, 540))


SCREENS = {360: (780, 100, 250), 1440: (900, 0, 0)}

if __name__ == "__main__":
    names = ["open-road", "duel", "fair", "river-mills", "lanterns", "coast-fires", "workshops"]
    with ProcessPoolExecutor(3) as pool:
        hidden, small = pool.submit(covered), list(pool.map(draw, names))
    page = Image.new("RGB", (360 * 4 + 24, 450 * 2 + 8), "#1d1420")
    for i, im in enumerate(small):
        page.paste(im, (i % 4 * 368, i // 4 * 458))
    c.save(page, "caravanas-all-360")
    worst = hidden.result()
    for name, (v, where) in sorted(worst.items(), key=lambda kv: -kv[1][0]):
        print(f"{name:32} {v:6.2f} %  at {where}" + ("" if v < MOST else "  FAIL"))
    bad = [name for name, (v, _) in worst.items() if v >= MOST]
    sys.exit(f"these cover a shield or the robber: {', '.join(bad)}" if bad else 0)
