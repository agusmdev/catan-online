"""Bakes the carved originals onto the game meshes. The atlas, the washes and the export are those of
`common`; only the picture itself comes from single stones, beams and shingles instead of a flat part."""
import bpy
import numpy as np
from common import bake as line
from common import paint
from common.nodes import V, attribute, combine, mix, node, noise, put, step, stretch

from common.palette import linear
from models import LAMP, PAINTED

WOODS = {"#6b4a28", "#4a3524"}


@paint.material
def player_wood(p, seed, colour):  # the export knows the player's parts by this name
    """The white under the player's colour: split wood with its grain, checks and rubbed places."""
    grain = noise(stretch(p, 1, 1, 0.09), 85, 4, 0.65, 0.4)
    checks = step(noise(stretch(p, 1, 1, 0.05), 70, 2), 0.62, 0.70)
    c = mix(paint.shade(colour, 0.80), linear(colour), step(grain, 0.32, 0.58))
    return dict(colour=mix(c, paint.shade(colour, 0.5), checks * 0.6), height=grain * 0.0035 - checks * 0.003, rough=0.68, edge=0.9, brush=0.07)


@paint.material
def player_stone(p, seed, colour):
    """The same white on hewn stone, with the marks of the chisel."""
    cloud = noise(p, 16, 4, 0.6)
    chisel = noise(stretch(p, 1, 0.16, 0.5), 120, 2)
    c = mix(paint.shade(colour, 0.88), linear(colour), step(cloud, 0.32, 0.62))
    return dict(colour=c, height=cloud * 0.006 + chisel * 0.002, rough=0.85, edge=0.9, brush=0.05)


@paint.material
def cloth(p, seed, colour):
    """Heavy wool, faded where it rubs."""
    faded = step(noise(p, 11, 3), 0.45, 0.72)
    weave = noise(p, 150, 1)
    c = mix(linear(colour), paint.shade(colour, 1.9), faded * 0.45)
    return dict(colour=c, height=weave * 0.0012, rough=0.96, edge=1.0, brush=0.12)


# What burns by night, and in which light: the lantern as warm as its pool on the ground (G1's glow()).
# Redder than it looks: the tone curve of the hall turns bright colours pale.
LIGHTS = {LAMP: (1.0, 0.27, 0.018)}


def burning(m):
    """The light of a material, linear. Black for all that does not burn."""
    return next((light for glass, light in LIGHTS.items() if m["material"].name.startswith(f"painted-{glass}")), (0.0, 0.0, 0.0))


def soiled(colour):
    """Damp and earth at the foot of the robber. The colour of a player stays clean."""
    low = attribute("paint_low", "Factor")
    stain = noise(attribute("paint_co"), 30, 3)
    return mix(colour, linear("#4b3a22"), step(low + (stain - 0.5) * 0.9, 0.45, 1.05) * 0.62)


def material(key, player):
    colour, metal, rough = key
    if player:
        return player_stone(colour) if rough > PAINTED else player_wood(colour)
    if metal:
        return paint.iron(colour)
    if colour in WOODS:
        return paint.wood(colour)
    if rough >= 0.95:
        return cloth(colour)
    return paint.painted(colour, rough=rough)


def build(name, level, mesh, soft=38, material=material, foot=0.045):
    """A Blender object from one level of a kit model. foot: how high the damp of the ground climbs."""
    data = bpy.data.meshes.new(f"{name}-{level}")
    data.from_pydata([tuple(v) for v in mesh.verts], [], mesh.faces)
    slots, which = {}, []
    for key, player in zip(mesh.key, mesh.player):
        mat = material(key, player)
        if mat.name not in slots:
            slots[mat.name] = len(slots)
            data.materials.append(mat)
        which.append(slots[mat.name])
    data.polygons.foreach_set("material_index", which)
    if any(mesh.player):  # where the pattern of the player goes, in units
        marks = np.array([uv for face in mesh.mark for uv in face], np.float32)
        data.uv_layers.new(name="pattern", do_init=False).uv.foreach_set("vector", marks.ravel())
    o = bpy.data.objects.new(data.name, data)
    bpy.context.collection.objects.link(o)
    if level == "h":
        data.attributes.new("paint_co", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.array(mesh.co, np.float32).ravel())
        low = [max(0.0, 1 - v.z / foot) if foot else 0.0 for v in mesh.verts]
        data.attributes.new("paint_low", "FLOAT", "POINT").data.foreach_set("value", np.array(low, np.float32))
        data.attributes.new("paint_seed", "FLOAT", "POINT").data.foreach_set("value", np.array(mesh.seed, np.float32))
    data.shade_smooth()
    data.set_sharp_from_angle(angle=np.radians(soft))
    return o


# (level, how far outside the game mesh a ray starts, how far it looks inwards)
REACH = {"m": (0.009, 0.024), "l": (0.020, 0.055)}


