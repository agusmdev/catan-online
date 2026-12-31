"""From models made of many painted parts to one mesh for each model and one atlas for the family.

1. Every different mesh gets its own place in the atlas. Copies share it.
2. Cycles bakes colour, normal, roughness and metal, and two masks: worn edges and hollows.
3. The masks go over the colour as a painter does it: a wash in the hollows, a dry brush on the edges.
4. Copies get their tint and the shadow of what stands near them as a colour on their corners.
5. The parts of each model become one mesh with the materials `<family>` and `player`.
"""

import json
import math
import random
import sys
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from . import atlas
from .nodes import V, combine, node, put
from .paint import MATERIALS
from .palette import linear

SRC3D = Path(__file__).resolve().parent.parent
MARGIN = 8  # px around each island in an atlas of 2048
WASH = np.array([0.55, 0.68, 0.72])  # how much a hollow takes from red, green and blue: warm shadows
SMALL_ROUND = 0.006  # radius of the edges that the normal picture rounds


def family(name, models, size=2048, double_sided=False, low_apart=False):
    """Build every model, bake them together and write assets/src3d/.build/<name>/ for pack.ts.

    models: {node name: function}. size: side of the atlas, 1024 or 2048. double_sided: only for
    things without thickness, such as sails. low_apart: `x_low` goes only into the file of the low
    level, which saves the others its download. In --draft the atlas has half the size.
    """
    start = time.time()
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    draft = "--draft" in args
    if "--only" in args:
        wanted = args[args.index("--only") + 1].split(",")
        models = {n: f for n, f in models.items() if any(n.startswith(w) for w in wanted)}
        assert models, f"no model of {name} starts with {wanted}"
    built = {n: build(n, make) for n, make in models.items()}
    out = SRC3D / ".build" / name
    out.mkdir(parents=True, exist_ok=True)
    hidden = {n: drop_hidden(objects) for n, objects in built.items()}
    made = time.time()
    print("  faces that nobody can see, left out: " + ", ".join(f"{n} {k}" for n, k in hidden.items()))
    side = size // 2 if draft else size
    parts = unwrap(built, side)
    unwrapped = time.time()
    save_atlas(bake(built, parts, side, draft), out)
    baked = time.time()
    export(name, built, out)
    settings = dict(family=name, size=side, doubleSided=double_sided, lowApart=low_apart, draft=draft or "--only" in args)
    (out / "family.json").write_text(json.dumps(settings))
    print(f"{name}: shapes {made - start:.1f} s, atlas {unwrapped - made:.1f} s, bake {baked - unwrapped:.1f} s, export {time.time() - baked:.1f} s")


def build(name, make):
    """Run a model function in a collection of its own."""
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    layer = next(x for x in bpy.context.view_layer.layer_collection.children if x.collection == c)
    bpy.context.view_layer.active_layer_collection = layer
    make()
    for o in c.objects:
        if o.modifiers:
            fixed = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            o.modifiers.clear()
            o.data = fixed
    bpy.context.view_layer.update()
    return list(c.objects)


def drop_hidden(objects):
    """Delete the faces from which no straight line leaves the model: they cost triangles and pixels.
    Copies stay whole. What stands on Z = 0 stands on the table, so its underside goes too."""
    world, floor = bmesh.new(), None
    for o in objects:
        m = o.data.copy()
        m.transform(o.matrix_world)
        world.from_mesh(m)
    lowest = min((v.co.z for v in world.verts), default=0)
    if abs(lowest) < 0.002:
        floor = lowest - 0.001
    tree = BVHTree.FromBMesh(world)
    world.free()
    rays, gone = dome(24), 0
    for o in objects:
        if o.data.users > 1:
            continue
        bm = bmesh.new()
        bm.from_mesh(o.data)
        turn = o.matrix_world.to_3x3().inverted().transposed()
        hidden = []
        for f in bm.faces:
            normal = (turn @ f.normal).normalized()
            if normal.length < 0.5:
                continue
            middle = f.calc_center_median()
            spin = Vector((0, 0, 1)).rotation_difference(normal)
            points = [o.matrix_world @ p for p in [middle, *(middle.lerp(v.co, 0.85) for v in f.verts)]]
            if not any(leaves_model(p + normal * 0.0015, spin @ r, tree, floor) for p in points for r in rays):
                hidden.append(f)
        gone += len(hidden)
        if hidden and len(hidden) < len(bm.faces):
            bmesh.ops.delete(bm, geom=hidden, context="FACES")
            bm.to_mesh(o.data)
        bm.free()
    return gone


