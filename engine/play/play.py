#!/usr/bin/env python3
"""Random games with every check after every move. Build first: play.py build.

    play.py run GAMES [--cores 2] [--first 1] [--dir dist/games]
        Plays until GAMES games are finished, and prints what came up. Stop it with Ctrl-C and run the same command
        to go on: every block of seeds that is done is a file in the folder. A failure is shrunk to a short log.
    play.py summary [--dir dist/games]
    play.py replay FILE     a log, with every check
    play.py shrink FILE     a log that fails, made as short as it goes
"""

import argparse
import collections
import concurrent.futures
import hashlib
import os
import pathlib
import re
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
DIST = HERE.parent / "dist"
PLAY = pathlib.Path(os.environ.get("PLAY", DIST / "play"))
BLOCK = 100  # games in one process: what a stop can lose
# What must come up in a long run. The summary lists those that did not.
EXPECTED = (HERE / "expected.txt").read_text().splitlines()


def build(*options):
    DIST.mkdir(exist_ok=True)
    subprocess.run(["blood", "build", "play.main", *(options or ["--release"]), "-o", str(PLAY)], cwd=HERE.parent, check=True)


def fault(run):
    """The name of what went wrong, or None. Two logs with one name fail in the same way."""
    if run.returncode == 0:
        return None
    said = re.search(r"^broken (?:\d+ )?(\S+: .*)", run.stdout + run.stderr, re.M)
    if said:
        # Without what changes from one game to another: numbers, the data of the move, and the count of moves.
        text = re.sub(r" \((?:move|after) \d.*", "", said[1])
        name, detail = text.split(": ", 1)
        return f"{name}: " + re.sub(r"\d+", "_", re.sub(r'\{"type":"(\w+)".*?(?=, | gives|$)', r"\1", detail))
    trap = re.search(r"trap: .*", run.stderr)
    return trap[0] if trap else f"exit {run.returncode}"


def play(*args):
    return subprocess.run([PLAY, *map(str, args)], capture_output=True, text=True)


def moves_of(log):
    head, *moves = [line for line in log.splitlines() if not line.startswith("=")]
    return head, moves


