"""The line between the server processes: one connection that listens to Postgres.

Every process hears every note, its own too, and all in the same order: that of the
commits. Notes in a transaction are sent by ``quick_games.py``; others by ``send``.
While the line is broken a process hears nothing, so ``restored`` tells it to look at
everything again.
"""

import asyncio
import json
from collections.abc import Callable, Sequence
from typing import Any

import asyncpg
from loguru import logger

from app.core.config import settings
from app.dependencies import get_engine
from app.modules.play.quick_games import CHANNEL

Note = dict[str, Any]

# Postgres takes less than 8000 bytes.
MAX_NOTE_BYTES = 7900
_ANSWER_S = 5.0
_FIRST_WAIT_S = 0.1
_LONGEST_WAIT_S = 2.0


class LineDownError(ConnectionError):
    """This process cannot talk to the others now."""


class Line:
    def __init__(
        self,
        name: str,
        hear: Callable[[Note], None],
        restored: Callable[[], None],
        broken: Callable[[], None],
    ) -> None:
        self._name = name
        self._hear = hear
        self._restored = restored
        self._broken = broken
        self._connection: asyncpg.Connection | None = None
        self._first = asyncio.Event()
        # asyncpg does one thing at a time on a connection.
        self._turn = asyncio.Lock()

    @property
    def is_up(self) -> bool:
        return self._connection is not None

    async def wait_until_up(self, seconds: float) -> None:
        """Wait for the first time that it is up."""
        await asyncio.wait_for(self._first.wait(), seconds)

    async def run(self) -> None:
        """Keep the line up, for ever: without it this process is deaf."""
        wait = _FIRST_WAIT_S
        while True:
            # Of this connection alone: the last one can say late that it closed.
            closed = asyncio.Event()
            try:
                connection = await self._open(closed)
                try:
                    self._connection = connection
                    self._restored()
                    self._first.set()
                    wait = _FIRST_WAIT_S
                    await self._watch(closed)
                    logger.warning("line_broken")
                finally:
                    self._connection = None
                    connection.terminate()
                    self._broken()
            except (OSError, asyncpg.PostgresError, asyncpg.InterfaceError) as error:
                logger.warning("line_not_open", reason=type(error).__name__)
            except Exception:
                logger.exception("line_failed")
            # Always a pause: whatever goes wrong, the event loop must get its turn.
            await asyncio.sleep(wait)
            wait = min(2 * wait, _LONGEST_WAIT_S)

    async def others_get_in(self) -> bool:
        """Whether Postgres takes a connection that is not the line. Then a line that is
        down is the fault of this process, and not an outage."""
        try:
            connection = await _connect("line-check")
        except (OSError, asyncpg.PostgresError, asyncpg.InterfaceError):
            return False
        connection.terminate()
        return True

    async def _open(self, closed: asyncio.Event) -> asyncpg.Connection:
        connection = await _connect(self._name)
        try:
            connection.add_termination_listener(lambda _: closed.set())
            await connection.add_listener(CHANNEL, self._on_note)
        except BaseException:
            connection.terminate()
            raise
        return connection

    async def _watch(self, closed: asyncio.Event) -> None:
        """Return when the connection is gone, also if nobody closed it."""
        while True:
            try:
                await asyncio.wait_for(closed.wait(), settings.PROCESS_ALIVE_SECONDS)
                return
            except TimeoutError:
                try:
                    await self.fetch("SELECT 1")
                except (OSError, asyncpg.PostgresError, asyncpg.InterfaceError):
                    return

    def _on_note(self, _connection: Any, _pid: int, _channel: str, text: Any) -> None:
        try:
            self._hear(json.loads(text))
        except Exception:
            logger.exception("note_failed")

    async def fetch(self, query: str, *values: Any) -> list[asyncpg.Record]:
        """Read something small. It sees everything that was announced so far."""
        async with self._turn:
            if (connection := self._connection) is None:
                raise LineDownError()
            try:
                return await connection.fetch(query, *values)
            except TimeoutError:
                # The next query would first wait, without a limit, until Postgres has
                # cancelled this one. So whoever finds the line dead ends it.
                connection.terminate()
                raise

    async def send(self, notes: Sequence[Note]) -> None:
        """Tell all processes something that needs no transaction."""
        await self.fetch(
            "SELECT pg_notify($1, note) FROM unnest($2::text[]) WITH ORDINALITY "
            "AS notes(note, place) ORDER BY place",
            CHANNEL,
            [write(note) for note in notes],
        )


async def _connect(name: str) -> asyncpg.Connection:
    engine = get_engine()
    _, options = engine.dialect.create_connect_args(engine.url)
    return await asyncpg.connect(
        **options,
        timeout=_ANSWER_S,
        command_timeout=_ANSWER_S,
        server_settings={"application_name": name},
    )


def write(note: Note) -> str:
    """The text of a note. It is ASCII, so its length is its size in bytes."""
    return json.dumps(note, separators=(",", ":"))
