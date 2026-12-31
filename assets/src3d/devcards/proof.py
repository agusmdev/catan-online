# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow==12.0.0"]
# ///
"""Sheets to look at: the cards at full size, in a hand at 360 px, next to the resource cards, the awards at plate size, the board.

    uv run --script assets/src3d/devcards/proof.py [ART_FOLDER] [OUT_FOLDER]
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

art = Path(sys.argv[1] if len(sys.argv) > 1 else "frontend/public/assets3d/art")
out = Path(sys.argv[2] if len(sys.argv) > 2 else "/tmp/art3d/devcards")
other = Path(__file__).resolve().parents[3] / "frontend/public/assets3d/art"
OURS = ["knight", "road-building", "year-of-plenty", "monopoly", *(f"victory-point-{b}" for b in ("fountain", "belfry", "bridge", "inn", "dovecote")), "back-development"]
AWARDS = ["longest-road", "largest-army"]
EXPANSION = ["landmark-works", "landmark-fair", "landmark-watch", "laurel"]  # Murallas y Estandartes
OAK, VELLUM = "#3a2415", "#ecdcb8"


def load(kind, name, tag, width):
    p = art / kind / f"{name}@{tag}.webp"
    p = p if p.exists() else other / kind / f"{name}@{tag}.webp"
    if not p.exists():
        return None
    im = Image.open(p).convert("RGBA")
    return im.resize((width, round(width * im.height / im.width)), Image.LANCZOS)


def lay(sheet, im, x, y):
    if im:
        sheet.paste(im, (round(x), round(y)), im)


cards = Image.new("RGB", (5 * 440 + 20, 2 * 650 + 20), OAK)
for i, n in enumerate(OURS):
    lay(cards, load("cards", n, "2x", 420), 20 + i % 5 * 440, 20 + i // 5 * 650)
cards.save(out / "cards.png")

hand = Image.new("RGB", (1080, 1500), OAK)  # a phone of 360 px at three times its size
row = [n for n in OURS if n != "back-development"]
for i, n in enumerate(row):  # fanned: a third of each shows
    lay(hand, load("cards", n, "1x", 216), 30 + i * 98, 40)
for i, n in enumerate(["wood", "brick", "wool", "wheat", "ore", "knight", "year-of-plenty"]):  # both decks in one hand
    lay(hand, load("cards", n, "1x", 216), 30 + i * 132, 420)
for i, n in enumerate(["back-resource", "back-development", "knight", "road-building", "monopoly", "victory-point-inn"]):  # 56 px wide on the phone
    lay(hand, load("cards", n, "1x", 168), 20 + i * 176, 800)
d = ImageDraw.Draw(hand)
for j, ground in enumerate((OAK, VELLUM)):
    d.rectangle((0, 1090 + j * 200, 1080, 1290 + j * 200), fill=ground)
    x = 24
    for n in AWARDS:
        for size in (24, 32, 40):
            lay(hand, load("awards", n + "-small", "2x", size * 3), x, 1110 + j * 200)
            x += size * 3 + 22
        lay(hand, load("awards", n, "1x", 170), x, 1105 + j * 200)
        x += 200
hand.save(out / "hand.png")

if (art / "awards/laurel@2x.webp").exists():  # large, and at 24, 32 and 40 px of a phone, on oak and on vellum
    more = Image.new("RGB", (4 * 470 + 20, 2 * 470 + 2 * 150), OAK)
    d = ImageDraw.Draw(more)
    d.rectangle((0, 470, more.width, 940), fill=VELLUM)
    d.rectangle((0, 1090, more.width, 1240), fill=VELLUM)
    for i, n in enumerate(EXPANSION):
        for j in range(2):
            lay(more, load("awards", n, "2x", 440), 20 + i * 470, 15 + j * 470)
            for k, size in enumerate((24, 32, 40)):
                lay(more, load("awards", n + "-small", "2x", size * 3), 20 + i * 470 + (0, 90, 204)[k], 955 + j * 150)
    more.save(out / "murallas.png")

things = Image.new("RGB", (2 * 540 + 560, 700), OAK)
for i, n in enumerate(AWARDS):
    lay(things, load("awards", n, "2x", 512), 20 + i * 540, 90)
lay(things, load("panels", "costs", "2x", 524), 1100, 30)
things.save(out / "things.png")
print("sheets:", *(out / f"{n}.png" for n in ("cards", "hand", "things")))
