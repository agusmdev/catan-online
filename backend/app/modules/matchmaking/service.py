"""Matchmaking service - business logic layer.

- A person is in one place: the queue, a room or a running game. Joining the queue takes
  them out of the room where they waited, and entering a room takes them out of the
  queue. Who plays can do neither. Each of these holds the user first.
- Every server process forms groups. Two of them may choose the same person: both lock
  the users, and the second finds that they are no longer in the queue.
- Only people with an open socket, in any process, get a game. Who loses the connection
  keeps the place in the queue for ``ABSENCE``, and meanwhile the others play without
  them.
"""

import secrets
import uuid
from collections.abc import Collection
from datetime import UTC, datetime, timedelta

from loguru import logger

from app.engine.contract import Config
from app.modules.games import (
    GameBusyError,
    GameService,
    LockedGame,
    Position,
    allowed_colours,
)
from app.modules.matchmaking.abandonment import WINDOW, wait_left
from app.modules.matchmaking.exceptions import RankedWaitError
from app.modules.matchmaking.groups import Candidate, form_groups
from app.modules.matchmaking.repository import QueueRepository
from app.modules.matchmaking.waiting import waiting_since
from app.modules.play.messages import QueueWaiting
from app.modules.rooms import RoomService
from app.modules.rooms.engine import first_state

# How long the queue keeps the place of a person without a connection.
ABSENCE = timedelta(seconds=60)
# Each process says every second who is connected to it. Older than this, it has died.
PRESENCE_LASTS = timedelta(seconds=5)

# Every ranked game is played with the same rules. There are no bots at the start.
_SETTINGS = {"board": "variable", "turn_seconds": 90, "bots": None}


class _NotAllHereError(Exception):
    """Somebody left the queue, lost the connection or got another game meanwhile."""


class MatchmakingService:
    def __init__(
        self, repo: QueueRepository, games: GameService, rooms: RoomService
    ) -> None:
        self.repo = repo
        self.games = games
        self.rooms = rooms

    async def join(self, user_id: uuid.UUID) -> QueueWaiting:
        """Wait for a game. Doing it again changes nothing.

        Raises ``RankedWaitError`` for who abandoned ranked games lately.
        """
        joined_at = await self.repo.joined_at(user_id)
        if joined_at is None:
            async with self.rooms.out_of_every_room(user_id):
                # In the block: a refusal leaves them in the room where they were.
                await self._check_abandoned(user_id)
                joined_at = await self.repo.add(user_id)
        return waiting_since(joined_at)

    async def _check_abandoned(self, user_id: uuid.UUID) -> None:
        now = datetime.now(UTC)
        left = wait_left(
            *await self.repo.abandoned_since(user_id, now - WINDOW), now=now
        )
        if left:
            raise RankedWaitError(left)

    async def leave(self, user_id: uuid.UUID) -> None:
        """Stop waiting. It is too late if a game just started, and the socket says so."""
        await self.repo.leave_queue(user_id)
        await self.repo.commit()

    async def everybody(self) -> dict[uuid.UUID, datetime]:
        return await self.repo.everybody()

    async def ranked_games(
        self, user_ids: Collection[uuid.UUID]
    ) -> dict[uuid.UUID, uuid.UUID]:
        return await self.repo.ranked_games(user_ids)

    async def new_ranked_games(self, since: datetime) -> dict[uuid.UUID, uuid.UUID]:
        return await self.repo.new_ranked_games(since)

    async def note_presence(
        self, here: Collection[uuid.UUID], gone: Collection[uuid.UUID]
    ) -> None:
        """Store who is connected to this process, and forget who is away for long."""
        now = datetime.now(UTC)
        await self.repo.note_presence(gone, now, connected=False)
        await self.repo.note_presence(here, now, connected=True)
        await self.repo.remove_absent(now - ABSENCE)
        await self.repo.commit()

    async def form_games(self) -> bool:
        """Start every game that the queue can fill now. Tell whether there was one."""
        now = datetime.now(UTC)
        candidates = await self.repo.candidates(now, now - PRESENCE_LASTS)
        blocked = await self.repo.blocked_pairs([c.user_id for c in candidates])
        await self.repo.commit()
        started = False
        for group in form_groups(candidates, blocked):
            try:
                started = await self._start(group) or started
            except (_NotAllHereError, GameBusyError):
                pass  # The next round looks again.
        return started

    async def _start(self, group: list[Candidate]) -> bool:
        user_ids = [person.user_id for person in group]
        # The seats and colours say nothing about the rating or the wait.
        secrets.SystemRandom().shuffle(user_ids)
        colours = allowed_colours("variable", len(user_ids))
        secrets.SystemRandom().shuffle(colours)

        try:
            await self.games.lock_users(user_ids)
            async with self.games.locked_all([], LockedGame):
                seen_since = datetime.now(UTC) - PRESENCE_LASTS
                busy = [
                    user_id
                    for user_id in user_ids
                    # Who left the queue may be busy: another process was faster.
                    if await self.repo.joined_at(user_id)
                    and await self._is_busy(user_id)
                ]
                if busy:
                    # Joining either place leaves the other, so this is a bug. But
                    # nobody plays twice, and the queue goes on without them.
                    logger.bind(user_ids=[*map(str, busy)]).error("queued_and_busy")
                    for user_id in busy:
                        await self.repo.leave_queue(user_id)
                    return False
                present = await self.repo.take_present(user_ids, seen_since)
                if len(present) < len(user_ids):
                    raise _NotAllHereError()
                game = await self.repo.create_ranked_game(user_ids, _SETTINGS)
                first = first_state(
                    Config(mode=game.board, colours=colours[: len(user_ids)]),
                    None,  # Ranked games are the base game (O-EXP-7).
                )
                # The server then expects them, and starts the clocks (WS-CLOCK-4).
                await LockedGame(self.repo, game).start(
                    rules_version=first.game.rules_version,
                    config=first.game.config,
                    entropy=first.game.entropy,
                    position=Position(first.game.state, first.awaited_seats),
                )
        except BaseException:
            await self.repo.rollback()
            raise
        logger.bind(
            game_id=str(game.id),
            ratings=sorted(person.rating for person in group),
            longest_wait_s=round(max(person.waited for person in group), 1),
        ).info("ranked_game_started")
        return True

    async def _is_busy(self, user_id: uuid.UUID) -> bool:
        return await self.repo.is_playing(user_id) or bool(
            await self.repo.lobby_ids(user_id)
        )
