"""One process that makes a part of the load, and writes down all that happened.

It writes one JSON list in each line of its file: the kind first, then what `report.py`
reads. So nothing is lost when a run ends early.
"""

from __future__ import annotations

import asyncio
import json
import random
import time
import traceback
from contextlib import suppress
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import httpx

from tests.e2e.stack import Database
from tests.load.people import Table, new_guest, seats_of, spectators_of
from tests.load.visitors import Visitor

if TYPE_CHECKING:
    from collections.abc import Coroutine
    from pathlib import Path

    from websockets.asyncio.client import ClientConnection

_TICK_S = 0.05
_HTTP_S = 20.0
# One person looks at the pages for each so many games.
GAMES_PER_VISITOR = 2


@dataclass(frozen=True)
class Options:
    base_url: str
    pages_url: str
    db_url: str
    file: Path
    # Which part of the games and visitors is this process's own.
    number: int
    makers: int
    # At most so many games in the whole run.
    games: int
    hurry: float
    # Tables from this number on begin in a room, over HTTP, as people do: the server may
    # refuse them. The others are there from the start, in the middle of a game.
    rooms_from: int


class Maker:
    def __init__(self, options: Options) -> None:
        self.options = options
        self.db = Database(options.db_url)
        self.connecting = asyncio.Semaphore(100)
        self._file = options.file.open("a", buffering=1 << 16)
        self._counts: dict[str, int] = {}
        self._others: set[asyncio.Task[Any]] = set()
        self._left_behind: set[ClientConnection] = set()
        self._people = [
            str(id_)
            for (id_,) in self.db.fetch_all("SELECT user_id FROM ratings LIMIT 500")
        ]
        self._past_games = [
            str(id_)
            for (id_,) in self.db.fetch_all(
                "SELECT id FROM games WHERE status = 'finished' LIMIT 200"
            )
        ]
        # Less than the 5 s after which the server closes a quiet connection: a request in
        # that moment would get no answer.
        limits = httpx.Limits(
            max_connections=200, max_keepalive_connections=100, keepalive_expiry=3
        )
        self._api = httpx.AsyncClient(
            base_url=options.base_url, timeout=_HTTP_S, limits=limits, trust_env=False
        )
        self._pages = httpx.AsyncClient(
            base_url=options.pages_url, timeout=_HTTP_S, limits=limits, trust_env=False
        )

    # --- What happened ------------------------------------------------------

    def write(self, kind: str, *values: Any) -> None:
        line = [kind, *(round(v, 5) if type(v) is float else v for v in values)]
        self._file.write(json.dumps(line, separators=(",", ":")) + "\n")

    def trouble(self, what: str) -> None:
        self.write("trouble", time.monotonic(), what)

    def count(self, what: str) -> None:
        self._counts[what] = self._counts.get(what, 0) + 1

    # --- For the people -----------------------------------------------------

    def somebody(self, rng: random.Random) -> str:
        return rng.choice(self._people)

    def past_game(self, rng: random.Random) -> str:
        return rng.choice(self._past_games)

    def in_background(self, work: Coroutine[Any, Any, Any]) -> None:
        async def quietly() -> None:
            with suppress(Exception):
                await work

        task = asyncio.create_task(quietly())
        self._others.add(task)
        task.add_done_callback(self._others.discard)

    def leave_behind(self, socket: ClientConnection) -> None:
        """Read an old connection until the server ends it."""

        async def read() -> None:
            try:
                async with asyncio.timeout(60):
                    async for _ in socket:
                        pass
            finally:
                socket.transport.abort()

        self.in_background(read())

    async def ask(self, who: Any, method: str, path: str, **body: Any) -> Any:
        """A request to the API. None: it failed, and that is written down."""
        name = _route(path)
        began = time.monotonic()
        try:
            answer = await self._api.request(
                method, path, json=body or None, headers=who.headers
            )
        except httpx.HTTPError as error:
            self.write("http", began, time.monotonic() - began, method, name, 0)
            self.trouble(f"{method} {name}: {type(error).__name__}")
            return None
        took = time.monotonic() - began
        self.write("http", began, took, method, name, answer.status_code)
        if answer.is_success:
            return answer.json() if answer.content else {}
        with suppress(ValueError):
            code = answer.json().get("error_code")
            if code == "server_busy" and "retry-after" in answer.headers:
                self.write("busy", began, f"{method} {name}")
                who.wait_until = time.monotonic() + int(answer.headers["retry-after"])
                return None
            self.trouble(f"{method} {name}: {answer.status_code} {code}")
        return None

    async def load_page(self, path: str) -> str:
        name = "a file" if "." in path.rsplit("/", 1)[-1] else "a page"
        began = time.monotonic()
        try:
            answer = await self._pages.get(path)
        except httpx.HTTPError as error:
            self.write("http", began, time.monotonic() - began, "GET", name, 0)
            self.trouble(f"GET {name}: {type(error).__name__}")
            return ""
        took = time.monotonic() - began
        self.write("http", began, took, "GET", name, answer.status_code)
        if not answer.is_success:
            self.trouble(f"GET {name}: {answer.status_code}")
        return answer.text if name == "a page" else ""

    # --- The run ------------------------------------------------------------

    def _invite(self) -> tuple[list[Table], list[Visitor]]:
        options = self.options
        rng = random.Random(f"maker {options.number}")
        tables, visitors = [], []
        with httpx.Client(
            base_url=options.base_url, timeout=60, trust_env=False
        ) as api:
            for number in range(options.number, options.games, options.makers):
                size = seats_of(number)[0] + spectators_of(number)
                guests = [new_guest(api, rng) for _ in range(size)]
                tables.append(Table(self, number, guests))
            most = options.games // GAMES_PER_VISITOR
            for number in range(options.number, most, options.makers):
                visitors.append(Visitor(self, number, api))
        for table in tables:
            table.prepare()
        return tables, visitors

    async def _measure_lag(self) -> None:
        """How late this process itself is, twenty times a second."""
        seen: list[float] = []
        while True:
            before = time.monotonic()
            await asyncio.sleep(_TICK_S)
            now = time.monotonic()
            seen.append(round(now - before - _TICK_S, 5))
            if len(seen) == 20:
                self.write("lag", now, seen)
                seen = []

    async def run(self, ready: Any, target: Any) -> None:
        tables, visitors = self._invite()
        ready.release()
        running: list[asyncio.Task[Any]] = [asyncio.create_task(self._measure_lag())]
        playing: list[Table] = []
        while (games := target.value) >= 0:
            while tables and tables[0].number < games:
                table = tables.pop(0)
                playing.append(table)
                running.append(asyncio.create_task(table.play()))
            while visitors and len(visitors) > self._visitors_left(games):
                running.append(asyncio.create_task(visitors.pop(0).browse()))
            await asyncio.sleep(0.25)
            for table in playing:
                table.save_shown()
            self._file.flush()  # So that `report.py` can read along.
            for task in running:
                if task.done():
                    task.result()  # They never end by themselves, except with an error.
        for table in playing:
            table.save_shown()
        self.write("counts", self._counts)
        self._file.close()
        for task in [*running, *self._others]:
            task.cancel()
        await asyncio.wait([*running, *self._others], timeout=5)

    def _visitors_left(self, games: int) -> int:
        """How many of this process's visitors do not come yet."""
        options = self.options
        mine = range(options.number, options.games // GAMES_PER_VISITOR, options.makers)
        return sum(number >= games // GAMES_PER_VISITOR for number in mine)


def _route(path: str) -> str:
    """The path without its ids."""
    parts = path.partition("?")[0].split("/")
    return "/".join(
        "{id}" if len(part) == 36 or part.isdigit() else part for part in parts
    )


def make_load(options: Options, ready: Any, target: Any, problems: Any) -> None:
    """The main function of a load maker's process."""
    try:
        asyncio.run(_run(options, ready, target))
    except BaseException:
        problems.put(traceback.format_exc())
        raise


async def _run(options: Options, ready: Any, target: Any) -> None:
    await Maker(options).run(ready, target)
