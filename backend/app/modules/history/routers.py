"""History router: the finished games of a person, and what happened in each."""

import uuid

from fastapi import APIRouter, Depends, Query, Response, status
from fastapi_filter import FilterDepends
from fastapi_pagination import Page, Params

from app.core.logging import log_action, log_entity
from app.middlewares import may_be_compressed
from app.modules.games.models import Game, RatingChange
from app.modules.history.dependencies import get_history_service
from app.modules.history.filters import MatchFilter
from app.modules.history.schemas import (
    FinishedGameResponse,
    MatchRatingChange,
    MatchResponse,
    ReplayResponse,
    StatisticsResponse,
)
from app.modules.history.service import HistoryService
from app.user.auth import require_current_user_id

# Finished games have names and results, and no secret of anybody.
history_router = APIRouter(
    tags=["history"],
    dependencies=[Depends(require_current_user_id), Depends(may_be_compressed)],
)


@history_router.get("/users/{user_id}/games", status_code=status.HTTP_200_OK)
async def list_matches(
    user_id: uuid.UUID,
    pagination: Params = Depends(),
    match_filter: MatchFilter = FilterDepends(MatchFilter),
    reader_id: uuid.UUID = Depends(require_current_user_id),
    history_service: HistoryService = Depends(get_history_service),
) -> Page[MatchResponse]:
    """Return the finished games of a person, newest first: all of them to themselves,
    and to others the ranked ones and those they played together."""
    log_action("list")
    log_entity("user", user_id)
    result = await history_service.get_matches(
        pagination, match_filter, user_id=user_id, reader_id=reader_id
    )
    return Page[MatchResponse](
        items=[_match(game, change, user_id) for game, change in result.items],
        total=result.total,
        page=result.page,
        size=result.size,
        pages=result.pages,
    )


@history_router.get("/games/{game_id}/statistics", status_code=status.HTTP_200_OK)
async def get_statistics(
    game_id: uuid.UUID,
    reader_id: uuid.UUID = Depends(require_current_user_id),
    history_service: HistoryService = Depends(get_history_service),
) -> StatisticsResponse:
    """Return the numbers of a finished game, the same for every reader."""
    log_action("get")
    return await history_service.get_statistics(game_id, reader_id)


@history_router.get(
    "/games/{game_id}/replay",
    status_code=status.HTTP_200_OK,
    response_model=ReplayResponse,
)
async def get_replay(
    game_id: uuid.UUID,
    from_seq: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    reader_id: uuid.UUID = Depends(require_current_user_id),
    history_service: HistoryService = Depends(get_history_service),
) -> Response:
    """Return steps of a finished game from ``from_seq`` on, as the reader saw them."""
    log_action("get")
    body = await history_service.get_replay(
        game_id, reader_id, from_seq=from_seq, limit=limit
    )
    return Response(body, media_type="application/json")


def _match(
    game: Game, change: RatingChange | None, user_id: uuid.UUID
) -> MatchResponse:
    return MatchResponse(
        game=FinishedGameResponse.model_validate(game),
        seat=next(seat.seat for seat in game.seats if seat.user_id == user_id),
        rating_change=MatchRatingChange(
            before=change.rating_before, after=change.rating_after
        )
        if change
        else None,
    )
