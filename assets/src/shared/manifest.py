# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow==12.0.0"]
# ///
"""Collects every sprite into assets/sprites/manifest.json, with the numbers the board code needs.

    uv run --script assets/src/shared/manifest.py            write it
    uv run --script assets/src/shared/manifest.py --check    fail if it is out of date

One sprite per line, sorted. After a merge conflict, take either side and run this again.
"""
import glob
import json
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shared import spec

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "sprites")
R = lambda v: round(v, 5)


def board():
    """Everything in W, with y down, as on a screen."""
    sides = {"ne": (0.25, -0.75), "nw": (-0.25, -0.75), "w": (-0.5, 0), "sw": (-0.25, 0.75), "se": (0.25, 0.75), "e": (0.5, 0)}
    corners = {"ne": (0, 5), "nw": (0, 1), "w": (1, 2), "sw": (2, 3), "se": (3, 4), "e": (4, 5)}
    assert all(abs((spec.CORNERS[a][0] + spec.CORNERS[b][0]) / 2 - sides[s][0]) < 1e-9 for s, (a, b) in corners.items())
    return {
        "note": "Unit W = width of one hexagon on screen. y points down. Integer x, y of contracts/board.json turn into W with grid.",
        "px": spec.PX,
        "grid": {"origin": [5, 8], "step": [0.5, R(spec.HALF_H / 2)]},
        "hex": [[x, R(-y)] for x, y in spec.CORNERS],
        "layers": spec.LAYERS,
        "token": [spec.TOKEN[0], R(-spec.TOKEN[1])],
        "robber": [spec.ROBBER[0], R(-spec.ROBBER[1])],
        "corsair": {"alone": [0, 0], "beside": [spec.CORSAIR_BESIDE[0], R(-spec.CORSAIR_BESIDE[1])], "harbour": [spec.CORSAIR_AT_HARBOUR[0], R(-spec.CORSAIR_AT_HARBOUR[1])]},
        "blocked": {"scale": 0.9, "color": spec.BLOCKED[0], "opacity": spec.BLOCKED[1]},
        "ports": {s: {"edge": [x, R(y * spec.HALF_H)], "ship": [R(spec.PORT[s][0]), R(-spec.PORT[s][1])]} for s, (x, y) in sides.items()},
        "coast": [-2.7, R(-(2 * spec.ROW + spec.HALF_H + 0.17)), 2.7, R(2 * spec.ROW + spec.HALF_H + 0.17)],
        "fit": {"wholePageMinW": 110, "margin": 0.04},
        "ghost": {"opacity": 0.6, "hoverOpacity": 0.9},
        "caravanas": {
            "caravan": {at: [x, R(-y)] for at, (x, y) in spec.CARAVAN.items()},
            "mill": {at: [x, R(-y)] for at, (x, y) in spec.MILL.items()},
            "wagons": {at: [[x, R(-y)] for x, y in places] for at, places in spec.WAGONS.items()},
            "onTile": {what: R(-y) for what, y in spec.ON_TILE.items()},
            "rider": {run: [x, R(-y)] for run, (x, y) in spec.RIDER.items()},
        },
        "variants": ["a", "b", "c"],
        "voyages": voyages(),
        "dice": {"frames": ["roll-1", "roll-2", "roll-3"], "frameMs": 70, "rollMs": 760, "settleMs": 220, "secondDelayMs": 90},
    }


def voyages():
    """The places on a hex of the voyages, [x, y, scale] with y down. The keys 1 to 6 say how many share it."""
    down = lambda v: {str(k): down(q) for k, q in v.items()} if isinstance(v, dict) else [down(q) for q in v] if isinstance(v, list) else [R(v[0]), R(-v[1]), v[2]]
    return {k: down(v) for k, v in spec.VOYAGES.items()}


def main():
    sprites = {}
    for f in sorted(glob.glob(ROOT + "/**/*.json", recursive=True)):
        name = os.path.relpath(f, ROOT)[:-5]
        if not os.path.exists(f"{f[:-5]}@1x.webp"):  # this file, and the index of the interface art
            continue
        d = json.load(open(f))
        size = {t: list(Image.open(f"{f[:-5]}@{t}.webp").size) for t in ("1x", "2x")}
        b = d["box"]
        sprites[name] = {"layer": d["layer"], "size": size, "anchor": {t: [R(-b[0] * s[0] / (b[2] - b[0])), R(-b[1] * s[1] / (b[3] - b[1]))] for t, s in size.items()}, "box": b, "kb": d["kb"]}
    for name, s in sprites.items():
        if name + "-shadow" in sprites:
            s["shadow"] = name + "-shadow"
    lines = ",\n".join(f"    {json.dumps(n)}: {json.dumps(s)}" for n, s in sprites.items())
    text = '{\n  "file": "{name}@{1x|2x}.webp",\n  "board": ' + json.dumps(board(), indent=2).replace("\n", "\n  ") + ',\n  "sprites": {\n' + lines + "\n  }\n}\n"
    json.loads(text)
    path = os.path.join(ROOT, "manifest.json")
    if "--check" in sys.argv:
        sys.exit(0 if os.path.exists(path) and open(path).read() == text else "manifest.json is out of date: run manifest.py")
    open(path, "w").write(text)
    print(f"manifest: {len(sprites)} sprites")


main()
