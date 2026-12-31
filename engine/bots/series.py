#!/usr/bin/env python3
"""A long tournament of dist/arena in pieces with fixed seeds, and what they come to together.

    ../tools/slot --light python3 bots/series.py LEVELS GAMES [--seed S] [--piece N] [NUMBER=VALUE ..] murallas

Each piece is one run of the arena with a seed of its own, S, S + 1 and so on. A failure shows with its piece. LEVELS and the rest are those of bots/arena.blood. ARENA=path names another program.
The margins are 95%, by the normal approximation: 1.96 standard errors, with a game as the unit.
"""

import argparse
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ENGINE = Path(__file__).resolve().parent.parent
SOURCES = ["settlements", "cities", "ruins", "landmarks", "laurels", "road"]
KINDS = "improve wall repair recruit promote rally march chase yield retreat play sell".split()
CARDS = """road_crew masons good_seam new_route full_kilns market_day toll forced_barter town_feast caravan
alarm_bell levy ambush scouts safe_conduct""".split()
COPIES = [4, 4, 3, 2, 3, 4, 3, 3, 3, 3, 4, 4, 3, 3, 2]
LISTS = {"turns", "lengths"}


def share(part: float, whole: int) -> str:
    """A share with its margin, both in percent."""
    if not whole:
        return "-"
    p = part / whole
    return f"{100 * p:.1f}% ± {196 * (max(p * (1 - p), 0) / whole) ** 0.5:.1f}"


def average(values: list[int]) -> str:
    mean = sum(values) / len(values)
    spread = (sum((v - mean) ** 2 for v in values) / max(len(values) - 1, 1)) ** 0.5
    return f"{mean:.1f} ± {1.96 * spread / len(values) ** 0.5:.1f}"


def run(command: list[str]) -> str:
    done = subprocess.run(command, capture_output=True, text=True, cwd=ENGINE)
    if done.returncode:
        raise SystemExit(f"{' '.join(command)}\n{done.stdout[-1500:]}\n{done.stderr[-3000:]}")
    return done.stdout


def main() -> None:
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("levels")
    ask.add_argument("games", type=int)
    ask.add_argument("--seed", type=int, default=1)
    ask.add_argument("--piece", type=int, default=0, help="games in a piece; a multiple of the seats keeps them fair")
    ask.add_argument("--cores", type=int, default=1, choices=[1, 2])
    ask.add_argument("--short", action="store_true", help="only who wins and how long it takes")
    ask.add_argument("rest", nargs="*")
    args = ask.parse_args()
    seats = len(args.levels)
    piece = args.piece or {3: 150, 4: 100, 5: 60, 6: 48}.get(seats, 60)
    arena = os.environ.get("ARENA", str(ENGINE / "dist/arena"))
    count = -(-args.games // piece)
    commands = [
        [arena, args.levels, str(piece), str(args.seed + i), *args.rest] for i in range(count)
    ]
    wins: dict[str, list[int]] = {}
    sums: dict[str, list[int]] = {}
    times: dict[str, list[list[int]]] = {}
    with ThreadPoolExecutor(args.cores) as pool:
        for text in pool.map(run, commands):
            for name, played, won, points, *took in re.findall(
                r"^(\w+) seats (\d+) wins (\d+) points (\d+) \| us p50 (\d+) p99 (\d+) p999 (\d+) max (\d+)", text, re.M
            ):
                have = wins.setdefault(name, [0, 0, 0])
                for i, value in enumerate((played, won, points)):
                    have[i] += int(value)
                times.setdefault(name, []).append([int(t) for t in took])
            for line in re.findall(r"^sum (.*)$", text, re.M):
                name, *values = line.split()
                numbers = [int(v) for v in values]
                if name in LISTS:
                    sums.setdefault(name, []).extend(numbers)
                else:
                    old = sums.get(name, [0] * len(numbers))
                    sums[name] = [a + b for a, b in zip(old, numbers, strict=True)]
    games = count * piece
    print(f"{args.levels} {' '.join(args.rest)}: {games} games, seeds {args.seed} to {args.seed + count - 1}")
    for name, (played, won, points) in wins.items():
        # Several seats of a kind share the games, so the unit is the game and not the seat.
        alone = played // games
        each = won / alone if alone else 0
        took = times[name]
        middle = [sorted(t[i] for t in took)[len(took) // 2] for i in range(3)]
        print(
            f"  {name}: each seat wins {share(each, games)}, all {alone} of them {share(won, games)};"
            f" {points / played:.1f} points; us p50 {middle[0]} p99 {middle[1]} p99.9 {middle[2]} max {max(t[3] for t in took)}"
        )
    if "turns" not in sums:
        return
    turns, moves = sorted(sums["turns"]), sums["lengths"]
    print(
        f"  turns {average(turns)}, 95% under {turns[int(len(turns) * 0.95)]}, longest {turns[-1]};"
        f" {sum(turns) / len(turns) / seats:.1f} for each person; moves {average(moves)}"
    )
    attacks, held, laurels, late, cuts, unarmed, first, _ended = sums["raid"]
    print(
        f"  attacks {attacks / games:.1f}, held {100 * held / max(attacks, 1):.1f}%, laurels {laurels / games:.1f},"
        f" fewer points to win in {share(late, games)}, first player wins {share(first, games)}"
    )
    if args.short:
        return
    print("  source        winners who have it    all players    points of the winner")
    for i, name in enumerate(SOURCES):
        print(
            f"    {name:12}{share(sums['winners'][i], games):>20}{share(sums['all'][i], games * seats):>18}"
            f"{sums['points'][i] / games:>10.2f}"
        )
    for i, name in enumerate(["works", "fair", "watch"]):
        print(
            f"    {name:12}landmark of the winner {share(sums['marks'][i], games)}, level 2 of the winner"
            f" {share(sums['skilled'][i], games)}, of all {share(sums['skilled_all'][i], games * seats)}"
        )
    print(f"  winners without a banner {share(unarmed, games)}; {cuts / games:.2f} times a game a banner took the road")
    print("  moves in a game: " + ", ".join(f"{k} {v / games:.1f}" for k, v in zip(KINDS, sums["moves"], strict=True)))
    print("  card          played in a game   for each copy   players of it who win")
    for i, name in enumerate(CARDS):
        print(
            f"    {name:14}{sums['cards'][i] / games:>8.2f}{sums['cards'][i] / games / COPIES[i]:>16.2f}"
            f"{share(sums['lucky'][i], sums['players'][i]):>22}"
        )


if __name__ == "__main__":
    sys.exit(main())
