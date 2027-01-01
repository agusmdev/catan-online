# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow==12.0.0", "numpy==2.3.5"]
# ///
"""The voyages on their own maps, as the app will show them, in assets/proof/voyages-*.webp. Run manifest.py first.

    uv run --script assets/src/voyages/proof.py [fever]

With `fever` it paints only the sheets of the fever, in some seconds.

The maps come from contracts/voyages.md, and every place on a hex from board.voyages of the manifest.
It fails when a wharf or a fever hides a disc, when six ships hide each other, or when crews hide the disc of a den.
"""
import itertools
import math
import os
import random
import re
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ONLY_FEVER = "fever" in sys.argv[1:]
sys.argv = [a for a in sys.argv if a != "fever"]  # compose reads the rest
from shared import compose, spec
from shared.compose import B, INFO

V = B["voyages"]
TEXT = open(os.path.join(compose.root, "..", "contracts", "voyages.md")).read()
PEOPLES = ["nerevi", "oskani", "veluma", "tirrun"]
COLOURS = list(spec.PLAYERS)
STEP = B["grid"]["step"][1] * 3  # between two rows of hexes


def chart(scenario, size):
    """{centre: sign} of a map in section 9 of the rules."""
    rows = [r.split() for r in re.search(rf"### `{scenario}`.*?```{size}\n(.*?)```", TEXT, re.S)[1].strip().splitlines()]
    return {(i - (len(r) - 1) / 2, (k - (len(rows) - 1) / 2) * STEP): sign for k, r in enumerate(rows) for i, sign in enumerate(r)}


def paste(im, name, X, Y, W, k=1.0):
    """A sprite with its shadow, k times its size."""
    for n in (INFO[name].get("shadow"), name):
        if n:
            compose.paste(im, n, X, Y, W * k)


def sea(w, h, W, size, lands, at):
    """The page with open water, and the shore under every charted hex that is not sea, in two rounds."""
    im = Image.new("RGBA", (w, h), spec.SEA)
    compose.paste(im, f"board/page-voyages-{size}", *at(0, 0), W)
    for name in ("shallows", "shore"):
        for c in lands:
            compose.paste(im, f"voyages/{name}", *at(*c), W)
    return im


