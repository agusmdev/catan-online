"""What people write to each other in a waiting room and in its game."""

import uuid

from sqlalchemy import ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.mixins import TimestampMixin
from app.user.models import User

CHAT_TEXT_MAX_LENGTH = 200


class ChatMessage(TimestampMixin, Base):
    """One message. It goes with the account of who wrote it.

    ``game_id`` is no foreign key: checking one takes a lock on the ``games`` row, and
    people who talk would hold up the moves (as in ``GameSpectator``).
    """

    __tablename__ = "chat_messages"
    __table_args__ = (
        # The chat of a game, newest first.
        Index("chat_messages_game_id_created_at_idx", "game_id", "created_at", "id"),
        # The limit for each person.
        Index("chat_messages_user_id_created_at_idx", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    game_id: Mapped[uuid.UUID] = mapped_column()
    # The person and not the seat: in a waiting room people change places and go.
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE")
    )
    # Offensive words are already masked.
    text: Mapped[str] = mapped_column(String(CHAT_TEXT_MAX_LENGTH))

    player: Mapped[User] = relationship(lazy="raise")
