import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, ClassVar, Generic, TypeVar

from sqlalchemy import ColumnElement, delete, func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail.models import OutgoingEmail
from app.repositories.sql_repository import SQLAlchemyRepository
from app.user.auth.models import (
    CountedAttempt,
    EmailVerificationToken,
    GuestCreation,
    OAuthAttempt,
    OAuthIdentity,
    PasswordResetToken,
    Session,
)
from app.user.auth.tokens import fingerprint
from app.user.models import User

T_Token = TypeVar("T_Token", PasswordResetToken, EmailVerificationToken)


class SessionRepository(SQLAlchemyRepository[Session]):
    model = Session

    async def delete_session(self, token: str) -> None:
        await self._session.execute(
            delete(Session).where(Session.id == fingerprint(token))
        )
        await self._session.commit()

    async def delete_all_for_user(
        self, user_id: uuid.UUID, except_token: str | None = None
    ) -> None:
        """Delete all sessions of a user, or all but one. The caller commits."""
        stmt = delete(Session).where(Session.user_id == user_id)
        if except_token is not None:
            stmt = stmt.where(Session.id != fingerprint(except_token))
        await self._session.execute(stmt)

    async def commit(self) -> None:
        await self._session.commit()


@dataclass(frozen=True)
class Limit:
    """At most so many attempts with this key within the window."""

    key: str
    most: int
    window: timedelta


class CountedAttemptRepository(SQLAlchemyRepository[CountedAttempt]):
    model = CountedAttempt

    async def count(self, *limits: Limit) -> bool:
        """Count one attempt towards all of these limits.

        False, and nothing is counted, if one of them is reached. The count is in the
        database, so every server process shares it. The locks make attempts with the
        same key take turns: a burst cannot pass the count together.
        """
        for key in sorted(limit.key for limit in limits):
            await self._session.execute(
                select(func.pg_advisory_xact_lock(func.hashtextextended(key, 0)))
            )
        now = datetime.now(UTC)
        counts = await self._session.execute(
            select(CountedAttempt.key, func.count())
            .where(
                CountedAttempt.key.in_([limit.key for limit in limits]),
                CountedAttempt.expires_at > now,
            )
            .group_by(CountedAttempt.key)
        )
        counted = dict(counts.tuples().all())
        allowed = all(counted.get(limit.key, 0) < limit.most for limit in limits)
        if allowed:
            await self._session.execute(
                insert(CountedAttempt),
                [
                    {"key": limit.key, "expires_at": now + limit.window}
                    for limit in limits
                ],
            )
        await self._session.commit()
        return allowed

    async def forget(self, key: str) -> None:
        """Start the count of a key again."""
        await self._session.execute(
            delete(CountedAttempt).where(CountedAttempt.key == key)
        )
        await self._session.commit()


class GuestCreationRepository(SQLAlchemyRepository[GuestCreation]):
    model = GuestCreation

    async def record(self, client_address: str, limit: int, window: timedelta) -> bool:
        """Count one guest creation. False if the address is at its limit.

        The count is in the database, so every server process shares it. The
        lock makes requests from one address take turns: a burst cannot pass
        the count together.
        """
        await self._session.execute(
            select(func.pg_advisory_xact_lock(func.hashtextextended(client_address, 0)))
        )
        now = datetime.now(UTC)
        await self._session.execute(
            # SKIP LOCKED: another address may be deleting the same old rows.
            delete(GuestCreation).where(
                GuestCreation.id.in_(
                    select(GuestCreation.id)
                    .where(GuestCreation.created_at <= now - window)
                    .with_for_update(skip_locked=True)
                )
            )
        )
        count = await self._session.scalar(
            select(func.count())
            .select_from(GuestCreation)
            .where(
                GuestCreation.client_address == client_address,
                GuestCreation.created_at > now - window,
            )
        )
        allowed = (count or 0) < limit
        if allowed:
            await self._session.execute(
                insert(GuestCreation).values(client_address=client_address)
            )
        await self._session.commit()
        return allowed