def leaves_model(start, ray, tree, floor):
    return not (floor is not None and ray.z < -0.02) and tree.ray_cast(start, ray)[0] is None


# ---- the atlas ----


def unwrap(built, side):
    """{mesh: [(model, object), ...]} with the UV map `atlas` and the coordinates of the paint."""
    parts = {}
    for name, objects in built.items():
        for o in objects:
            parts.setdefault(o.data, []).append((name, o))
    bpy.ops.object.select_all(action="DESELECT")
    for i, (mesh, users) in enumerate(parts.items()):
        assert all(m and m.name in MATERIALS for m in mesh.materials) and mesh.materials, f"{users[0][0]}: a part has no material of common.paint"
        paint_coordinates(mesh, users[0][1], i)
        # A family may bring its own `pattern`, in units. It must come after `atlas`: the file goes by order.
        pattern = get(mesh.uv_layers["pattern"].uv, "vector", 2) if "pattern" in mesh.uv_layers else None
        for old in [u.name for u in mesh.uv_layers]:
            mesh.uv_layers.remove(mesh.uv_layers[old])
        mesh.uv_layers.new(name="atlas")
        if pattern is not None:
            mesh.uv_layers.new(name="pattern", do_init=False).uv.foreach_set("vector", pattern.ravel())
        mesh.uv_layers["atlas"].active_render = True
        mesh.uv_layers.active = mesh.uv_layers["atlas"]
        users[0][1].select_set(True)
    bpy.context.view_layer.objects.active = users[0][1]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.0)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    start = time.time()
    flat, labels, first = [], [], 0
    for mesh, users in parts.items():
        scale = max(max(o.matrix_world.to_scale()) for _, o in users)
        low = all(n.endswith("_low") for n, _ in users)
        k = mesh.get("detail", 1.0) * scale * (0.5 if low else 1.0)
        uv = get(mesh.uv_layers["atlas"].uv, "vector", 2)
        starts, corners = np.empty(len(mesh.polygons), np.int32), np.empty(len(mesh.loops), np.int32)
        mesh.polygons.foreach_get("loop_start", starts)
        mesh.loops.foreach_get("vertex_index", corners)
        real, drawn = areas(mesh, uv)
        label = atlas.islands(uv, corners, starts)
        labels.append(label + first)
        first += label.max() + 1
        flat.append(uv * k * math.sqrt(real / max(drawn, 1e-12)))
    packed, used = atlas.pack(np.concatenate(flat).astype(np.float64), np.concatenate(labels), side, MARGIN * side // 2048 or 1)
    at = 0
    for mesh, uv in zip(parts, flat):
        mesh.uv_layers["atlas"].uv.foreach_set("vector", packed[at : at + len(uv)].astype(np.float32).ravel())
        at += len(uv)
    print(f"  atlas: {len(parts)} parts, {first} islands, {used:.0%} of the square, packed in {time.time() - start:.1f} s")
    return parts


def areas(mesh, uv):
    """The area of a mesh in space and in the atlas."""
    mesh.calc_loop_triangles()
    tri = np.array([t.loops[:] for t in mesh.loop_triangles])
    d, e = uv[tri[:, 1]] - uv[tri[:, 0]], uv[tri[:, 2]] - uv[tri[:, 0]]
    return sum(t.area for t in mesh.loop_triangles), np.abs(d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0]).sum() / 2


