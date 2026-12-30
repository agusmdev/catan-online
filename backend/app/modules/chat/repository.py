"""Chat repository - database access layer. The service commits.

It locks no game, so a message never waits for a move, nor a move for a message.
"""

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import Select, exists, func, select
from sqlalchemy.orm import joinedload

from app.modules.chat.models import ChatMessage
from app.modules.games.models import BotReason, GameSeat
from app.modules.moderation.models import Block
from app.modules.play.quick_games import CHANNEL
from app.repositories.sql_repository import SQLAlchemyRepository
from app.user.models import User

# Who left for good is like anyone without a seat (WS-WATCH-2).
_STAYED = GameSeat.bot_reason.is_distinct_from(BotReason.LEFT)


class ChatRepository(SQLAlchemyRepository[ChatMessage]):
    model = ChatMessage

    @SQLAlchemyRepository.translate_commit_errors
    async def commit(self) -> None:
        await self._session.commit()

    async def add(self, message: ChatMessage) -> None:
        self._session.add(message)
        await self._session.flush()

    async def notify(self, note: str) -> None:
        """Send it to every server process when the transaction commits."""
        await self._session.execute(select(func.pg_notify(CHANNEL, note)))

    async def person_at(self, game_id: uuid.UUID, user_id: uuid.UUID) -> User | None:
        """The user, if they have a seat in this waiting room or game, also after its
        end. A room that closed has no seats."""
        return await self._session.scalar(
            select(User)
            .join(GameSeat, GameSeat.user_id == User.id)
            .where(GameSeat.game_id == game_id, User.id == user_id, _STAYED)
        )

    async def readers_of(
        self, game_id: uuid.UUID, author_id: uuid.UUID
    ) -> Sequence[uuid.UUID]:
        """The people at the table who may see what the author writes."""
        blocks_author = exists().where(
            Block.blocker_id == User.id, Block.blocked_id == author_id
        )
        readers = await self._session.scalars(
            select(User.id)
            .join(GameSeat, GameSeat.user_id == User.id)
            .where(GameSeat.game_id == game_id, _STAYED, ~blocks_author)
        )
        return readers.all()

    @staticmethod
    def shown_to(
        reader_id: uuid.UUID, game_id: uuid.UUID
    ) -> Select[tuple[ChatMessage]]:
        """What the reader may see of the chat, newest first."""
        is_blocked = exists().where(
            Block.blocker_id == reader_id, Block.blocked_id == ChatMessage.user_id
        )
        return (
            select(ChatMessage)
            .where(ChatMessage.game_id == game_id, ~is_blocked)
            .options(joinedload(ChatMessage.player))
            .order_by(ChatMessage.created_at.desc(), ChatMessage.id.desc())
        )

    async def count_since(self, user_id: uuid.UUID, since: datetime) -> int:
        count = await self._session.scalar(
            select(func.count())
            .select_from(ChatMessage)
            .where(ChatMessage.user_id == user_id, ChatMessage.created_at > since)
        )
        return count or 0
