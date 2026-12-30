"""The WebSocket at /ws (contracts/socket.md), and leaving a running game."""

import time
import uuid
from typing import TYPE_CHECKING

from fastapi import APIRouter, Depends, Request, Response, WebSocket, status
from loguru import logger

from app.core.client_address import get_client_address, network_of
from app.core.config import settings
from app.core.logging import log_action, log_entity
from app.modules.play.connection import Connection
from app.modules.play.handlers import greet, serve
from app.modules.play.limits import MessageLimit
from app.modules.play.schemas import LeaveGameResponse
from app.user.auth import require_current_user_id

if TYPE_CHECKING:
    from app.modules.play.live import Live

play_router = APIRouter(tags=["play"])


@play_router.websocket("/ws")
async def play(websocket: WebSocket) -> None:
    # Browsers do not apply CORS to WebSockets, so any page could open one.
    if websocket.headers.get("origin") != settings.FRONTEND_URL:
        await websocket.close()  # Before `accept`, this is a 403 (WS-AUTH-1).
        return
    live: Live = websocket.app.state.live
    address = network_of(get_client_address(websocket))
    if not live.addresses.enter(address):
        # Before `accept`, so it costs little. The browser tries again later.
        await websocket.send_denial_response(Response(status_code=429))
        return
    live.roll.changed()
    opened_at = time.monotonic()
    connection = Connection(websocket)
    limit = MessageLimit(settings.WS_MESSAGES_PER_SECOND, settings.WS_MESSAGE_BURST)
    client = None
    try:
        try:
            if await connection.accept():
                client = await greet(connection, live, limit)
        finally:
            live.addresses.pass_door(address)
            live.roll.changed()
        if client is not None:
            await serve(client, live, limit)
    except Exception:
        # Such as a database outage during `hello`. The browser reconnects.
        logger.exception("socket_failed")
    finally:
        try:
            await connection.finish()
        finally:
            live.addresses.leave(address)
            live.roll.changed()
        logger.bind(
            user_id=str(client.user_id) if client else None,
            reason=connection.close_reason,
            duration_s=round(time.monotonic() - opened_at, 1),
        ).info("socket_closed")


@play_router.post("/games/{game_id}/leave", status_code=status.HTTP_200_OK)
async def leave_running_game(
    game_id: uuid.UUID,
    request: Request,
    user_id: uuid.UUID = Depends(require_current_user_id),
) -> LeaveGameResponse:
    """Leave a running game for good: a bot plays on. In a ranked game it is a loss."""
    log_action("leave")
    log_entity("game", game_id)
    ranked = await request.app.state.live.tables.leave_game(game_id, user_id)
    return LeaveGameResponse(game_id=game_id, ranked=ranked, counts_as_loss=ranked)
