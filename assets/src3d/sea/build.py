"""The sea family: water, coast, rim, harbours and their sail.

    assets/pack3d sea --look                                                the files of the game, and pictures
    blender -b -P assets/src3d/sea/build.py -- --check [--only coast]       seconds: counts, circles, faces turned inside out
    tools/slot --light blender -b -t 2 -P ... -- --shot sheet:TAG           Cycles pictures in /tmp/art3d/sea

It does not use family() of common: the rim and the beach are 35 units long, so the atlas is a sheet of
strips that repeat along U (paint.py), and the vertex colours tint them and hold the soft occlusion.

For the code of the game:
- `sea`, `coast` and `frame_0` lie at the origin of the board. The rim stands on Y = -0.26, the water is at -0.10.
- `port_*`: at the middle of the coast edge + 0.433 along the way out, Y = 0, turned so that +Z looks out to
  sea: rotation.y = atan2(out.x, out.z).
- `port_sign`: at (0, 0.50, 0.15) of its harbour, never turned with it, only leant back: rotation.x = -0.5.
  Room for a picture and 2:1, or for 3:1 alone: 0.50 x 0.28 around its origin, on a plane at z = +0.065.
- Moving water: clone the material for the node `sea`, set `normalMap` to water_normal.webp (it repeats, no
  colour space), on UVs made from the place: (x, z) / 1.6. normalScale 0.6, roughness as in the file (0.17 to 0.22).
  Move the offset by (0.010, 0.006) each second. Still with reduced motion and in the low level: then leave the
  material of the file, which has carved waves of its own.
- The lamp of the lighthouse for a light at night: (3.20, 0.51, -3.30).
"""
import argparse
import hashlib
import json
import math
import sys
import tempfile
import time
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import coast  # noqa: E402
import harbour  # noqa: E402
import paint  # noqa: E402
from shape import Shape  # noqa: E402

OUT = Path("/tmp/art3d/sea")
WAVE_TILE, WAVE_STRENGTH = 1.6, 0.6  # units for one turn of the waves; the numbers G1 uses too


_last = time.monotonic()


def clock(what):
    global _last
    now = time.monotonic()
    print(f"{what} ({now - _last:.1f} s)", flush=True)
    _last = now


def image(name, rows, data=False):
    h, w = rows.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=False)
    im.colorspace_settings.name = "Non-Color" if data else "sRGB"
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = rows[::-1] / 255.0 if rows.dtype == np.uint8 else rows[::-1]
    im.pixels.foreach_set(px.ravel())
    im.pack()
    return im


