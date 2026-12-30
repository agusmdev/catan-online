import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete, literal_column, select, text, update
from sqlalchemy import table as sql_table
from sqlalchemy.sql import quoted_name

from app.repositories.sql_repository import SQLAlchemyRepository
from app.user.auth.models import (
    EmailVerificationToken,
    OAuthAttempt,
    PasswordResetToken,
    Session,
)
from app.user.models import User

# Rows in these tables belong to the login, not to anything the user did.
_LOGIN_TABLES = [
    model.__tablename__
    for model in (Session, PasswordResetToken, EmailVerificationToken, OAuthAttempt)
]


class UserRepository(SQLAlchemyRepository[User]):
    model = User

    async def release(self) -> None:
        """Give the connection back to the pool, before slow work that needs none.

        It ends the transaction. Rows that were read stay as they are.
        """
        await self._session.commit()

    async def lock(self, user_id: uuid.UUID, **expected: Any) -> bool:
        """Keep this user as it is until the commit. False: it has other values by now.

        Whoever also changes tokens or sessions of the user takes this lock first, so
        no two requests wait for each other.
        """
        found = await self._session.scalar(
            select(User.id)
            .where(User.id == user_id, User.is_active)
            .filter_by(**expected)
            .with_for_update(key_share=True)
        )
        return found is not None

    async def set_password(self, user_id: uuid.UUID, hashed_password: str) -> None:
        """The caller commits."""
        await self._session.execute(
            update(User).where(User.id == user_id).values(password=hashed_password),
            execution_options={"synchronize_session": False},
        )

    @SQLAlchemyRepository.translate_commit_errors
    async def register_guest(
        self, user_id: uuid.UUID, values: dict[str, Any]
    ) -> User | None:
        """Give a guest an email and password. None if the user is not a guest.

        The check is part of the UPDATE, so of two requests at once only one wins.
        """
        result = await self._session.execute(
            update(User)
            .where(User.id == user_id, User.email.is_(None))
            .values(**values)
            .returning(User)
        )
        await self._session.commit()
        return result.scalar_one_or_none()

    async def delete_abandoned_guests(self, created_before: datetime) -> int:
        """Delete old guests with no live session and no data; return how many.

        "No data" means that no row outside the login tables refers to the
        guest. The foreign keys come from the database, so a new table (games,
        seats) protects its players without a change here.
        """
        references = await self._session.execute(
            text(
                "SELECT c.conrelid::regclass::text, quote_ident(a.attname) "
                "FROM pg_constraint c "
                "JOIN pg_class t ON t.oid = c.conrelid "
                "JOIN pg_attribute a "
                "ON a.attrelid = c.conrelid AND a.attnum = c.conkey[1] "
                "WHERE c.contype = 'f' AND c.confrelid = '\"user\"'::regclass "
                "AND t.relname <> ALL(:login_tables)"
            ),
            {"login_tables": _LOGIN_TABLES},
        )
        stmt = delete(User).where(
            User.email.is_(None),
            User.created_at < created_before,
            ~select(Session.id)
            .where(Session.user_id == User.id, Session.expires_at > datetime.now(UTC))
            .exists(),
        )
        for referring_table, column in references.all():
            # Both names are already quoted by Postgres. The alias keeps the
            # two sides apart when the user table refers to itself.
            source = sql_table(quoted_name(referring_table, quote=False)).alias(
                "referrer"
            )
            stmt = stmt.where(
                ~select(literal_column("1"))
                .select_from(source)
                .where(literal_column(f"referrer.{column}") == User.id)
                .exists()
            )
        result = await self._session.execute(
            stmt, execution_options={"synchronize_session": False}
        )
        await self._session.commit()
        return result.rowcount