def get(data, name, width):
    out = np.empty(len(data) * width, np.float32)
    data.foreach_get(name, out)
    return out.reshape(-1, width)


def paint_coordinates(mesh, o, index):
    """The long side of the part along Z, and another start for each part. Ground keeps its axes."""
    rng = random.Random(index * 7919 + 1)
    co = get(mesh.vertices, "co", 3) * np.array(o.matrix_world.to_scale())
    span = np.ptp(co, axis=0)
    if span[2] < 0.7 * span.max():
        co = co[:, [1, 2, 0]] if span[0] >= span[1] else co[:, [2, 0, 1]]
    co = co + np.array([rng.uniform(0, 50) for _ in range(3)])
    mesh.attributes.new("paint_co", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", co.astype(np.float32).ravel())
    mesh.attributes.new("paint_seed", "FLOAT", "POINT").data.foreach_set("value", np.full(len(co), rng.random(), np.float32))


# ---- baking ----


def bake(built, parts, side, draft):
    scene = bpy.context.scene
    place = {name: Matrix.Translation((i * 6, 0, 0)) for i, name in enumerate(built)}
    # The picture is painted on these copies. All the rest only throws shade.
    targets = []
    for i, (mesh, users) in enumerate(parts.items()):
        name, o = users[0]
        t = bpy.data.objects.new("target", mesh.copy())
        shared = len(users) > 1
        t.matrix_world = Matrix.Translation((i * 6, 40, 0)) @ Matrix.Diagonal((*o.matrix_world.to_scale(), 1)) if shared else place[name] @ o.matrix_world
        scene.collection.objects.link(t)
        targets.append(t)
        o.hide_render = not shared
    for name, objects in built.items():
        for o in objects:
            o.matrix_world = place[name] @ o.matrix_world
        lowest = min((o.matrix_world @ Vector(c)).z for o in objects for c in o.bound_box)
        if abs(lowest) < 0.002:  # it stands on something
            bpy.ops.mesh.primitive_plane_add(size=5, location=(*place[name].translation[:2], -0.002))
    bpy.ops.object.select_all(action="DESELECT")
    for t in targets:
        t.select_set(True)
    bpy.context.view_layer.objects.active = targets[0]
    bpy.ops.object.join()
    target = bpy.context.view_layer.objects.active
    scene.render.engine = "CYCLES"
    c = scene.cycles
    c.device, c.seed, c.use_animated_seed, c.use_adaptive_sampling, c.use_denoising = "CPU", 1, False, False, False
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    scene.render.use_persistent_data = True

    def masks(m):
        geometry = node("NewGeometry", 1)
        round_normal = node("Bevel", 0, {"samples": 4}, Radius=0.012)
        dot = V.tree.nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        put(dot.inputs[0], geometry)
        put(dot.inputs[1], round_normal)
        near = node("AmbientOcclusion", 1, {"samples": 3}, Distance=0.04)
        far = node("AmbientOcclusion", 1, {"samples": 3}, Distance=0.3)
        return combine((V(dot.outputs["Value"]) * -1 + 1) * 3.4, near, far)

    def rounded(m):
        """The relief on top of a rounded edge."""
        bump = m["bsdf"].node.inputs["Normal"]
        round_normal = node("Bevel", 0, {"samples": 4}, Radius=SMALL_ROUND)
        put(bump.links[0].from_node.inputs["Normal"] if bump.links else bump, round_normal)

    half = side // 2
    few = 1 if draft else 2
    out = {}
    for kind, px, samples, what in (
        ("colour", side, few, lambda m: m["colour"]),
        ("props", half, 1, lambda m: m["props"]),
        ("masks", half, 6 if draft else 14, masks),
        ("normal", half, 3 if draft else 6, rounded),
    ):
        start = time.time()
        image = bpy.data.images.new(kind, px, px, alpha=True, float_buffer=True, is_data=True)
        image.generated_color = (0, 0, 0, 0)
        for m in MATERIALS.values():
            V.tree = m["tree"]
            made = what(m)
            if kind != "normal":
                put(m["glow"].inputs[0], made)
            V.tree.links.new(m["bsdf"] if kind == "normal" else m["glow"].outputs[0], m["output"])
            n = V.tree.nodes.get("picture") or V.tree.nodes.new("ShaderNodeTexImage")
            n.name, n.image = "picture", image
            V.tree.nodes.active = n
        c.samples = samples
        bpy.ops.object.bake(type="NORMAL" if kind == "normal" else "EMIT", margin=max(2, MARGIN * px // 2048), margin_type="ADJACENT_FACES", use_clear=True, uv_layer="atlas")
        out[kind] = pixels(image)
        print(f"  {kind}: {px} px, {samples} samples, {time.time() - start:.1f} s")
    bpy.data.objects.remove(target)
    for name, objects in built.items():
        for o in objects:
            o.matrix_world = place[name].inverted() @ o.matrix_world
    return out


def pixels(image):
    w, h = image.size
    out = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(out)
    return out.reshape(h, w, 4)


def double(a):
    """Twice the size, smoothly."""
    for ax in (0, 1):
        before, after = np.roll(a, 1, ax), np.roll(a, -1, ax)
        pair = np.stack([a * 0.75 + before * 0.25, a * 0.75 + after * 0.25], ax + 1)
        shape = list(a.shape)
        shape[ax] *= 2
        a = pair.reshape(shape)
    return a


def save_atlas(baked, out):
    colour, props, masks = baked["colour"], baked["props"], baked["masks"]
    known = colour[..., 3] > 0
    edge_k, near, far = props[..., 0], masks[..., 1], masks[..., 2]
    worn = double((np.clip(masks[..., 0], 0, 1) * edge_k * np.sqrt(np.clip(near, 0, 1)))[..., None])
    near, far = np.clip(near, 0, 1), np.clip(far, 0, 1)
    hollow = double((1 - near * 0.75 - far * 0.25)[..., None])
    base = colour[..., :3] * (1 - np.clip(hollow, 0, 1) * WASH)
    dry = np.minimum(1, base * 2.1 + np.array(linear("bone")) * 0.1)
    base = base + (dry - base) * np.clip(worn * 1.4, 0, 1) * 0.8
    if known.any():
        base[~known] = base[known].mean(axis=0)
    srgb = np.where(base <= 0.0031308, base * 12.92, 1.055 * np.maximum(base, 1e-6) ** (1 / 2.4) - 0.055)
    save(srgb, out / "base.png")
    normal = baked["normal"][..., :3].copy()
    normal[baked["normal"][..., 3] == 0] = (0.5, 0.5, 1)
    save(normal, out / "normal.png")
    orm = np.stack([near * 0.4 + far * 0.6, np.clip(props[..., 1], 0.05, 1), np.clip(props[..., 2], 0, 1)], -1)
    orm[props[..., 3] == 0] = (1, 0.8, 0)
    save(orm, out / "orm.png")


def save(rgb, path):
    h, w = rgb.shape[:2]
    image = bpy.data.images.new(path.name, w, h, alpha=False, is_data=True)
    image.pixels.foreach_set(np.concatenate([np.clip(rgb, 0, 1), np.ones((h, w, 1))], -1).astype(np.float32).ravel())
    image.filepath_raw, image.file_format = str(path), "PNG"
    image.save()


# ---- one mesh for each model ----


def nearby_shade(co, normal, tree, rays):
    """How open the sky is at a corner, from 0 to 1."""
    turn = Vector((0, 0, 1)).rotation_difference(normal)
    start = co + normal * 0.004
    return sum(tree.ray_cast(start, turn @ r, 0.3)[0] is None for r in rays) / len(rays)


def dome(n):
    golden = math.pi * (3 - math.sqrt(5))
    out = []
    for i in range(n):
        z = math.sqrt(1 - (i + 0.5) / n)
        r = math.sqrt(1 - z * z)
        out.append(Vector((r * math.cos(i * golden), r * math.sin(i * golden), z)))
    return out


def export(name, built, out):
    for m in MATERIALS.values():
        m["material"]["player"] = m["material"].name.startswith("player")
    for old in ("player", name):
        if old in bpy.data.materials:
            bpy.data.materials[old].name = old + "-paint"
    finals = [bpy.data.materials.new(name), bpy.data.materials.new("player")]
    finals[0].name, finals[1].name = name, "player"
    count = {}
    for objects in built.values():
        for o in objects:
            count[o.data] = count.get(o.data, 0) + 1
    done = []
    rays = dome(20)
    for model, objects in built.items():
        world = bmesh.new()
        for o in objects:
            m = o.data.copy()
            m.transform(o.matrix_world)
            world.from_mesh(m)
        tree = BVHTree.FromBMesh(world)
        world.free()
        coloured = any(count[o.data] > 1 or "tint" in o for o in objects)
        copies = []
        for o in objects:
            mesh = o.data.copy()
            if o.matrix_world.determinant() < 0:
                mesh.flip_normals()
            mesh.transform(o.matrix_world)
            is_player = [bool(m["player"]) for m in mesh.materials]
            which = [int(is_player[p.material_index]) for p in mesh.polygons]
            mesh.materials.clear()
            for m in finals:
                mesh.materials.append(m)
            mesh.polygons.foreach_set("material_index", which)
            for a in ("paint_co", "paint_seed"):
                mesh.attributes.remove(mesh.attributes[a])
            if coloured:
                tint = np.array(o.get("tint", (1, 1, 1)))
                light = np.ones(len(mesh.vertices))
                if count[o.data] > 1:
                    light = np.array([0.35 + 0.65 * nearby_shade(v.co, v.normal, tree, rays) for v in mesh.vertices]) ** 0.7
                rgba = np.concatenate([np.clip(light[:, None] * tint, 0, 1), np.ones((len(light), 1))], 1)
                mesh.attributes.new("Color", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba.astype(np.float32).ravel())
            if any(which) and "pattern" not in mesh.uv_layers:
                pattern_coordinates(mesh)
            c = bpy.data.objects.new(model, mesh)
            bpy.context.scene.collection.objects.link(c)
            copies.append(c)
        bpy.ops.object.select_all(action="DESELECT")
        for c in copies:
            c.select_set(True)
        bpy.context.view_layer.objects.active = copies[0]
        if len(copies) > 1:
            bpy.ops.object.join()
        final = bpy.context.view_layer.objects.active
        if coloured:
            final.data.color_attributes.active_color = final.data.color_attributes["Color"]
        final.name = final.data.name = model
        done.append(final)
    bpy.ops.object.select_all(action="DESELECT")
    for f in done:
        f.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(out / "raw.glb"), export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
        export_materials="EXPORT", export_unused_textures=False, export_normals=True, export_texcoords=True, export_tangents=False,
        export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_active_vertex_color_when_no_material=False,
        export_animations=False,
    )  # fmt: skip


def pattern_coordinates(mesh):
    """A second UV map in units, for the pattern of the player: u runs level, v runs up the face."""
    layer = mesh.uv_layers.new(name="pattern", do_init=False)
    uv = np.zeros((len(mesh.loops), 2), np.float32)
    for p in mesh.polygons:
        up = Vector((0, 0, 1)) if abs(p.normal.z) < 0.95 else Vector((0, 1, 0))
        v = (up - p.normal * up.dot(p.normal)).normalized()
        u = v.cross(p.normal)
        for i in p.loop_indices:
            co = mesh.vertices[mesh.loops[i].vertex_index].co
            uv[i] = co.dot(u), co.dot(v)
    layer.uv.foreach_set("vector", uv.ravel())