def material(name, colour, normal, orm, waves=None):
    """For the previews of shot.py. The game gets its material from common/pack.ts."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    link, new = t.links.new, t.nodes.new
    b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")

    def tex(im):
        n = new("ShaderNodeTexImage")
        n.image = im
        return n

    c, o, n, nm = tex(colour), tex(orm), tex(waves or normal), new("ShaderNodeNormalMap")
    link(n.outputs[0], nm.inputs["Color"]), link(nm.outputs[0], b.inputs["Normal"])
    if waves:
        at, scale = new("ShaderNodeNewGeometry"), new("ShaderNodeVectorMath")
        scale.operation, scale.inputs[1].default_value = "MULTIPLY", (1 / WAVE_TILE,) * 3
        link(at.outputs["Position"], scale.inputs[0]), link(scale.outputs[0], n.inputs[0])
        nm.inputs["Strength"].default_value = WAVE_STRENGTH
        nm.space = "WORLD"  # flat water: the world is the tangent space
    va, mul, sep = new("ShaderNodeVertexColor"), new("ShaderNodeMix"), new("ShaderNodeSeparateColor")
    va.layer_name = "Color"
    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
    mul.inputs[0].default_value = 1
    link(c.outputs[0], mul.inputs[6]), link(va.outputs[0], mul.inputs[7]), link(mul.outputs[2], b.inputs["Base Color"])
    link(o.outputs[0], sep.inputs[0]), link(sep.outputs[1], b.inputs["Roughness"]), link(sep.outputs[2], b.inputs["Metallic"])
    return m


def painted():
    """The four pictures. They depend only on paint.py, so a copy is kept between runs."""
    key = hashlib.sha256((HERE / "paint.py").read_bytes()).hexdigest()[:16]
    kept = Path(tempfile.gettempdir()) / f"comarca-sea-{key}.npz"
    if kept.exists():
        with np.load(kept) as f:
            return [f[k] for k in f.files]
    out = [np.round(v * 255).astype(np.uint8) for v in (*paint.sheet(), paint.waves())]
    part = kept.with_suffix(f".{time.time_ns()}.npz")
    np.savez(part, *out)
    part.replace(kept)  # two runs at once never see half a file
    return out


def only(pictures, strips):
    """The sheet with nothing but these strips: plain areas cost no download."""
    top, out = 0, [p.copy() for p in pictures[:3]]
    for name, high in paint.STRIPS.items():
        if name not in strips:
            for p in out:
                p[top:top + high] = p[top:top + high].mean(axis=(0, 1))
        top += high
    return [*out, *pictures[3:]]


def save(rows, path):
    im = image(path.name, rows, True)
    im.filepath_raw, im.file_format = str(path), "PNG"
    im.save()


def export(shapes, pictures, draft, family):
    """What common/pack.ts reads: the meshes, three pictures and the settings."""
    out = HERE.parent / ".build" / family
    out.mkdir(parents=True, exist_ok=True)
    for rows, name in zip(pictures, ("base", "normal", "orm", "waves")):
        save(rows, out / f"{name}.png")
    if not draft and family == "sea":  # the moving waves, which the code lays over the node `sea`
        im = image("water_normal", pictures[3], True)
        im.filepath_raw, im.file_format = str(HERE.parents[2] / "frontend/public/assets3d/water_normal.webp"), "WEBP"
        im.save(quality=88)
    plain = bpy.data.materials.new("sea-file")
    plain.name = family
    bpy.ops.object.select_all(action="DESELECT")
    for name, s in shapes.items():
        s.object(name, plain).select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(out / "raw.glb"), export_format="GLB", use_selection=True, export_yup=True, export_materials="EXPORT",
        export_normals=True, export_texcoords=True, export_tangents=False, export_animations=False,
        export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_active_vertex_color_when_no_material=False,
    )
    (out / "family.json").write_text(json.dumps(dict(family=family, size=SIZES[family] // (2 if draft else 1), doubleSided=False, limitKB=None, lowApart=family in OPEN, draft=draft)))


# Side of the atlas. The boards of expansions are seen from further away, and those of Mareas are loaded on top of `sea`.
SIZES = {"sea": 2048, "sea_large": 2048, "mareas_sea": 1024, "voyages_sea": 1024}
# Families with nothing but open water and its rim: the end of the names of their nodes, and the frame in coast.py.
OPEN = {"mareas_sea": {f"mareas_{size}": size for size in coast.MAREAS}, "voyages_sea": {size: size for size in coast.VOYAGES}}


def main(family="sea"):
    """`sea_large`: only the water, the shore and the rim of the island of 5 and 6 players: ../sea_large/build.py.
    `mareas_sea`, `voyages_sea`: only the water and the rim of the two boards of an expansion: ../mareas_sea/build.py."""
    p = argparse.ArgumentParser()
    p.add_argument("family", nargs="?")
    p.add_argument("--draft", action="store_true")
    p.add_argument("--shot", help="MODE:TAG, with MODE of harbours, close, wide, phone, night, low joined by +; sheet is the first four")
    p.add_argument("--check", action="store_true", help="only build the shapes and count: seconds, no light, no pictures")
    p.add_argument("--only", default="", help="names that hold one of these texts, with commas")
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if a.check:
        Shape.occlude = lambda *_, **__: None
        pictures = None
    else:
        pictures = painted()
    clock("pictures")
    make = {"sea": coast.sea}
    for lo in (False, True):
        tail = "_low" if lo else ""
        make |= {"coast" + tail: lambda lo=lo: coast.coast(lo), "frame_0" + tail: lambda lo=lo: coast.frame(lo), "port_sign" + tail: lambda lo=lo: harbour.sign(lo)}
        make |= {f"port_{k}{tail}": lambda k=k, lo=lo: harbour.port(k, lo) for k in harbour.KINDS}
    if a.shot:  # only what the picture shows
        modes = a.shot.split(":")[0].split("+")
        low, harbours = "low" in modes, set(modes) <= {"harbours", "low"}
        make = {n: f for n, f in make.items() if n == "sea" or n.endswith("_low") == low}
        make = {n: f for n, f in make.items() if not harbours or n.startswith("port_")}
    make = {n: f for n, f in make.items() if any(w in n for w in a.only.split(","))}
    if family == "sea_large":
        coast.use(large=True)
        make = {}
        for tail, lo in (("", False), ("_low", True)):
            make |= {f"coast_large{tail}": lambda lo=lo: coast.coast(lo), f"frame_large{tail}": lambda lo=lo: coast.frame(lo)}
        make = {"sea_large": coast.sea} | make
    if family in OPEN:
        make = {}
        for name, size in OPEN[family].items():
            make[f"sea_{name}"] = lambda size=size: coast.open_sea(size)
            for tail, lo in (("", False), ("_low", True)):
                make[f"frame_{name}{tail}"] = lambda size=size, lo=lo: coast.frame(lo, coast.mareas_corner(size), cuts=1, petals=16)
    shapes = {}
    for name, f in make.items():
        s = shapes[name] = f()
        clock(f"TRI {name} {s.triangles}")
        if a.check:
            if s.object(name, None).data.validate(verbose=True):
                print("  NOT A VALID MESH")
            hits, bad = s.inside_out()
            if bad:
                print(f"  INSIDE OUT {len(bad)} of {hits}", bad[:: max(1, len(bad) // 6)][:6])
        if name.startswith("port_") and "sign" not in name:
            print("  circle", round(max(math.hypot(x, z) for x, y, z in s.v), 3), "high", round(max(v[1] for v in s.v), 3))
    if a.check and not a.only:
        print("SPOTS", *(tuple(round(v, 2) for v in p) for p in coast.quiet_spots()))
    if a.check:
        return
    if family in OPEN:
        pictures = only(pictures, {"water", "braid", "rope", "oak", "gilt"})
    if not a.shot:
        export(shapes, pictures, a.draft or bool(a.only), family)
        clock("export")
        return
    import shot

    col, nrm, orm, swell = (image(n, p, n != "colour") for n, p in zip(("colour", "normal", "orm", "waves"), pictures))
    mats = material("stuff", col, nrm, orm), material("water", col, nrm, orm, swell)
    shot.run({n: s.object(n, mats[n == "sea"]) for n, s in shapes.items()}, OUT, a.shot)


if __name__ == "__main__":
    main()
