# /// script
# requires-python = ">=3.12"
# ///
"""Makes the development cards, their back, the awards and the board of costs. Same input, same pictures.

    uv run --script assets/src3d/devcards/build.py [--only knight,belfry,back,award-road,award-army,award-works,award-fair,award-watch,award-laurel,costs] [--draft] [--paint]

Needs `eval "$(tools/setup-machine --env)"`. Each group of renders takes a turn of `tools/slot --light`. Renders stay in
~/.cache/comarca-art3d/devcards, so painting again needs no Blender: `--paint`.
"""
import argparse
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
HOUSES = ("fountain", "belfry", "bridge", "inn", "dovecote")
SCENES = {"knight": ["knight"], "roads": ["roads"], "invention": ["invention"], "monopoly": ["monopoly"],
          **{h: [f"buildings:{h}"] for h in HOUSES}, "back": ["back:x"], "award-road": ["awards:road", "awards:road_small"],
          "award-army": ["awards:army", "awards:army_small"], "costs": ["panel"],
          **{f"award-{n}": [f"landmarks:{n}", f"landmarks:{n}_small"] for n in ("works", "fair", "watch", "laurel")}}
OWN = {n for n in SCENES if SCENES[n][0].startswith("landmarks:")}  # nothing in them comes from anybody else

SIZE = {"panel": (1680, 24), "back:x": (1000, 28), "back:frame": (1000, 28), "roads": (840, 24)}  # width and samples; the others 840 and 28


def run(*command):
    subprocess.run([str(c) for c in command], check=True, cwd=ROOT)


p = argparse.ArgumentParser()
p.add_argument("--only", default=",".join(SCENES))
p.add_argument("--draft", action="store_true", help="small and rough, into /tmp/art3d/devcards/draft")
p.add_argument("--paint", action="store_true", help="keep the renders that are there")
p.add_argument("--out", type=Path)
a = p.parse_args()
names = a.only.split(",")
if wrong := set(names) - set(SCENES):
    p.error(f"unknown: {', '.join(sorted(wrong))}")
raw = Path.home() / ".cache/comarca-art3d/devcards" / ("draft" if a.draft else "final")
out = a.out or (Path("/tmp/art3d/devcards/draft") if a.draft else ROOT / "frontend/public/assets3d/art")
if not a.paint:
    if needs := set(names) - OWN:
        run("python3", HERE / "fetch.py")
    for turn in [*([["back:frame"]] if needs else []), *(SCENES[n] for n in names)]:  # one turn each, so that others get theirs: at most five minutes
        width, samples = SIZE.get(turn[0], (840, 28))
        if a.draft:
            width, samples = width // 2, 16
        run(ROOT / "tools/slot", "--light", "blender", "-b", "--factory-startup", "-t", "2", "--python-exit-code", "1", "-P", HERE / "render.py",
            "--", raw, *turn, "--width", width, "--samples", samples)
run("uv", "run", "-q", "--script", HERE / "card.py", raw, out, "--only", ",".join(names))
