"""The pieces of the expansion Murallas y Estandartes: README.md says what they are and where they stand.

Shapes and carving are those of ../pieces (kit.py, carve.py), the atlas, the export and the packing those of
../common. Only games of the expansion load the files of this family.
"""

import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "pieces"), str(HERE.parent)]

import carve
from banners import BANNERS
from common import bake as line
from common import paint
from landmarks import LANDMARKS
from raid import LIFT, THINGS
from walls import WALLED

MODELS = BANNERS | WALLED | LANDMARKS | THINGS
SIZE = 1024  # at 2048 the file has twice the weight, and at the scales of the game nobody sees it
OUTLINES = line.SRC3D.parents[1] / "frontend/src/features/board3d/outlines-murallas.json"
# Share of the atlas for each model: the closer a player looks, the more.
DETAIL = {"wall": 0.62, "ruin": 0.85, "raid": 1.0, "raid_track": 0.42, "event_die": 1.5, **dict.fromkeys(LANDMARKS, 1.15)}
CLEAN = ("raid_track", "event_die", *LANDMARKS)  # they stand on no ground, so no earth sticks to them


def material(key, player):
    """The paints of the pieces, and gold and rock."""
    colour, metal, rough = key
    if not player and metal >= 0.9:
        return paint.gold(colour)
    if not player and rough == 0.88:
        return paint.stone(colour, "#5f5340")
    return carve.material(key, player)


def shift(o, z):
    for v in o.data.vertices:
        v.co.z += z


def measure(built):
    """--dry: the triangles and the size of each model, in the axes of the game. Seconds, and no picture."""
    for name, (o,) in built.items():
        if name.startswith("event_die"):
            shift(o, -LIFT)
        o.data.calc_loop_triangles()
        p = [v.co for v in o.data.vertices]
        spans = [(min(v[i] for v in p), max(v[i] for v in p)) for i in range(3)]
        x, z, y = spans[0], (-spans[1][1], -spans[1][0]), spans[2]
        print(f"  {name:22} {len(o.data.loop_triangles):5}  " + "  ".join(f"{k} {a:+.3f} {b:+.3f}" for k, (a, b) in zip("XYZ", (x, y, z))))


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    draft = "--draft" in args
    wanted = args[args.index("--only") + 1].split(",") if "--only" in args else [""]
    models = {n: f for n, f in MODELS.items() if any(n.startswith(w) for w in wanted)}
    side = int(os.environ.get("MURALLAS_SIZE", SIZE)) // (2 if draft else 1)
    start = time.time()
    carved, built, outlines = {}, {}, {}
    for name, make in models.items():
        model = make()
        if model.solids:  # as three.js has it: Y up, Z towards the player
            outlines[name] = [dict(front=[[round(c, 4) for c in p] for p in front], z=[round(-far, 4), round(-near, 4)]) for front, near, far in model.solids]
        carved[name] = carve.build(name, "h", model.levels["h"], material=material)
        if name in CLEAN:
            low = carved[name].data.attributes["paint_low"].data
            low.foreach_set("value", [0.0] * len(low))
        for level, node in (("m", name), ("l", f"{name}_low")):
            o = carve.build(name, level, model.levels[level], material=material)
            o.data["detail"] = DETAIL.get(name, 1.0)
            built[node] = [o]
    if "--dry" in args:
        return measure(built)
    if len(models) == len(MODELS):
        OUTLINES.write_text(json.dumps(outlines, separators=(",", ":")) + "\n")
    out = line.SRC3D / ".build" / "murallas"
    out.mkdir(parents=True, exist_ok=True)
    print("  faces that nobody can see, left out: " + ", ".join(f"{n} {line.drop_hidden(o)}" for n, o in built.items()))
    line.unwrap(built, side)
    shaped = time.time()
    pictures = carve.bake(built, carved, side, draft, together=True)
    line.save_atlas(pictures, out)
    carve.save_glow(pictures["glow"], out)
    baked = time.time()
    for name in ("event_die", "event_die_low"):
        if name in built:
            shift(built[name][0], -LIFT)
    line.export("murallas", built, out)
    settings = dict(family="murallas", size=side, doubleSided=False, draft=draft or len(models) < len(MODELS))
    (out / "family.json").write_text(json.dumps(settings))
    print(f"murallas: shapes {shaped - start:.1f} s, bake {baked - shaped:.1f} s, export {time.time() - baked:.1f} s")


main()
