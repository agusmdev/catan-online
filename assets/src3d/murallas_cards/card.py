# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.3.5", "numba==0.63.1", "scipy==1.16.3", "pillow==12.0.0"]
# ///
"""Paints the renders with the hand of the other cards, puts them in the frame of their branch and writes the WebP files.

    uv run --script card.py RAW_FOLDER OUT_FOLDER [--only tile,road-crew] [--png]
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("dev_card", HERE.parent / "devcards/card.py")
dev = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dev)  # the development cards: same painter, same quiet lower edge
g9 = dev.g9  # the resource cards: same frame, same sizes, same limits

GOODS = {"tile": "#27c4c8", "ale": "#e07a1a", "steel": "#e4ecf6"}
WORKS = ("road-crew", "masons", "good-seam", "new-route", "full-kilns")
FAIR = ("market-day", "toll", "forced-barter", "town-feast", "caravan")
WATCH = ("alarm-bell", "levy", "ambush", "scouts", "safe-conduct")
# The enamel of a branch and its stones. The three differ in lightness as well, so that they stay apart without colour vision.
BRANCH = {"works": ("#2a9aa0", "#f2ead2"), "fair": ("#a01c22", "#35b981"), "watch": ("#24303f", "#7fb4ec")}
g9.ENAMEL |= {k: (g9.GREEN, stone) for k, stone in GOODS.items()} | BRANCH
HOME = {k: k for k in GOODS} | {k: "works" for k in WORKS} | {k: "fair" for k in FAIR} | {k: "watch" for k in WATCH}
MODULE = {k: "goods" for k in GOODS} | {k: v for k, v in HOME.items() if v in BRANCH}

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--only", default=",".join([*HOME, *(f"back-{b}" for b in BRANCH)]))
    p.add_argument("--png", action="store_true", help="also the large picture")
    a = p.parse_args()
    f = a.raw / "back-frame.npz"
    border = np.load(f)
    for name in a.only.split(","):
        if name.startswith("back-"):
            im = g9.compose(np.zeros((g9.H, g9.W, 3)), g9.frame(np.load(a.raw / f"backs-{name}.npz"), name[5:]))
        else:
            raw = np.load(a.raw / f"{MODULE[name]}-{name}.npz")
            dev.SHARE[name] = json.loads(str(raw["settings"])).get("brush", {})  # each scene says itself how much of the brush shows
            im = g9.compose(dev.picture(raw, name), g9.frame(border, HOME[name]))
        a.out.mkdir(parents=True, exist_ok=True)
        if a.png:
            Image.fromarray((im.clip(0, 1) * 255).round().astype(np.uint8), "RGBA").save(a.out / f"{name}.png")
        for w, tag, limit in ((420, "2x", 0), (210, "1x", 1)):
            g9.save(g9.shrink(im, w, w * 3 // 2, 0.25), a.out / f"{name}@{tag}.webp", g9.LIMIT["card"][limit])
