"""The shore of one land hex of Voyages: that of Mareas, in a file of its own, or its games would load every piece of Mareas.

    assets/pack3d voyages_shore    the files of the game. Only a game of Voyages loads them.
"""

import sys
from functools import partial
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "mareas"), str(HERE.parent)]

import water
from common import family

family("voyages_shore", {"shore_voyages": water.shore, "shore_voyages_low": partial(water.shore, low=True)}, size=512, low_apart=True)
