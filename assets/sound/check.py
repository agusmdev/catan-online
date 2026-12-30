"""Proves the limits of the sounds on the finished files. Python's standard library is enough.

The build measured what it had written, by decoding the MP3 files again. This proves that the files
and the program are still those ones, and that the numbers are within the limits below. That a
browser hears the same is proven by frontend/e2e/sound.spec.ts.
"""

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = ROOT / "frontend/src/features/game/sound/files"
REPORT = OUT / "sounds.json"
SOURCES = ("build.py", "check.py", "measure.py", "synth.py")

MOST_BYTES = 400_000
EFFECTS = {
    "kilobits": 96,
    "peak_db": -3.0,
    # Loudest 0.4 s, in LUFS. What comes beside somebody's thoughts or a screen reader is softer.
    "lufs": {
        "die-1": -27, "die-2": -27, "die-3": -27,
        "road": -26, "plank": -27, "settlement": -26, "city": -25,
        "deal-1": -28, "deal-2": -28, "take": -27, "discard": -27,
        "trade": -26, "drag": -27, "robber": -25, "buy": -27, "play": -26,
        "award": -25, "victory": -23,
        "turn": -26, "time": -27, "message": -28,
    },
    "off": 1.5,
}  # fmt: skip
HALL = {"kilobits": 64, "lufs": -36, "off": 1.0}
# A small speaker has no bass. It may take this much away, or a phone would play nothing.
LOST_ON_A_PHONE = 5.0
LONGEST = {"victory": 3.2, "award": 1.3, "turn": 1.2}
LONGEST_OTHER = 0.8
# So much of the energy in one tone is a beep. Bronze, pewter and gut may sing.
PUREST = 33
SINGS = ("award", "victory", "turn", "message")
PUREST_SONG = 60
# Quieter than this at both ends: no ear hears an edge there.
EDGE_DB = -50.0


def source_hash():
    return hashlib.sha256(b"".join((HERE / name).read_bytes() for name in SOURCES)).hexdigest()


def problems():
    if not REPORT.exists():
        return ["there is no report"]
    report = json.loads(REPORT.read_text())
    found = []

    def need(is_right, text):
        if not is_right:
            found.append(text)

    need(report["source"] == source_hash(), "the program changed after the files were made")
    total = 0
    for name, facts in report["files"].items():
        data = (OUT / name).read_bytes()
        total += len(data)
        need(hashlib.sha256(data).hexdigest() == facts["sha256"], f"{name} is not the file that was measured")
    need(total <= MOST_BYTES, f"{total} bytes, and at most {MOST_BYTES} are allowed")
    need(set(report["effects"]) == set(EFFECTS["lufs"]), "the sounds are not the ones of the list")
    for name, facts in report["effects"].items():
        wanted = EFFECTS["lufs"].get(name, 0)
        need(abs(facts["lufs"] - wanted) <= EFFECTS["off"], f"{name}: {facts['lufs']} LUFS, not {wanted}")
        need(facts["peak_db"] <= EFFECTS["peak_db"], f"{name}: peak {facts['peak_db']} dB")
        need(facts["seconds"] <= LONGEST.get(name, LONGEST_OTHER), f"{name}: {facts['seconds']} s is long")
        lost = facts["lufs"] - facts["phone_lufs"]
        need(lost <= LOST_ON_A_PHONE, f"{name}: a phone loses {lost:.1f} dB of it")
        for end in ("start_db", "end_db"):
            need(facts[end] <= EDGE_DB, f"{name}: {end} is {facts[end]}, which clicks")
        pure = PUREST_SONG if name in SINGS else PUREST
        need(facts["tone_percent"] <= pure, f"{name}: {facts['tone_percent']}% in one tone, which beeps")
        # Soft: thin and sharp sounds, and those of a computer, have their energy up there.
        need(facts["over_6khz_percent"] <= 10, f"{name}: sharp, {facts['over_6khz_percent']}% over 6 kHz")
    hall = report["hall"]
    need(abs(hall["lufs"] - HALL["lufs"]) <= HALL["off"], f"hall: {hall['lufs']} LUFS")
    need(hall["peak_db"] <= EFFECTS["peak_db"], f"hall: peak {hall['peak_db']} dB")
    need(hall["seam"] <= 1.5, f"hall: the seam is {hall['seam']} times a usual step")
    return found


def table():
    report = json.loads(REPORT.read_text())
    print(f"{'sound':<12}{'s':>7}{'LUFS':>7}{'phone':>7}{'peak dB':>9}{'middle Hz':>11}{'>6 kHz %':>10}{'one tone %':>12}{'start':>8}{'end':>8}")
    for name, facts in report["effects"].items():
        print(
            f"{name:<12}{facts['seconds']:>7.2f}{facts['lufs']:>7}{facts['phone_lufs']:>7}{facts['peak_db']:>9}{facts['middle_hz']:>11}"
            f"{facts['over_6khz_percent']:>10}{facts['tone_percent']:>12}{facts['start_db']:>8}{facts['end_db']:>8}"
        )
    hall = report["hall"]
    print(
        f"{'hall':<12}{hall['seconds']:>7.2f}{hall['lufs']:>7}{hall['phone_lufs']:>7}{hall['peak_db']:>9}{hall['middle_hz']:>11}"
        f"{hall['over_6khz_percent']:>10}   seam {hall['seam']}"
    )
    for name, facts in report["files"].items():
        print(f"{name}: {facts['bytes']} bytes")


if __name__ == "__main__":
    if REPORT.exists() and "--quiet" not in sys.argv:
        table()
    bad = problems()
    for text in bad:
        print(f"assets/packsound: {text}", file=sys.stderr)
    sys.exit(1 if bad else 0)
