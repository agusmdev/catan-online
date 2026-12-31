# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.3.5", "pillow==12.0.0", "resvg-py==0.6.0"]
# ///
"""Sheets to judge the interface art of the expansion at the sizes players see. Run cards/build.py first.

    uv run --script assets/src/murallas/proof_cards.py --out DIR [--sprites DIR]

cards, cards-grey: every card large and small. fan-360: hands on a phone 360 px wide, at 2x density.
signs-zoom: goods beside resources at 16, 20 and 32 px, and the icons at 20 px, all three times as large.
"""
import argparse
import functools
import io
import sys
from pathlib import Path

import numpy as np
import resvg_py
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from shared import colour

a = argparse.ArgumentParser()
a.add_argument("--sprites", type=Path, default=HERE.parents[1] / "sprites")
a.add_argument("--out", type=Path, required=True)
a = a.parse_args()
a.out.mkdir(parents=True, exist_ok=True)

ACTIONS = {
    "works": ("road-crew", "masons", "good-seam", "new-route", "full-kilns"),
    "fair": ("market-day", "toll", "forced-barter", "town-feast", "caravan"),
    "watch": ("alarm-bell", "levy", "ambush", "scouts", "safe-conduct"),
}
GOODS = [f"murallas/good-{g}" for g in ("tile", "ale", "steel")]
RESOURCES = [f"cards/{r}" for r in ("wood", "brick", "wool", "wheat", "ore")]
card = lambda n: f"murallas/action-{n}"
VELLUM, OAK, INK = "#f7edd2", "#2a1c15", "#1d1420"


@functools.cache
def art(name, w, text=INK):
    svg = (a.sprites / f"{name}.svg").read_text().replace("currentColor", text)
    return Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg, width=w)))).convert("RGBA")


def rows(lines, width, ground):
    """lines: (names, width of each, gap)."""
    y, at = 12, []
    for names, w, gap in lines:
        ims = [art(n, w, VELLUM if ground == OAK else INK) for n in names]
        at += [(im, 12 + i * (w + gap), y) for i, im in enumerate(ims)]
        y += max(im.height for im in ims) + 12
    page = Image.new("RGBA", (width, y), ground)
    for im, x, yy in at:
        page.alpha_composite(im, (x, yy))
    return page


def fan(cards, w, step, k=2, angle=1.6):
    """The first card at the left and lowest in the pile."""
    page = Image.new("RGBA", (360 * k, round((w * 1.5 + 34) * k)), OAK)
    left = (360 - w - step * (len(cards) - 1)) / 2
    for i, n in enumerate(cards):
        turn = (len(cards) - 1) / 2 - i
        im = art(n, w * k * 2).rotate(turn * angle, Image.Resampling.BICUBIC, expand=True)
        im = im.resize((im.width // 2, im.height // 2), Image.Resampling.BOX)
        cx, cy = (left + step * i + w / 2) * k, (w * 0.75 + 10 + (0.42 * turn * turn if angle else 0)) * k
        page.alpha_composite(im, (round(cx - im.width / 2), max(0, round(cy - im.height / 2))))
    return page


def pile(pages):
    page = Image.new("RGBA", (max(p.width for p in pages), sum(p.height for p in pages)), OAK)
    y = 0
    for p in pages:
        page.paste(p, (0, y))
        y += p.height
    return page


def save(im, name):
    im.convert("RGB").save(a.out / f"{name}.webp", quality=90, method=2)


every = [card(n) for ns in ACTIONS.values() for n in ns]
backs = [f"murallas/back-{b}" for b in ACTIONS]
awards = [f"murallas/award-{b}" for b in (*ACTIONS, "laurel")]
sheet = rows([(every[0:8], 200, 12), (every[8:], 200, 12), (GOODS + backs, 200, 12), (awards, 200, 12), (every, 64, 12), (GOODS + backs + awards, 64, 12), (awards, 32, 12)], 1716, VELLUM)
save(sheet, "cards")
grey = colour.to_srgb(colour.luminance(np.asarray(sheet.convert("RGB"), float) / 255))
save(Image.fromarray((np.repeat(grey[..., None], 3, -1) * 255 + 0.5).astype("uint8")), "cards-grey")

mixed = [card(n) for i in range(5) for n in (ACTIONS["works"][i], ACTIONS["fair"][i], ACTIONS["watch"][i])]
four = [card(n) for n in ("masons", "caravan", "alarm-bell", "toll")]
save(pile([fan(four, 72, 26), fan(mixed[:8], 60, 20), fan(mixed[7:], 60, 20), fan(RESOURCES + GOODS, 72, 26), fan([*RESOURCES, *GOODS, *four], 40, 14, angle=0)]), "fan-360")

signs = [f"resources/{r}" for r in ("wood", "brick", "wool", "wheat", "ore", "tile", "ale", "steel")]
icons = [f"icons/murallas/{f.stem}" for f in sorted((a.sprites / "icons/murallas").glob("*.svg"))] + ["icons/knight", "icons/robber", "icons/dice"]
small = [rows([(signs, 16, 8), (signs, 20, 8), (signs, 32, 8), (icons, 20, 8), (icons, 32, 8)], 730, g) for g in (VELLUM, OAK)]
save(pile([p.resize((p.width * 2, p.height * 2), Image.Resampling.NEAREST) for p in small]), "signs-zoom")
