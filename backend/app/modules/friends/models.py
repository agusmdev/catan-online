"""Friendships, friend codes and invitations to a room."""

import enum
import secrets
import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.database.mixins import TimestampMixin

# 12 characters out of 21 make 7e15 codes: nobody finds a person by guessing.
FRIEND_CODE_LENGTH = 12
# No characters that look alike and no vowels, as in an invite code.
_ALPHABET = "CDFGHJKMNPQRTWXY34679"


def new_friend_code() -> str:
    return "".join(secrets.choice(_ALPHABET) for _ in range(FRIEND_CODE_LENGTH))


class FriendshipStatus(enum.StrEnum):
    ASKED = "asked"
    FRIENDS = "friends"
    # Declined, withdrawn, or no longer friends. The row stays for the waiting times.
    ENDED = "ended"


class InvitationStatus(enum.StrEnum):
    OPEN = "open"
    ACCEPTED = "accepted"
    DECLINED = "declined"


def _enum(values: type[enum.StrEnum], name: str) -> Enum:
    return Enum(values, name=name, values_callable=lambda e: [m.value for m in e])


class Friendship(TimestampMixin, Base):
    """What two people are to each other: one row for each pair, whoever asked.

    So two crossing requests meet in the same row.
    """

    __tablename__ = "friendships"
    __table_args__ = (
        CheckConstraint("low_id < high_id", name="pair"),
        CheckConstraint("asked_by_id IN (low_id, high_id)", name="asked_by"),
        CheckConstraint("refused_by_id IN (low_id, high_id)", name="refused_by"),
        CheckConstraint(
            "(status = 'friends') = (friends_since IS NOT NULL)", name="since"
        ),
        CheckConstraint(
            "(refused_by_id IS NULL) = (refused_at IS NULL)", name="refused"
        ),
        # The limits on requests.
        Index("friendships_asked_by_id_asked_at_idx", "asked_by_id", "asked_at"),
    )

    low_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"), primary_key=True
    )
    high_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    status: Mapped[FriendshipStatus] = mapped_column(
        _enum(FriendshipStatus, "friendship_status")
    )
    # Who sent the last request, and when.
    asked_by_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE")
    )
    asked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    friends_since: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Who declined the request or ended the friendship: the other one has to wait.
    refused_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE")
    )
    refused_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class FriendCode(TimestampMixin, Base):
    """The code that a person gives to those who may ask to be their friend."""

    __tablename__ = "friend_codes"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"), primary_key=True
    )
    code: Mapped[str] = mapped_column(String(FRIEND_CODE_LENGTH), unique=True)


class RoomInvitation(TimestampMixin, Base):
    """An invitation to a waiting room: one row for each room and person.

    ``status`` is only what the person answered. Whether it still works also depends
    on the room and the friendship: ``InvitationRepository`` asks for that each time,
    so nothing has to end an invitation when a room fills up, starts or closes.
    """

    __tablename__ = "room_invitations"
    __table_args__ = (
        UniqueConstraint(
            "room_id", "invited_id", name="room_invitations_room_id_invited_id_key"
        ),
        Index("room_invitations_inviter_id_sent_at_idx", "inviter_id", "sent_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    room_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("games.id", ondelete="CASCADE")
    )
    inviter_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE")
    )
    invited_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"), index=True
    )
    status: Mapped[InvitationStatus] = mapped_column(
        _enum(InvitationStatus, "invitation_status")
    )
    sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(tz=UTC)
    )
