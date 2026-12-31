# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow==12.0.0", "numpy==2.3.5"]
# ///
"""Puts the sprites of Mareas on an archipelago, as the app will, and measures that they cover no number.

    uv run --script assets/src/mareas/proof.py --out DIR [--sprites DIR] [--extra DIR]

frame-360 is the whole frame on a phone, near-360 the same board at W = 61 px. `-zoom` is the 1x picture three times
as large. --extra takes sprites from a second folder first, such as the previews of render.sh.
"""
import json
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
EXTRA = Path(sys.argv.pop(sys.argv.index("--extra") + 1)) if "--extra" in sys.argv else None
if EXTRA:
    sys.argv.remove("--extra")
from shared import compose as c
from shared import spec

WHO = list(spec.PLAYERS)
KINDS = {"F": "forest", "H": "hills", "P": "pasture", "W": "fields", "M": "mountains", "D": "desert", "G": "fair"}
SMALL = "~PF~~ HWG~~F FPW~?GH ~MFD~??P HP~~~?M M~~W~~ G~FH~"
LARGE = "~PFW~~H HWMPF~~W FPWGM~~~F ~MFDPH~~GP WHPFM~~?H MW~~W~?P ~~GF~MW"
HEX = [(round(x, 4), round(y, 4)) for x, y in c.B["hex"]]
key = lambda x, y: (round(x, 2), round(y, 2))


class Chart:
    """The hexes, corners and edges of a frame, in W with y down and the middle of the frame at 0, 0."""

    def __init__(self, rows):
        self.rows, self.kind = rows.split(), rows.replace(" ", "")
        middle = (len(self.rows) - 1) / 2
        self.hexes = [(k - (len(row) - 1) / 2, (r - middle) * spec.ROW) for r, row in enumerate(self.rows) for k in range(len(row))]
        self.corners, self.edges = {}, {}
        for i, (x, y) in enumerate(self.hexes):
            ends = [key(x + dx, y + dy) for dx, dy in HEX]
            for a, (dx, dy) in zip(ends, HEX):
                self.corners.setdefault(a, []).append(i)
            for a, b in zip(ends, ends[1:] + ends[:1]):
                self.edges.setdefault(tuple(sorted((a, b))), []).append(i)
        self.near = {a: [e for e in self.edges if a in e] for a in self.corners}

    def has(self, hexes, kinds):
        return any((self.kind[i] in KINDS) == (kinds == "land") and (kinds != "sea" or self.kind[i] == "~") for i in hexes)

    def size(self):
        return "large" if len(self.rows[0]) == 7 else "small"


def run_of(edge):
    (ax, ay), (bx, by) = sorted(edge)
    return "v" if abs(ax - bx) < 0.01 else "up" if by < ay else "down"


def middle(edge):
    return (edge[0][0] + edge[1][0]) / 2, (edge[0][1] + edge[1][1]) / 2


