"""Games router: a user's own games."""

import uuid

from fastapi import APIRouter, Depends, status
from fastapi_filter import FilterDepends
from fastapi_pagination import Page, Params

from app.core.logging import log_action
from app.modules.games.dependencies import get_game_service
from app.modules.games.filters import GameFilter
from app.modules.games.schemas import GameResponse
from app.modules.games.service import GameService
from app.user.auth import require_current_user_id

games_router = APIRouter(
    prefix="/games",
    tags=["games"],
    dependencies=[Depends(require_current_user_id)],
)


@games_router.get("", status_code=status.HTTP_200_OK)
async def list_my_games(
    pagination: Params = Depends(),
    game_filter: GameFilter = FilterDepends(GameFilter),
    user_id: uuid.UUID = Depends(require_current_user_id),
    game_service: GameService = Depends(get_game_service),
) -> Page[GameResponse]:
    """Return the games where the user has a seat, newest first."""
    log_action("list")
    result = await game_service.get_all_paginated(
        pagination_params=pagination, entity_filter=game_filter, user_id=user_id
    )
    return Page[GameResponse](
        items=[GameResponse.model_validate(game) for game in result.items],
        total=result.total,
        page=result.page,
        size=result.size,
        pages=result.pages,
    )


@games_router.get("/{game_id}", status_code=status.HTTP_200_OK)
async def get_game(
    game_id: uuid.UUID,
    user_id: uuid.UUID = Depends(require_current_user_id),
    game_service: GameService = Depends(get_game_service),
) -> GameResponse:
    log_action("get")
    game = await game_service.get_by_id(game_id, user_id=user_id)
    return GameResponse.model_validate(game)