def bake(built, carved, side, draft, together=False):
    """The four pictures of common.bake, taken from the carved originals. built: {node: [object]}.
    together: join the originals first. Blender bakes each one on its own, so with many of them it takes minutes less."""
    scene = bpy.context.scene
    names = list(carved)
    for i, name in enumerate(names):
        carved[name].location.x = i * 6
        bpy.ops.mesh.primitive_plane_add(size=3, location=(i * 6, 0, carved[name].get("floor", -0.003)))
        bpy.context.object.name = "floor"
    targets = {"m": [], "l": []}
    for node_name, (o,) in built.items():
        o.location.x = names.index(node_name.removesuffix("_low")) * 6
        targets["l" if node_name.endswith("_low") else "m"].append(o)
    if together:
        carved = {"all": line_up(list(carved.values()))}
    scene.render.engine = "CYCLES"
    c = scene.cycles
    c.device, c.seed, c.use_animated_seed, c.use_adaptive_sampling, c.use_denoising = "CPU", 1, False, False, False
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    scene.render.use_persistent_data = True

    def masks(m):
        if any(burning(m)):
            return combine(0.0, 1.0, 1.0)  # lit from inside: no frame throws shade on it
        dot = V.tree.nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        put(dot.inputs[0], node("NewGeometry", 1))
        put(dot.inputs[1], node("Bevel", 0, {"samples": 4}, Radius=0.004))
        near = node("AmbientOcclusion", 1, {"samples": 3}, Distance=0.012)
        far = node("AmbientOcclusion", 1, {"samples": 3}, Distance=0.10)
        return combine((V(dot.outputs["Value"]) * -1 + 1) * 3.0, near, far)

    plain = bpy.data.materials.new("target")
    plain.use_nodes = True
    picture = plain.node_tree.nodes.new("ShaderNodeTexImage")
    plain.node_tree.nodes.active = picture
    joined = {}
    for level, objects in targets.items():
        bpy.ops.object.select_all(action="DESELECT")
        for o in objects:
            t = o.copy()
            t.data = o.data.copy()
            t.data.materials.clear()
            t.data.materials.append(plain)
            t.data.polygons.foreach_set("material_index", [0] * len(t.data.polygons))
            scene.collection.objects.link(t)
            t.select_set(True)
            o.hide_render = True
        bpy.context.view_layer.objects.active = t
        bpy.ops.object.join()
        joined[level] = bpy.context.view_layer.objects.active
    out, met = {}, {}
    for kind, px, samples, what in (
        ("colour", side, 1 if draft else 4, lambda m: m["colour"] if m["material"].name.startswith("player") else soiled(m["colour"])),
        ("props", side // 2, 1 if draft else 4, lambda m: m["props"]),
        ("masks", side // 2, 4 if draft else 16, masks),
        ("glow", side // 2, 1 if draft else 4, lambda m: combine(*burning(m))),
        ("normal", side, 1 if draft else 4, None),
    ):
        image = bpy.data.images.new(kind, px, px, alpha=True, float_buffer=True, is_data=True)
        image.generated_color = (0, 0, 0, 0)
        picture.image = image
        for m in paint.MATERIALS.values():
            V.tree = m["tree"]
            if what:
                put(m["glow"].inputs[0], what(m))
            V.tree.links.new(m["glow"].outputs[0] if what else m["bsdf"], m["output"])
        c.samples = samples
        total = None
        for level, target in joined.items():
            for other in joined.values():
                other.hide_render = other is not target
            bpy.ops.object.select_all(action="DESELECT")
            for o in carved.values():
                o.select_set(True)
            target.select_set(True)
            bpy.context.view_layer.objects.active = target
            start, reach = REACH[level]
            bpy.ops.object.bake(
                type="EMIT" if what else "NORMAL", use_selected_to_active=True, cage_extrusion=start, max_ray_distance=start + reach,
                margin=max(1, line.MARGIN * px // 2048), margin_type="EXTEND", use_clear=True, uv_layer="atlas",
            )  # fmt: skip
            got = line.pixels(image)
            # Alpha says nothing: Blender makes the whole picture solid. But where a ray met something the
            # paint is never black and never quite smooth, and the other two pictures met the same things.
            if kind in ("colour", "props"):
                met[level, px] = got[..., :3].sum(-1) > 1e-4
            got[..., 3] = met[level, px]
            covered = float(met[level, px].mean())
            print(f"  {kind} {level}: {covered:.0%} of the atlas")
            assert 0.02 < covered < 0.9, f"the picture {kind} of level {level} is empty or solid"
            total = got if total is None else np.where(total[..., 3:] > 0, total, got)
        out[kind] = fill(total, neutral=(0.5, 0.5, 1) if not what else None)
    for o in list(joined.values()):
        bpy.data.objects.remove(o)
    for (o,) in built.values():
        o.location.x = 0
    return out


def line_up(objects):
    """One object from all, each where it stands."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    return objects[0]


def save_glow(picture, out, px=256):
    """glow.png: the lights alone, small. pack.ts puts it into the files as the emissive picture."""
    light = np.where(picture[..., 3:] > 0, picture[..., :3], 0)
    n = len(light) // px
    light = light.reshape(px, n, px, n, 3).mean((1, 3))
    share = light.max(-1) > 0.02
    print(f"  glow: {share.mean():.2%} of the atlas is light")
    assert 0.0001 < share.mean() < 0.05, "the picture of the lights is empty or too full"
    line.save(np.where(light <= 0.0031308, light * 12.92, 1.055 * np.maximum(light, 1e-6) ** (1 / 2.4) - 0.055), out / "glow.png")


def fill(picture, neutral):
    """Rays that met nothing leave holes: they take the colour of what is next to them."""
    known = picture[..., 3] > 0
    if neutral:
        picture[~known, :3] = neutral
        return picture
    for _ in range(12):
        if known.all():
            break
        total, count = np.zeros_like(picture[..., :3]), np.zeros(known.shape)
        for axis in (0, 1):
            for by in (-1, 1):
                there = np.roll(known, by, axis)
                total += np.roll(picture[..., :3], by, axis) * there[..., None]
                count += there
        new = ~known & (count > 0)
        picture[new, :3] = total[new] / count[new][:, None]
        picture[new, 3] = 1
        known = known | new
    return picture
