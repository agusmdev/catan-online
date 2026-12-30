"""Matchmaking router. What happens in the queue comes over the socket (``queue``)."""

import asyncio
import uuid
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager, suppress

from fastapi import APIRouter, Depends, FastAPI, status

from app.core.logging import log_action
from app.modules.matchmaking.dependencies import (
    get_matchmaker,
    get_matchmaking_service,
    matchmaking_service,
)
from app.modules.matchmaking.matchmaker import Matchmaker
from app.modules.matchmaking.service import MatchmakingService
from app.modules.play.messages import QueueWaiting
from app.user.auth import require_registered_user


@asynccontextmanager
async def matchmaker_lifespan(app: FastAPI) -> AsyncGenerator[None]:
    # `live` is there: the lifespan of the app is around those of its routers.
    app.state.matchmaker = Matchmaker(app.state.live.clients, matchmaking_service)
    task = asyncio.create_task(app.state.matchmaker.run())
    yield
    task.cancel()
    with suppress(asyncio.CancelledError):
        await task


queue_router = APIRouter(
    prefix="/queue",
    tags=["matchmaking"],
    dependencies=[Depends(require_registered_user)],
    lifespan=matchmaker_lifespan,
)


@queue_router.post("", status_code=status.HTTP_200_OK)
async def join_queue(
    user_id: uuid.UUID = Depends(require_registered_user),
    service: MatchmakingService = Depends(get_matchmaking_service),
    matchmaker: Matchmaker = Depends(get_matchmaker),
) -> QueueWaiting:
    """Look for a ranked game. The user leaves the room where they waited before.

    Only who has an open socket gets a game. Guests get 403.
    """
    log_action("join")
    waiting = await service.join(user_id)
    matchmaker.wake()
    return waiting


@queue_router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def leave_queue(
    user_id: uuid.UUID = Depends(require_registered_user),
    service: MatchmakingService = Depends(get_matchmaking_service),
    matchmaker: Matchmaker = Depends(get_matchmaker),
) -> None:
    """Stop looking. If a game started a moment ago, the socket says ``matched``."""
    log_action("leave")
    await service.leave(user_id)
    matchmaker.wake()
