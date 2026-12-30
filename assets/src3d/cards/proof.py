# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.3.5", "pillow==12.0.0"]
# ///
"""Sheets to judge the cards at the sizes players see them.

    uv run --script proof.py ART_FOLDER OUT_FOLDER [--prefix r1-] [--neighbours icons-HASH.webp]

cards: all at their largest. hand: a fan at 60 px, and one where only the left third shows, on oak and on vellum
by day, by night (as dim as the game makes it), without red and green (deutan, protan) and in grey. icons: 48, 32 and 24 px, then the
24 px ones enlarged; with --neighbours also in one row with the other icons of the game. Hand and icons are at 2x density, as on a phone.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from shared import colour

RES = ("wood", "brick", "wool", "wheat", "ore")
OAK, VELLUM, NIGHT = "#2e1d12", "#f3e6c8", "#120c0a"


def art(folder, group, name, w, tag="2x"):
    im = Image.open(folder / f"{group}/{name}@{tag}.webp").convert("RGBA")
    return im.resize((w, round(w * im.height / im.width)), Image.LANCZOS)


def seen(im, kind):
    c = np.asarray(im.convert("RGB"), float) / 255
    c = np.repeat(colour.to_srgb(colour.luminance(c))[..., None], 3, -1) if kind == "grey" else colour.simulate(c, kind)
    return Image.fromarray((np.clip(c, 0, 1) * 255).round().astype(np.uint8))


def dim(im, k=0.8):
    return Image.fromarray((np.asarray(im.convert("RGB"), float) * k).round().astype(np.uint8))


def fan(folder, names, w, step, ground, turn=2.2):
    k = 2
    page = Image.new("RGBA", (round((w + step * (len(names) - 1) + 40) * k), round((w * 1.5 + 34) * k)), ground)
    for i, n in enumerate(names):
        off = i - (len(names) - 1) / 2
        im = art(folder, "cards", n, w * k).rotate(-off * turn, Image.BICUBIC, expand=True)
        cx, cy = (20 + w / 2 + step * i) * k, (w * 0.75 + 10 + off * off * 0.8) * k
        page.alpha_composite(im, (round(cx - im.width / 2), max(0, round(cy - im.height / 2))))
        if step > w * 0.7:  # the badge of the game
            d = ImageDraw.Draw(page)
            bx, by = cx + w * k * 0.36, cy + w * k * 0.66
            d.ellipse((bx - 24, by - 24, bx + 24, by + 24), fill="#f7edd2", outline="#4a3018", width=3)
            d.text((bx - 6, by - 14), str(i + 1), fill="#1d1420", font_size=26)
    return page


def stacked(images, ground="#1b120c", gap=10):
    page = Image.new("RGB", (max(i.width for i in images), sum(i.height + gap for i in images)), ground)
    y = 0
    for i in images:
        page.paste(i.convert("RGB"), (0, y))
        y += i.height + gap
    return page


def main():
    p = argparse.ArgumentParser()
    p.add_argument("art", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--prefix", default="")
    p.add_argument("--neighbours", type=Path, help="the sheet of assets/src3d/icons: cells of 96 px in 7 columns")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    have = [n for n in (*RES, "back-resource") if (a.art / f"cards/{n}@2x.webp").exists()]
    if have:
        page = Image.new("RGBA", (440 * min(3, len(have)) + 20, 650 * ((len(have) + 2) // 3) + 20), OAK)
        for i, n in enumerate(have):
            page.alpha_composite(art(a.art, "cards", n, 420), (20 + 440 * (i % 3), 20 + 650 * (i // 3)))
        page.convert("RGB").save(a.out / f"{a.prefix}cards.webp", quality=90)
    faces = [n for n in RES if n in have]
    if len(faces) == 5:
        mixed = ["wood", "wool", "wood", "ore", "brick", "wheat", "wool", "brick", "ore", "wheat"]
        rows = [Image.new("RGBA", (1240, 280), OAK)]
        rows[0].alpha_composite(fan(a.art, faces, 60, 56, OAK), (0, 0))
        rows[0].alpha_composite(fan(a.art, mixed, 60, 20, OAK, 1.0), (640, 0))
        light = Image.new("RGBA", (1240, 280), VELLUM)
        light.alpha_composite(fan(a.art, faces, 76, 70, VELLUM), (0, 0))
        light.alpha_composite(fan(a.art, mixed, 60, 20, VELLUM, 1.0), (760, 0))
        night = Image.new("RGBA", (1240, 280), NIGHT)
        night.alpha_composite(fan(a.art, faces, 40, 37, NIGHT), (0, 0))
        night.alpha_composite(fan(a.art, mixed, 60, 20, NIGHT, 1.0), (640, 0))
        stacked([rows[0], light, dim(night), *(seen(rows[0], k) for k in ("deutan", "protan", "grey"))]).save(a.out / f"{a.prefix}hand.webp", quality=90)
    icons = [n for n in RES if (a.art / f"resources/{n}@2x.webp").exists()]
    if icons:
        rows = []
        for ground in (OAK, VELLUM):
            row = Image.new("RGBA", (1300, 270), ground)
            x = 10
            for i, n in enumerate(icons):
                row.alpha_composite(art(a.art, "resources", n, 128, "1x"), (10 + 136 * i, 6))
            for w in (48, 32, 24):
                for n in icons:
                    row.alpha_composite(art(a.art, "resources", n, w * 2, "1x"), (x, 150))
                    x += w * 2 + 14
            for i, n in enumerate(icons):  # 24 px on an old screen, four times as large
                row.alpha_composite(art(a.art, "resources", n, 24, "1x").resize((96, 96), Image.NEAREST), (710 + 104 * i, 20))
            rows.append(row)
        if a.neighbours:
            sheet = Image.open(a.neighbours).convert("RGBA")
            others = [sheet.crop((x * 96, y * 96, x * 96 + 96, y * 96 + 96)) for y in range(2) for x in range(7)]
            for ground, night in ((VELLUM, False), (OAK, False), (NIGHT, True)):
                row, x, y = Image.new("RGBA", (1300, 176), ground), 8, 4
                for w in (48, 32, 24):
                    if w == 32:
                        x, y = 8, 106
                    for pair in zip(icons, others):
                        for im in (art(a.art, "resources", pair[0], w * 2, "1x"), pair[1].resize((w * 2, w * 2), Image.LANCZOS)):
                            row.alpha_composite(im, (x, y))
                            x += w * 2 + 6
                rows.append(dim(row) if night else row)
        rows += [seen(rows[0], "deutan"), seen(rows[1], "grey")]
        stacked(rows).save(a.out / f"{a.prefix}icons.webp", quality=92)


main()
