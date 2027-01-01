# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.3.5", "pillow==12.0.0", "resvg-py==0.6.0"]
# ///
"""Sheets to judge the interface art at the sizes players see. Run build.py first.

    uv run --script assets/src/cards/proof.py [--sprites DIR] [--out DIR]

vellum, oak: everything at real size. grey, deutan: the same, without colour and for a red-green deficiency.
hand-360: a hand of 9 resource and 3 development cards on a phone 360 px wide, at 2x density.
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
a.add_argument("--out", type=Path, default=HERE / "proof")
a = a.parse_args()
a.out.mkdir(parents=True, exist_ok=True)

RES = ["wood", "brick", "wool", "wheat", "ore"]
DEV = ["knight", "road-building", "year-of-plenty", "monopoly"] + [f"victory-point-{n}" for n in ("fountain", "belfry", "bridge", "inn", "dovecote")]
CHRONICLES = [f"chronicle-{n}" for n in ("fair-wind", "soft-rain", "deep-vein", "road-crew", "merchantmen", "pilgrims", "open-hand", "quiet")]
CARDS = [f"cards/{n}" for n in RES + DEV + ["back-resource", "back-development"] + CHRONICLES + ["back-chronicle"]]
CRESTS = [f"crests/{k}-{c}" for k in ("shield", "seal") for c in ("blue", "red", "orange", "white")]
AVATARS = [f"avatars/{n}" for n in ("lion", "eagle", "tower", "wolf", "stag", "boar", "bear", "griffin", "dragon", "horse", "ship", "oak")]
OTHER = ["awards/longest-road", "awards/largest-army", "awards/bridge-keeper", "emblem/emblem", "emblem/app-icon"]
SCENARIOS = [f"scenarios/{n}" for n in ("open-road", "duel", "fair", "river-mills", "lanterns", "coast-fires", "workshops")]
ICONS = sorted(f"icons/{f.stem}" for f in (a.sprites / "icons").glob("*.svg") if f.stem != "sheet")


@functools.cache
def art(name, w, text="#1d1420"):
    svg = (a.sprites / f"{name}.svg").read_text().replace("currentColor", text)
    return Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg, width=w)))).convert("RGBA")


def sheet(ground, text):
    page = Image.new("RGBA", (1720, 4200), ground)
    y = 16
    for names, sizes, gap in ((CARDS, (200, 64, 40), 12), (CRESTS, (160, 64, 40, 32, 20), 14), (OTHER, (200, 160, 64, 40, 32), 14), (SCENARIOS, (160, 48), 14), (AVATARS, (160, 64, 40, 32), 12), (ICONS, (32, 20), 14)):
        for w in sizes:
            x, tall = 16, 0
            for n in names:
                im = art(n, w, text)
                if x + w > page.width - 10:
                    x, y = 16, y + tall + gap
                page.alpha_composite(im, (x, y))
                x, tall = x + w + gap, max(tall, im.height)
            y += tall + 16
    return page.crop((0, 0, page.width, y)).convert("RGB")


def save(im, name):
    im.save(a.out / f"{name}.webp", quality=80, method=3)


def simulated(im, f):
    return Image.fromarray((np.clip(f(np.asarray(im, float) / 255), 0, 1) * 255 + 0.5).astype("uint8"))


vellum = sheet("#f7edd2", "#1d1420")
save(vellum, "vellum")
save(sheet("#2a1c15", "#f3e6c8"), "oak")
save(simulated(vellum, lambda c: np.repeat(colour.to_srgb(colour.luminance(c))[..., None], 3, -1)), "grey")
save(simulated(vellum, lambda c: colour.simulate(c, "deutan")), "deutan")


def hand(w, step, cards, k=2, angle=1.6):
    """A fan, the first card at the left and lowest in the pile."""
    page = Image.new("RGBA", (360 * k, round((w * 1.5 + 46) * k)), "#2a1c15")
    left = (360 - w - step * (len(cards) - 1)) / 2
    for i, n in enumerate(cards):
        turn = (len(cards) - 1) / 2 - i
        im = art(n, w * k * 2).rotate(turn * angle, Image.Resampling.BICUBIC, expand=True)
        im = im.resize((im.width // 2, im.height // 2), Image.Resampling.BOX)
        cx, cy = (left + step * i + w / 2) * k, (w * 0.75 + 12 + (0.42 * turn * turn if angle else 0)) * k
        page.alpha_composite(im, (round(cx - im.width / 2), max(0, round(cy - im.height / 2))))
    return page


mixed = [f"cards/{n}" for n in ("wood", "wood", "brick", "wool", "wool", "wheat", "wheat", "ore", "ore", "knight", "monopoly", "victory-point-belfry")]
shuffled = [f"cards/{n}" for n in ("wool", "ore", "wheat", "brick", "wood", "wheat", "ore", "wool", "wood", "year-of-plenty", "road-building", "knight")]
rows = [hand(72, 24, mixed), hand(40, 13.4, shuffled, angle=0)]
stack = Image.new("RGBA", (720, 300), "#2a1c15")  # only the top third shows
for c, names in enumerate((RES, ["ore", "wool", "wheat", "wood", "brick"], ["knight", "road-building", "year-of-plenty", "monopoly", "victory-point-inn"])):
    for i, n in enumerate(names):
        stack.alpha_composite(art(f"cards/{n}", 80), (60 + c * 230, 12 + i * 40))
rows.append(stack)
page = Image.new("RGB", (720, sum(r.height for r in rows)), "#2a1c15")
y = 0
for r in rows:
    page.paste(r.convert("RGB"), (0, y))
    y += r.height
save(page, "hand-360")
for f in sorted(a.out.glob("*.webp")):
    print(f"{f.name:16} {f.stat().st_size / 1024:6.1f} KB")
