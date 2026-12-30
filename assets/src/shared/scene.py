"""Camera, light and pigment. Calibrated so a flat colour leaves the render as the hex that went in."""
import math

import bpy

FILL, KEY = 0.62, 0.38  # soft fill plus one key light; together 1.0 on the flat page
KEY_FROM = (-0.55, 0.60, 1.0)  # upper left, the same for every sprite


def setup(threads=2):
    from mathutils import Vector

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.device, c.use_denoising, c.denoiser = "CPU", True, "OPENIMAGEDENOISE"
    c.use_adaptive_sampling, c.adaptive_threshold = True, 0.03
    c.max_bounces, c.diffuse_bounces, c.seed = 1, 0, 1
    sc.render.threads_mode, sc.render.threads = "FIXED", min(2, threads)
    sc.render.film_transparent = True
    sc.render.filter_size = 1.2
    sc.view_settings.view_transform = "Standard"
    f = sc.render.image_settings
    f.file_format, f.color_mode, f.color_depth = "PNG", "RGBA", "16"

    w = bpy.data.worlds.new("fill")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = FILL

    d = bpy.data.lights.new("key", "SUN")
    way = Vector(KEY_FROM).normalized()
    d.energy, d.angle = KEY * math.pi / way.z, math.radians(18)
    o = bpy.data.objects.new("key", d)
    o.rotation_euler = way.to_track_quat("Z", "Y").to_euler()
    sc.collection.objects.link(o)

    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    cam.data.type, cam.data.sensor_fit, cam.data.clip_end = "ORTHO", "HORIZONTAL", 20
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def pigment():
    """Matte paint. Its tone drifts a little and it shows fine grain, but it never glints."""
    m = bpy.data.materials.new("pigment")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    link = t.links.new

    def new(kind, **kw):
        n = t.nodes.new("ShaderNode" + kind)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    pos = new("NewGeometry").outputs["Position"]

    def drift(scale, detail, lo, hi):
        n = new("TexNoise")
        link(pos, n.inputs["Vector"])
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
        r = new("MapRange")
        link(n.outputs[0], r.inputs[0])
        for i, v in enumerate((0.3, 0.7, lo, hi)):
            r.inputs[i + 1].default_value = v
        return r.outputs[0]

    mul = new("Math", operation="MULTIPLY")
    link(drift(5.0, 3.0, 0.955, 1.045), mul.inputs[0])
    link(drift(75.0, 2.0, 0.96, 1.04), mul.inputs[1])
    col = new("Attribute", attribute_name="Col").outputs["Color"]
    scale = new("VectorMath", operation="SCALE")
    link(col, scale.inputs[0])
    link(mul.outputs[0], scale.inputs["Scale"])
    bsdf, out = new("BsdfDiffuse"), new("OutputMaterial")
    link(scale.outputs[0], bsdf.inputs[0])
    link(bsdf.outputs[0], out.inputs[0])
    return m
