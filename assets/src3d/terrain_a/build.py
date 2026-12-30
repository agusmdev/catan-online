"""Family terrain_a: forest, hills and pasture, each as _a and _b, with _low for the low level.

mesh.py has the carving tools, kit.py the things that stand around, ground.py the painted ground, paints.py
the paints and layout.py the place of everything. This file hands them to the shared line.
"""
import math
import sys
from functools import partial
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

import bpy
import numpy as np

import layout
import paints
from common import family, ground
from mesh import LEVEL

PAINTS, MESHES = {}, {}
TONES = {
    "forest": dict(tones=("#1f4130", "#325a34", "#4f7a3c"), earth=("#6d4a2b", "#a67e4e"), verge="#6f8c4c", worn=0.55),
    "hills": dict(tones=("#7e3520", "#9c472a", "#b35c37"), earth=("#a85a36", "#cf8a59"), verge="#c08a5a", worn=0.45, rut=0.65),
    "pasture": dict(tones=("#4c7528", "#6c9034", "#92a944"), earth=("#9a8a4c", "#c0b26c"), verge="#b3b566", worn=0.50),
}
CHIPS, MUD, ASH, CLAY = "#cda870", "#74583a", "#54403a", "#dc9a66"
SPOTS = {"forest_a": [(CHIPS, 0.10, -0.52, 0.13), (CHIPS, -0.22, -0.50, 0.17)], "forest_b": [(CHIPS, 0.20, -0.50, 0.14), (CHIPS, -0.36, -0.36, 0.12)],
         "hills_a": [(ASH, 0.53, -0.21, 0.10), (CLAY, 0.22, -0.50, 0.20)], "hills_b": [(ASH, 0.45, -0.50, 0.09), (CLAY, -0.20, -0.50, 0.24)],
         "pasture_a": [(MUD, -0.31, -0.42, 0.21), (MUD, 0.37, 0.24, 0.07)], "pasture_b": [(MUD, 0.32, -0.43, 0.21), (MUD, -0.31, 0.27, 0.07)]}


def dry_grass(colour, height, at):
    """Straw that grows in from the edge of the clay pit."""
    where = ground.step(ground.fbm(at["x"] + 5, at["y"] + 5, 3.2, at["seed"] + 60, 3) + at["border"] * 0.12, 0.54, 0.66) * (1 - at["open"])
    straw = ground.mix(ground.rgb("#a5823f"), ground.rgb("#d8b962"), at["brush"])
    return ground.mix(colour, straw, where * 0.65), height + where * at["brush"] * 0.004


# Pixels of the atlas: the calm ground needs few, the small things in front of it need many.
DETAIL = {"ground": 0.72, "piece": 0.85, "smoke": 0.8, "bricks": 1.7, "sheep": 1.5, "tuft": 1.6, "flowers": 1.8, "mushroom": 1.8, "fern": 1.4,
          "axe_block": 1.5, "log_pile": 1.4, "stump": 1.4, "cart": 1.4, "ladder": 1.6, "spade": 1.6, "pots": 1.5, "wall": 1.3, "wattle": 1.5, "hut": 1.3, "kiln": 1.2}


def paint(name):
    if not PAINTS:
        PAINTS.update(paints.all_paints())
    if name not in PAINTS:
        which = name.removeprefix("ground_")
        terrain = which.split("_")[0]
        seed = 100 + 10 * list(SPOTS).index(which)
        made = ground.picture(seed, spots=SPOTS[which], extra=dry_grass if terrain == "hills" else None, **TONES[terrain])
        PAINTS[name] = ground.paint(name, *made)
    return PAINTS[name]


def mesh_of(part, name):
    """The Blender mesh of a part, the same one each time."""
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
    me.shade_smooth()
    if not set(part.m) & {"needles", "needles2", "leaves", "leaves2"}:  # crowns are round, all the rest is cut
        me.set_sharp_from_angle(angle=math.radians(42))
    MESHES[id(part)] = (part, me)
    return me


def tile(which, low=False):
    LEVEL["low"] = low
    made = layout.TILES[which]()
    LEVEL["low"] = False
    for part, where, tint in [(made, None, None), *made.stands]:
        name = getattr(part, "name", "ground" if part is made else "piece")
        ob = bpy.data.objects.new(name, mesh_of(part, name))
        if name in DETAIL:
            ob.data["detail"] = DETAIL[name]
        if where is not None:
            ob.matrix_world = where
        if tint:
            ob["tint"] = tint
        bpy.context.collection.objects.link(ob)
    print("TILE", which, "low" if low else "", made.triangles)


models = {}
for which in layout.TILES:
    models[which] = partial(tile, which)
    models[which + "_low"] = partial(tile, which, True)
family("terrain_a", models, size=1024)  # 2048 px weighs 800 KB more, over the limit of a family
