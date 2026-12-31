"""The sea around the island of 5 and 6 players: water, shore and rim. The harbours are those of ../sea.

    assets/pack3d sea_large    the files of the game. Only a game of 5 or 6 loads them.
"""

import importlib.util
import sys
from pathlib import Path

SEA = Path(__file__).resolve().parent.parent / "sea"
sys.path.insert(0, str(SEA))
spec = importlib.util.spec_from_file_location("sea_build", SEA / "build.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
build.main("sea_large")
