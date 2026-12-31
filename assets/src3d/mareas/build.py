"""The family mareas: what the expansion puts on the table. `assets/pack3d mareas --look` runs it, README.md explains it."""

import sys
from functools import partial
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

import fair
import places
import ships
import water
from common import family

MODELS = {
    "ship": ships.ship,
    "corsair": ships.corsair,
    "terrain_fair_a": fair.fair_a,
    "terrain_fair_b": fair.fair_b,
    "fog": water.fog,
    "lighthouse": places.lighthouse,
    "lighthouse_flame": places.flame,
    "lair": places.lair,
    "lair_ruin": places.ruin,
    "flag": places.flag,
    "shore": water.shore,
}

family("mareas", {name + tail: partial(make, low=bool(tail)) for name, make in MODELS.items() for tail in ("", "_low")}, size=1024, low_apart=True)
