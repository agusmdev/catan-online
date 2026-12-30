"""Play many games at the same time, and say whether the server keeps up (task H2).

    tools/slot uv run python -m tests.load --plan 5:30,10:60               a small one
    uv run python -m tests.load --makers 3 --plan 25:75,50:75,100:90,200:1800,lose:120,restart:90,300:120

Run it in ``backend/``. It starts the whole game with Docker as in production
(``server.py``) on free ports, as the project ``comarca-load``, and removes its containers
and data at the end. ``people.py`` and ``visitors.py`` say who plays and what they do.

``--set SERVER_PROCESSES=4 --set BACKEND_MEMORY=2g`` changes the ``.env`` of that server.

The plan is a list of steps. ``200:1800`` is 200 games, measured for 1800 s once the new
ones have begun. Three words are things that happen to the server while everybody plays,
with the seconds to watch afterwards:

- ``lose``: one server process is killed;
- ``restart``: the backend stops and starts again, as in an update;
- ``renew``: its processes are replaced without a gap (SIGHUP).

Every move is timed from the moment its player sends it, until that player has both the
answer and the new view, and until the last player at the table has it. All programs are on
this machine, so there is no network in the numbers, only Docker's. The load makers wait
for the processor too, which can only make the numbers worse than the server is.

To change what is left of the plan while it runs, write the new one into the file ``plan``
of the folder. The step that runs then ends, and counts until there. No more games are
possible than the first plan had.

A step passes if the 95th percentile until the last player is under 150 ms and nothing went
wrong. The exit code is 0 if all steps passed. Everything is written down in ``--folder``,
and ``python -m tests.load.report FOLDER`` tells it again.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing
import os
import signal
import sys
import tempfile
import time
from pathlib import Path
from typing import TYPE_CHECKING, Any

from tests.e2e import engine
from tests.e2e.stack import Database
from tests.load.history import store_the_past
from tests.load.machine import Watch
from tests.load.maker import Options, make_load
from tests.load.report import read, say, tell
from tests.load.server import Stack

if TYPE_CHECKING:
    from collections.abc import Callable

_PREPARE_S = 900.0
_SETTLE_S = 20.0
_EVENTS = {
    "lose": "one server process is lost",
    "restart": "the server restarts",
    "renew": "the server processes are renewed",
}


def _plan(text: str, *, goes_on: bool = False) -> list[tuple[str, float]]:
    steps = []
    for step in text.split(","):
        what, _, seconds = step.partition(":")
        if what not in _EVENTS and not what.isdigit():
            raise argparse.ArgumentTypeError(
                f"{what} is no number of games and no event"
            )
        steps.append((what, float(seconds or 60)))
    if not goes_on and not steps[0][0].isdigit():
        raise argparse.ArgumentTypeError("the first step is a number of games")
    return steps


def _setting(text: str) -> tuple[str, str]:
    name, equals, value = text.partition("=")
    if not equals:
        raise argparse.ArgumentTypeError(f"{text} is not NAME=VALUE")
    return name, value


class Run:
    def __init__(self, options: argparse.Namespace) -> None:
        self._options = options
        self.folder = options.folder or Path(tempfile.mkdtemp(prefix="comarca-load-"))
        self.folder.mkdir(parents=True, exist_ok=True)
        self._stack = Stack(self.folder, dict(options.set), options.tree)
        context = multiprocessing.get_context("spawn")
        self._context: Any = context
        self._ready: Any = context.Semaphore(0)
        self._target: Any = context.Value("i", 0)
        self._problems: Any = context.Queue()
        self._makers: list[Any] = []
        self._watch: Watch | None = None
        self._games = self._most = 0
        self._plan: list[tuple[str, float]] = []

    def _mark(self, kind: str, **values: Any) -> None:
        with (self.folder / "marks.jsonl").open("a") as file:
            file.write(json.dumps({"kind": kind, **values}) + "\n")

    def go(self) -> bool:
        try:
            self._prepare()
            self._plan = list(self._options.plan)
            while self._plan:
                what, seconds = self._plan.pop(0)
                if what in _EVENTS:
                    self._let_happen(what, seconds)
                else:
                    self._play(int(what), seconds)
            self._end_of_play()
        finally:
            for maker in self._makers:
                maker.terminate()
            if self._watch is not None:
                self._watch.stop()
            self._stack.remove()
        return all(not line.count("FAIL") for line in tell(self.folder))

    def _prepare(self) -> None:
        options = self._options
        say(f"the server starts; everything is written down in {self.folder}")
        engine.new_game(  # Builds the library once, not in each load maker.
            {"mode": "variable", "colours": ["blue", "red", "orange"]}, bytes(192)
        )
        self._stack.start()
        self._mark("clock", wall=time.time(), monotonic=time.monotonic())
        db = Database(self._stack.db_url)
        store_the_past(db, options.accounts, options.past_games)
        db.close()
        most = self._most = max(int(what) for what, _ in options.plan if what.isdigit())
        say(f"{most} games are being prepared")
        for number in range(options.makers):
            load = Options(
                self._stack.base_url,
                self._stack.pages_url,
                self._stack.db_url,
                self.folder / f"maker-{number}.jsonl",
                number,
                options.makers,
                most,
                options.hurry,
                options.rooms_from,
            )
            maker = self._context.Process(
                target=make_load,
                args=(load, self._ready, self._target, self._problems),
            )
            maker.start()
            self._makers.append(maker)
        deadline = time.monotonic() + _PREPARE_S
        for _ in self._makers:
            while not self._ready.acquire(timeout=1):
                self._look_after_makers()
                if time.monotonic() > deadline:
                    raise RuntimeError("the games were not ready in time")
        self._watch = Watch(
            self.folder / "machine.jsonl",
            self._stack.db_url,
            lambda: {
                name: self._stack.pid(name) for name in ("backend", "db", "frontend")
            },
            self._stack.server_pids,
            {f"maker {number}": maker.pid for number, maker in enumerate(self._makers)},
        )
        self._watch.start()

    def _look_after_makers(self) -> None:
        if any(maker.exitcode is not None for maker in self._makers):
            raise RuntimeError(f"a load maker ended:\n{self._problems.get(timeout=10)}")

    def _wait(self, seconds: float) -> None:
        until = time.monotonic() + seconds
        while (left := until - time.monotonic()) > 0:
            self._look_after_makers()
            if self._has_new_plan():
                return
            time.sleep(min(0.5, left))

    def _has_new_plan(self) -> bool:
        file = self.folder / "plan"
        if not file.exists():
            return False
        text = file.read_text().strip()
        file.unlink()
        try:
            self._plan = _plan(text, goes_on=True) if text else []
        except (argparse.ArgumentTypeError, ValueError) as error:
            say(f"the new plan is wrong: {error}")
            return False
        say(f"a new plan: {text or 'the end'}")
        return True

    def _play(self, games: int, seconds: float) -> None:
        games = min(games, self._most)
        if games > self._games:
            self._games = games
            self._target.value = games
            self._wait(_SETTLE_S)
        say(f"{time.strftime('%H:%M:%S')} {games} games, {seconds:.0f} s")
        since = time.monotonic()
        self._wait(seconds)
        self._mark("step", games=self._games, **{"from": since, "to": time.monotonic()})
        self._save_what_it_says()

    def _let_happen(self, what: str, seconds: float) -> None:
        do: Callable[[], None] = {
            "lose": self._stack.lose_one_process,
            "restart": self._stack.restart,
            "renew": self._stack.renew,
        }[what]
        say(f"{time.strftime('%H:%M:%S')} {_EVENTS[what]}")
        at = time.monotonic()
        do()
        for later_s in (2.0, 5.0, 10.0):
            self._wait(later_s)
            if self._watch is not None:
                self._watch.look_for_them()
        self._wait(at + seconds - time.monotonic())
        until = time.monotonic()
        name = _EVENTS[what]
        self._mark("event", name=name, games=self._games, at=at, until=until)
        self._save_what_it_says()

    def _save_what_it_says(self) -> None:
        self._stack.save_log()
        with (self.folder / "metrics.jsonl").open("a") as file:
            line = {"at": time.monotonic(), "metrics": self._stack.metrics()}
            file.write(json.dumps(line) + "\n")

    def _end_of_play(self) -> None:
        self._target.value = -1
        for maker in self._makers:
            maker.join(30)
        self._stack.save_log()
        self._look_for_lost_moves()

    def _look_for_lost_moves(self) -> None:
        """Every move that the server accepted is stored once, under the same number."""
        moves = read(self.folder).moves
        db = Database(self._stack.db_url)
        ((missing, twice),) = db.fetch_all(
            "WITH told AS (SELECT DISTINCT * FROM unnest(%s::uuid[], %s::int[], %s::uuid[]) "
            "AS t(game_id, seq, id)) SELECT "
            "(SELECT count(*) FROM told LEFT JOIN game_moves m ON m.game_id = "
            "told.game_id AND m.seq = told.seq AND m.client_move_id = told.id "
            "WHERE m.seq IS NULL), "
            "(SELECT count(*) FROM (SELECT 1 FROM game_moves JOIN told "
            "ON client_move_id = id GROUP BY id HAVING count(*) > 1) AS again)",
            ([m.game for m in moves], [m.seq for m in moves], [m.id for m in moves]),
        )
        db.close()
        self._mark("stored", accepted=len(moves), missing=missing, twice=twice)


def _stop(signum: int, frame: Any) -> None:
    raise KeyboardInterrupt(f"stopped by signal {signum}")


def main() -> int:
    # `timeout` and the like: remove the server first.
    signal.signal(signal.SIGTERM, _stop)
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    add = parser.add_argument
    add("--plan", type=_plan, default="10:60", help="the steps, see above")
    add("--makers", type=int, default=2, help="processes that make the load")
    add("--hurry", type=float, default=1, help="how much faster people think")
    add("--set", type=_setting, action="append", default=[], metavar="NAME=VALUE")
    add("--accounts", type=int, default=2000, help="accounts from before")
    add("--past-games", type=int, default=2000, help="finished games from before")
    add("--rooms-from", type=int, default=200, help="tables that begin in a room")
    add("--folder", type=Path, help="where to write everything down")
    add("--tree", type=Path, help="another checkout, to test its server")
    options = parser.parse_args()
    if options.makers >= (os.cpu_count() or 1):
        parser.error("leave some processors to the server")
    return 0 if Run(options).go() else 1


if __name__ == "__main__":
    sys.exit(main())
