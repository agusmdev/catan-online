"""Brings the news of friends and invitations to the sockets of this process.

``modules/play/live.py`` gives it what comes over the line between the processes, so it
does not matter which of them handled the request (WS-NEWS-1). After the line was broken,
``restored`` tells everybody here what is open (WS-NEWS-3 allows it twice), and which of
the invitations that they were told of are not.
"""

import asyncio
import time
import uuid
import weakref
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from functools import partial
from typing import TYPE_CHECKING, Any

from loguru import logger

from app.dependencies import get_db_session
from app.modules.friends.dependencies import (
    get_friend_service,
    get_invitation_service,
)
from app.modules.friends.news import (
    FriendMessage,
    InvitationMessage,
    invitation_ended,
)
from app.modules.friends.repository import FriendRepository, InvitationRepository
from app.modules.friends.service import FriendService, InvitationService
from app.modules.games import GameRepository, GameService
from app.modules.play.clients import Clients
from app.modules.play.line import Note
from app.modules.rooms.dependencies import get_room_service
from app.modules.rooms.live import RoomChange
from app.modules.rooms.repository import RoomRepository

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from app.modules.play.clients import Client

_db_session = asynccontextmanager(get_db_session)


@asynccontextmanager
async def _services() -> AsyncGenerator[tuple[FriendService, InvitationService]]:
    async with _db_session() as session:
        friends = FriendRepository(session)
        rooms = get_room_service(repo=RoomRepository(session))
        yield (
            get_friend_service(friends, GameService(GameRepository(session))),
            get_invitation_service(InvitationRepository(session), friends, rooms),
        )


class FriendNews:
    def __init__(self, clients: Clients) -> None:
        self._clients = clients
        # One thing at a time, so that an older look never arrives after a newer one.
        self._work: asyncio.Queue[Callable[[], Awaitable[None]]] = asyncio.Queue()
        # The last news of each thing that a socket got: the same is not sent again.
        self._told: weakref.WeakKeyDictionary[Client, dict[str, Any]] = (
            weakref.WeakKeyDictionary()
        )

    async def run(self) -> None:
        while True:
            work = await self._work.get()
            try:
                await work()
            except Exception:
                logger.exception("friend_news_failed")

    # --- What modules/rooms calls -------------------------------------------

    def room_changed(self, change: RoomChange) -> None:
        """Its invitations may have changed, ended or come back (WS-NEWS-4)."""
        self._work.put_nowait(partial(self._announce_room, change.room_id, time.time()))

    def connected_users(self, room_id: uuid.UUID) -> set[uuid.UUID]:
        return set()  # ``RoomWatch`` knows.

    @staticmethod
    async def _announce_room(room_id: uuid.UUID, changed_at: float) -> None:
        async with _services() as (_, invitations):
            await invitations.announce_room(room_id, changed_at)

    # --- Hear ---------------------------------------------------------------

    def hear(self, note: Note) -> None:
        user_id = uuid.UUID(note["user"])
        # Who comes after a change sees it in the lists, which the browser asks for after
        # `welcome`. To that socket it is no news, however long this takes.
        changed_at = note.get("at", time.time())
        if any(c.opened_at <= changed_at for c in self._clients.of_user(user_id)):
            self._work.put_nowait(partial(self._tell, user_id, note, changed_at))

    def restored(self) -> None:
        for user_id in {client.user_id for client in self._clients.all()}:
            self._work.put_nowait(partial(self._tell_all, user_id))

    async def _tell(self, user_id: uuid.UUID, note: Note, changed_at: float) -> None:
        async with _services() as (friends, invitations):
            if "person" in note:
                news = await friends.news_about(user_id, uuid.UUID(note["person"]))
            else:
                news = await invitations.news_about(
                    user_id, uuid.UUID(note["invitation"])
                )
        if news is not None:
            self._send(user_id, news, changed_at)

    async def _tell_all(self, user_id: uuid.UUID) -> None:
        # Nothing is said when one expires (WS-NEWS-4).
        told = {
            about
            for client in self._clients.of_user(user_id)
            for about, message in self._told.get(client, {}).items()
            if message["type"] == "room_invitation"
            and message["expires_at"] > time.time() * 1000
        }
        async with _services() as (friends, invitations):
            requests = await friends.open_news(user_id)
            invited = await invitations.open_news(user_id)
        ended = told - {message["invitation_id"] for message in invited}
        for message in [
            *requests,
            *invited,
            *(invitation_ended(uuid.UUID(about)) for about in ended),
        ]:
            self._send(user_id, message, time.time())

    def _send(
        self,
        user_id: uuid.UUID,
        message: FriendMessage | InvitationMessage,
        changed_at: float,
    ) -> None:
        """To the sockets that were there when it changed."""
        about = (
            message["player"]["user_id"]
            if message["type"] == "friend_request" or message["type"] == "friend_added"
            else message["invitation_id"]
        )
        for client in list(self._clients.of_user(user_id)):
            if client.opened_at > changed_at:
                continue
            told = self._told.setdefault(client, {})
            if told.get(about) != message:
                told[about] = message
                client.connection.send(message)
