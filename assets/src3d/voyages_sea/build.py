"""The sea around the boards of Voyages: water and rim for 3 and 4 players (`small`) and for 5 and 6 (`large`).

    assets/pack3d voyages_sea    the files of the game. Only a game of Voyages loads them.

The shapes are in ../sea/coast.py (open_sea, frame), and everything about them is in ../voyages/README.md.
"""

import importlib.util
import sys
from pathlib import Path

SEA = Path(__file__).resolve().parent.parent / "sea"
sys.path.insert(0, str(SEA))
spec = importlib.util.spec_from_file_location("sea_build", SEA / "build.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
build.main("voyages_sea")
