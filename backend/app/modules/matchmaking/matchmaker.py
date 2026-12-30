"""The background task of matchmaking: one per server process.

A round says who is connected to this process, starts the games that can be played, and
tells the sockets what changed. Nothing is announced between processes: each one compares
what the queue holds with what its own sockets were told (``Client.waits``). So a change
made by another process arrives within ``ROUND_SECONDS``, and none can get lost. Somebody
may join and get a game between two rounds of a process. So it also looks at the games
that started lately, for sockets that never heard of the wait.
"""

import asyncio
import uuid
from collections.abc import Callable, Mapping
from contextlib import AbstractAsyncContextManager, suppress
from datetime import UTC, datetime, timedelta

from loguru import logger

from app.core.busy import busy
from app.modules.matchmaking.service import MatchmakingService
from app.modules.matchmaking.waiting import waiting_since
from app.modules.play.clients import Client, Clients
from app.modules.play.messages import QueueStatus

ROUND_SECONDS = 1.0
_AFTER_FAILURE_S = 3.0
# A game that started this long before the last look may not have been visible in it: its
# transaction was still open, or the clock of its server is behind.
_LATE = timedelta(seconds=10)

OpenService = Callable[[], AbstractAsyncContextManager[MatchmakingService]]


class Matchmaker:
    def __init__(self, clients: Clients, open_service: OpenService) -> None:
        self._clients = clients
        self._open_service = open_service
        self._wake = asyncio.Event()
        # Who the last round found connected here and in the queue.
        self._here: set[uuid.UUID] = set()
        # When the sockets were last told everything.
        self._told_at = datetime.now(UTC)

    def wake(self) -> None:
        """The queue changed: do not wait for the next round."""
        self._wake.set()

    async def run(self) -> None:
        while True:
            self._wake.clear()
            try:
                await self._round()
            except Exception:
                # Usually an outage. The queue is still there afterwards.
                logger.exception("matchmaking_failed")
                await asyncio.sleep(_AFTER_FAILURE_S)
            with suppress(TimeoutError):
                async with asyncio.timeout(ROUND_SECONDS):
                    await self._wake.wait()

    async def _round(self) -> None:
        async with self._open_service() as service:
            if not (waiting := await self._tell(service)):
                self._here = set()
                return
            connected = {
                client.user_id
                for client in self._clients.all()
                if not client.connection.is_closing
            }
            here = connected & waiting
            await service.note_presence(here, self._here - here)
            self._here = here
            if not busy.is_busy and await service.form_games():
                await self._tell(service)

    async def _tell(self, service: MatchmakingService) -> set[uuid.UUID]:
        """Tell each socket what it does not know yet. Return who is in the queue."""
        # Before the queue is read: a socket that comes later may know more than that.
        clients = self._clients.all()
        now = datetime.now(UTC)
        waiting = await service.everybody()
        out = {c.user_id for c in clients if c.waits and c.user_id not in waiting}
        games = await service.ranked_games(out) if out else {}
        if clients:
            games |= await service.new_ranked_games(self._told_at - _LATE)
        for client in clients:
            status = _news_for(client, waiting, games)
            if status is None:
                continue
            client.waits = status["type"] == "waiting"
            if status["type"] == "matched":
                client.game_id = games[client.user_id]
            client.connection.send({"type": "queue", "status": status})
        self._told_at = now
        return set(waiting)


def _news_for(
    client: Client,
    waiting: Mapping[uuid.UUID, datetime],
    games: Mapping[uuid.UUID, uuid.UUID],
) -> QueueStatus | None:
    if joined_at := waiting.get(client.user_id):
        return None if client.waits else waiting_since(joined_at)
    game_id = games.get(client.user_id)
    if game_id and (client.waits or client.game_id != game_id):
        return {"type": "matched", "game_id": str(game_id)}
    return {"type": "idle"} if client.waits else None
