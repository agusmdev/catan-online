"""The expansion "Caravanas y Fronteras": every piece of contracts/caravanas.md, each also as `_low`.

water.py, roads.py, houses.py and folk.py say what they are, shapes.py has what they share, paints.py the
paints. The carved originals and the way they get onto the game meshes are those of ../pieces. See README.md.
"""
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "pieces"), str(HERE.parent)]

import carve
import folk
import houses
import paints
import roads
import water
from common import bake as line
from common import ground

FAMILY = "caravanas"
SIZE = 2048
QUALITY = {"base": 77, "normal": 80, "orm": 70}  # 21 pieces on one atlas: with the usual one the file is too heavy
OUTLINES = line.SRC3D.parents[1] / "frontend/src/features/board3d/outlines.caravanas.json"
MODELS = {**water.MODELS, **roads.MODELS, **houses.MODELS, **folk.MODELS}
# Share of the atlas: small figures get more, the calm ground of the lake less.
DETAIL = {"lake": 0.62, "river": 0.9, "fair": 0.85, "coast_raider": 1.35, "rider": 1.25, "wagon": 1.15, "wagon_load": 1.0, "beacon": 1.2, "caravan": 1.1, "mill": 1.1}
CLEAN = {"river", "river_joint", "river_mouth", "lake", "bridge", "paving", "fair"}  # no damp foot: they lie on the ground


def pictured():
    """The two painted pictures of the lake, as materials of the names that water.py uses."""
    made = {}
    for name, picture in zip(("lake_ground", "lake_water"), water.lake_pictures()):
        made[name] = ground.paint(name, *picture)
    return {water.GROUND: made["lake_ground"], water.POND: made["lake_water"]}


def main():
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    draft, only = "--draft" in args, args[args.index("--only") + 1].split(",") if "--only" in args else None
    models = {n: f for n, f in MODELS.items() if not only or any(n.startswith(o) for o in only)}
    assert models, f"no model of {FAMILY} starts with {only}"
    side, start = SIZE // 2 if draft else SIZE, time.time()
    pictures = pictured() if "lake" in models else {}
    choose = lambda key, player: pictures.get(key[0]) or paints.material(key, player)
    carved, built, outlines = {}, {}, {}
    for name, make in models.items():
        model = make()
        if model.solids:  # as three.js has it: Y up, Z towards the player
            outlines[name] = [dict(front=[[round(c, 4) for c in p] for p in front], z=[round(-far, 4), round(-near, 4)]) for front, near, far in model.solids]
        o = carved[name] = carve.build(name, "h", model.levels["h"], material=choose, foot=0 if name in CLEAN else 0.03)
        o["floor"] = min(v.z for v in model.levels["h"].verts) - 0.003
        if name == "lake":
            spot = np.array(model.levels["h"].verts, np.float32)
            o.data.attributes.new("spot", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", spot.ravel())
        for level, node in (("m", name), ("l", f"{name}_low")):
            o = carve.build(name, level, model.levels[level], material=choose)
            o.data["detail"] = DETAIL.get(name, 1.0)
            built[node] = [o]
    if not only:
        OUTLINES.write_text(json.dumps(outlines, separators=(",", ":")) + "\n")
    out = line.SRC3D / ".build" / FAMILY
    out.mkdir(parents=True, exist_ok=True)
    print("  faces that nobody can see, left out: " + ", ".join(f"{n} {line.drop_hidden(o)}" for n, o in built.items()))
    line.unwrap(built, side)
    shaped = time.time()
    made = carve.bake(built, carved, side, draft, together=True)
    line.save_atlas(made, out)
    (out / "glow.png").unlink(missing_ok=True)
    if not only or any(n.startswith(("caravan", "coast_raider", "beacon", "workshop", "fair", "mill")) for n in models):
        carve.save_glow(made["glow"], out)
    baked = time.time()
    line.export(FAMILY, built, out)
    settings = dict(family=FAMILY, size=side, doubleSided=False, draft=draft or bool(only), quality=QUALITY)
    (out / "family.json").write_text(json.dumps(settings))
    print(f"{FAMILY}: shapes {shaped - start:.1f} s, bake {baked - shaped:.1f} s, export {time.time() - baked:.1f} s")


main()