def shrink(file, limit=60):
    """Takes out ever smaller pieces while the log still fails in the same way at its end. Stops after `limit` seconds."""
    head, moves = moves_of(file.read_text())
    scratch, started = file.with_suffix(".try"), time.monotonic()

    def attempt(some):
        """The moves of `some` that were legal, if it fails as it should."""
        scratch.write_text("\n".join([head, *some]) + "\n")
        run = play("last", scratch)
        if fault(run) != want:
            return None
        legal = next((line.split()[1:] for line in run.stdout.splitlines() if line.startswith("legal")), None)
        return some if legal is None else [some[int(i)] for i in legal] + some[-1:]

    scratch.write_text("\n".join([head, *moves]) + "\n")
    want = fault(play("last", scratch))
    if want is None:  # it fails before its end, or not at all
        want = fault(play("replay", scratch))
        if want is None:
            scratch.unlink()
            return None
        low, high = 0, len(moves)
        while low + 1 < high:  # the shortest start that fails
            middle = (low + high) // 2
            scratch.write_text("\n".join([head, *moves[:middle]]) + "\n")
            low, high = (low, middle) if fault(play("replay", scratch)) == want else (middle, high)
        moves = moves[:high]
    moves = attempt(moves) or moves
    before = None
    while before != len(moves) and time.monotonic() - started < limit:
        before = len(moves)
        # Whole turns first, because a turn without its end leaves the next seats with nothing to do.
        turns = len([m for m in moves if '"end_turn"' in m])
        size = max(1, turns // 2)
        while size and turns:
            at = 0
            while time.monotonic() - started < limit:
                ends = [-1] + [i for i, m in enumerate(moves[:-1]) if '"end_turn"' in m]
                if at + size >= len(ends):
                    break
                fewer = attempt(moves[: ends[at] + 1] + moves[ends[at + size] + 1 :])
                moves, at = (fewer, at) if fewer else (moves, at + size)
            size //= 2
        size = max(1, len(moves) // 4)
        while size:
            at = 0
            while at + size < len(moves) and time.monotonic() - started < limit:
                fewer = attempt(moves[:at] + moves[at + size :])
                moves, at = (fewer, at) if fewer else (moves, at + size)
            size //= 2
    short = file.with_suffix(".short")
    short.write_text("\n".join([head, *moves]) + "\n")
    # The last move alone, with the state it meets: enough when the failure needs a long game behind it.
    call = next((line[5:] for line in play("last", short).stdout.splitlines() if line.startswith("call ")), "")
    file.with_suffix(".call.json").write_text(call + "\n")
    scratch.unlink()
    return short, len(moves), want


def shortest(seed, look=60, limit=30):
    """Of this seed and the next ones, the game that fails in the same way after the fewest moves."""
    best, started = play("trace", seed), time.monotonic()
    want, first = fault(best), seed
    for other in range(first + 1, first + look):
        if time.monotonic() - started > limit:
            break
        run = play("trace", other)
        if fault(run) == want and run.stdout.count("\n") < best.stdout.count("\n"):
            seed, best = other, run
    return seed, best


def report(seed, folder, told):
    """One failed seed: the log of the game, the shortest log and how to run it."""
    run = play("trace", seed)
    if fault(run) in told:
        return
    told.add(fault(run))
    print(f"seed {seed} fails: {(run.stderr.strip().splitlines() or ['no message'])[-1]}")
    seed, run = shortest(seed)
    log = folder / f"fail-{seed}.log"
    log.write_text(run.stdout)
    print(f"  shortest of the next games: seed {seed}, {len(moves_of(run.stdout)[1])} moves: {log}")
    done = shrink(log)
    if done is None:
        print("  the replay of its log holds: only the choice of moves fails", flush=True)
        return
    short, moves, want = done
    print(f"  {moves} moves still fail with `{want}`\n  python3 {HERE / 'play.py'} replay {short}\n  the last move alone, as input of engine_apply: {log.with_suffix('.call.json')}", flush=True)


def block(first, folder):
    """Plays one block of seeds and writes its file. Returns the seeds that failed."""
    started = time.monotonic()
    run = play("run", first, BLOCK)
    lines = run.stdout.splitlines()
    failed = [int(line.split()[1]) for line in lines if line.startswith("broken ")]
    if run.returncode not in (0, 1):  # a trap ends the process in the middle of a game
        failed.append(int([line for line in lines if line.startswith("seed ")][-1].split()[1]))
    counts = [line for line in lines if line.startswith("count ")]
    counts.append(f"count {int((time.monotonic() - started) * 1000)} milliseconds")
    if not failed:
        part = folder / f"{first}.part"
        part.write_text("\n".join(counts) + "\n")
        part.rename(folder / f"{first}.txt")
    return failed


def totals(folder):
    total = collections.Counter()
    for file in folder.glob("*.txt"):
        for line in file.read_text().splitlines():
            _, count, name = line.split(" ", 2)
            total[name] += int(count)
    return total


def finished(total):
    return sum(n for name, n in total.items() if name.startswith("games finished"))


def summary(folder):
    total = totals(folder)
    if not total:
        sys.exit(f"nothing in {folder}")
    seconds = total.pop("milliseconds") / 1000
    print(f"{finished(total):,} games finished, {total['moves']:,} moves, {finished(total) / seconds:.1f} games per second on one core")
    for name, count in sorted(total.items()):
        print(f"{count:14,}  {name}")
    never = [name for name in EXPECTED if not total[name]]
    print("never came up: " + ("; ".join(never) if never else "nothing on the list"))


def run(args):
    # Results of another build are of another engine.
    folder = args.dir / hashlib.sha256(PLAY.read_bytes()).hexdigest()[:12]
    folder.mkdir(parents=True, exist_ok=True)
    print(f"results in {folder}", flush=True)
    done = finished(totals(folder))
    first, failures, told, reported = args.first, 0, time.monotonic(), set()
    with concurrent.futures.ThreadPoolExecutor(args.cores) as pool:
        waiting = {}
        try:
            while (done < args.games and not failures) or waiting:
                while done < args.games and not failures and len(waiting) < args.cores:
                    if not (folder / f"{first}.txt").exists():
                        waiting[pool.submit(block, first, folder)] = first
                    first += BLOCK
                ready, _ = concurrent.futures.wait(waiting, return_when=concurrent.futures.FIRST_COMPLETED)
                for one in ready:
                    begun = waiting.pop(one)
                    for seed in one.result():
                        failures += 1
                        report(seed, folder, reported)
                    if (folder / f"{begun}.txt").exists():
                        lines = (folder / f"{begun}.txt").read_text().splitlines()
                        done += sum(int(line.split()[1]) for line in lines if " games finished" in line)
                if time.monotonic() - told > 60:
                    told = time.monotonic()
                    print(f"{done:,} games", flush=True)
        except KeyboardInterrupt:
            print("stopped: the same command goes on from here")
            os._exit(130)
    if failures:
        print("stopped at a broken promise")
        return 1
    summary(folder)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build")
    one = commands.add_parser("run")
    one.add_argument("games", type=int)
    one.add_argument("--cores", type=int, default=2)
    one.add_argument("--first", type=int, default=1)
    one.add_argument("--dir", type=pathlib.Path, default=DIST / "games")
    commands.add_parser("summary").add_argument("dir", type=pathlib.Path)
    for name in ("replay", "shrink"):
        commands.add_parser(name).add_argument("file", type=pathlib.Path)
    args = parser.parse_args()
    if args.command == "build":
        build()
    elif args.command == "run":
        sys.exit(run(args))
    elif args.command == "summary":
        summary(args.dir)
    elif args.command == "replay":
        sys.exit(subprocess.run([PLAY, "replay", args.file]).returncode)
    else:
        done = shrink(args.file)
        print(f"{done[1]} moves in {done[0]}: {done[2]}" if done else "this log does not fail")


if __name__ == "__main__":
    main()
