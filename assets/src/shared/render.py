"""Blender side: draws every sprite of the given asset files to raw PNG. Use render.sh, not this file."""
import argparse
import fnmatch
import importlib.util
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy

from shared import scene, spec
from shared.pen import Pen
from shared.sprite import REGISTRY

p = argparse.ArgumentParser()
p.add_argument("files", nargs="+")
p.add_argument("--only", default="*")
p.add_argument("--raw", required=True)
p.add_argument("--preview", action="store_true")
a = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])

cam = scene.setup()
for f in a.files:
    s = importlib.util.spec_from_file_location("asset_" + os.path.basename(f)[:-3], f)
    s.loader.exec_module(importlib.util.module_from_spec(s))
mat = scene.pigment()
sc = bpy.context.scene
names = [n for n in REGISTRY if fnmatch.fnmatch(n, a.only)]
assert names, f"no sprite matches {a.only}"
for name in names:
    o = REGISTRY[name]
    W = spec.PX["1x" if a.preview else "2x"] * o["scale"]
    pen = Pen()
    o["draw"](pen)
    ob = pen.object(name, mat)
    x0, y0, x1, y1 = (-0.5, -spec.HALF_H, 0.5, spec.HALF_H) if o["clip"] else pen.bounds()
    margin = (spec.INK_LINE + spec.VELLUM_LINE) * o["outline"] + (0 if o["clip"] else 0.008)
    # Whole pairs of 2x pixels from the anchor, so 1x is an exact half.
    k = W / 2
    box = [math.floor((x0 - margin) * k) / k, math.floor((y0 - margin) * k) / k, math.ceil((x1 + margin) * k) / k, math.ceil((y1 + margin) * k) / k]
    w, h = box[2] - box[0], box[3] - box[1]
    cam.location = ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2, 10)
    cam.data.ortho_scale = w
    sc.render.resolution_x, sc.render.resolution_y = round(w * W), round(h * W)
    sc.cycles.samples = 6 if a.preview else o["samples"]
    raw = os.path.join(a.raw, name.replace("/", "__"))
    sc.render.filepath = raw + ".png"
    t = time.time()
    bpy.ops.render.render(write_still=True)
    meta = {k: o[k] for k in ("layer", "outline", "shadow", "clip", "quality", "halo")}
    # y down, as in the browser
    json.dump(dict(meta, name=name, box=[box[0], -box[3], box[2], -box[1]], px=W, preview=a.preview), open(raw + ".json", "w"))
    print(f"SPRITE {name} {time.time() - t:.1f}s")
    bpy.data.objects.remove(ob)
