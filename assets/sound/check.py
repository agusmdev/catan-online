"""Proves the limits of the sounds on the finished files. Python's standard library is enough.

The build measured what it had written, by decoding the MP3 files again. This proves that the files
and the program are still those ones, and that the numbers are within the limits below and those of
each pack (packs/*.toml). That a browser hears the same is proven by frontend/e2e/sound.spec.ts.
"""

import hashlib
import json
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = ROOT / "frontend/src/features/game/sound/files"
PACKS = HERE / "packs"
# What every pack is made with. A pack adds its own two files, so a new one leaves the others alone.
SOURCES = ("build.py", "check.py", "measure.py", "synth.py")

# How loud each effect is stands in its pack: the loudest 0.4 s, in LUFS.
EFFECTS = {"kilobits": 96, "peak_db": -3.0, "softest": -28, "loudest": -23, "off": 1.5}
HALL = {"kilobits": 64, "lufs": -36, "off": 1.0}
# A small speaker has no bass. It may take this much away, or a phone would play nothing.
LOST_ON_A_PHONE = 5.0
# A pack names the few that last longer.
LONGEST_OTHER = 0.8
# So much of the energy in one tone is a beep. A pack names the few that may sing.
PUREST = 33
PUREST_SONG = 60
# Quieter than this at both ends: no ear hears an edge there.
EDGE_DB = -50.0


@dataclass(frozen=True)
class Pack:
    """Sounds that are downloaded together: the base game, or one expansion."""

    name: str
    effects: str
    report: str
    most_bytes: int
    lufs: dict[str, float]
    longest: dict[str, float] = field(default_factory=dict)
    sings: tuple[str, ...] = ()
    hall: str | None = None

    @property
    def files(self):
        return [name for name in (self.effects, self.hall) if name]

    def source_hash(self):
        paths = [HERE / name for name in SOURCES] + [PACKS / f"{self.name}{end}" for end in (".py", ".toml")]
        return hashlib.sha256(b"".join(path.read_bytes() for path in paths)).hexdigest()


def packs():
    """Every pack has a list, packs/<name>.toml, and its recipes beside it."""
    found = []
    for path in sorted(PACKS.glob("*.toml")):
        name = path.stem
        names = {"effects": f"{name}.mp3", "report": f"{name}.json"}
        found.append(Pack(name=name, **(names | tomllib.loads(path.read_text()))))
    return found


def problems(pack):
    if not (OUT / pack.report).exists():
        return ["there is no report"]
    report = json.loads((OUT / pack.report).read_text())
    found = []

    def need(is_right, text):
        if not is_right:
            found.append(text)

    need(report["source"] == pack.source_hash(), "the program changed after the files were made")
    need(set(report["files"]) == set(pack.files), "the files are not the ones of the pack")
    total = 0
    for name, facts in report["files"].items():
        data = (OUT / name).read_bytes()
        total += len(data)
        need(hashlib.sha256(data).hexdigest() == facts["sha256"], f"{name} is not the file that was measured")
    need(total <= pack.most_bytes, f"{total} bytes, and at most {pack.most_bytes} are allowed")
    need(set(report["effects"]) == set(pack.lufs), "the sounds are not the ones of the list")
    for name in (*pack.longest, *pack.sings):
        need(name in pack.lufs, f"{name}: has an exception, and is no sound of the list")
    for name, facts in report["effects"].items():
        wanted = pack.lufs.get(name, 0)
        need(EFFECTS["softest"] <= wanted <= EFFECTS["loudest"], f"{name}: the list wants {wanted} LUFS")
        need(abs(facts["lufs"] - wanted) <= EFFECTS["off"], f"{name}: {facts['lufs']} LUFS, not {wanted}")
        need(facts["peak_db"] <= EFFECTS["peak_db"], f"{name}: peak {facts['peak_db']} dB")
        need(facts["seconds"] <= pack.longest.get(name, LONGEST_OTHER), f"{name}: {facts['seconds']} s is long")
        lost = facts["lufs"] - facts["phone_lufs"]
        need(lost <= LOST_ON_A_PHONE, f"{name}: a phone loses {lost:.1f} dB of it")
        for end in ("start_db", "end_db"):
            need(facts[end] <= EDGE_DB, f"{name}: {end} is {facts[end]}, which clicks")
        pure = PUREST_SONG if name in pack.sings else PUREST
        need(facts["tone_percent"] <= pure, f"{name}: {facts['tone_percent']}% in one tone, which beeps")
        # Soft: thin and sharp sounds, and those of a computer, have their energy up there.
        need(facts["over_6khz_percent"] <= 10, f"{name}: sharp, {facts['over_6khz_percent']}% over 6 kHz")
    if pack.hall:
        hall = report["hall"]
        need(abs(hall["lufs"] - HALL["lufs"]) <= HALL["off"], f"hall: {hall['lufs']} LUFS")
        need(hall["peak_db"] <= EFFECTS["peak_db"], f"hall: peak {hall['peak_db']} dB")
        need(hall["seam"] <= 1.5, f"hall: the seam is {hall['seam']} times a usual step")
    return found


def shared_names(all_packs):
    """A game with an expansion plays from two packs, so a name says one sound."""
    owner = {}
    for pack in all_packs:
        for name in pack.lufs:
            if name in owner:
                yield f"{name} is in {owner[name]} and in {pack.name}"
            owner[name] = pack.name


def table(pack):
    report = json.loads((OUT / pack.report).read_text())
    print(f"{pack.name:<14}{'s':>7}{'LUFS':>7}{'phone':>7}{'peak dB':>9}{'middle Hz':>11}{'>6 kHz %':>10}{'one tone %':>12}{'start':>8}{'end':>8}")
    for name, facts in report["effects"].items():
        print(
            f"{name:<14}{facts['seconds']:>7.2f}{facts['lufs']:>7}{facts['phone_lufs']:>7}{facts['peak_db']:>9}{facts['middle_hz']:>11}"
            f"{facts['over_6khz_percent']:>10}{facts['tone_percent']:>12}{facts['start_db']:>8}{facts['end_db']:>8}"
        )
    if pack.hall:
        hall = report["hall"]
        print(
            f"{'hall':<14}{hall['seconds']:>7.2f}{hall['lufs']:>7}{hall['phone_lufs']:>7}{hall['peak_db']:>9}{hall['middle_hz']:>11}"
            f"{hall['over_6khz_percent']:>10}   seam {hall['seam']}"
        )
    for name, facts in report["files"].items():
        print(f"{name}: {facts['bytes']} bytes")
    print(f"together at most {pack.most_bytes}\n")


if __name__ == "__main__":
    all_packs = packs()
    bad = list(shared_names(all_packs))
    for pack in all_packs:
        if (OUT / pack.report).exists() and "--quiet" not in sys.argv:
            table(pack)
        bad += [f"{pack.name}: {text}" for text in problems(pack)]
    for text in bad:
        print(f"assets/packsound: {text}", file=sys.stderr)
    sys.exit(1 if bad else 0)
