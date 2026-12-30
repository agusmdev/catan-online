"""Module with the models for the DB connection for user"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, Index, String
from sqlalchemy.orm import Mapped, column_property, mapped_column

from app.database.base import Base
from app.database.mixins import TimestampMixin
from app.user.profile import DISPLAY_NAME_MAX_LENGTH, Avatar


class User(TimestampMixin, Base):
    __tablename__ = "user"
    # Same schema as the migrations: a UNIQUE constraint plus a plain index.
    # (`unique=True, index=True` would mean one unique index instead.)
    __table_args__ = (Index("user_email_idx", "email"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # NULL for a guest: an account is a guest until it has an email.
    email: Mapped[str | None] = mapped_column(unique=True)
    display_name: Mapped[str] = mapped_column(
        String(DISPLAY_NAME_MAX_LENGTH), index=True
    )
    avatar: Mapped[Avatar] = mapped_column(
        Enum(
            Avatar,
            name="avatar",
            values_callable=lambda avatars: [avatar.value for avatar in avatars],
        )
    )
    is_active: Mapped[bool] = mapped_column(default=True)

    password: Mapped[str | None] = mapped_column()
    # False for a guest, and for an account that only signs in with a provider.
    has_password: Mapped[bool] = column_property(password.is_not(None))
    email_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=None
    )

    @property
    def is_guest(self) -> bool:
        return self.email is None

    @property
    def is_email_verified(self) -> bool:
        return self.email_verified_at is not None
