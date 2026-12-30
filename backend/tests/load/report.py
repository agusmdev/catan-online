"""Read what a run wrote down, and say how the server did.

    uv run python -m tests.load.report FOLDER

It also works while the run goes on.
"""

from __future__ import annotations

import json
import statistics
import sys
from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from tests.load.server import complaints, count

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

LIMIT_MS = 150.0
# A load maker that wakes up later than this is the bottleneck itself.
MOST_LAG_MS = 25.0
_SLICE_S = 300.0
_PARTS = ("backend", "db", "frontend", "docker's network", "load makers")
# What the people cause themselves, and what the server may do when a process missed
# something (WS-WATCH-4).
_NORMAL = {"closing: replaced", "a snapshot that nobody asked for"}


@dataclass
class Move:
    game: str
    seq: int
    at: float
    answered_at: float
    seen_at: float
    kind: str
    was_cut: bool
    id: str


@dataclass
class Run:
    marks: list[dict[str, Any]] = field(default_factory=list)
    moves: list[Move] = field(default_factory=list)
    # By game and seq: when the last player saw it, and who made the move.
    shown: dict[tuple[str, int], tuple[float, str]] = field(default_factory=dict)
    refused: list[tuple[float, str]] = field(default_factory=list)
    trouble: list[tuple[float, str]] = field(default_factory=list)
    http: list[tuple[float, float, str, int]] = field(default_factory=list)
    lag: list[tuple[float, float]] = field(default_factory=list)
    late: list[tuple[float, float]] = field(default_factory=list)
    back: list[tuple[float, float]] = field(default_factory=list)
    busy: list[tuple[float, str]] = field(default_factory=list)
    counts: Counter[str] = field(default_factory=Counter)
    machine: list[dict[str, Any]] = field(default_factory=list)
    complaints: list[tuple[float, str]] = field(default_factory=list)


def _lines(file: Path) -> Iterable[Any]:
    with file.open() as lines:
        for line in lines:
            if line.endswith("\n"):  # The last one may still be on its way.
                yield json.loads(line)


def read(folder: Path) -> Run:
    run = Run()
    for file in sorted(folder.glob("maker-*.jsonl")):
        for kind, *values in _lines(file):
            match kind:
                case "move":
                    run.moves.append(Move(*values))
                case "shown":
                    game, seq, at, origin = values
                    run.shown[game, seq] = (at, origin)
                case "refused":
                    run.refused.append((values[0], values[1]))
                case "trouble":
                    run.trouble.append((values[0], values[1]))
                case "http":
                    began, took, method, name, status = values
                    run.http.append((began, took, f"{method} {name}", status))
                case "lag":
                    run.lag += [(values[0], late) for late in values[1]]
                case "late":
                    run.late.append((values[0], values[1]))
                case "busy":
                    run.busy.append((values[0], values[1]))
                case "back":
                    run.back.append((values[0], values[1]))
                case "counts":
                    run.counts.update(values[0])
    run.marks = list(_lines(folder / "marks.jsonl"))
    if (folder / "machine.jsonl").exists():
        run.machine = list(_lines(folder / "machine.jsonl"))
    clock = next(mark for mark in run.marks if mark["kind"] == "clock")
    offset = clock["monotonic"] - clock["wall"]
    run.complaints = [
        (at + offset, what) for at, what in complaints(folder / "server.log")
    ]
    return run


def say(text: str = "") -> None:
    sys.stdout.write(text + "\n")
    sys.stdout.flush()


def cuts(seconds: list[float]) -> tuple[float, float, float, float] | None:
    """Median, 95th and 99th percentile and the worst, in milliseconds."""
    if len(seconds) < 2:
        return None
    all_ = statistics.quantiles(seconds, n=100, method="inclusive")
    return all_[49] * 1e3, all_[94] * 1e3, all_[98] * 1e3, max(seconds) * 1e3


def _row(name: str, seconds: list[float]) -> None:
    found = cuts(seconds)
    if found is None:
        say(f"  {name:<34} nothing to measure")
    else:
        say(
            f"  {name:<34}"
            + "".join(f"{ms:8.1f}" for ms in found)
            + f"  {len(seconds)}"
        )


