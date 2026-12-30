# /// script
# dependencies = ["pillow==12.0.0"]
# ///
"""Rendered PNGs to the WebP files of the app: uv run --script pack.py FOLDER_WITH_PNGS

Writes frontend/public/assets3d/art/pages/ and frontend/src/lib/scenes.json, which gives each file
the hash of its content, so a browser never keeps an old one.
"""

import hashlib
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "frontend/public/assets3d/art/pages"
INDEX = ROOT / "frontend/src/lib/scenes.json"
TEXTURES = Path.home() / ".cache/comarca-textures"
# Gamma: how much the shadows open. The render keeps every tone, so this costs no new render.
LIFT = {"day": 1.42, "night": 1.12, "door-day": 1.12, "wall-day": 1.0}
LIMIT = {800: 90_000, 1600: 230_000}  # bytes: a phone's picture, a desk's picture


def save(picture, name, limit, quality=80):
    """The best quality that fits the limit."""
    file = OUT / f"{name}.webp"
    while True:
        picture.save(file, "WEBP", quality=quality, method=6)
        if file.stat().st_size <= limit or quality <= 40:
            return
        quality -= 6


def fit(picture, width):
    return picture.resize((width, round(picture.height * width / picture.width)), Image.LANCZOS)


def planks():
    """The table top under every page: a quiet tile that repeats without a seam."""
    source = Image.open(TEXTURES / "oak_wood_planks_diff_1k.jpg").convert("RGB")
    # Without its broad light and dark patches and knots, the eye does not see where it repeats.
    broad = source.filter(ImageFilter.BoxBlur(60))
    level = Image.new("RGB", source.size, (118, 84, 56))
    fine = ImageChops.add(level, ImageChops.subtract(source, broad, 1, 128), 1, -128)
    save(ImageEnhance.Contrast(fine).enhance(0.95), "planks", 80_000, 60)


def main(folder):
    OUT.mkdir(parents=True, exist_ok=True)
    planks()
    for file in sorted(Path(folder).glob("*.png")):
        picture = Image.open(file)
        if file.stem.startswith("chair"):
            save(fit(picture.convert("RGBA"), 360), file.stem.removesuffix("-day"), 26_000)
            continue
        lift = 1 / LIFT.get(file.stem, LIFT[file.stem.rsplit("-", 1)[1]])
        picture = picture.convert("RGB").point([round(255 * (v / 255) ** lift) for v in range(256)] * 3)
        for width in (800,) if file.stem.startswith("table-tall") else (800, 1600):
            save(fit(picture, width), f"{file.stem}-{width}", LIMIT[width])
    index = {f.stem: hashlib.sha256(f.read_bytes()).hexdigest()[:8] for f in sorted(OUT.glob("*.webp"))}
    INDEX.write_text(json.dumps(index, indent=2) + "\n")
    for f in sorted(OUT.glob("*.webp")):
        print(f"{f.stat().st_size / 1000:6.0f} KB  {f.name}")


main(sys.argv[1])
