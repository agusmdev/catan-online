"""Ratings router: the leaderboard, any player's rating, and what each game did to it."""

import uuid

from fastapi import APIRouter, Depends, status
from fastapi_filter import FilterDepends
from fastapi_pagination import Page, Params

from app.core.logging import log_action, log_entity
from app.modules.ratings.dependencies import get_rating_service
from app.modules.ratings.filters import RatingChangeFilter
from app.modules.ratings.schemas import (
    LeaderboardEntryResponse,
    LeaderboardPlaceResponse,
    RatingChangeResponse,
    RatingResponse,
)
from app.modules.ratings.service import RatingService
from app.user.auth import require_current_user_id

ratings_router = APIRouter(
    prefix="/ratings",
    tags=["ratings"],
    dependencies=[Depends(require_current_user_id)],
)


@ratings_router.get("", status_code=status.HTTP_200_OK)
async def list_leaderboard(
    pagination: Params = Depends(),
    rating_service: RatingService = Depends(get_rating_service),
) -> Page[LeaderboardEntryResponse]:
    """Return the players with enough ranked games, best rating first. It has no filter
    and no other order: a place means something only in the whole list."""
    log_action("list")
    result = await rating_service.get_leaderboard(pagination)
    return Page[LeaderboardEntryResponse](
        items=[LeaderboardEntryResponse.model_validate(line) for line in result.items],
        total=result.total,
        page=result.page,
        size=result.size,
        pages=result.pages,
    )


@ratings_router.get("/{user_id}", status_code=status.HTTP_200_OK)
async def get_rating(
    user_id: uuid.UUID,
    rating_service: RatingService = Depends(get_rating_service),
) -> RatingResponse:
    log_action("get")
    log_entity("user", user_id)
    return await rating_service.get_rating(user_id)


@ratings_router.get("/{user_id}/place", status_code=status.HTTP_200_OK)
async def get_leaderboard_place(
    user_id: uuid.UUID,
    rating_service: RatingService = Depends(get_rating_service),
) -> LeaderboardPlaceResponse:
    """Return a player's line of the leaderboard, whatever page it is on."""
    log_action("get")
    log_entity("user", user_id)
    return await rating_service.get_place(user_id)


@ratings_router.get("/{user_id}/changes", status_code=status.HTTP_200_OK)
async def list_rating_changes(
    user_id: uuid.UUID,
    pagination: Params = Depends(),
    change_filter: RatingChangeFilter = FilterDepends(RatingChangeFilter),
    rating_service: RatingService = Depends(get_rating_service),
) -> Page[RatingChangeResponse]:
    """Return the changes of a player's rating, newest first."""
    log_action("list")
    log_entity("user", user_id)
    result = await rating_service.get_all_paginated(
        pagination_params=pagination, entity_filter=change_filter, user_id=user_id
    )
    return Page[RatingChangeResponse](
        items=[
            RatingChangeResponse(
                game_id=change.game_id,
                before=change.rating_before,
                after=change.rating_after,
                created_at=change.created_at,
            )
            for change in result.items
        ],
        total=result.total,
        page=result.page,
        size=result.size,
        pages=result.pages,
    )
