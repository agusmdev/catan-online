"""Everything about play that lives in the memory of this process.

One per process, in ``app.state.live``. The lifespan of the app starts and stops it.
"""

import asyncio
import signal
import threading
import time
import uuid
from collections.abc import AsyncGenerator, Callable
from contextlib import AsyncExitStack, asynccontextmanager
from types import FrameType
from typing import Any

from fastapi import FastAPI
from loguru import logger

from app.core.config import settings
from app.modules.friends.live import FriendNews
from app.modules.play.audiences import Audiences
from app.modules.play.chat import bring_chat
from app.modules.play.clients import Clients
from app.modules.play.dependencies import play_engine, play_service
from app.modules.play.gallery import Gallery
from app.modules.play.limits import AddressLimit
from app.modules.play.line import Line, Note
from app.modules.play.outages import set_gate
from app.modules.play.postgres_announcer import PostgresAnnouncer
from app.modules.play.processes import Processes
from app.modules.play.roll import Roll
from app.modules.play.room_watch import RoomWatch
from app.modules.play.supervisor import beat
from app.modules.play.tables import Tables
from app.modules.play.timers import Timers
from app.modules.rooms.live import add_listener, remove_listener

# WS-AUTH-3 allows 5 s from the end of a session to the end of its sockets.
_SESSION_CHECK_S = 2.0
# How long a server that stops waits for its sockets to say goodbye.
_GOODBYE_S = 2.0
_FIRST_CONNECTIONS = 10
# How long a server that starts waits until it hears the other processes.
_FIRST_LINE_S = 5.0
# How often to look whether this process hears the others.
_LINE_CHECK_S = 1.0


async def _open_connections() -> None:
    """Open some database connections before the first players come.

    After a restart everybody comes back at once, and on a busy machine opening 20
    connections takes seconds: moves would fail with ``GameBusyError``.
    """
    engine = play_engine()
    async with AsyncExitStack() as stack:
        for _ in range(min(_FIRST_CONNECTIONS, settings.DB_PLAY_POOL_SIZE)):
            await stack.enter_async_context(engine.connect())