class _TokenRepository(SQLAlchemyRepository[T_Token], Generic[T_Token]):  # noqa: UP046
    """Time-limited, single-use tokens (password reset, email verification).

    The database has only their fingerprints. Whoever changes them here commits together
    with what they allow, and holds the user first (``UserRepository.lock``).
    """

    async def user_of(self, token: str) -> uuid.UUID | None:
        """Return whose token this is, if it works. It is not used up."""
        return await self._session.scalar(
            select(self.model.user_id).where(*self._works(token))
        )

    async def use(self, token: str) -> uuid.UUID | None:
        """Use a token up and return whose it was, or None if it does not work.

        One UPDATE, so of several requests at once only one gets it. The caller commits.
        """
        return await self._session.scalar(
            update(self.model)
            .where(*self._works(token))
            .values(used_at=datetime.now(UTC))
            .returning(self.model.user_id),
            execution_options={"synchronize_session": False},
        )

    def _works(self, token: str) -> tuple[ColumnElement[bool], ...]:
        return (
            self.model.id == fingerprint(token),
            self.model.expires_at > datetime.now(UTC),
            self.model.used_at.is_(None),
        )

    async def invalidate_user_tokens(self, user_id: uuid.UUID) -> None:
        """Invalidate all unused tokens for the given user. The caller commits."""
        await self._session.execute(
            update(self.model)
            .where(self.model.user_id == user_id, self.model.used_at.is_(None))
            .values(used_at=datetime.now(UTC)),
            execution_options={"synchronize_session": False},
        )


class PasswordResetTokenRepository(_TokenRepository[PasswordResetToken]):
    model = PasswordResetToken


class EmailVerificationTokenRepository(_TokenRepository[EmailVerificationToken]):
    model = EmailVerificationToken


class OAuthAttemptRepository(SQLAlchemyRepository[OAuthAttempt]):
    model = OAuthAttempt

    async def take(
        self, attempt_id: str, browser: str, provider: str
    ) -> OAuthAttempt | None:
        """Delete and return an attempt of this browser that has not expired.

        One statement, so of two requests at once only one gets it.
        """
        result = await self._session.execute(
            delete(OAuthAttempt)
            .where(
                OAuthAttempt.id == attempt_id,
                OAuthAttempt.browser == browser,
                OAuthAttempt.provider == provider,
                OAuthAttempt.expires_at > datetime.now(UTC),
            )
            .returning(OAuthAttempt),
            execution_options={"synchronize_session": False},
        )
        attempt = result.scalar_one_or_none()
        await self._session.commit()
        return attempt

    async def delete_expired(self) -> None:
        await self._session.execute(
            # SKIP LOCKED: another request may be deleting the same rows.
            delete(OAuthAttempt).where(
                OAuthAttempt.id.in_(
                    select(OAuthAttempt.id)
                    .where(OAuthAttempt.expires_at <= datetime.now(UTC))
                    .with_for_update(skip_locked=True)
                )
            )
        )
        await self._session.commit()


class OAuthIdentityRepository(SQLAlchemyRepository[OAuthIdentity]):
    model = OAuthIdentity

    async def find_user(self, provider: str, subject: str) -> User | None:
        """Return the user that this account at the provider opens."""
        return await self._session.scalar(
            select(User)
            .join(OAuthIdentity, OAuthIdentity.user_id == User.id)
            .where(OAuthIdentity.provider == provider, OAuthIdentity.subject == subject)
        )


class LoginSweepRepository:
    """Deletes rows of the login, and emails, that nobody can use any more."""

    KINDS: ClassVar = (
        Session,
        PasswordResetToken,
        EmailVerificationToken,
        OAuthAttempt,
        CountedAttempt,
        OutgoingEmail,
    )

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def delete_ended(self, kind: type[Any], most: int) -> int:
        """Delete some rows of this kind that expired or were used; return how many."""
        ended = kind.expires_at <= datetime.now(UTC)
        if hasattr(kind, "used_at"):
            ended |= kind.used_at.is_not(None)
        result = await self._session.execute(
            delete(kind).where(
                kind.id.in_(
                    # SKIP LOCKED: another process may be deleting the same rows.
                    select(kind.id)
                    .where(ended)
                    .limit(most)
                    .with_for_update(skip_locked=True)
                )
            ),
            execution_options={"synchronize_session": False},
        )
        await self._session.commit()
        return result.rowcount
