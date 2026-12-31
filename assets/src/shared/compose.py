# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow==12.0.0", "numpy==2.3.5"]
# ///
"""Puts finished sprites on the official fixed board, the way the app will, and writes the proof images.

    uv run --script assets/src/shared/compose.py [--sprites DIR] [--out DIR]

All positions come from contracts/ and all sizes from manifest.json. Run manifest.py first.
"""
import argparse
import itertools
import json
import math
import os
import random
import re
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shared import spec
from shared.colour import luminance, simulate, to_srgb

root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ap = argparse.ArgumentParser()
ap.add_argument("--sprites", default=os.path.join(root, "sprites"))
ap.add_argument("--out", default=os.path.join(root, "proof"))
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
_img = {}

# ---- the board: only contracts/ and the manifest are read, as the app does ----
MAN = json.load(open(os.path.join(args.sprites, "manifest.json")))
INFO, B = MAN["sprites"], MAN["board"]
RULES = open(os.path.join(root, "..", "contracts", "rules.md")).read()
GEO = json.load(open(os.path.join(root, "..", "contracts", "board.json")))
grid = lambda x, y: ((x - B["grid"]["origin"][0]) * B["grid"]["step"][0], (y - B["grid"]["origin"][1]) * B["grid"]["step"][1])
HEX = [grid(h["x"], h["y"]) for h in GEO["hexes"]]
CORNER = {}
for h, (hx, hy) in zip(GEO["hexes"], HEX):
    for i, c in enumerate(h["corners"]):  # clockwise from the top; the manifest goes the other way round
        dx, dy = B["hex"][-i % 6]
        CORNER[c] = (hx + dx, hy + dy)
EDGES = sorted({tuple(sorted((h["corners"][i], h["corners"][(i + 1) % 6]))) for h in GEO["hexes"] for i in range(6)})
LINKS = {c: [b if a == c else a for a, b in EDGES if c in (a, b)] for c in CORNER}


def fixed():
    """The official beginner board, read from section 4 of the rules."""
    part = RULES.split("## 4. Fixed setup")[1].split("## 5.")[0]
    land = [(w[0], int(w[1]) if len(w) > 1 else None) for row in re.findall(r"^\| \d+ to \d+ \| (.*?) \|$", part, re.M) for w in (x.split() for x in row.split(";"))]
    line = next(x for x in part.splitlines() if "R-FIX-3" in x)
    ports = {}
    for kind, spots in re.findall(r"(3:1|wool|brick|wood|wheat|ore) on ((?:`\d+-\d+`(?:, | and )?)+)", line):
        for a, b in re.findall(r"(\d+)-(\d+)", spots):
            ports[int(a), int(b)] = "any" if kind == "3:1" else kind
    built, roads = {}, {}
    for colour, rest in re.findall(r"^\| (blue|red|orange|white) \| (.*)$", part, re.M):
        for corner, a, b in re.findall(r"(\d+), `(\d+)-(\d+)`", rest):
            built[int(corner)] = (colour, "settlement")
            roads[int(a), int(b)] = colour
    assert len(land) == 19 and len(ports) == 9 and len(built) == len(roads) == 8, (len(land), len(ports), len(built))
    return dict(land=land, ports=ports, built=built, roads=roads, robber=0)


def crowded():
    """The same land late in a game: every colour, with settlement and city, on every terrain and on the coast."""
    pos, rng = fixed(), random.Random(3)
    touch = {c: [i for i, h in enumerate(GEO["hexes"]) if c in h["corners"]] for c in CORNER}
    kinds = {t for t, _ in pos["land"]}
    want = {(p, k) for p in spec.PLAYERS for k in kinds - {"desert"}} | {(p, "coast", b) for p in spec.PLAYERS for b in ("settlement", "city")}
    gain = lambda p, b, c: {(p, pos["land"][i][0]) for i in touch[c]} | ({(p, "coast", b)} if len(touch[c]) < 3 else set())
    best = None
    for _ in range(3000):
        built, need = {}, set(want)
        order = [(p, b) for p in spec.PLAYERS for b in ("settlement", "city") * 2]
        rng.shuffle(order)
        for p, b in order:
            spots = [c for c in CORNER if c not in built and not any(n in built for n in LINKS[c])]
            if not spots:
                break
            c = max(spots, key=lambda c: (len(gain(p, b, c) & need), rng.random()))
            built[c] = (p, b)
            need -= gain(p, b, c)
        if best is None or len(need) < best[0]:
            best = (len(need), built)
        if not need:
            break
    roads = {}
    for c, (p, _) in best[1].items():
        ways = [e for e in EDGES if c in e and e not in roads]
        rng.shuffle(ways)
        for e in ways[: 1 + (rng.random() < 0.6)]:
            roads[e] = p
    return dict(pos, built=best[1], roads=roads, robber=4, missing=best[0])