class Live:
    def __init__(self) -> None:
        # What others call this process, also in the database (WS-CLOCK-4).
        self.process_id = uuid.uuid4()
        name = str(self.process_id)
        audiences = Audiences()
        self.line = Line(
            f"live-{name}", self._hear, self._line_restored, self._line_broken
        )
        self.clients = Clients()
        self.addresses = AddressLimit(
            settings.WS_SOCKETS_PER_ADDRESS,
            settings.WS_UNSIGNED_PER_ADDRESS,
            lambda address: self.roll.address_elsewhere(address),
        )
        self.rooms = RoomWatch(
            audiences, self.line, lambda room_id: self.roll.users_elsewhere(room_id)
        )
        self.roll = Roll(
            name, self.clients, self.addresses, self.line, self.rooms.presence_changed
        )
        self.gallery = Gallery(self.roll.changed, self.roll.watchers_elsewhere)
        self.announcer = PostgresAnnouncer(name, audiences, self.line)
        self.processes = Processes(
            self.process_id,
            audiences,
            self.announcer,
            self.close_sockets,
            self.roll.hears,
        )
        self.tables = Tables(self.process_id, audiences, self.announcer, self.processes)
        self.announcer.catch_up = self.tables.catch_up
        self.friends = FriendNews(self.clients)
        self.timers = Timers(self.process_id, self.announcer, self.processes.is_overdue)
        # Who comes, or comes back, takes at most half of the connections, so that those
        # who play go on. After a restart everybody comes at once.
        self.door = asyncio.Semaphore(max(1, settings.DB_PLAY_POOL_SIZE // 2))
        # The process is about to end: it takes no new sockets.
        self.is_stopping = False
        # It hears no other process, and a new process would: see ``watch_line``.
        self.is_deaf = False

    # --- The line to the other processes ------------------------------------

    def _hear(self, note: Note) -> None:
        match note["kind"]:
            case "game":
                self.announcer.hear(note)
            case "room":
                self.rooms.hear(note)
            case "chat":
                bring_chat(note, self.clients)
            case "friends":
                self.friends.hear(note)
            case "roll":
                self.roll.hear(note)
            case "who":
                self.roll.asked(note)
            case "bye":
                self.roll.left(note)
            # Others are of a newer version, during a deploy.

    def _line_restored(self) -> None:
        self.roll.restored()
        self.announcer.restored()
        self.rooms.restored()
        self.friends.restored()

    def _line_broken(self) -> None:
        self.announcer.broken()

    # --- Tasks --------------------------------------------------------------

    async def watch_sessions(self) -> None:
        """Close the sockets of ended sessions (WS-AUTH-3).

        The database is asked, not told: a session ends in many ways (logout,
        expiry, password reset, deactivation) and through any server process.
        """
        while True:
            await asyncio.sleep(_SESSION_CHECK_S)
            try:
                await self._close_ended_sessions()
            except Exception:
                # Usually an outage. The next round asks again.
                logger.exception("session_check_failed")

    async def _close_ended_sessions(self) -> None:
        clients = self.clients.all()
        if not clients:
            return
        async with play_service() as play:
            ended = await play.ended_sessions({client.session for client in clients})
        for client in clients:
            if client.session in ended:
                client.connection.close("session_ended")

    async def watch_line(self) -> None:
        """Notice when this process stays deaf: the supervisor then replaces it. In an
        outage of the database a new one would hear nothing either."""
        if settings.SUPERVISOR_PIPE is None:
            return
        since: float | None = None
        while True:
            await asyncio.sleep(_LINE_CHECK_S)
            if self.line.is_up or not await self.line.others_get_in():
                since, self.is_deaf = None, False
                continue
            since = since or time.monotonic()
            self.is_deaf = time.monotonic() - since >= settings.PROCESS_DEAF_SECONDS

    async def run_games(self) -> None:
        """Make the games go on, once it is known whether another server did."""
        while True:
            try:
                await self.processes.join()
                break
            except Exception:
                logger.exception("process_join_failed")
                await asyncio.sleep(1)
        async with asyncio.TaskGroup() as tasks:
            tasks.create_task(self.processes.run())
            tasks.create_task(self.processes.settle_games())
            tasks.create_task(self.timers.run())

    def close_sockets(self) -> None:
        """Close every socket with ``server_restart``, so that the browsers come back."""
        for client in self.clients.all():
            client.connection.close("server_restart")

    async def say_goodbye(self) -> None:
        self.is_stopping = True
        logger.info("server_stopping", sockets=len(self.clients))
        self.close_sockets()
        async with asyncio.timeout(_GOODBYE_S):
            while len(self.clients):
                await asyncio.sleep(0.02)


@asynccontextmanager
async def live_play(app: FastAPI) -> AsyncGenerator[None]:
    live = app.state.live = Live()
    set_gate(live.processes)
    try:
        await _open_connections()
    except Exception:
        # The server works again when the database does.
        logger.exception("first_connections_failed")
    tasks = [
        asyncio.create_task(live.watch_sessions()),
        asyncio.create_task(live.line.run()),
        asyncio.create_task(live.watch_line()),
        asyncio.create_task(live.announcer.run()),
        asyncio.create_task(live.announcer.store_told()),
        asyncio.create_task(live.roll.run()),
        asyncio.create_task(live.gallery.run()),
        asyncio.create_task(live.rooms.watch_absence()),
        asyncio.create_task(live.rooms.check_versions()),
        asyncio.create_task(live.run_games()),
        asyncio.create_task(live.friends.run()),
    ]
    add_listener(live.rooms)
    add_listener(live.friends)
    try:
        await live.line.wait_until_up(_FIRST_LINE_S)
    except TimeoutError:
        logger.warning("started_without_line")
    tasks.append(asyncio.create_task(beat(lambda: live.is_deaf)))
    with_signals = threading.current_thread() is threading.main_thread()
    restore = _say_goodbye_on_signals(live) if with_signals else None
    try:
        yield
    finally:
        if restore:
            restore()
        remove_listener(live.rooms)
        remove_listener(live.friends)
        try:
            await live.roll.leave()
        except Exception:
            logger.warning("roll_leave_failed")  # The others notice in a while.
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await live.timers.stop()
        try:
            await live.processes.leave()
        except Exception:
            logger.exception("process_leave_failed")
        await play_engine().dispose()


def _say_goodbye_on_signals(live: Live) -> Callable[[], None]:
    """Say goodbye before uvicorn handles SIGTERM or SIGINT; return how to undo it.

    uvicorn cuts every WebSocket before it runs the shutdown of the app, so the
    lifespan would come too late.
    """
    loop = asyncio.get_running_loop()
    previous: dict[int, Any] = {
        number: signal.getsignal(number) for number in (signal.SIGTERM, signal.SIGINT)
    }
    goodbyes: set[asyncio.Task[None]] = set()

    async def goodbye(number: int) -> None:
        try:
            await live.say_goodbye()
        except TimeoutError:
            logger.warning("sockets_cut_at_shutdown", sockets=len(live.clients))
        finally:
            previous[number](number, None)

    def start(number: int) -> None:
        goodbyes.add(asyncio.create_task(goodbye(number)))

    def handle(number: int, frame: FrameType | None) -> None:
        if live.is_stopping:  # The second signal is impatient.
            previous[number](number, frame)
        else:
            loop.call_soon_threadsafe(start, number)

    for number, handler in previous.items():
        if callable(handler):
            signal.signal(number, handle)

    def restore() -> None:
        for number, handler in previous.items():
            if callable(handler):
                signal.signal(number, handler)

    return restore
