"""Who blocked whom, and the reports about players."""

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.database.mixins import TimestampMixin
from app.user.profile import DISPLAY_NAME_MAX_LENGTH

REPORT_TEXT_MAX_LENGTH = 500


class ReportReason(enum.StrEnum):
    OFFENSIVE_NAME = "offensive_name"
    CHEATING = "cheating"
    TEAMING = "teaming"  # Two players who play as one.
    STALLING = "stalling"  # Lets the clock run on purpose.
    REACTIONS = "reactions"  # Bothers others with phrases and emotes.
    CHAT = "chat"  # What they wrote in the chat of the game.
    OTHER = "other"


class ReportOutcome(enum.StrEnum):
    UPHELD = "upheld"
    DISMISSED = "dismissed"


def _enum(values: type[enum.StrEnum], name: str) -> Enum:
    return Enum(values, name=name, values_callable=lambda e: [m.value for m in e])


class Block(TimestampMixin, Base):
    """One person does not want to hear from another. The other one is never told."""

    __tablename__ = "blocks"
    __table_args__ = (CheckConstraint("blocker_id <> blocked_id", name="two_people"),)

    blocker_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"), primary_key=True
    )
    blocked_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class PlayerReport(TimestampMixin, Base):
    """What one person says about another one in a game, for an operator to judge.

    It outlives both accounts: the seat still says who it was about in the replay.
    """

    __tablename__ = "player_reports"
    __table_args__ = (
        UniqueConstraint(
            "game_id",
            "reporter_id",
            "reported_id",
            name="player_reports_game_id_reporter_id_reported_id_key",
        ),
        CheckConstraint("reporter_id <> reported_id", name="two_people"),
        CheckConstraint("(outcome IS NULL) = (settled_at IS NULL)", name="settled"),
        # Nobody is punished for a report that is open or dismissed.
        CheckConstraint(
            "(renamed_at IS NULL AND deactivated_at IS NULL) "
            "OR outcome IS NOT DISTINCT FROM 'upheld'",
            name="sanctions",
        ),
        # The limit for each day.
        Index("player_reports_reporter_id_created_at_idx", "reporter_id", "created_at"),
        # What waits for an operator, oldest first.
        Index(
            "player_reports_open_idx",
            "created_at",
            postgresql_where=text("outcome IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # No cascade, as for the moves: the game is the evidence.
    game_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("games.id"))
    reporter_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("user.id", ondelete="SET NULL")
    )
    reported_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("user.id", ondelete="SET NULL"), index=True
    )
    reported_seat: Mapped[int] = mapped_column()
    # As it was then: the name may be the reason, and can change.
    reported_name: Mapped[str] = mapped_column(String(DISPLAY_NAME_MAX_LENGTH))
    reason: Mapped[ReportReason] = mapped_column(_enum(ReportReason, "report_reason"))
    text: Mapped[str | None] = mapped_column(String(REPORT_TEXT_MAX_LENGTH))

    # What the operator decided. NULL: nobody did yet.
    outcome: Mapped[ReportOutcome | None] = mapped_column(
        _enum(ReportOutcome, "report_outcome")
    )
    settled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    note: Mapped[str | None] = mapped_column(String(REPORT_TEXT_MAX_LENGTH))
    # What the operator did to the account because of it.
    renamed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deactivated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
