"""Renders scenes and writes what the painter of assets/src3d/cards needs: light, normals, depth, and which object is where.

    tools/slot --light blender -b --factory-startup -t 2 -P assets/src3d/devcards/render.py -- OUT_FOLDER SCENE [SCENE ...]
        [--width 840] [--samples 64] [--scenes FOLDER]

A scene is `build()` in scenes/<name>.py, or `build(part)` for <name>:<part>. It returns the settings for paint.py.
Several scenes in one run take one turn of tools/slot. `--scenes` adds the folder of another family that uses this kit. `--blend` saves the scene and draws nothing.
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
import kit  # noqa: E402


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    p.add_argument("scenes", nargs="+")
    p.add_argument("--width", type=int, default=840)
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--dump", action="store_true", help="only the triangles, for a look without a render")
    p.add_argument("--scenes", dest="folder", type=Path)
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if a.folder:
        sys.path[:0] = [str(a.folder.resolve().parent), str(a.folder.resolve())]
    failed = []
    for scene in a.scenes:
        try:
            draw(scene, a.out / f"{scene.replace(':', '-')}.npz", a.width, a.samples, a.dump)
        except Exception:  # the others still use this turn
            traceback.print_exc()
            failed.append(scene)
    if failed:
        raise SystemExit(f"failed: {failed}")


def draw(scene, target, width, samples, dump=False):
    start = time.time()
    name, _, part = scene.partition(":")
    s = kit.reset()
    settings = importlib.import_module(name).build(*([part] if part else [])) or {}
    built = time.time()
    target.parent.mkdir(parents=True, exist_ok=True)
    layer, c, r = bpy.context.view_layer, s.cycles, s.render
    c.samples, c.seed, c.use_denoising, c.denoiser = samples, 7, True, "OPENIMAGEDENOISE"
    c.use_adaptive_sampling, c.adaptive_threshold = True, 0.03
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 5, 3, 3, 3, 12
    c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = 4, False, False
    r.film_transparent = not settings.get("sky", False)
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, round(width * settings.get("ratio", 1.5)), 100
    if dump:
        sys.path.insert(0, "/tmp/art3d/devcards/work")
        from plotmesh import dump as write
        write(str(target))
        cam = s.camera
        print("CAMERA", list(cam.location), list(cam.matrix_world.to_quaternion()), cam.data.lens)
        return
    layer.use_pass_normal = layer.use_pass_z = layer.use_pass_object_index = layer.use_pass_material_index = True
    r.image_settings.media_type = "MULTI_LAYER_IMAGE"
    r.image_settings.file_format, r.image_settings.color_depth = "OPEN_EXR_MULTILAYER", "32"
    with tempfile.TemporaryDirectory() as tmp:
        r.filepath, r.use_file_extension = f"{tmp}/r.exr", False
        bpy.ops.render.render(write_still=True)
        out = read(r.filepath, "Material" if settings.get("by_material") else "Object")
    out["normal"] = (out["normal"] @ np.array(s.camera.matrix_world.to_3x3())).astype(np.float16)  # x right, y up, z to the viewer
    np.savez(target, settings=json.dumps(settings), **out)
    print(f"RENDERED {scene} {target} built {built - start:.0f} s, drawn {time.time() - built:.0f} s", flush=True)


def read(path, index):
    f = oiio.ImageInput.open(path)
    data, k = {}, 0
    while f.seek_subimage(k, 0):
        spec = f.spec()
        px = f.read_image(k, 0, 0, spec.nchannels, "float")
        data |= {n: px[..., i] for i, n in enumerate(spec.channelnames)}
        k += 1
    find = lambda part, ch: next(v for n, v in data.items() if part in n and n.endswith("." + ch))
    ids = next(v for n, v in data.items() if f"{index} Index" in n or ("IndexMA" if index == "Material" else "IndexOB") in n)
    return {
        "colour": np.stack([find("Combined", c) for c in "RGB"], -1).astype(np.float32),
        "alpha": find("Combined", "A").astype(np.float16),
        "normal": np.stack([find("Normal", c) for c in "XYZ"], -1),
        "depth": np.minimum(next(v for n, v in data.items() if "Depth" in n), 1000).astype(np.float32),
        "index": np.round(ids).astype(np.uint8),
    }


main()
