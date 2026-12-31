#!/usr/bin/env python3
"""Write the examples of Caravanas in contracts/examples/engine from real games. Run it after a change of its shapes.

    blood build play.caravanas.main --release -o dist/play-caravanas && play/caravanas/examples.py

It takes the first short value for every type and every word of an enum that no earlier one has.
"""

import json
import pathlib
import subprocess

ENGINE = pathlib.Path(__file__).resolve().parents[2]
EXAMPLES = ENGINE.parent / "contracts/examples/engine"
SCENARIOS = ["open_road", "duel", "fair", "river_mills", "lanterns", "coast_fires", "workshops"]
WORDS = ("event", "next", "source")  # keys whose value is a word of an enum of ours


def traits(value, key=""):
    """What an example shows: tags, words, and which optional things are there."""
    if isinstance(value, dict):
        if "type" in value and key in ("", "move", "event", "phase", "table", "expansion"):
            yield f"{key} {value['type']}"
        for name, inner in value.items():
            if isinstance(inner, list) and inner:
                yield f"{key} {name} filled"
            yield from traits(inner, name)
    elif key in WORDS:
        yield f"{key} {value}"


def name_of(kind, value):
    if kind in ("Move", "GameEvent"):
        return value[kind.removeprefix("Game").lower()][kind.removeprefix("Game").lower()]["type"]
    phase = value["phase"]
    place = phase["phase"]["phase"]["type"] if phase["type"] == "expansion" else phase["type"]
    return f"{value['expansion']['table']['type']}_{place}"


def main():
    seen, taken = {"Move": set(), "GameEvent": set(), "State": set()}, {}
    owner, views = None, 0  # the state whose views come next
    for old in EXAMPLES.glob("*/caravanas_*.json"):
        old.unlink()
    for scenario in SCENARIOS:
        games = subprocess.run([ENGINE / "dist/play-caravanas", "1", "3", scenario, "show"], capture_output=True, text=True, check=True)
        for line in games.stdout.splitlines():
            kind, _, text = line.partition(" ")
            if kind not in (*seen, "View"):
                continue
            value = json.loads(text)
            if kind == "View":
                # The two views of a state follow it: who must act, then a spectator.
                if owner:
                    who = "spectator" if value["type"] == "spectator" else "owner"
                    # What a phase shows to who acts, and the table to everybody.
                    if (who == "owner") == ("_main" not in owner and "_finished" not in owner):
                        (EXAMPLES / "View" / f"caravanas_{owner}.{who}.json").write_text(text)
                        views += 1
                continue
            if kind == "State":
                owner = None
                name = name_of(kind, value)
                # The end of a duel is the only list of two results.
                if value["phase"]["type"] not in ("main", "expansion") and name != "duel_finished":
                    continue
                found = {name}
            else:
                found = set(traits(value))
            if found <= seen[kind]:
                continue
            seen[kind] |= found
            if kind == "State":
                owner = name
            taken.setdefault((kind, name_of(kind, value)), []).append(value)
    for (kind, name), values in taken.items():
        for i, value in enumerate(values):
            path = EXAMPLES / kind / f"caravanas_{name}{f'.{i + 1}' if i else ''}.json"
            path.write_text(json.dumps(value))
    colours = ["blue", "red", "orange"]
    for scenario in SCENARIOS:
        variants = {"chronicles": True, "gentle_robber": scenario != "fair", "harbour_guild": scenario == "open_road"}
        call = {
            "config": {"mode": "variable", "colours": colours[:2] if scenario == "duel" else colours},
            "entropy": bytes(i * 37 % 256 for i in range(704)).hex(),
            "expansion": {"type": "caravanas", "scenario": scenario, "variants": variants},
        }
        (EXAMPLES / "NewInput" / f"caravanas_{scenario}.json").write_text(json.dumps(call))
    print(f"{sum(map(len, taken.values())) + views + len(SCENARIOS)} examples. Now run tools/contracts")


main()
