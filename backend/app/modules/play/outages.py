"""Gives a game back the time in which no server process was alive (WS-CLOCK-4).

``processes.py`` finds out that there was such a time and stores it as an ``Outage``.
Until then no game changes through this process. Then the first one to lock a game, for
whatever reason, settles it here before anything else happens to it, and
``Game.outage_id`` is stored in the same transaction. So each game gets each outage once,
and nobody can come, leave or play in a game that did not get it yet.
"""

import uuid
from collections.abc import AsyncGenerator, Iterable
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Protocol

from app.modules.games import GameBusyError, GameService, GameStatus, LockedGame
from app.modules.play import presence
from app.modules.play.quick_games import QuickGameRepository
from app.modules.play.schedule import bot_time, wait_for_people


class Gate(Protocol):
    """``Processes``: whether this process may change games."""

    async def until_settled(self) -> None: ...

    def is_overdue(self, now: datetime) -> bool: ...


# A command such as `app.modules.moderation` is no server process, and has none.
_gate: Gate | None = None


def set_gate(gate: Gate | None) -> None:
    global _gate
    _gate = gate


class PlayedGameService(GameService):
    """Every change to a running game goes through this ``locked_all``."""

    def __init__(self, repo: QuickGameRepository) -> None:
        super().__init__(repo)
        self._quick = repo

    @asynccontextmanager
    async def locked_all[L: LockedGame](
        self, game_ids: Iterable[uuid.UUID], kind: type[L]
    ) -> AsyncGenerator[dict[uuid.UUID, L]]:
        if _gate is not None:
            await _gate.until_settled()
        async with super().locked_all(game_ids, kind) as games:
            if _gate is not None and _gate.is_overdue(datetime.now(UTC)):
                raise GameBusyError()  # It hung while it waited for the lock.
            for locked in games.values():
                await self._settle(locked)
            yield games

    async def _settle(self, locked: LockedGame) -> None:
        game = locked.game
        if game.status != GameStatus.RUNNING:
            return
        missed = await self._quick.missed_outages(game)
        if missed is None:
            return
        locked.postpone(missed.lost, missed.last_id)
        if missed.began_at is None:
            return
        bot_at = bot_time(game)
        for seat in game.seats:
            if seat.process_id is not None:
                # Nobody sat down since, so its server is one of those that ended. The
                # person's clock stops at its last sign of life. One that hung and says
                # again that it is alive had ended when the outage began.
                ended = missed.signs.get(seat.process_id, missed.began_at)
                presence.lose_process(
                    locked, seat.seat, min(ended, missed.began_at) + missed.lost
                )
        if bot_at is not None:
            # A bot lost no more than the outage, whichever server ended when.
            wait_for_people(locked, datetime.now(UTC), bot_at)
