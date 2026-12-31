# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow==12.0.0", "numpy==2.3.5", "resvg-py==0.6.0"]
# ///
"""Puts the pieces of the expansion on a late board, as the app will, and measures that they cover no number.

    uv run --script assets/src/murallas/proof.py --out DIR [--sprites DIR]

board-360@1x is what a phone shows; board-360-zoom is the same picture three times as large.
"""
import json
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shared import compose as c
from shared import spec

RANKS, STATES, BRANCHES = (1, 2, 3), ("ready", "resting"), ("works", "fair", "watch")
WHO = list(spec.PLAYERS)
KINDS = [(r, s) for r in RANKS for s in STATES]


def position():
    """A crowded game: two cities in ruins, walls, the three landmarks, and banners on the free corners."""
    pos, more, rng = c.crowded(), [], random.Random(5)
    cities = [k for k, (_, b) in pos["built"].items() if b == "city"]
    put = lambda name, at, dy=0.0: more.append(("piece", c.CORNER[at][1] + dy, f"murallas/{name}", *c.CORNER[at], 1))
    for i, k in enumerate(cities):
        who = pos["built"][k][0]
        if i % 6 == 5:
            del pos["built"][k]
            put(f"ruin-{who}", k)
            put(f"landmark-{BRANCHES[i // 6 % 3]}", k, -1e-6)
            continue
        if i % 4 < 3 and i < 11:
            put(f"landmark-{BRANCHES[i % 3]}", k, -1e-6)
        if i % 2 == 0:
            put("wall", k, 1e-6)
    free = [k for k in c.CORNER if k not in pos["built"] and not any(m[3:5] == c.CORNER[k] for m in more)]
    rng.shuffle(free)
    for i, k in enumerate(free[:22]):
        rank, state = KINDS[i % 6]
        if i == 0:
            put(f"banner-{rank}-{state}-selected", k, -1e-6)
        put(f"banner-{rank}-{state}-{WHO[(i + i // 6) % 6]}", k)
    x, y = c.HEX[0]
    more.append(("robber", y, "murallas/raid", x - 0.62, y + 0.05, 1))
    return dict(pos, more=more)


def table(W):
    """Every piece in every colour, on the colour of a terrain, at the size of a hexagon of W px."""
    rows = [f"banner-{r}-{s}-{{}}" for s in STATES for r in RANKS] + ["ruin-{}", "city", "wall", "landmark-works", "landmark-fair", "landmark-watch", "all", "sacked"]
    cw, ch = round(W * 0.72), round(W * 0.78)
    im = Image.new("RGBA", (cw * len(rows), ch * 7), spec.GROUND["fields"])
    for j, who in enumerate(WHO):
        for i, row in enumerate(rows):
            x, y = i * cw, j * ch
            im.paste(Image.new("RGBA", (cw, ch), list(spec.GROUND.values())[(i + j) % 6]), (x, y))
            city = f"pieces/city-{who}"
            stacks = {
                "city": [city],
                "wall": [city, "murallas/wall"],
                "all": [f"murallas/landmark-{BRANCHES[j % 3]}", city, "murallas/wall"],
                "sacked": [f"murallas/landmark-{BRANCHES[(j + 1) % 3]}", f"murallas/ruin-{who}"],
            }
            names = [f"murallas/{row.format(who)}"] if "{" in row else stacks.get(row) or [f"murallas/{row}", city]
            for n in names:
                for part in (c.INFO[n].get("shadow"), n):
                    if part:
                        c.paste(im, part, x + cw / 2, y + ch * 0.58, W)
    faces = [f"murallas/die-{k}" for k in ("march", "forced-march", "muster", *BRANCHES, "roll-1", "roll-2", "roll-3")]
    for i, n in enumerate([*faces, "dice/ivory-5", "dice/red-6", "murallas/raid", "pieces/robber"]):
        c.paste(im, n, (i + 0.5) * cw, ch * (6.5 if "di" in n and "raid" not in n else 6.75), W)
    return im.convert("RGB")


def covered():
    """The most of any number shield, in %, that a piece hides on any corner of its tile."""
    W, n = 320, 640

    def alpha(name, x, y):
        im = Image.new("RGBA", (n, n))
        c.paste(im, name, n / 2 + x * W, n / 2 + y * W, W)
        return np.asarray(im.getchannel("A"), float) / 255

    shields = [alpha(k, 0, 0) for k in c.INFO if k.startswith("tokens/shield") and not k.endswith("shadow")]
    for name in sorted(k for k in c.INFO if k.startswith("murallas/") and k.endswith(("blue", "wall")) or k.startswith("murallas/landmark") and not k.endswith("shadow")):
        on = [alpha(name, *at) for at in c.B["hex"]]
        yield name, max((a * t).sum() / t.sum() * 100 for a in on for t in shields)


def main():
    for f in Path(c.args.sprites, "murallas").glob("*.json"):  # also a rough render that is in no manifest
        c.INFO["murallas/" + f.stem] = json.loads(f.read_text())
    for n, d in c.INFO.items():
        if n + "-shadow" in c.INFO:
            d["shadow"] = n + "-shadow"
    pos = position()
    for d in (1, 2):
        W, cx, cy = c.fit(pos, 360, 780, 100, 250)
        im = c.board(pos, 360 * d, 780 * d, W * d, cx * d, cy * d).crop((0, 130 * d, 360 * d, 510 * d))
        c.save(im, f"board-360@{d}x")
        if d == 1:
            c.save(im.resize((1080, 1140), Image.Resampling.LANCZOS), "board-360-zoom")
        else:
            c.save(c.change(im, "grey"), "board-360-grey@2x")
    small = table(61)
    c.save(small, "pieces-61")
    c.save(small.resize((small.width * 3, small.height * 3), Image.Resampling.LANCZOS), "pieces-61-zoom")
    c.save(table(140), "pieces-140")
    worst = dict(covered())
    for name, v in sorted(worst.items(), key=lambda t: -t[1])[:6]:
        print(f"most of a shield hidden by {name}: {v:.2f} %")
    assert max(worst.values()) < 0.5, "a shield is not clear"


main()
