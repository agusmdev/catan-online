"""Quick pictures of the sea family from the camera of the game, with stand-in tiles."""
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

import coast
import harbour
from shape import Shape, lin, shade

SPRITES = Path(__file__).parents[3] / "assets/sprites/resources"
TERRAIN = "desert fields pasture hills pasture forest mountains forest fields hills forest pasture fields hills mountains forest mountains fields pasture".split()
GROUND = {"forest": "#3f7a43", "hills": "#c4643c", "pasture": "#8fae4e", "fields": "#e2b04a", "mountains": "#8f929c", "desert": "#e3c38a"}


def tiles():
    s = Shape(2)
    for h, kind in zip(coast.BOARD["hexes"], TERRAIN):
        x, z = coast.place(h)
        s.at(x, -0.14, z)
        c = lin(GROUND[kind])
        s.lathe([(0.97, 0, shade(c, 0.4)), (0.97, 0.125, shade(c, 0.7)), (0.95, 0.14, c)], 6, "paint", soft=False, cap=True)
        s.at(x, 0, z).lathe([(0.27, 0), (0.27, 0.05), (0.25, 0.06)], 20, "canvas", soft=False, cap=True)
    for i, x in ((3, 0), (9, 1), (14, 2)):  # houses on harbour corners, to see that they fit
        cx, cz = coast.COAST[i]
        s.at(cx, 0, cz).box((0.24, 0.18, 0.26), (0, 0.09, 0), "paint", lin("#d8492f")).__class__
    return s


def text(content, mat):
    c = bpy.data.curves.new("t", "FONT")
    c.body, c.size, c.align_x, c.align_y = content, 0.27 if content == "3:1" else 0.23, "CENTER", "CENTER"
    c.offset = 0.006
    c.materials.append(mat)
    return c


def picture(kind):
    """The resource beside the 2:1, as the code may draw it."""
    if kind in bpy.data.meshes:
        return bpy.data.meshes[kind]
    mesh = bpy.data.meshes.new(kind)
    r = 0.115
    mesh.from_pydata([(-r, -r, 0), (r, -r, 0), (r, r, 0), (-r, r, 0)], [], [(0, 1, 2, 3)])
    mesh.uv_layers.new().data.foreach_set("uv", (0, 0, 1, 0, 1, 1, 0, 1))
    m = bpy.data.materials.new(kind)
    m.use_nodes = True
    t, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    tex = t.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(f"{SPRITES}/{kind}@2x.webp")
    t.links.new(tex.outputs[0], b.inputs["Base Color"]), t.links.new(tex.outputs[1], b.inputs["Alpha"])
    mesh.materials.append(m)
    return mesh


def put(obs, name, m):
    o = obs[name].copy()
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = m
    return o


def light(night):
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.10, 0.13, 0.28, 1) if night else (0.62, 0.74, 0.95, 1)
    bg.inputs[1].default_value = 0.35 if night else 0.55
    def sun(rot, colour, power, angle):
        l = bpy.data.lights.new("l", "SUN")
        l.color, l.energy, l.angle = colour, power, math.radians(angle)
        o = bpy.data.objects.new("l", l)
        o.rotation_euler = [math.radians(v) for v in rot]
        bpy.context.scene.collection.objects.link(o)
    if night:
        sun((52, 0, -50), (1.0, 0.55, 0.22), 2.4, 6)
        sun((40, 0, 150), (0.4, 0.55, 1.0), 0.5, 10)
    else:
        sun((48, 0, -42), (1.0, 0.90, 0.74), 3.8, 3)