class Window:
    """What happened between two moments."""

    def __init__(self, run: Run, since: float, until: float) -> None:
        self.run, self.since, self.until = run, since, until
        self.seconds = until - since
        self.moves = [m for m in run.moves if self.has(m.at)]
        self.whole = [m for m in self.moves if not m.was_cut]
        self.shown = [
            (key, at, origin) for key, (at, origin) in run.shown.items() if self.has(at)
        ]
        self.machine = [line for line in run.machine if self.has(line["at"])]

    def has(self, moment: float) -> bool:
        return self.since <= moment < self.until

    def to_mover(self) -> list[float]:
        return [max(m.answered_at, m.seen_at) - m.at for m in self.whole]

    def to_last(self) -> list[float]:
        shown = self.run.shown
        return [
            max(shown[m.game, m.seq][0], m.seen_at) - m.at
            for m in self.whole
            if (m.game, m.seq) in shown
        ]

    def lag_ms(self) -> float:
        found = cuts([late for at, late in self.run.lag if self.has(at)])
        return found[1] if found else 0.0

    def cores(self, part: str) -> list[float]:
        return [_of(line["cores"], part, sum) for line in self.machine]

    def memory(self, part: str) -> list[float]:
        return [_of(line["memory"], part, sum) / 2**20 for line in self.machine]

    def database(self) -> list[list[int]]:
        return [line["database"] for line in self.machine if line.get("database")]

    def trouble(self) -> dict[str, int]:
        return count([what for at, what in self.run.trouble if self.has(at)])

    def complaints(self) -> dict[str, int]:
        return count([what for at, what in self.run.complaints if self.has(at)])


def _of(values: dict[str, float], part: str, add: Callable[..., float]) -> float:
    if part == "load makers":
        return add(value for name, value in values.items() if name.startswith("maker"))
    return values.get(part, 0)


def mean(values: list[float]) -> float:
    return sum(values) / max(1, len(values))


def _tell_moves(window: Window, games: int) -> float:
    origins = Counter(origin for _, _, origin in window.shown)
    total = len(window.shown)
    playing = len({key[0] for key, _, _ in window.shown})
    say(f"  {playing} games had a move")
    say(
        f"  {total} moves, {total / window.seconds:.1f} each second, one in every "
        f"{games * window.seconds / max(1, total):.1f} s in each game: {dict(origins)}"
    )
    say(f"\n  {'milliseconds':<34}  median     95%     99%    most  number")
    _row("sent, until the mover has it", window.to_mover())
    _row("sent, until the last player has it", window.to_last())
    if others := [m for m in window.moves if m.was_cut]:
        say(f"  {len(others)} more moves were under way when their player's line broke")
    pages = [
        t for at, t, name, s in window.run.http if window.has(at) and _is_page(name)
    ]
    answers = [
        t for at, t, name, s in window.run.http if window.has(at) and not _is_page(name)
    ]
    _row("pages and files", pages)
    _row("answers of the API", answers)
    slowest: dict[str, list[float]] = defaultdict(list)
    for at, took, name, _ in window.run.http:
        if window.has(at):
            slowest[name].append(took)
    worst = sorted(slowest.items(), key=lambda item: -(cuts(item[1]) or (0, 0))[1])
    for name, took in worst[:3]:
        _row(f"  {name}"[:34], took)
    _row("lag of the load makers", [t for at, t in window.run.lag if window.has(at)])
    if late := [t for at, t in window.run.late if window.has(at)]:
        say(f"  spectators are {min(late):.2f} to {max(late):.2f} s behind the players")
    found = cuts(window.to_last())
    return found[1] if found else 0.0


def _is_page(name: str) -> bool:
    return name in ("GET a page", "GET a file")


