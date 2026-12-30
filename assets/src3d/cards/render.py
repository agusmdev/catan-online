"""Renders one scene and writes what the painter needs: light, normals, depth and which object is where.

    blender -b --factory-startup -t 2 -P render.py -- SCENE OUT.npz [SCENE OUT.npz ...] [--width 840] [--samples 48]

A scene is scenes/<name>.py with `build(icon)`, and `<name>:icon` is its object alone. It returns the settings
for paint.py as a dictionary. Several scenes in one run take one turn of tools/slot.
"""
import argparse
import importlib
import json
import sys
import tempfile
import time
import traceback
from pathlib import Path

import bpy
import numpy as np
import OpenImageIO as oiio

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "scenes")]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("jobs", nargs="+")
    p.add_argument("--width", type=int, default=840)
    p.add_argument("--samples", type=int, default=48)
    p.add_argument("--dry", action="store_true", help="only build the scenes: finds mistakes in seconds")
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
    failed = []
    for scene, out in zip(a.jobs[::2], a.jobs[1::2], strict=True):
        try:
            render(scene, Path(out), a.width, a.samples, a.dry)
        except Exception:  # the others still use this turn
            traceback.print_exc()
            failed.append(scene)
    if failed:
        raise SystemExit(f"failed: {failed}")


def render(scene, target, width, samples, dry=False):
    start = time.time()
    name, _, icon = scene.partition(":")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    settings = importlib.import_module(name).build(bool(icon)) or {}
    built = time.time()
    if dry:
        print(f"BUILT {scene} {built - start:.1f} s, {sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')} faces")
        return

    s, layer = bpy.context.scene, bpy.context.view_layer
    s.render.engine = "CYCLES"
    c = s.cycles
    c.device, c.samples, c.seed, c.use_denoising = "CPU", samples, 7, True
    c.use_adaptive_sampling, c.adaptive_threshold = True, 0.03
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = 5, 3, 3, 12
    c.sample_clamp_indirect = 4
    s.render.film_transparent = True
    ratio = settings.get("ratio", 1.0 if icon else 1.5)
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = width, round(width * ratio), 100
    layer.use_pass_normal = layer.use_pass_z = layer.use_pass_object_index = True
    layer.use_pass_material_index = True
    s.render.image_settings.media_type = "MULTI_LAYER_IMAGE"
    s.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
    s.render.image_settings.color_depth = "32"
    with tempfile.TemporaryDirectory() as tmp:
        s.render.filepath = f"{tmp}/r.exr"
        s.render.use_file_extension = False
        bpy.ops.render.render(write_still=True)
        out = read(s.render.filepath, "Material" if settings.get("by_material") else "Object")
    cam = np.array(s.camera.matrix_world.to_3x3())
    out["normal"] = (out["normal"] @ cam).astype(np.float16)  # x right, y up, z to the viewer
    target.parent.mkdir(parents=True, exist_ok=True)
    np.savez(target, settings=json.dumps(settings), **out)
    print(f"RENDERED {scene} {target} built {built - start:.0f} s, drawn {time.time() - built:.0f} s")


def read(path, index):
    f = oiio.ImageInput.open(path)
    spec, data = f.spec(), {}
    k = 0
    while f.seek_subimage(k, 0):
        spec = f.spec()
        px = f.read_image(k, 0, 0, spec.nchannels, "float")
        for i, n in enumerate(spec.channelnames):
            data[n] = px[..., i]
        k += 1
    find = lambda part, ch: next(v for n, v in data.items() if part in n and n.endswith("." + ch))
    alpha = find("Combined", "A")
    return {
        "colour": np.stack([find("Combined", c) for c in "RGB"], -1).astype(np.float32),
        "alpha": alpha.astype(np.float16),
        "normal": np.stack([find("Normal", c) for c in "XYZ"], -1),
        "depth": np.minimum(next(v for n, v in data.items() if "Depth" in n), 1000).astype(np.float32),
        "index": np.round(next(v for n, v in data.items() if "Index" in n and (index in n or f"Index{index[0]}" in n or "IndexMA" in n and index == "Material" or "IndexOB" in n and index == "Object"))).astype(np.uint8),
    }


main()
