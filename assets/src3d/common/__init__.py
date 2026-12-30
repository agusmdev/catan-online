"""The shared line of the 3D assets. `from common import *` in assets/src3d/<family>/build.py. See ../README.md."""

import math
import random
from functools import partial

from .bake import family
from .mesh import *  # noqa: F403
from .paint import *  # noqa: F403
from .palette import COLOURS, PLAYERS, linear