def game(cells, w, W, seed=4, charted=0.6, rim=1.3):
    """A game in the middle of it, w px wide. rim: how much of the page shows over and under the hexes, in W."""
    rng = random.Random(seed)
    ys = [y for _, y in cells]
    h = round((max(ys) - min(ys) + rim) * W)
    at = lambda x, y: (w / 2 + x * W, h / 2 + y * W)
    unknown = [c for c, s in cells.items() if s in "nf"]
    rng.shuffle(unknown)
    seen = unknown[: round(len(unknown) * charted)]
    sites = [f"village-{p}" for p in PEOPLES] + ["den", "den", "grove"]
    what = {c: sites[i] if i < len(sites) else "land" for i, c in enumerate(seen)}
    what |= {c: {"h": "land", ".": "sea"}.get(s, "uncharted") for c, s in cells.items() if c not in what}
    size = "large" if max(x for x, _ in cells) > 4 else "small"
    im = sea(w, h, W, size, [c for c, k in what.items() if k not in ("sea", "uncharted")], at)
    kinds, discs, count = ["mountains", "forest", "pasture", "hills", "fields"], [6, 8, 5, 9, 4, 10, 3, 11, 2, 12], itertools.count()
    order = sorted(cells, key=lambda c: (c[1], c[0]))
    for c in order:
        kind, i = what[c], next(count)
        if kind != "sea":
            compose.paste(im, f"tiles/{kinds[i % 5]}-{'abc'[i % 3]}" if kind == "land" else f"voyages/uncharted-{'abc'[(i * 7) % 3]}" if kind == "uncharted" else f"voyages/{kind}", *at(*c), W)
    for i, c in enumerate(order):
        X, Y = at(*c)
        if what[c] == "land":
            paste(im, f"tokens/shield-{discs[i % 10]}", X, Y, W)
        elif what[c] == "den":
            x, y, k = V["denToken"]
            paste(im, f"tokens/shield-{discs[i % 10]}", X + x * W, Y + y * W, W, k)
            for n, (x, y, k) in enumerate(V["crews"]["4" if i % 2 else "3"][:-1]):
                paste(im, f"voyages/crew-{COLOURS[(n + i) % 6]}", X + x * W, Y + y * W, W, k)
        elif what[c].startswith("village"):
            x, y, k = V["plaque"]
            sign = f"resources/{('wood', 'wool', 'wheat', 'ore', 'brick')[i % 5]}"
            compose.paste(im, sign, X + x * W, Y + y * W, W * k / (INFO[sign]["box"][2] - INFO[sign]["box"][0]))
    corners = {(round(x + dx, 3), round(y + dy, 3)) for (x, y), k in what.items() if k == "land" for dx, dy in B["hex"]}
    free, built, sick = sorted(corners), [], []
    rng.shuffle(free)
    for c in free:
        if all(math.dist(c, b) > 0.9 for b in built) and len(built) < 18:
            built.append(c)
    coast = [c for c in order if what[c] == "land" and any(k == "sea" and math.dist(c, s) < 1.1 for s, k in what.items())]
    for c in coast[1 :: max(1, len(coast) // 3)][:3]:
        X, Y = at(*c)
        sick.append((X + B["robber"][0] * W, Y + B["robber"][1] * W))
    for i, c in enumerate(sorted(built, key=lambda c: c[1])):
        wet = any(k == "sea" and math.dist(c, s) < 0.6 for s, k in what.items())
        paste(im, f"{'voyages/wharf' if wet and i % 3 else 'pieces/settlement'}-{COLOURS[i % 6]}", *at(*c), W)
    for X, Y in sick:  # in the layer of the robber, over the buildings
        paste(im, "voyages/fever", X, Y, W)
    waters = [c for c, k in what.items() if k == "sea"]
    rng.shuffle(waters)
    for c, n, foe in zip(waters, (6, 3, 2, 1, 1, 1, 4, 0), (0, 0, 1, 0, 0, 0, 1, 1)):
        X, Y = at(*c)
        fleet(im, X, Y, W, n, foe)
    return im


def fevers(W):
    """The fever on every terrain, with a building on each corner beside it. Then what it must not look like: the robber,
    the raider and a den."""
    im = Image.new("RGBA", (round(5.4 * W), round(2.6 * W)), spec.SEA)
    for i, kind in enumerate(("forest", "pasture", "fields", "hills", "mountains")):
        X, Y = (0.7 + i) * W, 0.65 * W
        compose.paste(im, f"tiles/{kind}-{'abc'[i % 3]}", X, Y, W)
    for i, kind in enumerate(("forest", "pasture", "fields", "hills", "mountains")):
        X, Y = (0.7 + i) * W, 0.65 * W
        paste(im, f"tokens/shield-{(8, 5, 4, 9, 10)[i]}", X, Y, W)
        for c in B["hex"][:: 5 if i else 1]:
            paste(im, f"pieces/settlement-{COLOURS[i]}", X + c[0] * W, Y + c[1] * W, W)
        paste(im, "voyages/fever", X + B["robber"][0] * W, Y + B["robber"][1] * W, W)
    for i, kind in enumerate(("tiles/mountains-a", "tiles/forest-a", "voyages/den")):
        X, Y = (0.7 + 1.1 * i) * W, 1.85 * W
        compose.paste(im, kind, X, Y, W)
        x, y, k = V["denToken"] if i == 2 else (0, 0, 1)
        paste(im, "tokens/shield-6", X + x * W, Y + y * W, W, k)
        if i < 2:
            paste(im, ("voyages/fever", "pieces/robber")[i], X + B["robber"][0] * W, Y + B["robber"][1] * W, W)
    paste(im, "voyages/raider", 4.0 * W, 1.85 * W, W)
    paste(im, "voyages/fever", 4.8 * W, 2.0 * W, W)
    return im


def fleet(im, X, Y, W, n, foe):
    things = [(*q, f"voyages/voyager-{COLOURS[i]}") for i, q in enumerate(V["shipsUnderRaider" if foe else "ships"][str(n)] if n else [])]
    if foe:
        things.append((*V["raiderAmongShips" if n else "raider"], "voyages/raider"))
    for x, y, k, name in sorted(things, key=lambda t: t[1]):
        paste(im, name, X + x * W, Y + y * W, W, k)


def alpha(name, x=0, y=0, k=1.0, W=320, n=960):
    im = Image.new("RGBA", (n, n))
    compose.paste(im, name, n / 2 + x * W, n / 2 + y * W, W * k)
    return np.asarray(im.getchannel("A"), float) / 255


def hidden(below, above):
    return float((below * above).sum() / below.sum() * 100)


def checks():
    bad = []

    def rule(value, most, text):
        print(f"{'ok  ' if value <= most else 'FAIL'}  {text}: {value:.1f} % (at most {most})")
        if value > most:
            bad.append(text)

    shield = alpha("tokens/shield-8")
    rule(max(hidden(shield, alpha("voyages/wharf-red", *c)) for c in B["hex"]), 0.5, "a disc hidden by a wharf on a corner of its hex")
    rule(hidden(shield, alpha("voyages/fever", *B["robber"])), 2, "a disc hidden by the fever")
    for n, crews in V["crews"].items():
        disc = alpha("tokens/shield-8", *V["denToken"])
        rule(hidden(disc, np.max([alpha("voyages/crew-red", *q) for q in crews], 0)), 10, f"the disc of a den hidden by {n} crews")
    for key, n in itertools.product(("ships", "shipsUnderRaider"), range(1, 7)):
        places = [("voyages/voyager-red", q) for q in V[key][str(n)]]
        if key == "shipsUnderRaider":
            places.append(("voyages/raider", V["raiderAmongShips"]))
        places.sort(key=lambda t: t[1][1])
        layers = [alpha(name, *q) for name, q in places]
        worst = max([hidden(a, np.max(layers[i + 1 :], 0)) for i, a in enumerate(layers[:-1])], default=0)
        rule(worst, 35, f"{key} {n}: a ship hidden by the next")
        inside = Image.new("L", (960, 960))
        ImageDraw.Draw(inside).polygon([(480 + a * 320 * 1.08, 480 + b * 320 * 1.08) for a, b in B["hex"]], fill=255)
        rule(100 - hidden(np.max(layers, 0), np.asarray(inside, float) / 255), 8, f"{key} {n}: outside of the hex")
    return bad


def sheets_of_fever(save):
    """Large, and then at 40 and 80 px, in colour, in grey and for who confuses red and green."""
    save(fevers(220), "fever")
    rows = [fevers(40).convert("RGB"), fevers(80).convert("RGB")]  # one and two pixels to a point, on a phone
    rows += [compose.change(rows[1], how) for how in ("grey", "deutan")]
    small = Image.new("RGB", (max(r.width for r in rows), sum(r.height for r in rows)), spec.SEA)
    for i, r in enumerate(rows):
        small.paste(r, (0, sum(q.height for q in rows[:i])))
    save(small, "fever-40")


if __name__ == "__main__":
    save = lambda im, name: compose.save(im.convert("RGB"), f"voyages-{name}")
    sheets_of_fever(save)
    if ONLY_FEVER:
        sys.exit()
    small, large = chart("whole_horizon", "small"), chart("whole_horizon", "large")
    for d in (1, 2):
        save(game(small, 360 * d, 360 * d / 9.3), f"small-360@{d}x")
        save(game(large, 360 * d, 360 * d / 11.3, 5), f"large-360@{d}x")
    save(game(small, 900, 900 / 9.3), "small-900")
    save(game(small, 1200, 1200 / 12, rim=3.3), "page-small")
    save(game(large, 1200, 1200 / 14, 5, rim=3.3), "page-large")
    close = game(small, 1200, 122)
    save(close, "close")
    for how in ("grey", "deutan"):
        save(compose.change(game(small, 720, 720 / 9.3).convert("RGB"), how), f"small-360-{how}@2x")
    row = Image.new("RGBA", (7 * 130, 3 * 130), spec.SEA)  # every way in which ships share a hex
    for foe in (0, 1):
        for n in range(1 - foe, 7):
            fleet(row, (n - (1 - foe)) * 130 + 65, 65 + foe * 130, 122, n, foe)
    for i, name in enumerate([f"voyages/{k}-selected" for k in ("wharf", "voyager", "crew", "raider")]):
        X, Y = 65 + i * 130, 325 + (30 if "crew" in name else 0)
        compose.paste(row, name, X, Y, 122)
        paste(row, name.replace("-selected", "" if "raider" in name else "-blue"), X, Y, 122)
    save(row, "fleets")
    bad = checks()
    sys.exit("proof: " + "; ".join(bad) if bad else 0)
