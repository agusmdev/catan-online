"""Who waits for a ranked game."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class QueueEntry(Base):
    """A person in the queue. Whoever adds one or places its person in a game holds the
    user (``GameService.lock_users``), so nobody waits here and plays, or sits in a room.
    """

    __tablename__ = "queue_entries"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"), primary_key=True
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(tz=UTC)
    )
    # Whether some server process has a socket of this person, and when one last said
    # so. Every process says it in each round, so the word of one that died gets old.
    connected: Mapped[bool] = mapped_column(default=False)
    seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(tz=UTC)
    )