def _tell_machine(window: Window) -> None:
    say(
        f"\n  {'cores used':<20}{'mean':>7}{'most':>7}{'MB at first':>13}{'last':>7}{'most':>7}"
    )
    servers = {name for line in window.machine for name in line["memory"]}
    servers = {name for name in servers if name.startswith("server ")}
    for part in (_PARTS[0], *sorted(servers), *_PARTS[1:]):
        cores, memory = window.cores(part), window.memory(part)
        if not any(memory):
            continue
        tenth = max(1, len(memory) // 10)
        say(
            f"  {part:<20}{mean(cores):7.2f}{max(cores):7.2f}"
            f"{mean(memory[:tenth]):13.0f}{mean(memory[-tenth:]):7.0f}{max(memory):7.0f}"
        )
    all_ = [line["machine"] for line in window.machine]
    ours = [sum(window.cores(part)[i] for part in _PARTS) for i in range(len(all_))]
    others = [max(0.0, a - b) for a, b in zip(all_, ours, strict=True)]
    kills = [sum(line.get("killed", {}).values()) for line in window.machine]
    if any(kills):
        say(f"  LINUX ENDED {max(kills)} PROCESSES for lack of memory")
    stolen = mean([line["stolen"] for line in window.machine])
    say(f"  {'other programs':<20}{mean(others):7.2f}{max(others, default=0):7.2f}")
    say(f"  {'the whole machine':<20}{mean(all_):7.2f}{max(all_, default=0):7.2f}")
    work = sorted(line["work_ms"] for line in window.machine if "work_ms" in line)
    if work:
        say(f"  a fixed piece of work took {work[len(work) // 2]:.1f} ms (median)")
    if stolen > 0.05:
        say(f"  {'taken by the host':<20}{stolen:7.2f}")
    if rows := window.database():
        say(
            f"  database: {max(r[0] for r in rows)} connections at most, "
            f"{max(r[1] for r in rows)} busy, {max(r[2] for r in rows)} waiting for a lock; "
            f"{rows[0][3] / 2**20:.0f} to {rows[-1][3] / 2**20:.0f} MB; "
            f"{max(r[5] for r in rows)} games overdue by 3 s at most"
        )
    moves = max(1, len(window.shown))
    per_move = {
        part: mean(window.cores(part)) * window.seconds / moves * 1000
        for part in ("backend", "db")
    }
    say(
        f"  each move costs {per_move['backend']:.1f} ms of the servers and "
        f"{per_move['db']:.1f} ms of Postgres, with all the rest that they do"
    )


def _tell_step(run: Run, mark: dict[str, Any]) -> str:
    since, until, games = mark["from"], mark["to"], mark["games"]
    window = Window(run, since, until)
    say(f"\n=== {games} games, {until - since:.0f} s ===")
    slowest = _tell_moves(window, games)
    _tell_machine(window)
    trouble = {k: n for k, n in window.trouble().items() if k not in _NORMAL}
    warnings = window.complaints()
    politely = count([what for at, what in run.busy if window.has(at)])
    refused = count([why for at, why in run.refused if window.has(at)])
    say(f"  refused: {refused}")
    say(f"  too busy for: {politely or 'nothing'}")
    if again := window.trouble().get("a snapshot that nobody asked for"):
        say(f"  {again} snapshots that nobody asked for: allowed, and costly if many")
    say(f"  went wrong: {trouble or 'nothing'}")
    say(f"  the server logged: {warnings or 'no warning'}")
    if until - since >= 2 * _SLICE_S:
        _tell_slices(run, since, until)
    lag = window.lag_ms()
    result = f"{slowest:.0f} ms at the 95th percentile"
    if lag > MOST_LAG_MS:
        verdict = f"NO VERDICT, the load makers were {lag:.0f} ms late: {result}"
    elif slowest >= LIMIT_MS or not window.whole:
        verdict = f"FAIL, too slow: {result}"
    elif trouble:
        verdict = f"FAIL, quick enough but something went wrong: {result}"
    else:
        verdict = f"PASS: {result}"
    say(f"  {verdict}")
    return f"{games:>4} games  {verdict}"


def _tell_slices(run: Run, since: float, until: float) -> None:
    say(
        f"\n  {'minute':>8}{'moves/s':>9}{'median':>8}{'95%':>8}{'99%':>8}{'most':>8}"
        f"{'cores':>7}{'server MB':>16}{'db MB':>7}{'stored MB':>10}"
    )
    start = since
    while start < until - _SLICE_S / 2:
        part = Window(run, start, min(until, start + _SLICE_S))
        found = cuts(part.to_last()) or (0.0, 0.0, 0.0, 0.0)
        memory = [mean(part.memory(f"server {number}")) for number in (1, 2)]
        rows = part.database()
        say(
            f"  {(start - since) / 60:8.0f}{len(part.shown) / part.seconds:9.1f}"
            + "".join(f"{ms:8.1f}" for ms in found)
            + f"{mean(part.cores('backend')):7.2f}{memory[0]:8.0f}{memory[1]:8.0f}"
            + f"{mean(part.memory('db')):7.0f}"
            + f"{(rows[-1][3] if rows else 0) / 2**20:10.0f}"
        )
        start += _SLICE_S


def _tell_event(run: Run, mark: dict[str, Any]) -> str:
    asked, until = mark["at"], mark["until"]
    lost = [since for since, _ in run.back if asked <= since < until]
    # Count from the first line that ended: the command itself takes a while.
    at = min(lost, default=asked)
    window = Window(run, at, until)
    say(f"\n=== {mark['name']}, with {mark['games']} games ===")
    say(f"  the first line ended {at - asked:.1f} s after the command")
    down = [back - at for since, back in run.back if at <= since < until]
    if down:
        found = cuts(down) or (down[0] * 1e3,) * 4
        say(
            f"  {len(down)} people lost their line and saw their game again after "
            f"{found[0] / 1e3:.1f} s (median), {found[1] / 1e3:.1f} s (95%), "
            f"{found[3] / 1e3:.1f} s (the last)"
        )
    # When each game had its next move, and how long its longest wait was.
    moments: dict[str, list[float]] = defaultdict(list)
    for (game, _), (shown_at, _) in run.shown.items():
        if at - 60 <= shown_at < until:
            moments[game].append(shown_at)
    waits = []
    for times in moments.values():
        times.sort()
        first = bisect_left(times, at)
        if 0 < first < len(times):
            waits.append(times[first] - at)
    if len(waits) > 1:
        found = cuts(waits) or (0.0,) * 4
        say(
            f"  the next move in each of {len(waits)} games after {found[0] / 1e3:.1f} s "
            f"(median), {found[1] / 1e3:.1f} s (95%), {found[3] / 1e3:.1f} s (the last)"
        )
    before = Window(run, at - 60, at)
    usual = len(before.shown) / 60
    say(f"  before it: {usual:.1f} moves each second. After it, every 5 s:")
    rate, start = [], at
    while start < until:
        part = Window(run, start, start + 5)
        slow = cuts(part.to_last())
        rate.append(
            f"{start - at:4.0f} s: {len(part.shown) / 5:5.1f}/s"
            + (f" {slow[1]:6.0f} ms" if slow else "")
        )
        start += 5
    for line in range(0, len(rate), 4):
        say("    " + "   ".join(rate[line : line + 4]))
    cut = sum(m.was_cut for m in window.moves)
    say(f"  {cut} moves were under way and counted after a reconnection")
    trouble = window.trouble()
    say(f"  went wrong: {trouble or 'nothing'}")
    logged = Window(run, asked, until).complaints()
    say(f"  the server logged: {logged or 'no warning'}")
    _tell_machine(window)
    return f"{mark['name']}: the last person back after {max(down, default=0):.1f} s"


def tell(folder: Path) -> list[str]:
    run = read(folder)
    results = []
    for mark in run.marks:
        if mark["kind"] == "step":
            results.append(_tell_step(run, mark))
        elif mark["kind"] == "event":
            results.append(_tell_event(run, mark))
        elif mark["kind"] == "stored":
            results.append(
                f"{mark['accepted']} accepted moves: {mark['missing']} are not stored, "
                f"{mark['twice']} are stored twice"
            )
    say(f"\nsince the start: {dict(run.counts)}")
    say("\n=== In short ===")
    for line in results:
        say(line)
    return results


if __name__ == "__main__":
    tell(Path(sys.argv[1]))
