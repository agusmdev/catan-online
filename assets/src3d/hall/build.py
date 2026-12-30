"""The family `hall`: the oak table, its props, the room behind it, and the light by day and by night.

    assets/pack3d hall                                                       # models, atlas and light
    tools/slot --light blender -b -t 2 -P assets/src3d/hall/build.py -- --only-room day    # and night

The first writes hall.glb, hall.low.glb and hall_light.json, the second hall_day.webp and
hall_env_day.hdr, all to frontend/public/assets3d/. README.md says how the game uses them.
This family paints its atlas itself (paint.py) and does not bake: a table is mostly flat wood,
and its strips of wood repeat. Every node stands in its place, with the middle of the board as origin.
"""
import argparse
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import models  # noqa: E402
import paint  # noqa: E402
import room  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("family", nargs="?")
parser.add_argument("--draft", action="store_true")
parser.add_argument("--only")  # of the shared line; this family always builds all of it
parser.add_argument("--out", type=Path, default=HERE.parents[2] / "frontend/public/assets3d")
parser.add_argument("--only-room", choices=["day", "night"])
parser.add_argument("--samples", type=int, default=96)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
args.out.mkdir(parents=True, exist_ok=True)


def models_and_atlas():
    """What assets/src3d/common/pack.ts needs: raw.glb, three pictures and family.json."""
    build = HERE.parent / ".build/hall"
    build.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mat = bpy.data.materials.new("hall")
    made = [models.table().make("table", mat)]
    for name, (make, (x, z), turn) in models.PROPS.items():
        ob = make().make(name, mat, 50)
        # The chairs are measured from the floor, everything else from the top of the table
        ob.location, ob.rotation_euler = (x, -z, 0 if name == "chairs" else models.TOP), (0, 0, turn)
        ob.data.transform(ob.matrix_basis)
        ob.matrix_basis.identity()
        made.append(ob)
    made.append(room.shell().make("hall", mat))
    print("hall: " + ", ".join(f"{ob.name} {len(ob.data.polygons)}" for ob in made)
          + f"; {sum(len(ob.data.polygons) for ob in made)} triangles")
    bpy.ops.export_scene.gltf(filepath=str(build / "raw.glb"), export_format="GLB", export_yup=True,
                              export_materials="EXPORT", export_image_format="NONE", export_animations=False)
    for name, rows in zip(("base", "normal", "orm"), paint.paint()):
        im = paint.image(name, rows, data=name != "base")
        im.filepath_raw, im.file_format = str(build / f"{name}.png"), "PNG"
        im.save()
    # The low level shows the table without its props, so nobody downloads them for it.
    settings = dict(family="hall", size=paint.SIZE, doubleSided=True, draft=args.draft or bool(args.only),
                    notLow=list(models.PROPS))
    (build / "family.json").write_text(json.dumps(settings))
    light = json.loads((HERE / "light.json").read_text())
    (args.out / "hall_light.json").write_text(json.dumps(light, separators=(",", ":")) + "\n")


if args.only_room:
    room.render(args.only_room, args.out, args.samples)
else:
    models_and_atlas()
