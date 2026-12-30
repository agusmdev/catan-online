"""assets/pack3d <family> --cycles: the baked models in a row, with soft light, from the game's camera.

Not the look of the game: that is --look. Use it to tell whether a fault is in the model or in the
shadows of the browser. `blender -b -t 2 --factory-startup -P cycles.py -- <family> <out.png> [NODE,...]`
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

family, out, only = (sys.argv[sys.argv.index("--") + 1 :] + [""])[:3]
build = Path(__file__).resolve().parent.parent / ".build" / family
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(build / "raw.glb"))
for m in bpy.data.materials:
    if m.name not in (family, "player"):
        continue
    t = m.node_tree
    bsdf = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")

    def picture(name, colour):
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(build / f"{name}.png"), check_existing=True)
        n.image.colorspace_settings.name = "sRGB" if colour else "Non-Color"
        return n.outputs["Color"]

    tint = t.nodes.new("ShaderNodeMix")
    tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"
    tint.inputs[0].default_value = 1
    t.links.new(picture("base", True), tint.inputs[6])
    tint.inputs[7].default_value = (0.05, 0.21, 0.67, 1) if m.name == "player" else (1, 1, 1, 1)
    t.links.new(tint.outputs[2], bsdf.inputs["Base Color"])
    parts = t.nodes.new("ShaderNodeSeparateColor")
    t.links.new(picture("orm", False), parts.inputs[0])
    t.links.new(parts.outputs[1], bsdf.inputs["Roughness"])
    t.links.new(parts.outputs[2], bsdf.inputs["Metallic"])
    relief = t.nodes.new("ShaderNodeNormalMap")
    t.links.new(picture("normal", False), relief.inputs["Color"])
    t.links.new(relief.outputs[0], bsdf.inputs["Normal"])

x = low = 0.0
high = 0.0
for o in sorted((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: o.name):
    if only and not any(o.name.startswith(n) for n in only.split(",")):
        bpy.data.objects.remove(o)
        continue
    corners = [o.matrix_world @ Vector(c) for c in o.bound_box]
    left, right = min(c.x for c in corners), max(c.x for c in corners)
    o.location.x += x - left
    x += right - left + 0.08
    low, high = min(low, *(c.z for c in corners)), max(high, *(c.z for c in corners))
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, low))
floor = bpy.data.materials.new("floor")
floor.diffuse_color = (0.1, 0.045, 0.02, 1)
bpy.context.object.data.materials.append(floor)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle, sun.data.color = 3.6, 0.12, (1, 0.93, 0.82)
sun.rotation_euler = Vector((15, -8, -21)).to_track_quat("-Z", "Y").to_euler()
world = bpy.data.worlds.new("sky")
world.color = (0.3, 0.3, 0.33)
camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
wide = max(x, 0.5)
camera.data.angle = math.radians(32)
middle, tilt = Vector((x / 2 - 0.04, 0, (low + high) / 2)), math.radians(52)
away = wide * 0.55 / math.tan(math.radians(16)) + 0.3
camera.location = middle + Vector((0, -math.sin(tilt), math.cos(tilt))) * away
camera.rotation_euler = (tilt, 0, 0)
scene = bpy.context.scene
for o in (sun, camera):
    scene.collection.objects.link(o)
scene.world, scene.camera = world, camera
scene.render.engine = "CYCLES"
scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.seed = 24, True, 1
scene.render.threads_mode, scene.render.threads = "FIXED", 2
scene.render.resolution_x, scene.render.resolution_y = 1200, 700
scene.view_settings.view_transform = "Khronos PBR Neutral"
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
