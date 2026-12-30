"""Moderation services - business logic layer.

What a block does, and what it does not:

- It ends the friendship, and the invitations with it. A friend request of the blocked
  person looks sent and stays without an answer, as one that nobody answers. So
  nothing tells them about the block.
- In the ranked queue the two get other company if there is any
  (``app.modules.matchmaking.groups``).
- In a private room, also that of a third person, it does nothing. To refuse one of the
  two would tell them about the block, and would let anybody keep others out of a room
  that is not theirs. Who enters with a code sees first who is inside
  (``POST /rooms/preview``), and the host can take people out.
"""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi_pagination import Page, Params

from app.core.logging import log_entity
from app.modules.friends.exceptions import PersonNotFoundError
from app.modules.friends.service import FriendService
from app.modules.games import GameService
from app.modules.moderation.exceptions import (
    AlreadyReportedError,
    BlockLimitReachedError,
    CannotBlockYourselfError,
    CannotReportYourselfError,
    ReportLimitReachedError,
)
from app.modules.moderation.models import Block, PlayerReport
from app.modules.moderation.repository import BlockRepository, ReportRepository
from app.modules.moderation.schemas import BlockResponse, ReportCreate
from app.repositories.base_repository import QueryOptions
from app.repositories.exceptions import NotFoundError
from app.user.models import User
from app.user.schemas import PublicProfileResponse

MAX_BLOCKS = 200
# A game has three others at most.
REPORTS_PER_DAY = 10


def _response(user: User, block: Block) -> BlockResponse:
    return BlockResponse(
        player=PublicProfileResponse.model_validate(user), blocked_at=block.created_at
    )


class BlockService:
    def __init__(
        self, repo: BlockRepository, friends: FriendService, games: GameService
    ) -> None:
        self.repo = repo
        self.friends = friends
        self.games = games

    async def list_blocked(
        self, user_id: uuid.UUID, pagination: Params
    ) -> Page[BlockResponse]:
        page: Page[Any] = await self.repo.get_all_paginated(
            pagination, options=QueryOptions(base_query=self.repo.blocked_by(user_id))
        )
        return Page(
            items=[_response(*row) for row in page.items],
            total=page.total,
            page=page.page,
            size=page.size,
            pages=page.pages,
        )

    async def block(self, user_id: uuid.UUID, person_id: uuid.UUID) -> BlockResponse:
        """Block a person. Again is the same as once."""
        if person_id == user_id:
            raise CannotBlockYourselfError()
        # The same lock as for a friend request, so that none slips through.
        await self.games.lock_users([user_id, person_id])
        log_entity("user", person_id)
        person = await self.repo.get_person(person_id)
        if person is None:
            raise PersonNotFoundError()
        block = await self.repo.find(user_id, person_id)
        if block is None:
            if await self.repo.count(user_id) >= MAX_BLOCKS:
                raise BlockLimitReachedError()
            block = await self.repo.add(user_id, person_id)
            await self.friends.part(user_id, person_id)
        await self.repo.commit()
        return _response(person, block)

    async def unblock(self, user_id: uuid.UUID, person_id: uuid.UUID) -> None:
        """A request that they sent meanwhile appears now. The friendship is over."""
        log_entity("user", person_id)
        await self.repo.remove(user_id, person_id)
        await self.repo.commit()


class ReportService:
    def __init__(self, repo: ReportRepository, games: GameService) -> None:
        self.repo = repo
        self.games = games

    async def report(self, user_id: uuid.UUID, report: ReportCreate) -> PlayerReport:
        """Store a report about somebody in a game that the user plays or played."""
        # One at a time for each person, so that a burst cannot pass the limits.
        await self.games.lock_users([user_id])
        game = await self.games.get_with_a_seat_of(report.game_id, user_id)
        if game.started_at is None:
            raise NotFoundError(detail=f"Game {game.id} not found")
        if report.user_id == user_id:
            raise CannotReportYourselfError()
        seat = next((s for s in game.seats if s.user_id == report.user_id), None)
        if seat is None or seat.player is None:
            raise PersonNotFoundError()
        if await self.repo.was_reported(game.id, user_id, report.user_id):
            raise AlreadyReportedError()
        today = datetime.now(UTC) - timedelta(days=1)
        if await self.repo.count_since(user_id, today) >= REPORTS_PER_DAY:
            raise ReportLimitReachedError()
        stored = PlayerReport(
            game_id=game.id,
            reporter_id=user_id,
            reported_id=report.user_id,
            reported_seat=seat.seat,
            reported_name=seat.player.display_name,
            reason=report.reason,
            text=report.text,
        )
        self.repo.add(stored)
        await self.repo.commit()
        log_entity("player_reports", stored.id)
        return stored
