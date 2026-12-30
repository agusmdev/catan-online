"""Chat service - business logic layer.

What moderates the chat: only the people at the table read it, offensive words are masked,
nobody writes too fast, who blocked a person does not see what they write, and a report
(``app.modules.moderation``) shows it to an operator. Never log the text.
"""

import re
import uuid
from datetime import UTC, datetime, timedelta

from fastapi_pagination import Page, Params

from app.core.logging import log_entity
from app.modules.chat.exceptions import ChatLimitReachedError
from app.modules.chat.models import CHAT_TEXT_MAX_LENGTH, ChatMessage
from app.modules.chat.repository import ChatRepository
from app.modules.games import GameService
from app.modules.moderation.name_filter import refusal_of
from app.modules.play import messages
from app.modules.play.chat import chat_note
from app.modules.play.clocks import to_ms
from app.repositories.base_repository import QueryOptions
from app.repositories.exceptions import NotFoundError
from app.user.models import User

# For each person, over all their games and all server processes.
MOST_MESSAGES = 5
IN_SECONDS = 10


class ChatService:
    def __init__(self, repo: ChatRepository, games: GameService) -> None:
        self.repo = repo
        self.games = games

    async def get_messages(
        self, game_id: uuid.UUID, user_id: uuid.UUID, pagination: Params
    ) -> Page[ChatMessage]:
        await self._person_or_404(game_id, user_id)
        shown = QueryOptions(base_query=self.repo.shown_to(user_id, game_id))
        return await self.repo.get_all_paginated(pagination, options=shown)

    async def write(
        self, game_id: uuid.UUID, user_id: uuid.UUID, text: str
    ) -> messages.ChatMessage:
        """Store a message, and tell who watches in the same transaction."""
        # One at a time for each person, so that a burst cannot pass the limit.
        await self.games.lock_users([user_id])
        author = await self._person_or_404(game_id, user_id)
        since = datetime.now(UTC) - timedelta(seconds=IN_SECONDS)
        if await self.repo.count_since(user_id, since) >= MOST_MESSAGES:
            raise ChatLimitReachedError()
        message = ChatMessage(game_id=game_id, player=author, text=_mask(text))
        await self.repo.add(message)
        shown = as_shown(message)
        readers = await self.repo.readers_of(game_id, user_id)
        await self.repo.notify(chat_note(game_id, readers, shown))
        await self.repo.commit()
        log_entity("chat_messages", message.id)
        return shown

    async def _person_or_404(self, game_id: uuid.UUID, user_id: uuid.UUID) -> User:
        person = await self.repo.person_at(game_id, user_id)
        if person is None:
            raise NotFoundError(detail=f"Game {game_id} not found")
        return person


def as_shown(message: ChatMessage) -> messages.ChatMessage:
    """The same over HTTP and over the socket."""
    player = message.player
    return {
        "id": str(message.id),
        "player": {
            "user_id": str(player.id),
            "display_name": player.display_name,
            "avatar": player.avatar.value,
            "is_guest": player.is_guest,
        },
        "text": message.text,
        "sent_at": to_ms(message.created_at),
    }


def _mask(text: str) -> str:
    """Word by word: across them the filter of names finds what nobody wrote."""
    masked = re.sub(
        r"\S+",
        lambda word: "***" if refusal_of(word[0]) == "offensive" else word[0],
        text,
    )
    # A word of two letters gets longer.
    return masked[:CHAT_TEXT_MAX_LENGTH]
