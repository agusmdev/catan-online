# /// script
# requires-python = ">=3.12"
# ///
"""Makes the resource cards and objects: raw material, renders, paint, WebP. Same input, same pictures.

    uv run --script assets/src3d/cards/build.py [--only wood,wood-icon,frame,back] [--draft] [--out DIR]

Needs `eval "$(tools/setup-machine --env)"`. Each render takes a turn of `tools/slot --light`. Renders stay in
~/.cache/comarca-cards, so painting again needs no Blender: `--paint`.
"""
import argparse
import os
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RESOURCES = ("wood", "brick", "wool", "wheat", "ore")
ALL = (*RESOURCES, *(f"{r}-icon" for r in RESOURCES), "frame", "back")


def run(*command):
    subprocess.run([str(c) for c in command], check=True, cwd=ROOT)


p = argparse.ArgumentParser()
p.add_argument("--only", default=",".join(ALL))
p.add_argument("--draft", action="store_true", help="small and rough, into /tmp/art3d/cards/draft")
p.add_argument("--paint", action="store_true", help="keep the renders that are there")
p.add_argument("--out", type=Path)
a = p.parse_args()
names = a.only.split(",")
if wrong := set(names) - set(ALL):
    p.error(f"unknown: {', '.join(sorted(wrong))}")
raw = Path(os.environ.get("COMARCA_CARDS", Path.home() / ".cache/comarca-cards")) / ("draft" if a.draft else "final")
out = a.out or (Path("/tmp/art3d/cards/draft") if a.draft else ROOT / "frontend/public/assets3d/art")
if not a.paint:
    run("uv", "run", "-q", "--script", HERE / "fetch.py")
    for name in names:  # one turn each, so that others get theirs
        width, samples = (420, 12) if a.draft else (576, 24) if name.endswith("-icon") else (640, 24) if name in ("frame", "back") else (840, 16 if name == "ore" else 24)
        run(ROOT / "tools/slot", "--light", "blender", "-b", "--factory-startup", "-t", "2", "--python-exit-code", "1",
            "-P", HERE / "render.py", "--", name.replace("-", ":"), raw / f"{name}.npz", "--width", width, "--samples", samples)
painted = [n for n in names if n != "frame"] or [*RESOURCES]
run("uv", "run", "-q", "--script", HERE / "card.py", raw, out, "--only", ",".join(painted))