def position(chart, seed=4):
    """A late game: harbours, roads, ships in lines from the coast, flags, lighthouses, the lair whole and fallen. No game has
    so many corsairs: they show it alone, and beside each thing that may lie in the middle of a hex of sea."""
    rng, out = random.Random(seed), []
    put = lambda layer, name, x, y, dy=0.0: out.append((layer, y + dy, name, x, y, 1))
    seen = {}
    put("board", f"board/page-mareas-{chart.size()}", 0, 0)
    numbers = (2, 3, 3, 4, 4, 5, 5, 6, 8, 8, 9, 9, 10, 10, 11, 11, 12, 6) * 4
    for i, (x, y) in enumerate(chart.hexes):
        letter = chart.kind[i]
        if letter == "?":
            put("tile", "tiles/fog", x, y)
        if letter not in KINDS:
            continue
        put("shallows", "tiles/shallows", x, y)
        put("shore", "tiles/shore", x, y)
        n = seen[letter] = seen.get(letter, -1) + 1
        put("tile", f"tiles/{KINDS[letter]}-{'a' if letter == 'D' else 'ab'[n % 2] if letter == 'G' else 'abc'[n % 3]}", x, y)
        if letter != "D":
            put("token", f"tokens/shield-{numbers[i]}", x, y)
        elif sum(letter == "D" for letter in chart.kind[:i]) == 0:
            out.append(("blocked", 0, None, x, y, 1))
            put("robber", "pieces/robber", x + c.B["robber"][0], y + c.B["robber"][1])
    # Harbours, on coast edges that look at a hex of sea.
    taken, busy = set(), {}
    coast = [e for e, h in chart.edges.items() if len(h) == 2 and chart.has(h, "land") and chart.has(h, "sea")]
    rng.shuffle(coast)
    for edge in coast:
        land, sea = sorted(chart.edges[edge], key=lambda i: chart.kind[i] == "~")
        if taken & set(edge) or sea in busy or len(busy) >= 8:
            continue
        taken |= set(edge)
        x, y = middle(edge)
        hx, hy = chart.hexes[land]
        side = min(c.B["ports"], key=lambda s: math.dist((x - hx, y - hy), c.B["ports"][s]["edge"]))
        dx, dy = c.B["ports"][side]["ship"]
        put("pier", f"ports/pier-{side}", x, y)
        put("ship", f"ports/ship-{('any', 'wood', 'brick', 'wool', 'wheat', 'ore')[len(busy) % 6]}", x + dx, y + dy)
        busy[sea] = "harbour"
    # Buildings, two roads from each of some, and lines of ships from the coast.
    built, lines = {}, {}
    spots = [a for a, h in chart.corners.items() if chart.has(h, "land")]
    rng.shuffle(spots)
    for a in spots:
        if len(built) >= 22 or a in built or any(b in built for e in chart.near[a] for b in e):
            continue
        built[a] = (WHO[len(built) % 6], "city" if len(built) % 3 == 2 else "settlement")
    for a, (who, _) in built.items():
        for step in range(3):
            ways = [e for e in chart.near[a] if e not in lines and chart.has(chart.edges[e], "sea") and "?" not in {chart.kind[i] for i in chart.edges[e]}]
            if not ways:
                break
            edge = rng.choice(ways)
            lines[edge] = ("ship", who)
            a = next(b for b in edge if b != a)
            if a in built:
                break
    for a, (who, _) in built.items():
        for e in chart.near[a]:
            if e not in lines and all(chart.kind[i] in KINDS for i in chart.edges[e]):
                lines[e] = ("road", who)
                break
    for e, (what, who) in lines.items():
        put("road", f"pieces/{what}-{who}-{run_of(e)}", *middle(e))
    for i, (a, (who, what)) in enumerate(built.items()):
        put("piece", f"pieces/{what}-{who}", *a)
        if i % 2 == 0:
            put("piece", f"pieces/flag-{who}", *a, 1e-6)
    # What stands at sea: where there is most water first.
    free = [i for i, letter in enumerate(chart.kind) if letter == "~" and i not in busy]
    names = ["sea/lair", "sea/lighthouse-dark", "sea/lighthouse-red", "sea/lighthouse-blue", "sea/lair-fallen", "sea/lighthouse-white", "sea/lighthouse-brown"]
    rng.shuffle(free)
    for i, name in zip(free, names):
        put("ship", name, *chart.hexes[i])
    if len(free) > len(names):
        put("robber", "pieces/corsair", *chart.hexes[free[len(names)]])
    for i in [free[0], free[2], *busy][: 3]:  # with the lair, a lighthouse and a harbour
        x, y = chart.hexes[i]
        bx, by = c.B["corsair"]["harbour" if i in busy else "beside"]
        put("robber", "pieces/corsair", x + bx, y + by)
    return sorted(out, key=lambda s: (c.B["layers"].index(s[0]), s[1]))


def table(W):
    """Every piece in every colour, on the grounds it meets, at the size of a hexagon of W px."""
    rows = ["ship-v", "ship-up", "ship-down", "road-v", "road-up", "harbour", "settlement", "city", "lighthouse", "other"]
    others = ["pieces/corsair", "sea/lair", "sea/lair-fallen", "sea/lighthouse-dark", "pieces/robber", "ports/ship-any"]
    grounds = [spec.SEA, spec.COAST, spec.GROUND["fields"], spec.SEA, spec.GROUND["forest"], spec.SEA]
    cw, ch = round(W * 0.95), round(W * 0.95)
    im = Image.new("RGBA", (cw * len(rows), ch * 6), spec.SEA)
    for j, who in enumerate(WHO):
        for i, row in enumerate(rows):
            x, y = i * cw, j * ch
            im.paste(Image.new("RGBA", (cw, ch), grounds[(i + j) % 6] if i < 8 else spec.SEA), (x, y))
            kind, _, run = row.partition("-")
            names = {"ship": [f"pieces/ship-{who}-{run}"], "road": [f"pieces/road-{who}-{run}"], "harbour": [f"ports/ship-{('any', 'wood', 'brick', 'wool', 'wheat', 'ore')[j]}"], "lighthouse": [f"sea/lighthouse-{who}"], "other": [others[j]]}.get(kind) or [f"pieces/{kind}-{who}", f"pieces/flag-{who}"]
            for n in names:
                for part in (c.INFO[n].get("shadow"), n):
                    if part:
                        c.paste(im, part, x + cw / 2, y + ch * (0.90 if n == "pieces/robber" else 0.55), W)
    return im.convert("RGB")


