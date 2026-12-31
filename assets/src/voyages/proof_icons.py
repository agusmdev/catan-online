# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow==12.0.0", "resvg-py==0.6.0"]
# ///
"""The icons of Aguas sin nombre at 64, 32 and 20 px, on vellum and on oak, in assets/proof/voyages-icons.webp.

    uv run --script assets/src/voyages/proof_icons.py    after cards/build.py
"""
import io
import json
from pathlib import Path

import resvg_py
from PIL import Image

ASSETS = Path(__file__).resolve().parents[2]
names = [n for n in json.loads((ASSETS / "sprites/interface.json").read_text()) if n.startswith("icons/voyages/")]
im = Image.new("RGBA", (13 * 84, 2 * 330), "#f7edd2")
im.paste("#2a1c15", (0, 330, 13 * 84, 660))
for half, ink in ((0, "#1d1420"), (330, "#f3e6c8")):
    for i, n in enumerate(names):
        svg = (ASSETS / f"sprites/{n}.svg").read_text().replace("currentColor", ink)
        x, y = i % 13 * 84 + 8, half + i // 13 * 160 + 10
        for w, dx, dy in ((64, 0, 0), (32, 0, 76), (20, 42, 82)):
            im.alpha_composite(Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg, width=w)))).convert("RGBA"), (x + dx, y + dy))
im.convert("RGB").save(ASSETS / "proof/voyages-icons.webp", quality=88)
