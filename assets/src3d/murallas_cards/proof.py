# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.3.5", "pillow==12.0.0"]
# ///
"""Sheets to look at: every card at full size, beside today's cards, in a hand and 56 px wide on a phone, and without colour vision.

    uv run --script assets/src3d/murallas_cards/proof.py [CARD_FOLDER] [OUT_FOLDER]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

OLD = Path(__file__).resolve().parents[3] / "frontend/public/assets3d/art/cards"
new = Path(sys.argv[1]) if len(sys.argv) > 1 else OLD / "murallas"
out = Path(sys.argv[2] if len(sys.argv) > 2 else "/tmp/murallas-proof/cards")
GOODS = ["tile", "ale", "steel"]
DECKS = {"works": ["road-crew", "masons", "good-seam", "new-route", "full-kilns"], "fair": ["market-day", "toll", "forced-barter", "town-feast", "caravan"],
         "watch": ["alarm-bell", "levy", "ambush", "scouts", "safe-conduct"]}
OAK = "#3a2415"


def load(name, tag, width):
    p = next((q for q in (new / f"{name}@{tag}.webp", OLD / f"{name}@{tag}.webp") if q.exists()), None)
    if p is None:
        return None
    im = Image.open(p).convert("RGBA")
    return im if im.width == width else im.resize((width, round(width * im.height / im.width)), Image.LANCZOS)


def lay(sheet, name, x, y, width=420, tag="2x"):
    im = load(name, tag, width)
    if im:
        sheet.paste(im, (round(x), round(y)), im)


def grid(rows, file, width=420):
    gap = 20
    sheet = Image.new("RGB", (max(map(len, rows)) * (width + gap) + gap, len(rows) * (width * 3 // 2 + gap) + gap), OAK)
    for j, row in enumerate(rows):
        for i, name in enumerate(row):
            if name:
                lay(sheet, name, gap + i * (width + gap), gap + j * (width * 3 // 2 + gap), width)
    sheet.save(out / file)
    return sheet


out.mkdir(parents=True, exist_ok=True)
for deck, names in DECKS.items():
    grid([names], f"{deck}.png")
grid([[*GOODS, "back-works", "back-fair", "back-watch"]], "goods-and-backs.png")
grid([["knight", "monopoly", "road-building", "year-of-plenty", "victory-point-inn"], *DECKS.values()], "beside-development.png", 315)
grid([["wood", "brick", "wool", "wheat", "ore"], [*GOODS, "back-resource", "back-development"], ["back-works", "back-fair", "back-watch"]], "beside-resources.png", 315)

every = [n for names in DECKS.values() for n in names]
hand = Image.new("RGB", (1080, 1900), OAK)  # a phone of 360 px at three times its size
for j, names in enumerate(DECKS.values()):  # fanned: a third of each shows
    for i, n in enumerate(names):
        lay(hand, n, 30 + i * 72, 30 + j * 290, 168, "1x")
for i, n in enumerate(["wood", "brick", "tile", "wool", "wheat", "ale", "ore", "steel"]):
    lay(hand, n, 540 + i * 50, 30, 168, "1x")
for i, n in enumerate([*DECKS]):
    lay(hand, f"back-{n}", 540 + i * 176, 320, 168, "1x")
for i, n in enumerate(["back-resource", "back-development"]):
    lay(hand, n, 540 + i * 176, 610, 168, "1x")
for i, n in enumerate([*GOODS, *every]):  # each 56 px wide on the phone
    lay(hand, n, 24 + i % 6 * 176, 960 + i // 6 * 280, 168, "1x")
hand.save(out / "hand-360.png")

SIGHT = {"deutan": [[0.367, 0.861, -0.228], [0.280, 0.673, 0.047], [-0.012, 0.043, 0.969]], "protan": [[0.152, 1.053, -0.205], [0.115, 0.786, 0.099], [-0.004, -0.048, 1.052]],
         "tritan": [[1.256, -0.077, -0.179], [-0.078, 0.931, 0.148], [0.005, 0.691, 0.304]]}
row = Image.new("RGB", (5 * 176 + 16, 270), OAK)
for i, n in enumerate(["back-works", "back-fair", "back-watch", "back-development", "back-resource"]):
    lay(row, n, 16 + i * 176, 9, 168, "1x")
a = (np.asarray(row) / 255.0) ** 2.2
sheet = Image.new("RGB", (row.width, row.height * 4))
sheet.paste(row, (0, 0))
for j, m in enumerate(SIGHT.values()):
    sheet.paste(Image.fromarray((np.clip(a @ np.array(m).T, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)), (0, (j + 1) * row.height))
sheet.save(out / "colour-vision.png")
print("sheets in", out)
