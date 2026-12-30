"""The pieces: `road`, `settlement`, `city`, `robber`, each also `_low`. See README.md in this folder.

models.py says what they are, kit.py has the shapes, carve.py bakes the carved originals onto the
game meshes. The atlas, the export and the packing are those of assets/src3d/common.
"""

import json
import os
import sys
import time
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

import carve
from common import bake as line
from models import PIECES

SIZE = int(os.environ.get("PIECES_SIZE", 2048))  # smaller only to try the script
# Share of the atlas for each piece: the closer a player looks, the more.
OUTLINES = line.SRC3D.parents[1] / "frontend/src/features/board3d/outlines.json"
DETAIL = {"road": 1.0, "settlement": 1.15, "city": 1.0, "robber": 1.1}


def main():
    draft = "--draft" in sys.argv
    side = SIZE // 2 if draft else SIZE
    start = time.time()
    carved, built = {}, {}
    outlines = {}
    for name, make in PIECES.items():
        model = make()
        levels = model.levels
        if model.solids:  # as three.js has it: Y up, Z towards the player
            outlines[name] = [dict(front=[[round(c, 4) for c in p] for p in front], z=[round(-far, 4), round(-near, 4)]) for front, near, far in model.solids]
        carved[name] = carve.build(name, "h", levels["h"])
        for level, node in (("m", name), ("l", f"{name}_low")):
            o = carve.build(name, level, levels[level])
            o.data["detail"] = DETAIL[name]
            built[node] = [o]
    OUTLINES.write_text(json.dumps(outlines, separators=(",", ":")) + "\n")
    out = line.SRC3D / ".build" / "pieces"
    out.mkdir(parents=True, exist_ok=True)
    print("  faces that nobody can see, left out: " + ", ".join(f"{n} {line.drop_hidden(o)}" for n, o in built.items()))
    line.unwrap(built, side)
    shaped = time.time()
    pictures = carve.bake(built, carved, side, draft)
    line.save_atlas(pictures, out)
    carve.save_glow(pictures["glow"], out)
    baked = time.time()
    line.export("pieces", built, out)
    settings = dict(family="pieces", size=side, doubleSided=False, draft=draft)
    (out / "family.json").write_text(json.dumps(settings))
    print(f"pieces: shapes {shaped - start:.1f} s, bake {baked - shaped:.1f} s, export {time.time() - baked:.1f} s")


main()
