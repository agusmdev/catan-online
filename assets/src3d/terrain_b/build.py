"""The family terrain_b: fields, mountains and desert. `assets/pack3d terrain_b --look` runs it.

It paints its own atlas (paint.py) in place of the shared bake, so that rows, snow lines and sails lie
where the model needs them, and many parts share the same pixels.
"""
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mesh  # noqa: E402
import paint  # noqa: E402
import tiles  # noqa: E402

OUT = HERE.parent / ".build" / "terrain_b"
TALLEST, HIGH, LOW = 0.55, 5000, 1200


def sheets():
    """The atlas, kept in the temporary folder while paint.py does not change."""
    key = hashlib.sha256((HERE / "paint.py").read_bytes()).hexdigest()[:12]
    kept = Path(tempfile.gettempdir()) / f"terrain_b-{key}.npz"
    if kept.exists():
        with np.load(kept) as f:
            return [f[k].astype(np.float32) / 255 for k in ("col", "nor", "orm")]
    out = paint.atlas()
    part = kept.with_suffix(f".{os.getpid()}.npz")
    np.savez(part, **{k: (a * 255 + 0.5).astype(np.uint8) for k, a in zip(("col", "nor", "orm"), out)})
    part.replace(kept)
    return out


def ground_shade(col, orm, name, m, tree, size=74):
    """Soft occlusion where things meet the ground, painted into the tile's own part of the atlas."""
    x0, y0 = paint.TOPS[name]
    w, h = paint.CELL
    dirs, up = mesh.rays(20), Vector((0, 0, 1))
    ground = mesh.tree_of(m, name)  # the plate and the dunes on it
    rows = round(size * h / w)
    small = np.ones((rows, size), np.float32)
    for j in range(rows):
        for i in range(size):
            x, z = ((i + 0.5) / size - 0.5) * w / paint.PER_UNIT, ((j + 0.5) / rows - 0.5) * h / paint.PER_UNIT
            if paint.side(x, z) > 0:
                at, normal = ground.ray_cast(Vector((x, -z, 1)), -up)[:2]
                if at is not None:
                    small[j, i] = mesh.occlusion(tree, at, normal if normal.z > 0 else -normal, dirs, 0.30)
    y, x = (np.arange(h) + 0.5) * rows / h - 0.5, (np.arange(w) + 0.5) * size / w - 0.5
    yi, xi = np.clip(y.astype(int), 0, rows - 2), np.clip(x.astype(int), 0, size - 2)
    fy, fx = np.clip(y - yi, 0, 1)[:, None], np.clip(x - xi, 0, 1)[None]
    big = ((small[yi][:, xi] * (1 - fx) + small[yi][:, xi + 1] * fx) * (1 - fy)
           + (small[yi + 1][:, xi] * (1 - fx) + small[yi + 1][:, xi + 1] * fx) * fy)
    big = paint.blur(big, 3)
    col[y0:y0 + h, x0:x0 + w] *= (0.50 + 0.50 * big)[..., None] ** np.array([0.9, 1, 1.05], np.float32)
    orm[y0:y0 + h, x0:x0 + w, 0] *= big


def part_shade(m, tree, ground_faces):
    dirs = mesh.rays(12, 5)

    def shade(me):
        value, seen = np.ones((len(me.loops), 4), np.float32), {}
        for p in me.polygons:
            if p.index in ground_faces:
                continue
            for li in p.loop_indices:
                vi = me.loops[li].vertex_index
                n = me.vertices[vi].normal if p.use_smooth else p.normal
                key = (vi, round(n.x, 2), round(n.y, 2), round(n.z, 2))
                if key not in seen:
                    # a little inside the face: in a sharp corner the next face would hide all the light
                    a = mesh.occlusion(tree, me.vertices[vi].co.lerp(p.center, 0.3) + n * 0.003, n, dirs, 0.14)
                    low = 0.80 if m.sheet[p.index] == "crag" else 0.58  # snow stays white
                    seen[key] = low + (1 - low) * min(a * 1.15, 1)
                a = seen[key]
                value[li, :3] = (a ** 0.9, a, a ** 1.05)
        return value.ravel()
    return shade


def picture(name, layer, folder):
    im = bpy.data.images.new(name, paint.SIZE, paint.SIZE, alpha=False)
    if name != "base":
        im.colorspace_settings.name = "Non-Color"
    px = np.ones((paint.SIZE, paint.SIZE, 4), np.float32)
    px[..., :3] = layer[::-1]
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw, im.file_format = str(folder / f"{name}.png"), "PNG"
    im.save()
    return im


def material(col, nor, orm, folder):
    mat = bpy.data.materials.new("painted")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    def tex(name, layer):
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = picture(name, layer, folder)
        return node.outputs[0]
    tint = nt.nodes.new("ShaderNodeVertexColor")
    tint.layer_name = "Color"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs[0].default_value = 1
    nt.links.new(tex("base", col), mix.inputs[6])
    nt.links.new(tint.outputs[0], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    split = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex("orm", orm), split.inputs[0])
    nt.links.new(split.outputs[1], bsdf.inputs["Roughness"])
    nt.links.new(split.outputs[2], bsdf.inputs["Metallic"])
    bump = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tex("normal", nor), bump.inputs["Color"])
    nt.links.new(bump.outputs[0], bsdf.inputs["Normal"])
    return mat


def build(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col, nor, orm = sheets()
    made = {}
    for name, (m, top) in tiles.everything().items():
        low = name.endswith("_low")
        tall, limit = max(p[1] for p in m.v), LOW if low else HIGH
        print(f"{name}: {m.triangles} triangles, {tall:.3f} high", flush=True)
        if m.triangles > limit or tall > TALLEST + 1e-6:
            print(f"  OVER THE LIMIT of {limit} triangles or {TALLEST}")
        tree = mesh.tree_of(m)
        if not low:
            ground_shade(col, orm, top, m, tree)
        made[name] = (m, tree)
    mat = material(col, nor, orm, folder)
    out = {}
    for name, (m, tree) in made.items():
        flat = {i for i, s in enumerate(m.sheet) if s in paint.TOPS}  # their shade is in the atlas
        out[name] = m.build(name, mat, part_shade(m, tree, flat))
    return out


def export(objects, args):
    """The parts that assets/pack3d packs: one mesh for each node, three pictures and the settings."""
    mat = bpy.data.materials.new("terrain_b")
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objects.values():
        ob.data.materials[0] = mat
        ob.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT / "raw.glb"), export_format="GLB", use_selection=True, export_yup=True, export_materials="EXPORT",
        export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_active_vertex_color_when_no_material=False,
        export_animations=False,
    )  # fmt: skip
    settings = {"family": "terrain_b", "size": paint.SIZE, "doubleSided": False, "limitKB": None, "partial": False, "draft": "--draft" in args}
    (OUT / "family.json").write_text(json.dumps(settings))


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    OUT.mkdir(parents=True, exist_ok=True)
    objects = build(OUT)
    export(objects, args)
