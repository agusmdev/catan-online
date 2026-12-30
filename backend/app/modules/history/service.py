"""History service - business logic layer.

Who sees what is decided in one place, ``repository.visible_to``. A game that the
reader may not see gets the same answer as one that does not exist, and is not counted.
"""

import asyncio
import json
import uuid
from typing import Any, cast

from fastapi_filter.base.filter import BaseFilterModel
from fastapi_pagination import Page, Params

from app.modules.games.models import BotReason, Game, RatingChange
from app.modules.history.exceptions import GameNotFinishedError
from app.modules.history.replay import Replay, replays
from app.modules.history.repository import HistoryRepository
from app.modules.history.schemas import (
    FinishedGameResponse,
    StatisticsResponse,
)
from app.modules.history.statistics import Statistics
from app.repositories.base_repository import QueryOptions
from app.repositories.exceptions import NotFoundError
from app.services.base_crud_service import BaseService


class HistoryService(BaseService[Game]):
    repo: HistoryRepository

    def __init__(self, repo: HistoryRepository) -> None:
        self.repo = repo

    async def get_matches(
        self,
        pagination_params: Params,
        entity_filter: BaseFilterModel,
        *,
        user_id: uuid.UUID,
        reader_id: uuid.UUID,
    ) -> Page[tuple[Game, RatingChange | None]]:
        """Return the finished games of a person that the reader may see."""
        if not await self.repo.user_exists(user_id):
            raise NotFoundError(detail=f"User {user_id} not found")
        rows: Any = await self.repo.get_all_paginated(
            pagination_params,
            entity_filter,
            QueryOptions(base_query=self.repo.matches_of(user_id, reader_id)),
        )
        return cast("Page[tuple[Game, RatingChange | None]]", rows)

    async def get_statistics(
        self, game_id: uuid.UUID, reader_id: uuid.UUID
    ) -> StatisticsResponse:
        game = await self._get_finished(game_id, reader_id)
        shown = FinishedGameResponse.model_validate(game)
        await self.repo.end_transaction()
        async with replays.turn:
            statistics = await self._statistics(game_id)
        return StatisticsResponse(
            game=shown,
            duration_seconds=round(
                (shown.finished_at - shown.started_at).total_seconds()
            ),
            turns=statistics.turns,
            moves=statistics.moves,
            dice=statistics.dice,
            points_over_time=statistics.points_over_time,
            seats=statistics.seats,
        )

    async def get_replay(
        self, game_id: uuid.UUID, reader_id: uuid.UUID, *, from_seq: int, limit: int
    ) -> bytes:
        """Return a ``ReplayResponse`` in JSON: some steps, as this reader saw them."""
        seat = _seat_at_the_end(await self._get_finished(game_id, reader_id), reader_id)
        await self.repo.end_transaction()
        async with replays.turn:
            replay = await self._replay(game_id)
            steps = await asyncio.to_thread(
                lambda: b",".join(replay.steps(from_seq, limit, seat))
            )
        about = json.dumps(
            {
                "game_id": str(game_id),
                "rules_version": replay.rules_version,
                "seat": seat,
                "last_seq": replay.last_seq,
            },
            separators=(",", ":"),
        )
        return b'%b,"steps":[%b]}' % (about[:-1].encode(), steps)

    async def _get_finished(self, game_id: uuid.UUID, reader_id: uuid.UUID) -> Game:
        game = await self.repo.get_visible(game_id, reader_id)
        if game is None:
            # Only who sits in it may know that there is a game that still runs.
            if await self.repo.has_seat(game_id, reader_id):
                raise GameNotFinishedError()
            raise NotFoundError(detail=f"Game {game_id} not found")
        self._log_entity(game_id)
        return game

    async def _statistics(self, game_id: uuid.UUID) -> Statistics:
        """Call it with ``replays.turn``."""
        if (statistics := await replays.find_statistics(game_id)) is not None:
            return statistics
        stored = await self.repo.get_stored(game_id)
        await self.repo.end_transaction()
        return await replays.count(game_id, stored)

    async def _replay(self, game_id: uuid.UUID) -> Replay:
        """Call it with ``replays.turn``."""
        if (replay := replays.find(game_id)) is not None:
            return replay
        stored = await self.repo.get_stored(game_id)
        await self.repo.end_transaction()
        return await replays.make(game_id, stored)


def _seat_at_the_end(game: Game, reader_id: uuid.UUID) -> int | None:
    """The seat whose cards the reader may see: their own. Who left the game for good
    saw the rest of it as a stranger (WS-WATCH-2), so they get no cards here either.
    """
    return next(
        (
            seat.seat
            for seat in game.seats
            if seat.user_id == reader_id and seat.bot_reason != BotReason.LEFT
        ),
        None,
    )
