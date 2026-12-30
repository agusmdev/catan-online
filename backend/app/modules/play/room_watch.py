"""Follow a room: WS-ROOM and WS-WATCH of contracts/socket.md.

``modules/rooms`` changes rooms over HTTP and says so through its ``live.py``. This
module tells every server process, and each sends the room to its own listeners.
"""

import asyncio
import time
import uuid
import weakref
from collections.abc import Callable, Coroutine, Iterable
from typing import Any

import asyncpg
from loguru import logger

from app.core.config import settings
from app.modules.play.audiences import Audiences
from app.modules.play.clients import Client
from app.modules.play.dependencies import play_service, room_service
from app.modules.play.line import Line, Note
from app.modules.play.messages import Room
from app.modules.rooms.exceptions import RoomStartedError
from app.modules.rooms.live import GoneReason, RoomChange
from app.repositories.exceptions import NotFoundError

# When only `connected` changed, everyone gets the room again, but not more often.
_PRESENCE_EVERY_S = 1.0
_ABSENCE_CHECK_S = 30.0
# A change is told after its commit, so a process that dies between the two tells nobody.
_VERSION_CHECK_S = 5.0
_TRY_AGAIN_S = 1.0


class RoomWatch:
    def __init__(
        self,
        audiences: Audiences,
        line: Line,
        users_elsewhere: Callable[[uuid.UUID], set[uuid.UUID]],
    ) -> None:
        self._audiences = audiences
        self._line = line
        self._users_elsewhere = users_elsewhere
        self._followers: dict[uuid.UUID, set[Client]] = {}
        # Who waits for the answer to `watch`, and why they left the room meanwhile.
        self._reading: dict[Client, GoneReason | None] = {}
        # The version that the followers of each room have, and who left its game.
        self._versions: dict[uuid.UUID, tuple[int, int]] = {}
        # What each of them got last.
        self._shown: weakref.WeakKeyDictionary[Client, Room] = (
            weakref.WeakKeyDictionary()
        )
        # One read and send at a time for each room, so that a version never arrives
        # after a newer one.
        self._turns: weakref.WeakValueDictionary[uuid.UUID, asyncio.Lock] = (
            weakref.WeakValueDictionary()
        )
        self._tasks: set[asyncio.Task[None]] = set()
        # Rooms that will be sent again because somebody came or went.
        self._presence: set[uuid.UUID] = set()

    # --- What modules/rooms calls -------------------------------------------

    def connected_users(self, room_id: uuid.UUID) -> set[uuid.UUID]:
        """Who watches this room, or its game, through any server process."""
        return self._users_here(room_id) | self._users_elsewhere(room_id)

    def room_changed(self, change: RoomChange) -> None:
        self._start(self._tell_everyone(change))

    # --- Between the processes ----------------------------------------------

    def _users_here(self, room_id: uuid.UUID) -> set[uuid.UUID]:
        in_room = {client.user_id for client in self._followers.get(room_id, ())}
        return in_room | self._audiences.connected_users(room_id)

    async def _tell_everyone(self, change: RoomChange) -> None:
        note: Note = {
            "kind": "room",
            "room": str(change.room_id),
            "gone": {str(user_id): reason for user_id, reason in change.gone.items()},
        }
        try:
            await self._line.send([note])
        except (OSError, asyncpg.PostgresError, asyncpg.InterfaceError):
            self.hear(note)  # The others find out in ``check_versions``.

    def hear(self, note: Note) -> None:
        room_id = uuid.UUID(note["room"])
        followers = self._followers.get(room_id)
        if not followers:
            return
        for client in list(followers):
            if (reason := note["gone"].get(str(client.user_id))) is not None:
                self._end(client, room_id, reason)
        self._start(self._send_surely(room_id))

    def restored(self) -> None:
        """The line was down: any room may have changed."""
        for room_id in self._followers:
            self._start(self._send_surely(room_id))

    async def check_versions(self) -> None:
        """Send the rooms that changed and nobody said so, for ever."""
        while True:
            await asyncio.sleep(_VERSION_CHECK_S)
            if not self._versions:
                continue
            try:
                async with play_service() as play:
                    stored = await play.room_versions(list(self._versions))
            except Exception:
                logger.exception("room_version_check_failed")
                continue
            for room_id, versions in list(self._versions.items()):
                if (now := stored.get(room_id)) != versions:
                    self._start(self._send_surely(room_id, now))

    # --- Follow -------------------------------------------------------------

    async def watch(self, client: Client, room_id: uuid.UUID) -> bool:
        """Follow a room and send it. False: there is none for this user (WS-ROOM-1)."""
        before = self.connected_users(room_id)
        async with self._turn(room_id):
            # First, so that no change falls between this and the answer (WS-WATCH-3).
            self._followers.setdefault(room_id, set()).add(client)
            client.room_id = room_id
            self._reading[client] = None
            try:
                room = await self._read(room_id, client.user_id)
            except NotFoundError:
                self._forget(client)
                return False
            except Exception:
                self._forget(client)  # WS-WATCH-5
                raise
            finally:
                reason = self._reading.pop(client)
            if client.room_id != room_id:
                # They were taken out while this read the room with them in it. A
                # `watch` always gets an answer; then they hear why.
                client.connection.send(
                    {"type": "error", "code": "not_found", "about": "watch"}
                )
                self._say_ended(client, room_id, reason or "closed")
                return True
            self._show(client, room)
            self._versions[room_id] = (room["version"],) * 2
        if client.user_id not in before:
            self.presence_changed(room_id)
        return True

    def stop_watching(self, client: Client) -> None:
        room_id = client.room_id
        self._forget(client)
        if room_id is not None and client.user_id not in self.connected_users(room_id):
            self.presence_changed(room_id)

    def _forget(self, client: Client) -> None:
        room_id, client.room_id = client.room_id, None
        if room_id is not None:
            followers = self._followers[room_id]
            followers.discard(client)
            if not followers:
                del self._followers[room_id]
                self._versions.pop(room_id, None)

    def _end(self, client: Client, room_id: uuid.UUID, reason: GoneReason) -> None:
        self._forget(client)
        if client in self._reading:
            self._reading[client] = reason  # ``watch`` says it, after its answer.
        else:
            self._say_ended(client, room_id, reason)

    @staticmethod
    def _say_ended(client: Client, room_id: uuid.UUID, reason: GoneReason) -> None:
        client.connection.send(
            {"type": "room_ended", "room_id": str(room_id), "reason": reason}
        )

    # --- Send ---------------------------------------------------------------

    def _show(self, client: Client, room: Room) -> None:
        self._shown[client] = room
        client.connection.send({"type": "room", "room": room})

    async def _send_surely(
        self, room_id: uuid.UUID, versions: tuple[int, int] | None = None
    ) -> None:
        """Until it works or nobody listens: they would keep the old room for ever."""
        while room_id in self._followers:
            try:
                await self._send(room_id, versions)
                return
            except Exception:
                logger.exception("room_not_sent", room_id=str(room_id))
                await asyncio.sleep(_TRY_AGAIN_S)

    async def _send(self, room_id: uuid.UUID, versions: tuple[int, int] | None) -> None:
        """``versions``: those in the database, if they are why this looks again."""
        async with self._turn(room_id):
            user_ids = {c.user_id for c in self._followers.get(room_id, ())}
            room = await self._read_for_any(room_id, user_ids)
            members = _members(room) if room is not None else set()
            out: GoneReason = "closed" if room is None else "left"
            if room is not None and room["game_id"] is not None:
                # When the game has ended, who left it still sees the room, and the
                # players do not.
                for user_id in user_ids:
                    if await self._read_for_any(room_id, [user_id]) is None:
                        members.discard(str(user_id))
                        out = "closed"
            if room is not None and room_id in self._followers:
                self._versions[room_id] = versions or (room["version"],) * 2
            for client in list(self._followers.get(room_id, ())):
                if room is not None and str(client.user_id) in members:
                    # The same again would tell who left that something happened.
                    if versions is None or self._shown.get(client) != room:
                        self._show(client, room)
                elif client.user_id in user_ids:
                    # Nobody told us that they are out, so we cannot tell why.
                    self._end(client, room_id, out)

    async def _read_for_any(
        self, room_id: uuid.UUID, user_ids: Iterable[uuid.UUID]
    ) -> Room | None:
        """The room is the same for every member."""
        for user_id in user_ids:
            try:
                return await self._read(room_id, user_id)
            except NotFoundError:
                continue
        return None

    @staticmethod
    async def _read(room_id: uuid.UUID, user_id: uuid.UUID) -> Room:
        async with room_service() as rooms:
            return await rooms.get(room_id, user_id)

    def presence_changed(self, room_id: uuid.UUID) -> None:
        """Somebody came or went, here or in another process."""
        if room_id in self._presence or room_id not in self._followers:
            return
        self._presence.add(room_id)
        self._start(self._send_presence(room_id))

    async def _send_presence(self, room_id: uuid.UUID) -> None:
        await asyncio.sleep(_PRESENCE_EVERY_S)
        self._presence.discard(room_id)
        await self._send_surely(room_id)

    # --- Absence ------------------------------------------------------------

    async def watch_absence(self) -> None:
        """Take people out of a waiting room when they stay away from it.

        Their seat would keep the others from starting. A reload or a lost connection
        takes seconds, so they get ``ROOM_ABSENCE_SECONDS``. After a restart everyone
        gets that time again.
        """
        away_since: dict[tuple[uuid.UUID, uuid.UUID], float] = {}
        limit = settings.ROOM_ABSENCE_SECONDS
        while True:
            await asyncio.sleep(min(_ABSENCE_CHECK_S, limit / 3))
            if not self._line.is_up:
                away_since = {}  # They may be here through another process.
                continue
            try:
                async with play_service() as play:
                    waiting = await play.waiting_members()
                now = time.monotonic()
                away_since = {
                    (room_id, user_id): away_since.get((room_id, user_id), now)
                    for room_id, user_id in waiting
                    if user_id not in self.connected_users(room_id)
                }
                for (room_id, user_id), since in away_since.items():
                    if now - since >= limit:
                        await self._take_out(room_id, user_id)
            except Exception:
                logger.exception("room_absence_check_failed")

    @staticmethod
    async def _take_out(room_id: uuid.UUID, user_id: uuid.UUID) -> None:
        try:
            async with room_service() as rooms:
                await rooms.leave(room_id, user_id)
        except (NotFoundError, RoomStartedError):
            return  # They left, or the game began, a moment ago.
        logger.bind(room_id=str(room_id), user_id=str(user_id)).info("room_absent_left")

    # --- Helpers ------------------------------------------------------------

    def _turn(self, room_id: uuid.UUID) -> asyncio.Lock:
        turn = self._turns.get(room_id) or asyncio.Lock()
        self._turns[room_id] = turn
        return turn

    def _start(self, work: Coroutine[Any, Any, None]) -> None:
        async def logged() -> None:
            try:
                await work
            except Exception:
                logger.exception("room_message_failed")

        task = asyncio.create_task(logged())
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)


def _members(room: Room) -> set[str]:
    return {
        seat["occupant"]["player"]["user_id"]
        for seat in room["seats"]
        if seat["occupant"]["type"] == "person"
    }