def view(size, look, dist, pitch=52, fov=32):
    sc = bpy.context.scene
    cam = bpy.data.cameras.new("c")
    cam.angle = math.radians(fov)
    o = bpy.data.objects.new("c", cam)
    sc.collection.objects.link(o)
    a = math.radians(pitch)
    at = Vector((look[0], -look[1], 0))
    o.location = at + Vector((0, -math.cos(a) * dist, math.sin(a) * dist))
    o.rotation_euler = (at - o.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = o
    sc.render.resolution_x, sc.render.resolution_y = size
    return o


def render(path, samples=20):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = samples, True, 2
    sc.cycles.use_adaptive_sampling, sc.cycles.adaptive_threshold = True, 0.06
    sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
    sc.cycles.denoising_prefilter, sc.cycles.denoising_quality = "FAST", "FAST"
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print("SHOT", path, flush=True)


def run(obs, out, name):
    """Every picture of one round in one process, so that a round takes one turn of tools/slot."""
    sc = bpy.context.scene
    for o in obs.values():
        sc.collection.objects.unlink(o)
    mode, _, tag = name.partition(":")
    modes = set(mode.split("+"))
    if "sheet" in modes:
        modes |= {"harbours", "close", "wide", "phone"}
    low = "_low" if "low" in modes else ""
    mat = next(iter(obs["port_any" + low].data.materials))
    plain = {}
    for n, c in (("ink", (0.02, 0.012, 0.02)), ("table", (0.10, 0.045, 0.02))):
        plain[n] = bpy.data.materials.new(n)
        plain[n].use_nodes = True
        plain[n].node_tree.nodes["Principled BSDF"].inputs[0].default_value = (*c, 1)

    def clear():
        for o in list(sc.collection.objects):
            sc.collection.objects.unlink(o)

    def harbour_at(kind, x, z, turn):
        world = Matrix.Translation((x, -z, 0)) @ Matrix.Rotation(turn, 4, "Z")
        put(obs, f"port_{kind}{low}", world)
        at = world @ Vector((harbour.MAST[0], -harbour.MAST[2], harbour.MAST[1]))
        lean = Matrix.Translation(at) @ Matrix.Rotation(math.radians(-22), 4, "X")
        put(obs, "port_sign" + low, lean)
        t = bpy.data.objects.new("t", text("3:1" if kind == "any" else "2:1", plain["ink"]))
        sc.collection.objects.link(t)
        t.matrix_world = lean @ Matrix.Translation((0.10 if kind != "any" else 0, -0.066, -0.005)) @ Matrix.Rotation(math.pi / 2, 4, "X")

        if kind != "any":
            sc.collection.objects.link(p := bpy.data.objects.new("p", picture(kind)))
            p.matrix_world = lean @ Matrix.Translation((-0.145, -0.066, -0.005)) @ Matrix.Rotation(math.pi / 2, 4, "X")

    if "harbours" in modes:
        s = Shape(1)
        s.box((9, 0.02, 9), (0, harbour.WATER - 0.012, 0), "paint", lin("#2b7f8f"))
        s.object("ground", mat)
        for i, kind in enumerate(harbour.KINDS):
            harbour_at(kind, (i % 3 - 1) * 1.15, (i // 3) * 1.25 - 0.6, 0.35 * (i % 3 - 1))
        light(False)
        view((1100, 820), (0, 0.05), 6.0, 42)
        render(out / f"{tag}-harbours{low}.png", 16)
        clear()
    if not modes & {"close", "wide", "phone"}:
        return
    for n in ("sea", "coast" + low, "frame_0" + low):
        put(obs, n, Matrix.Identity(4))
    tiles().object("tiles", mat)
    s = Shape(1)
    s.box((60, 0.02, 60), (0, -0.27, 0), "paint")
    s.object("table", plain["table"])
    for i, kind in coast.FIXED.items():
        harbour_at(kind, *coast.port_place(i))
    night = "night" in modes
    light(night)
    tail = ("-night" if night else "") + low
    if "close" in modes:
        view((1100, 740), (2.4, 3.6), 6.5, 46)
        render(out / f"{tag}-close{tail}.png", 16)
    if "wide" in modes:
        view((1440, 900) if "full" in modes else (1080, 675), (0, 0.15), 21)
        render(out / f"{tag}-1440{tail}.png", 24 if "full" in modes else 10)
    if "phone" in modes:
        view((360, 640), (0, 0.1), 25.5)
        render(out / f"{tag}-360{tail}.png", 40)