def covered():
    """The most of any number shield, in %, that a ship on any side or a flag on any corner of its hex hides."""
    W, n = 320, 640

    def alpha(name, x, y):
        im = Image.new("RGBA", (n, n))
        c.paste(im, name, n / 2 + x * W, n / 2 + y * W, W)
        return np.asarray(im.getchannel("A"), float) / 255

    shields = [alpha(k, 0, 0) for k in c.INFO if k.startswith("tokens/shield") and not k.endswith("shadow")]
    hide = lambda on: max((a * t).sum() / t.sum() * 100 for a in on for t in shields)
    mids = {"v": "e", "up": "nw", "down": "ne"}
    for run, side in mids.items():
        x, y = c.B["ports"][side]["edge"]
        yield f"ship-{run}", hide([alpha(f"pieces/ship-red-{run}", k * x, k * y) for k in (1, -1)])
    yield "flag", hide([alpha("pieces/flag-red", *at) for at in c.B["hex"]])


def add_extra():
    """Rough renders stand in for the sprites that are not made yet."""
    find = c.load

    def load(name, W):
        f = EXTRA / f"{name}@1x.webp"
        if not f.exists():
            return find(name, W)
        if (name, W) not in c._img:
            x0, y0, x1, y1 = c.INFO[name]["box"]
            im = Image.open(f).convert("RGBA").convert("RGBa")
            c._img[name, W] = im.resize((max(1, round((x1 - x0) * W)), max(1, round((y1 - y0) * W))), Image.Resampling.LANCZOS).convert("RGBA")
        return c._img[name, W]

    c.load = load
    for f in EXTRA.rglob("*.json"):
        c.INFO[f.relative_to(EXTRA).as_posix()[:-5]] = json.loads(f.read_text())
    for n, d in c.INFO.items():
        if n + "-shadow" in c.INFO:
            d["shadow"] = n + "-shadow"


def main():
    if EXTRA:
        add_extra()
    for chart, name in ((Chart(SMALL), "frame"), (Chart(LARGE), "frame-large")):
        if f"board/page-mareas-{chart.size()}" not in c.INFO:
            print(f"no page for {name} yet")
            continue
        things = position(chart)
        half = len(max(chart.rows, key=len)) / 2 + 0.25
        W = 360 / (2 * half)
        for d in (1, 2):
            c.save(c.on_table(things, 360 * d, 330 * d, W * d, 180 * d, 165 * d), f"{name}-360@{d}x")
        print(f"{name} at 360 px: W = {W:.1f} px")
        if name == "frame":
            near = c.on_table(things, 360, 400, 61, 235, 195)
            c.save(near, "near-360@1x")
            c.save(near.resize((1080, 1200), Image.Resampling.LANCZOS), "near-360-zoom")
            sharp = c.on_table(things, 720, 800, 122, 470, 390)
            c.save(sharp, "near-360@2x")
            for how in ("grey", "deutan"):
                c.save(c.change(sharp, how), f"near-360-{how}@2x")
        box = c.INFO[f"board/page-mareas-{chart.size()}"]["box"]
        W = min(1440 / (box[2] - box[0]), 900 / (box[3] - box[1]))
        c.save(c.on_table(things, 1440, 900, W, 720, 450), f"{name}-1440")
    small = table(61)
    c.save(small.resize((small.width * 3, small.height * 3), Image.Resampling.LANCZOS), "pieces-61-zoom")
    c.save(table(140), "pieces-140")
    worst = dict(covered())
    for name, v in worst.items():
        print(f"most of a shield hidden by a {name}: {v:.2f} %")
    assert max(worst.values()) < 0.5, "a shield is not clear"


main()
