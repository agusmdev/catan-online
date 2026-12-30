"""Blender starts here: `blender -b -t 2 --factory-startup -P run.py -- <family> [--draft] [--only NAME,...]`."""

import runpy
import sys
import traceback
from pathlib import Path

import bpy

SRC3D = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SRC3D))
bpy.ops.wm.read_factory_settings(use_empty=True)
try:
    runpy.run_path(str(SRC3D / sys.argv[sys.argv.index("--") + 1] / "build.py"), run_name="__main__")
except BaseException:
    traceback.print_exc()
    sys.stdout.flush()
    sys.exit(1)
