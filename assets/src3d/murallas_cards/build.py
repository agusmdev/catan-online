# /// script
# requires-python = ">=3.12"
# ///
"""Makes the cards of Murallas y Estandartes: 3 goods, 15 action cards, 3 backs. Same input, same pictures.

    uv run --script assets/src3d/murallas_cards/build.py [--only tile,road-crew,back-works] [--draft] [--paint]

Needs `eval "$(tools/setup-machine --env)"`. Each card takes a turn of `tools/slot --light`. Renders stay in
~/.cache/comarca-art3d/murallas, so painting again needs no Blender: `--paint`.
"""
import argparse
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
KIT = HERE.parent / "devcards"
CARDS = {
    "goods": ("tile", "ale", "steel"),
    "works": ("road-crew", "masons", "good-seam", "new-route", "full-kilns"),
    "fair": ("market-day", "toll", "forced-barter", "town-feast", "caravan"),
    "watch": ("alarm-bell", "levy", "ambush", "scouts", "safe-conduct"),
    "backs": ("back-works", "back-fair", "back-watch"),
}
SCENES = {name: f"{module}:{name}" for module, names in CARDS.items() for name in names}


def run(*command):
    subprocess.run([str(c) for c in command], check=True, cwd=ROOT)


p = argparse.ArgumentParser()
p.add_argument("--only", default=",".join(SCENES))
p.add_argument("--draft", action="store_true", help="small and rough, into /tmp/art3d/murallas/draft")
p.add_argument("--paint", action="store_true", help="keep the renders that are there")
p.add_argument("--out", type=Path)
a = p.parse_args()
names = a.only.split(",")
if wrong := set(names) - set(SCENES):
    p.error(f"unknown: {', '.join(sorted(wrong))}")
raw = Path.home() / ".cache/comarca-art3d/murallas" / ("draft" if a.draft else "final")
out = a.out or (Path("/tmp/art3d/murallas/draft") if a.draft else ROOT / "frontend/public/assets3d/art/cards/murallas")
if not a.paint:
    run("python3", KIT / "fetch.py", "--sources", HERE / "sources.json")
    turns = [SCENES[n] for n in names]
    if not (raw / "back-frame.npz").exists():  # the carved frame, once for all cards
        turns.insert(0, "back:frame")
    for scene in turns:  # one turn each, so that others get theirs
        width, samples = (840, 24) if scene.startswith("back") else (840, 16)  # the painter evens out what 16 samples leave
        if a.draft:
            width, samples = width * 2 // 5, 8
        run(ROOT / "tools/slot", "--light", "blender", "-b", "--factory-startup", "-t", "2", "--python-exit-code", "1", "-P", KIT / "render.py",
            "--", raw, scene, "--scenes", HERE / "scenes", "--width", width, "--samples", samples)
run("uv", "run", "-q", "--script", HERE / "card.py", raw, out, "--only", ",".join(names))
