"""The family voyages: ships, cargo, raider and tiles of the expansion "Aguas sin nombre". `assets/pack3d voyages --look`.

pieces.py has what is moved by hand and the three holds of the ship, homes.py what stands on the tiles, tiles.py where
it stands, grounds.py the painted ground and brushes.py the paints. The carving tools, the trees and the stones are those of
terrain_a, so that both look like the work of the same hands.
"""
import json
import math
import sys
from functools import partial
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "terrain_a"), str(HERE.parent)]

import bpy
import numpy as np
from mathutils import noise

import brushes
import tiles
from common import bake, family
from grounds import paint_ground
from mesh import LEVEL
from pieces import PIECES

bake.MARGIN = 4  # px at 2048. Thousands of small faces: wider gaps would take three quarters of the atlas
noise.seed_set(1)  # without it wobble() of terrain_a gives another shape in each run
PAINTS, MESHES = {}, {}
OUTLINES = bake.SRC3D.parents[1] / "frontend/src/features/board3d/outlines.voyages.json"
ROUND = {"leaves", "leaves2", "orchard", "turf", "cabbage", "herb", "heather", "scrub", "mist", "mist_low", "fever_smoke"}  # smooth; all the rest is cut
# Pixels of the atlas: the calm ground needs few, what a player looks at from close by needs many.
DETAIL = {"ground": 0.62, "chart": 1.0, "piece": 1.0, "wharf": 1.5, "voyager": 1.5, "crew_marker": 1.8, "raider": 1.35, "cargo": 1.9, "fever": 1.5, "mist_bank": 0.7, "willow": 0.8, "crag": 0.9, "bush": 0.9, "rock": 0.9,
          "moonbloom": 1.3, "linen_line": 0.9, "watchtower": 1.1, "weavers_hall": 1.15, "store": 1.25, "great_loom": 1.25}


def paint(name):
    if not PAINTS:
        PAINTS.update(brushes.all_paints())
    if name not in PAINTS:
        PAINTS[name] = paint_ground(name)
    return PAINTS[name]


def mesh_of(part, name):
    """The Blender mesh of a part, the same one each time. As in terrain_a, with the pattern of the player."""
    if id(part) in MESHES:
        return MESHES[id(part)][1]
    part.seal()
    me = bpy.data.meshes.new(name)
    me.from_pydata(part.v, [], part.f)
    slots = sorted(set(part.m))
    for s in slots:
        me.materials.append(paint(s))
    me.polygons.foreach_set("material_index", [slots.index(m) for m in part.m])
    for key, kind, data in (("paint_co", "FLOAT_VECTOR", part.c), ("spot", "FLOAT_VECTOR", part.v),
                            ("paint_seed", "FLOAT", part.s), ("mask", "FLOAT", part.k)):
        a = me.attributes.new(key, kind, "POINT")
        a.data.foreach_set("vector" if kind == "FLOAT_VECTOR" else "value", np.array(data, np.float32).ravel())
    if hasattr(part, "marks"):
        corner = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", corner)
        me.uv_layers.new(name="pattern").uv.foreach_set("vector", np.array(part.marks, np.float32)[corner].ravel())
    me.shade_smooth()
    if not set(part.m) & ROUND:
        me.set_sharp_from_angle(angle=math.radians(42))
    MESHES[id(part)] = (part, me)
    return me


def place(part, name, where=None, tint=None):
    ob = bpy.data.objects.new("part", mesh_of(part, "part"))  # the name of a node stays free for its node
    ob.data["detail"] = DETAIL.get(name.split("_")[0] if name.startswith("cargo") else name, 1.0)
    if where is not None:
        ob.matrix_world = where
    if tint:
        ob["tint"] = tint if hasattr(tint, "__len__") else (tint,) * 3
    bpy.context.collection.objects.link(ob)


def tile(which, low=False):
    LEVEL["low"] = low
    made = tiles.TILES[which]()
    LEVEL["low"] = False
    place(made, "chart" if which == "tile_uncharted" else "ground")
    for part, where, tint in made.stands:
        place(part, getattr(part, "name", "piece"), where, tint)


def piece(which, low=False):
    LEVEL["low"] = low
    made = PIECES[which]()
    LEVEL["low"] = False
    place(made, which)


def outlines():
    """The blocks of the pieces of a player as three.js has it: Y up, Z towards the player."""
    solids = {name: getattr(make(), "solids", None) for name, make in PIECES.items()}
    return {name: [dict(front=[[round(c, 4) for c in p] for p in front], z=[round(-far, 4), round(-near, 4)]) for front, near, far in blocks]
            for name, blocks in solids.items() if blocks}


if "--only" not in sys.argv:
    OUTLINES.write_text(json.dumps(outlines(), separators=(",", ":")) + "\n")
models = {name + tail: partial(piece, name, bool(tail)) for name in PIECES for tail in ("", "_low")}
for name in tiles.TILES:
    models[name] = partial(tile, name)
    models[name + "_low"] = partial(tile, name, True)
family("voyages", models, size=1024)  # 2048 px would weigh about 700 KB more, over the limit of a family