def side_of(edge):
    h = next(i for i, x in enumerate(GEO["hexes"]) if set(edge) <= set(x["corners"]))
    mx, my = middle(edge)
    return h, min(B["ports"], key=lambda s: math.dist((mx - HEX[h][0], my - HEX[h][1]), B["ports"][s]["edge"]))


def middle(e):
    (ax, ay), (bx, by) = CORNER[e[0]], CORNER[e[1]]
    return (ax + bx) / 2, (ay + by) / 2


def run_of(e):
    (ax, ay), (bx, by) = sorted((CORNER[e[0]], CORNER[e[1]]))
    return "v" if abs(ax - bx) < 0.01 else "up" if by < ay else "down"


def scene(pos, ghosts=False):
    """[(layer, y, sprite, x, y, opacity)] in the order the app has to paint them."""
    out, seen = [("board", 0, "board/page", 0, 0, 1)], {}
    for (kind, n), (x, y) in zip(pos["land"], HEX):
        i = seen[kind] = seen.get(kind, -1) + 1
        out.append(("tile", y, f"tiles/{kind}-{'a' if kind == 'desert' else B['variants'][i % 3]}", x, y, 1))
        if n:
            out.append(("token", y, f"tokens/shield-{n}", x + B["token"][0], y + B["token"][1], 1))
    x, y = HEX[pos["robber"]]
    out += [("blocked", 0, None, x, y, 1), ("robber", 0, "pieces/robber", x + B["robber"][0], y + B["robber"][1], 1)]
    for e, kind in pos["ports"].items():
        (mx, my), (_, side) = middle(e), side_of(e)
        sx, sy = B["ports"][side]["ship"]
        out += [("pier", 0, f"ports/pier-{side}", mx, my, 1), ("ship", 0, f"ports/ship-{kind}", mx + sx, my + sy, 1)]
    out += [("road", 0, f"pieces/road-{p}-{run_of(e)}", *middle(e), 1) for e, p in pos["roads"].items()]
    out += [("piece", CORNER[c][1], f"pieces/{b}-{p}", *CORNER[c], 1) for c, (p, b) in pos["built"].items()]
    if ghosts:  # blue may build: free roads next to its own, free corners at their ends, one of each selected
        mine = {c for e, p in pos["roads"].items() if p == "blue" for c in e}
        free = [e for e in EDGES if e not in pos["roads"] and mine & set(e) and not any(c in pos["built"] and pos["built"][c][0] != "blue" and c in mine for c in e)]
        spots = [c for c in mine if c not in pos["built"] and not any(n in pos["built"] for n in LINKS[c])]
        out += [("road", 0, f"pieces/road-blue-{run_of(e)}", *middle(e), B["ghost"]["opacity"]) for e in free]
        out += [("piece", CORNER[c][1], "pieces/settlement-blue", *CORNER[c], B["ghost"]["opacity"]) for c in spots]
        c, up = [c for c, (p, _) in pos["built"].items() if p == "blue"]  # one selected, one that may become a city
        out = [s for s in out if s[2] != "pieces/settlement-blue" or (s[3], s[4]) != CORNER[up]]
        out.append(("piece", CORNER[up][1], "pieces/city-blue", *CORNER[up], B["ghost"]["opacity"]))
        out.append(("piece", CORNER[c][1] - 1e-6, "pieces/settlement-selected", *CORNER[c], 1))
    out += pos.get("more", [])  # what the proof of an expansion adds
    return sorted(out, key=lambda s: (B["layers"].index(s[0]), s[1]))


