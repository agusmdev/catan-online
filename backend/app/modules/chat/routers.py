"""Chat router: what people write to each other in a room and in its game."""

import uuid

from fastapi import APIRouter, Body, Depends, status
from fastapi_pagination import Page, Params

from app.core.logging import log_action, log_entity
from app.modules.chat.dependencies import get_chat_service
from app.modules.chat.schemas import ChatMessageCreate
from app.modules.chat.service import ChatService, as_shown
from app.modules.play.messages import ChatMessage
from app.user.auth import require_current_user_id

chat_router = APIRouter(
    prefix="/games/{game_id}/chat",
    tags=["chat"],
    dependencies=[Depends(require_current_user_id)],
)


@chat_router.get("", status_code=status.HTTP_200_OK)
async def list_chat_messages(
    game_id: uuid.UUID,
    pagination: Params = Depends(),
    user_id: uuid.UUID = Depends(require_current_user_id),
    chat_service: ChatService = Depends(get_chat_service),
) -> Page[ChatMessage]:
    """Return what the players wrote, newest first."""
    log_action("list")
    log_entity("game", game_id)
    result = await chat_service.get_messages(game_id, user_id, pagination)
    return Page[ChatMessage](
        items=[as_shown(item) for item in result.items],
        total=result.total,
        page=result.page,
        size=result.size,
        pages=result.pages,
    )


@chat_router.post("", status_code=status.HTTP_201_CREATED)
async def write_chat_message(
    game_id: uuid.UUID,
    message: ChatMessageCreate = Body(...),
    user_id: uuid.UUID = Depends(require_current_user_id),
    chat_service: ChatService = Depends(get_chat_service),
) -> ChatMessage:
    """Write to the table. The others get it over the socket (WS-TALK-2)."""
    log_action("create")
    log_entity("game", game_id)
    return await chat_service.write(game_id, user_id, message.text)
