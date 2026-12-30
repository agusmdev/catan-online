"""Shared camera, render settings and command line."""
import argparse
import math
import os
import sys
import time

import bpy
from mathutils import Matrix, Vector

TILT = math.radians(32)  # from straight down
# view -> pixels, world units across the image, how far the board centre sits above the image centre (units)
VIEWS = {"desktop": ((1440, 900), 16.6, 0.08), "phone": ((780, 1688), 9.45, 2.1)}
LIMIT = 590 * 1024  # the brief allows 600 KB per image
OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "directions"))


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--view", choices=VIEWS, default="desktop")
    p.add_argument("--percent", type=int, default=100)
    p.add_argument("--samples", type=int, default=0)
    p.add_argument("--fast", action="store_true", help="rough preview in seconds")
    p.add_argument("--solo", default="", help="render one object as a 512 px sprite, for example tile.forest.0")
    p.add_argument("--out", default="")
    p.add_argument("--zoom", type=float, default=1.0)
    p.add_argument("--focus", type=float, nargs=2, default=None, help="board point to centre, for close-ups")
    return p.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def shoot(name, a, samples, exposure=0.0, look="None", transform="AgX", denoise=True, bounces=5):
    sc = bpy.context.scene
    (w, h), width, lift = VIEWS[a.view]
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    sc.collection.objects.link(cam)
    cam.data.type, cam.data.sensor_fit = "ORTHO", "HORIZONTAL"
    cam.data.ortho_scale, cam.data.clip_end = width / a.zoom, 200
    rot = Matrix.Rotation(TILT, 4, "X")
    aim = Vector((*a.focus, 0)) if a.focus else rot @ Vector((0, -lift, 0))
    cam.matrix_world = Matrix.Translation(aim + rot @ Vector((0, 0, 60))) @ rot
    sc.camera = cam
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.device, c.samples = "CPU", a.samples or (10 if a.fast else samples)
    c.use_adaptive_sampling, c.adaptive_threshold = True, 0.1 if a.fast else 0.03
    c.use_denoising = denoise
    c.denoiser, c.denoising_input_passes = "OPENIMAGEDENOISE", "RGB_ALBEDO_NORMAL"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = bounces, 3, 3, 8
    c.transmission_bounces = 2
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 4
    c.seed = 1
    sc.render.threads_mode, sc.render.threads = "FIXED", 2
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, a.percent
    if a.fast:
        sc.render.resolution_percentage = min(a.percent, 55)
    sc.view_settings.view_transform = transform
    sc.view_settings.look = look
    sc.view_settings.exposure = exposure
    if a.solo:
        keep = {o for o in bpy.data.objects if o.name == a.solo}
        assert keep, f"no object named {a.solo}"
        keep |= {c for o in keep for c in o.children_recursive}
        spot = next(o for o in keep if o.name == a.solo).matrix_world.translation
        for o in bpy.data.objects:
            o.hide_render = o.type == "MESH" and o not in keep
        cam.matrix_world.translation = spot + rot @ Vector((0, 0, 60))
        cam.data.ortho_scale, w, h = 2.2, 512, 512
        sc.render.resolution_x, sc.render.resolution_y, sc.render.film_transparent = w, h, True
    path = a.out or os.path.join(OUT, name, a.view + ".webp")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sc.render.image_settings.file_format = "WEBP" if path.endswith("webp") else "PNG"
    sc.render.image_settings.color_mode = "RGBA" if a.solo else "RGB"
    sc.render.image_settings.quality = 90
    sc.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    secs = time.time() - t
    quality = 90
    while path.endswith("webp") and os.path.getsize(path) > LIMIT and quality > 60:
        quality -= 5
        sc.render.image_settings.quality = quality
        bpy.data.images["Render Result"].save_render(path, scene=sc)
    assert not path.endswith("webp") or os.path.getsize(path) <= LIMIT, "image over budget"
    px = w * h * (sc.render.resolution_percentage / 100) ** 2
    print(f"RENDER {name} {a.view} {secs:.1f}s {c.samples} samples {px / 1e6:.2f} Mpx {os.path.getsize(path) / 1024:.0f} KB {path}")
