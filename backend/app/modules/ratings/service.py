"""Rating service - business logic layer. Everybody may see the rating of a player."""

import uuid

from fastapi_filter.base.filter import BaseFilterModel
from fastapi_pagination import Page, Params
from sqlalchemy import select

from app.modules.games.models import RatingChange
from app.modules.ratings.repository import RankedPlayer, RatingRepository
from app.modules.ratings.schemas import (
    LeaderboardEntryResponse,
    LeaderboardPlaceResponse,
    RatingResponse,
)
from app.repositories.base_repository import QueryOptions
from app.repositories.exceptions import NotFoundError
from app.services.base_crud_service import BaseService

# Ranked games before a player is on the leaderboard. Everybody starts at 1000, so with
# fewer, one lucky win would stand above people who have held 1010 for a year. More would
# keep the list of a young community empty.
LEADERBOARD_MIN_GAMES = 5


class RatingService(BaseService[RatingChange]):
    repo: RatingRepository

    def __init__(self, repo: RatingRepository) -> None:
        self.repo = repo

    async def get_rating(self, user_id: uuid.UUID) -> RatingResponse:
        await self._check_user(user_id)
        rating = await self.repo.get_rating(user_id)
        return RatingResponse(
            user_id=user_id,
            rating=rating.rating if rating else None,
            games_played=rating.games_played if rating else 0,
        )

    async def get_leaderboard(self, pagination_params: Params) -> Page[RankedPlayer]:
        return await self.repo.get_leaderboard(pagination_params, LEADERBOARD_MIN_GAMES)

    async def get_place(self, user_id: uuid.UUID) -> LeaderboardPlaceResponse:
        rating = await self.get_rating(user_id)
        ranked = await self.repo.get_ranked_player(user_id, LEADERBOARD_MIN_GAMES)
        return LeaderboardPlaceResponse(
            entry=LeaderboardEntryResponse.model_validate(ranked) if ranked else None,
            games_played=rating.games_played,
            games_needed=max(0, LEADERBOARD_MIN_GAMES - rating.games_played),
        )

    async def get_all_paginated(  # type: ignore[override]  # adds required user_id to scope the list
        self,
        pagination_params: Params,
        entity_filter: BaseFilterModel | None = None,
        *,
        user_id: uuid.UUID,
    ) -> Page[RatingChange]:
        await self._check_user(user_id)
        base_query = select(RatingChange).where(RatingChange.user_id == user_id)
        return await self.repo.get_all_paginated(
            pagination_params, entity_filter, QueryOptions(base_query=base_query)
        )

    async def _check_user(self, user_id: uuid.UUID) -> None:
        if not await self.repo.user_exists(user_id):
            raise NotFoundError(detail=f"User {user_id} not found")
