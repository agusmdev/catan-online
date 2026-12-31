"""Makes every sound of the game, pack by pack. Run it with `assets/packsound`, which starts Blender
for its numpy and its MP3 encoder. README.md explains it."""

import hashlib
import importlib
import json
import sys
from pathlib import Path

import aud
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import measure  # noqa: E402
import synth as s  # noqa: E402
from check import EFFECTS, HALL, OUT, packs  # noqa: E402

RATE = s.RATE
# Silence between two sounds of the one file, so that none reaches into the next.
GAP = 0.08
# The file of the bed has a bit more of the circle at both ends, because an MP3 cannot begin and
# end exactly.
MARGIN = 0.4


def write(samples, path, kilobits):
    data = samples.astype(np.float32).reshape(-1, 1)
    aud.Sound.buffer(data, RATE).write(
        str(path), RATE, aud.CHANNELS_MONO, aud.FORMAT_S16, aud.CONTAINER_MP3, aud.CODEC_MP3, kilobits * 1000
    )


def read(path):
    """The file as a browser hears it."""
    return np.asarray(aud.Sound.file(str(path)).data())[:, 0].astype(np.float64)


def levelled(samples, lufs, peak):
    gain = 10 ** ((lufs - measure.loudest(samples)) / 20)
    # The first instant of a knock is far over the rest. It is rounded off, as an ear does too.
    most = 10 ** (peak / 20)
    return most * np.tanh(samples * gain / most)


def make_effects(pack, recipes):
    """All effects one after the other in one file. Returns what a browser hears of each."""
    pieces, places, at = [], {}, GAP
    pieces.append(np.zeros(int(GAP * RATE)))
    for name, recipe in recipes.items():
        sound = recipe()
        ends = 0.4 if name in pack.longest else 0.045
        sound = levelled(s.finish(sound, fade_out=ends), pack.lufs[name], EFFECTS["peak_db"] - 0.5)
        places[name] = (at, len(sound))
        pieces += [sound, np.zeros(int(GAP * RATE))]
        at += len(sound) / RATE + int(GAP * RATE) / RATE
    write(np.concatenate(pieces), OUT / pack.effects, EFFECTS["kilobits"])
    heard = read(OUT / pack.effects)
    effects = {}
    for name, (start, size) in places.items():
        first = round(start * RATE)
        effects[name] = {"start": round(start, 4), **measure.report(heard[first : first + size])}
    return effects


def make_hall(pack, bed):
    margin = int(MARGIN * RATE)
    bed *= 10 ** ((HALL["lufs"] - measure.overall(bed)) / 20)
    write(np.concatenate([bed[-margin:], bed, bed[:margin]]), OUT / pack.hall, HALL["kilobits"])
    circle = read(OUT / pack.hall)[margin : margin + len(bed)]
    middle, high = measure.spectrum(circle)
    steps = np.abs(np.diff(circle))
    return {
        "start": MARGIN,
        "seconds": len(bed) / RATE,
        "lufs": measure.overall(circle),
        "phone_lufs": measure.on_a_phone(circle, measure.overall),
        "peak_db": measure.decibels(np.max(np.abs(circle))),
        "middle_hz": middle,
        "over_6khz_percent": high,
        # The step from the last sample to the first, against the usual step between two.
        "seam": round(float(abs(circle[0] - circle[-1]) / np.percentile(steps, 99)), 2),
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    wanted = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    known = packs()
    if unknown := set(wanted) - {pack.name for pack in known}:
        sys.exit(f"There is no pack {', '.join(sorted(unknown))}")
    for pack in known:
        if wanted and pack.name not in wanted:
            continue
        recipes = importlib.import_module(f"packs.{pack.name}")
        made = {"effects": make_effects(pack, recipes.RECIPES)}
        if pack.hall:
            made["hall"] = make_hall(pack, recipes.hall())
        files = {}
        for name in pack.files:
            data = (OUT / name).read_bytes()
            files[name] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        report = {"source": pack.source_hash(), "files": files, **made}
        (OUT / pack.report).write_text(json.dumps(report, indent=2) + "\n")


main()