def view(pos):
    """The part of the board that must stay on screen: the coast and all ships of this game."""
    boxes = [B["coast"]]
    for layer, _, name, x, y, _ in scene(pos):
        if layer == "ship":
            b = INFO[name]["box"]
            boxes.append([x + b[0], y + b[1], x + b[2], y + b[3]])
    m = B["fit"]["margin"]
    return [min(b[0] for b in boxes) - m, min(b[1] for b in boxes) - m, max(b[2] for b in boxes) + m, max(b[3] for b in boxes) + m]


def fit(pos, w, h, top=0, bottom=0):
    """W and the screen position of the board centre. The whole page if it fits large enough, else coast and ships."""
    p = INFO["board/page"]["box"]
    W = min(w / (p[2] - p[0]), h / (p[3] - p[1]))
    if W >= B["fit"]["wholePageMinW"]:
        return W, w / 2 - (p[0] + p[2]) / 2 * W, h / 2 - (p[1] + p[3]) / 2 * W
    v, room = view(pos), h - top - bottom
    W = min(w / (v[2] - v[0]), room / (v[3] - v[1]))
    return W, w / 2 - (v[0] + v[2]) / 2 * W, top + room / 2 - (v[1] + v[3]) / 2 * W


def load(name, W):
    """The sprite scaled to W, from the smallest file that is big enough. Premultiplied, like a browser."""
    if (name, W) not in _img:
        i = INFO[name]
        tag = "1x" if W <= spec.PX["1x"] or "2x" not in i["kb"] else "2x"
        im = Image.open(os.path.join(args.sprites, f"{name}@{tag}.webp")).convert("RGBA").convert("RGBa")
        x0, y0, x1, y1 = i["box"]
        _img[name, W] = im.resize((max(1, round((x1 - x0) * W)), max(1, round((y1 - y0) * W))), Image.Resampling.LANCZOS).convert("RGBA")
    return _img[name, W]


def paste(canvas, name, X, Y, W, opacity=1):
    b, im = INFO[name]["box"], load(name, W)
    if opacity < 1:
        im = Image.merge("RGBA", (*im.split()[:3], im.getchannel("A").point(lambda v: round(v * opacity))))
    canvas.alpha_composite(*_clip(im, round(X + b[0] * W), round(Y + b[1] * W), canvas.size))


def _clip(im, x, y, size):
    l, t = max(0, -x), max(0, -y)
    r, b = min(im.width, size[0] - x), min(im.height, size[1] - y)
    return (im.crop((l, t, max(l + 1, r), max(t + 1, b))), (max(0, min(x, size[0] - 1)), max(0, min(y, size[1] - 1)))) if r > l and b > t else (Image.new("RGBA", (1, 1)), (0, 0))


def board(pos, w, h, W, cx, cy, ghosts=False):
    return on_table(scene(pos, ghosts), w, h, W, cx, cy)


