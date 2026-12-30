import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.user.models import User


class Session(TimestampMixin, Base):
    __tablename__ = "session"

    id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"), index=True
    )
    user: Mapped["User"] = relationship()
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class PasswordResetToken(TimestampMixin, Base):
    __tablename__ = "password_reset_token"

    id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"), index=True
    )
    user: Mapped["User"] = relationship()
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=None
    )


class EmailVerificationToken(TimestampMixin, Base):
    __tablename__ = "email_verification_token"

    id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"), index=True
    )
    user: Mapped["User"] = relationship()
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=None
    )


class GuestCreation(TimestampMixin, Base):
    """One guest created from a client address, kept only to limit the rate.

    It has no link to the user: the address is not part of the profile, and the
    row is deleted once it no longer counts.
    """

    __tablename__ = "guest_creation"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    client_address: Mapped[str] = mapped_column(index=True)


class CountedAttempt(TimestampMixin, Base):
    """Something that counts towards a limit, such as a login from an address.

    ``key`` says what is counted, with a fingerprint in place of an email. The row
    counts until ``expires_at``.
    """

    __tablename__ = "counted_attempt"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    key: Mapped[str] = mapped_column(index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class OAuthAttempt(TimestampMixin, Base):
    """A sign-in with a provider that a browser started and has not finished.

    It works once: whoever finishes it deletes it.
    """

    __tablename__ = "oauth_attempt"

    # SHA-256 of the state, and of the secret in the browser's cookie.
    id: Mapped[str] = mapped_column(primary_key=True)
    browser: Mapped[str] = mapped_column()
    provider: Mapped[str] = mapped_column()
    nonce: Mapped[str] = mapped_column()
    code_verifier: Mapped[str] = mapped_column()
    # The guest who started it, and whether they must not end in another account.
    guest_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"), index=True
    )
    keep_guest: Mapped[bool] = mapped_column()
    # The path of the app to open afterwards.
    redirect: Mapped[str | None] = mapped_column()
    # What the page that started it wants back.
    ticket: Mapped[str | None] = mapped_column()
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class OAuthIdentity(TimestampMixin, Base):
    """The account at a provider that opens a user."""

    __tablename__ = "oauth_identity"
    __table_args__ = (
        UniqueConstraint("provider", "subject"),
        UniqueConstraint("user_id", "provider"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    provider: Mapped[str] = mapped_column()
    # The provider's own id of the person (the claim `sub`).
    subject: Mapped[str] = mapped_column()
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE")
    )
    user: Mapped["User"] = relationship()
