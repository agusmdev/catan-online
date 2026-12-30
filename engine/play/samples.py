#!/usr/bin/env python3
"""The ten recorded games of contracts/games, which the tests of the engine, the server and the board replay.

    samples.py record            writes them again from SEEDS, with the table of their README
    samples.py check CASES_FILE  replays them through dist/libengine.so, and saves the calls for parity/wasm.mjs

`play trace` plays the games and `exports.py` calls the library. A move is recorded as seat,
entropy, move, and the start of the SHA-256 of the state after it, so a replay that goes another way says at which move.
"""

import hashlib
import json
import pathlib
import subprocess
import sys

from exports import APPLIED, PLAY, apply, call, compact, state_of

GAMES = pathlib.Path(__file__).resolve().parents[2] / "contracts" / "games"
SEEDS = (37, 410, 411, 425, 427, 468, 478, 486, 504, 505)
RESOURCES = ("wood", "brick", "wool", "wheat", "ore")
# What the ten games must show between them.
WANTED = (
    "3 players",
    "4 players",
    "fixed board",
    "variable board",
    "knight",
    "road building",
    "year of plenty",
    "monopoly",
    "victory point in the win",
    "longest road changes hands",
    "largest army changes hands",
    "port 3:1",
    *(f"port 2:1 {resource}" for resource in RESOURCES),
    "seven with discards",
    "player trade",
)


def digest(state):
    return hashlib.sha256(state).hexdigest()[:12]


def replay(new, moves, cases=None):
    """The state after each move, and what everybody saw of it."""
    answer = call(cases, "engine_new", new)
    state = answer[len(b'{"type":"ok","state":') : -1]
    for seat, entropy, move in moves:
        answer = apply(cases, state, seat, move, entropy)
        assert answer.startswith(APPLIED), f"{move.decode()} is refused: {answer.decode()}"
        state = state_of(answer)
        everyone = next(d for d in json.loads(answer)["deliveries"] if "seat" not in d)
        yield state, everyone["events"]


def covers(config, events, end):
    """The names of WANTED that a game shows."""
    seen = {f"{len(config['colours'])} players", f"{config['mode']} board"}
    for event in events:
        kind = event["type"]
        if kind == "development_played":
            seen.add(event["card"].replace("_", " "))
        elif kind == "award_changed" and None not in (event["previous"], event["holder"]):
            seen.add(f"{event['award'].replace('_', ' ')} changes hands")
        elif kind == "supply_traded" and event["rate"] < 4:
            seen.add("port 3:1" if event["rate"] == 3 else f"port 2:1 {event['give']}")
        elif kind == "cards_discarded":
            seen.add("seven with discards")
        elif kind == "trade_completed":
            seen.add("player trade")
    turn = end["phase"]["turn"]
    if end["players"][turn["active"]]["development"]["victory_point"] + turn["bought"]["victory_point"]:
        seen.add("victory point in the win")
    return [name for name in WANTED if name in seen]


def play(seed):
    """The file of the game of a seed, as a value."""
    trace = subprocess.run([PLAY, "trace", str(seed)], capture_output=True, check=True)
    new, *lines, last = trace.stdout.splitlines()
    assert last.startswith(b"="), "the game did not end"
    moves = []
    for line in lines:
        seat, entropy, move = line.split(b" ")
        moves.append((int(seat), entropy, move))
    rows, seen = [], []
    for (seat, entropy, move), (state, events) in zip(moves, replay(new, moves)):
        rows.append([seat, entropy.decode(), json.loads(move), digest(state)])
        seen += events
    assert state == last[1:], "INV-7: the library ends in another state than the simulator"
    new, end = json.loads(new), json.loads(state)
    assert end["phase"]["type"] == "finished", "nobody won"
    return {"seed": seed, "covers": covers(new["config"], seen, end), "new": new, "moves": rows, "end": end}


def table(games):
    lines = ["| File | Moves | Winner | What it shows |", "|---|---|---|---|"]
    for name, game in games.items():
        lines.append(f"| `{name}` | {len(game['moves'])} | seat {game['end']['phase']['turn']['active']} | {', '.join(game['covers'])} |")
    return "\n".join(lines) + "\n"


def record():
    games = {f"{number:02}.json": play(seed) for number, seed in enumerate(SEEDS, 1)}
    for name, game in games.items():
        (GAMES / name).write_text(json.dumps(game))
    subprocess.run([GAMES.parents[1] / "tools" / "contracts"], check=True)  # it lays out every JSON file
    readme = GAMES / "README.md"
    before, _ = readme.read_text().split("| File |")
    readme.write_text(before + table(games))


def check(file):
    """Compares with what is recorded, and never records."""
    games = {path.name: json.loads(path.read_text()) for path in sorted(GAMES.glob("*.json"))}
    assert len(games) == 10, f"{len(games)} games in {GAMES}"
    count = 0
    with open(file, "wb") as cases:
        for name, game in games.items():
            moves = [(seat, entropy.encode(), compact(move)) for seat, entropy, move, _ in game["moves"]]
            where, seen = "the start", []
            try:
                for number, (state, events) in enumerate(replay(compact(game["new"]), moves, cases), 1):
                    where = f"move {number}"
                    assert digest(state) == game["moves"][number - 1][3], "another state than the recorded one"
                    seen += events
                assert state == compact(game["end"]), "another end than the recorded one"
                assert covers(game["new"]["config"], seen, game["end"]) == game["covers"], "it shows other things than it says"
            except AssertionError as error:
                sys.exit(f"samples: {name}, seed {game['seed']}, {where}: {error}")
            count += len(moves)
    missing = set(WANTED).difference(*(game["covers"] for game in games.values()))
    assert not missing, f"no recorded game shows: {', '.join(sorted(missing))}"
    assert (GAMES / "README.md").read_text().endswith(table(games)), "the table of contracts/games/README.md is old: samples.py record"
    print(f"samples: {len(games)} recorded games, {count} moves, every state as recorded")


if __name__ == "__main__":
    if sys.argv[1:] == ["record"]:
        record()
    elif len(sys.argv) == 3 and sys.argv[1] == "check":
        check(sys.argv[2])
    else:
        sys.exit(__doc__)
