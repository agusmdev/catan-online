import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.database.mixins import TimestampMixin


class EmailKind(enum.StrEnum):
    CONFIRM_ADDRESS = "confirm_address"
    RESET_PASSWORD = "reset_password"
    ADDRESS_CHANGED = "address_changed"
    PASSWORD_CHANGED = "password_changed"


class EmailOutcome(enum.StrEnum):
    # The mail server may have it. It stays so if the server process ended, or the
    # connection broke, before the answer: then nobody knows, and it is not sent again.
    HANDED_OVER = "handed_over"
    SENT = "sent"
    # The mail server refused it for good, such as for an address that does not exist.
    REFUSED = "refused"
    # Nobody needs it any more: the address was confirmed or changed meanwhile.
    NOT_NEEDED = "not_needed"
    GIVEN_UP = "given_up"


class OutgoingEmail(TimestampMixin, Base):
    """An email to send, or one that was sent.

    It has no text and no link: a link in it would open the account to whoever reads
    the database. The sender writes the email, and makes the token, when it sends it.
    """

    __tablename__ = "outgoing_email"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"), index=True
    )
    # Values of EmailKind and EmailOutcome.
    kind: Mapped[str] = mapped_column()
    recipient: Mapped[str] = mapped_column(index=True)
    attempts: Mapped[int] = mapped_column(default=0)
    # NULL: it is over, and `outcome` says how.
    next_try_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), index=True
    )
    # Until then the process that took it has it for itself.
    taken_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), index=True
    )
    outcome: Mapped[str | None] = mapped_column()
    # When the row is deleted (user/auth/sweeper.py).
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