def on_table(things, w, h, W, cx, cy):
    """Paints what `scene` gives. An expansion with a frame of its own brings its own list."""
    canvas = Image.new("RGBA", (w, h))
    tag = "1x" if max(w, h) <= 900 else "2x"  # the table covers the screen, like CSS background-size: cover
    t = Image.open(os.path.join(args.sprites, f"board/table@{tag}.webp")).convert("RGBA")
    k = max(w / t.width, h / t.height)
    t = t.resize((math.ceil(t.width * k), math.ceil(t.height * k)), Image.Resampling.LANCZOS)
    canvas.paste(t, ((w - t.width) // 2, (h - t.height) // 2))
    for layer, _, name, x, y, opacity in things:
        X, Y = cx + x * W, cy + y * W
        if layer == "blocked":
            n, k = 2 * math.ceil(W), 4 * W * B["blocked"]["scale"]
            wash = Image.new("RGBA", (2 * n, 2 * n))
            c = B["blocked"]["color"]
            ImageDraw.Draw(wash).polygon([(n + a * k, n + b * k) for a, b in B["hex"]], fill=(*(int(c[i : i + 2], 16) for i in (1, 3, 5)), round(255 * B["blocked"]["opacity"])))
            wash = wash.resize((n // 2, n // 2), Image.Resampling.LANCZOS)
            canvas.alpha_composite(*_clip(wash, round(X - n / 4), round(Y - n / 4), canvas.size))
            continue
        if "shadow" in INFO[name] and opacity == 1:
            paste(canvas, INFO[name]["shadow"], X, Y, W)
        paste(canvas, name, X, Y, W, opacity)
    return canvas.convert("RGB")


def change(im, how):
    a = np.asarray(im, float) / 255
    if how == "grey":
        a = np.repeat(to_srgb(luminance(a))[..., None], 3, -1)
    else:
        a = simulate(a, how)
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype("uint8"))


def save(im, name):
    im.save(os.path.join(args.out, name + ".webp"), quality=88, method=6)


def sheet():
    """Every sprite at half of 1x, with its name, on the colour it usually meets."""
    groups = ["tiles", "tokens", "pieces", "ports", "dice", "resources"]  # an expansion has a proof of its own
    names = [n for n in INFO if n.split("/")[0] in groups and not n.endswith("-shadow")]
    W, cw, ch, cols, y = 110, 118, 128, 12, 8
    rows = sum(math.ceil(sum(n.startswith(g + "/") for n in names) / cols) for g in groups)
    im = Image.new("RGBA", (cols * cw + 16, rows * ch + 10 * len(groups) + 8), "#8fb8a0")
    pen = ImageDraw.Draw(im)
    for g in groups:
        mine = [n for n in names if n.startswith(g + "/")]
        for i, n in enumerate(mine):
            s, x, yy = load(n, W), 8 + i % cols * cw, y + i // cols * ch
            im.alpha_composite(s, (x + (cw - s.width) // 2, yy + (ch - 16 - s.height) // 2))
            pen.text((x + cw / 2, yy + ch - 9), n.split("/")[1], fill="#1d1420", anchor="mm", font_size=11)
        y += math.ceil(len(mine) / cols) * ch + 10
    return im.convert("RGB")


def covered():
    """Worst share of a shield, in %, hidden by a building on any corner, a road on any edge or the robber."""
    W, n, worst = 320, 640, {}

    def alpha(name, x, y):
        c = Image.new("RGBA", (n, n))
        paste(c, name, n / 2 + x * W, n / 2 + y * W, W)
        return np.asarray(c.getchannel("A"), float) / 255

    for token in sorted(k for k in INFO if k.startswith("tokens/shield") and not k.endswith("shadow")):
        t = alpha(token, 0, 0)
        for kind in ("settlement", "city"):
            worst[token, kind] = max((alpha(f"pieces/{kind}-red", *c) * t).sum() for c in B["hex"]) / t.sum() * 100
        mids = {"v": B["ports"]["e"]["edge"], "up": B["ports"]["nw"]["edge"], "down": B["ports"]["ne"]["edge"]}
        worst[token, "road"] = max((alpha(f"pieces/road-red-{r}", k * x, k * y) * t).sum() for r, (x, y) in mids.items() for k in (1, -1)) / t.sum() * 100
        worst[token, "robber"] = (alpha("pieces/robber", *B["robber"]) * t).sum() / t.sum() * 100
        box = INFO[token]["box"]
        worst[token, "corner gap (W)"] = min(math.hypot(max(0, abs(x) - box[2]), max(0, y - box[3], box[1] - y)) for x, y in B["hex"])
    return worst


def harbours_covered():
    """Worst share of a ship, in %, hidden by a building on one of the two corners of its harbour."""
    W, n, worst = 320, 640, 0

    def alpha(name, x, y):
        c = Image.new("RGBA", (n, n))
        paste(c, name, n / 2 + x * W, n / 2 + y * W, W)
        return np.asarray(c.getchannel("A"), float) / 255

    ship = alpha("ports/ship-any", 0, 0)
    for port in B["ports"].values():
        (ex, ey), (sx, sy) = port["edge"], port["ship"]
        ends = sorted(B["hex"], key=lambda c: math.dist(c, (ex, ey)))[:2]
        for kind in ("settlement", "city"):
            for x, y in ends:
                worst = max(worst, (alpha(f"pieces/{kind}-red", x - ex - sx, y - ey - sy) * ship).sum() / ship.sum() * 100)
    return worst


def ships_clear():
    """Smallest gap between two ship boxes over all 720 orders of the frame pieces (R-VAR-1 to R-VAR-3)."""
    coast = [int(c) for c in re.search(r"The coast, clockwise.*?`([\d ]+)`", RULES)[1].split()]
    at = [[int(o) for o in re.findall(r"offset (\d)", row)] for row in re.findall(r"^\| F\d \|.*$", RULES, re.M)]
    assert len(at) == 6
    b = INFO["ports/ship-any"]["box"]
    spot = []
    for i in range(30):
        e = tuple(sorted((coast[i], coast[(i + 1) % 30])))
        (x, y), (sx, sy) = middle(e), B["ports"][side_of(e)[1]]["ship"]
        spot.append((x + sx, y + sy))
    worst = 9
    for order in itertools.permutations(range(6)):
        ships = [spot[(5 * s + o) % 30] for s, f in enumerate(order) for o in at[f]]
        for (ax, ay), (bx, by) in itertools.combinations(ships, 2):
            worst = min(worst, max(abs(ax - bx) - (b[2] - b[0]), abs(ay - by) - (b[3] - b[1])))
    return worst


if __name__ == "__main__":
    pos, busy = fixed(), crowded()
    screens = {360: (780, 100, 250), 390: (844, 110, 270), 768: (1024, 90, 170), 1440: (900, 0, 0)}
    for w, (h, top, bottom) in screens.items():
        for d in (1, 2):
            W, cx, cy = fit(pos, w, h, top, bottom)
            im = board(pos, w * d, h * d, W * d, cx * d, cy * d)
            save(im, f"fixed-{w}@{d}x")
            if w == 390 and d == 2:
                for how in ("grey", "deutan", "protan", "tritan"):
                    save(change(im, how), f"fixed-390-{how}@2x")
        print(f"{w} x {h}: W = {W:.1f} px")
    later = dict(pos, roads=dict(pos["roads"]))
    for _ in range(2):  # blue has built on, so there are free corners to settle
        ends = [c for e, p in later["roads"].items() if p == "blue" for c in e if pos["built"].get(c, ("blue",))[0] == "blue"]
        later["roads"][next(e for e in EDGES if e not in later["roads"] and set(e) & set(ends) and all(pos["built"].get(c, ("blue",))[0] == "blue" for c in e))] = "blue"
    for name, p, ghosts in (("late-game", busy, False), ("build-and-select", later, True)):
        W, cx, cy = fit(p, 390, 844, 110, 270)
        save(board(p, 780, 1688, W * 2, cx * 2, cy * 2, ghosts), f"{name}-390@2x")
    save(board(busy, 2560, 1080, *fit(busy, 2560, 1080)), "late-game-2560")
    save(sheet(), "all-sprites")
    for t in ("1x", "2x"):
        print(f"all {len(INFO)} sprites at {t}: {sum(i['kb'][t] for i in INFO.values()):.0f} KB")
    print(f"late game: {len(busy['built'])} buildings, uncovered colour and ground pairs: {busy['missing']}")
    gap = ships_clear()
    print(f"smallest gap between two ships over all 720 coasts: {gap:.2f} W")
    assert gap >= 0, "two ships overlap"
    worst = covered()
    for what in ("settlement", "city", "road", "robber"):
        v = max(x for (_, k), x in worst.items() if k == what)
        print(f"most of a shield hidden by a {what}: {v:.2f} %")
        assert v < 0.5, "a shield is not clear"
    v = harbours_covered()
    print(f"most of a ship hidden by a building: {v:.2f} %")
    assert v < 8, "a harbour is not clear"  # only the edge of its sail
    v = min(x for (_, k), x in worst.items() if "gap" in k)
    print(f"smallest gap from a shield to a corner: {v:.2f} W")
    assert v >= spec.CORNER_FREE
