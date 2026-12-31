# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.3.5"]
# ///
"""Draws all interface art as SVG into assets/sprites/, with the sizes in assets/sprites/interface.json.

    uv run --script assets/src/cards/build.py [--out DIR]
"""
import argparse
import gzip
import importlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import ART
import mareas_icons
import murallas_icons
import voyages_icons
from icons import ICONS, icon, sheet
from svgpen import SvgPen

MODULES = ("resource_cards", "resource_signs", "development", "awards", "crests", "avatars", "emblem", "murallas", "voyages", "caravanas_icons", "caravanas_cards", "caravanas_emblems")
SHEETS = {"sheet": ("icons", ICONS), "murallas": ("icons/murallas", murallas_icons.ICONS), "voyages": ("icons/voyages", voyages_icons.ICONS), "mareas": ("icons/mareas", mareas_icons.ICONS)}  # file of the sheet: folder of its icons, drawings

p = argparse.ArgumentParser()
p.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[2] / "sprites")
a = p.parse_args()
for m in MODULES:
    importlib.import_module(m)
total, manifest = 0, {}


def write(name, svg, layer, box):
    global total
    f = a.out / f"{name}.svg"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(svg)
    size, sent = len(svg.encode()) / 1024, len(gzip.compress(svg.encode(), 9)) / 1024
    manifest[name] = {"layer": layer, "box": [box[0], -box[3], box[2], -box[1]], "kb": {"svg": round(size, 1), "gzip": round(sent, 1)}}
    total += sent
    print(f"{name:28} {size:6.1f} KB, {sent:5.1f} KB sent")


for name, (draw, box, layer, ink) in ART.items():
    pen = SvgPen(name, box, ink)
    draw(pen)
    write(name, pen.svg(), layer, box)
for name, (folder, icons) in SHEETS.items():
    before = total
    for i, body in icons.items():
        write(f"{folder}/{i}", icon(body), "icon", (-0.5, -0.5, 0.5, 0.5))
    text = sheet(icons)
    (a.out / f"icons/{name}.svg").write_text(text)
    sent = len(gzip.compress(text.encode(), 9)) / 1024
    total = before + sent  # the app loads the sheet or the single files, not both
    print(f"{'icons/' + name:28} {len(text) / 1024:6.1f} KB, {sent:5.1f} KB sent")
(a.out / "interface.json").write_text("{\n" + ",\n".join(f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in sorted(manifest.items())) + "\n}\n")
print(f"{'total':28} {total:.1f} KB sent, with the icons as sheets")
