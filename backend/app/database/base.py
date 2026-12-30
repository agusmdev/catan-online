import re

from sqlalchemy import Engine, ExceptionContext, MetaData, event
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings
from app.core.metrics.pool import counted_pool

meta = MetaData(
    naming_convention={
        "ix": "%(column_0_label)s_idx",
        "uq": "%(table_name)s_%(column_0_name)s_key",
        "ck": "%(table_name)s_%(constraint_name)s_check",
        "fk": "%(table_name)s_%(column_0_name)s_%(referred_table_name)s_fkey",
        "pk": "%(table_name)s_pkey",
    }
)


class Base(DeclarativeBase):
    metadata = meta

    @classmethod
    def _display_name(cls) -> str:
        return cls.__tablename__.capitalize()


def _require_postgres_url(db_url: str) -> str:
    """Return the scheme-less rest of a Postgres URL; reject any other database.

    The template is Postgres-only (asyncpg for the app, psycopg for Alembic).
    """
    for scheme in ("postgres://", "postgresql://"):
        if db_url.startswith(scheme):
            return db_url.removeprefix(scheme)
    raise ValueError(
        "DB_URL must be a Postgres URL (postgresql://user:password@host:port/db)"
    )


def _convert_url_to_async(db_url: str) -> str:
    """Convert a plain Postgres URL to the asyncpg driver (postgresql+asyncpg://)."""
    if db_url.startswith("postgresql+asyncpg://"):
        return db_url
    return f"postgresql+asyncpg://{_require_postgres_url(db_url)}"


def _convert_url_to_sync(db_url: str) -> str:
    """Convert a plain Postgres URL to the psycopg driver (postgresql+psycopg://)."""
    if db_url.startswith("postgresql+psycopg://"):
        return db_url
    return f"postgresql+psycopg://{_require_postgres_url(db_url)}"


_DETAIL = re.compile(r"\n(?:DETAIL|CONTEXT):.*", re.DOTALL)


def remove_error_detail(error: BaseException | None) -> None:
    """Take the DETAIL out of a database error and the errors that caused it.

    Postgres quotes the row there ("Failing row contains (...)"): game states,
    invite codes, emails. The message still names the table and the constraint.
    """
    seen: set[int] = set()
    pending = [error]
    while pending:
        error = pending.pop()
        if error is None or id(error) in seen:
            continue
        seen.add(id(error))
        if error.args and isinstance(text := error.args[0], str):
            error.args = (_DETAIL.sub("", text), *error.args[1:])
        if getattr(error, "detail", None) and hasattr(error, "sqlstate"):
            error.detail = None  # type: ignore[attr-defined]  # asyncpg prints it
        pending += [error.__cause__, error.__context__, getattr(error, "orig", None)]


@event.listens_for(Engine, "handle_error")
def _remove_detail(context: ExceptionContext) -> None:
    remove_error_detail(context.original_exception)
    remove_error_detail(context.sqlalchemy_exception)


def create_async_sqlalchemy_engine(
    *, db_url: str, pool_size: int, name: str
) -> AsyncEngine:
    """Create async SQLAlchemy engine (for application use).

    ``name`` is the label of its pool in the metrics.

    ``hide_parameters``: SQLAlchemy puts the bound values of a failed statement
    in the exception message (``[parameters: ...]``), and error logs include
    that message. The values are password hashes, tokens and user data.
    ``remove_error_detail`` does the same for the values that Postgres adds.
    """
    async_url = _convert_url_to_async(db_url)
    return create_async_engine(
        async_url,
        pool_pre_ping=settings.DB_POOL_PRE_PING,
        echo=settings.DEBUG_MODE,
        poolclass=counted_pool(name),
        pool_size=pool_size,
        # No connections beyond the pool: Postgres refuses them when many players come
        # back at once. They wait for their turn instead, and hold nothing meanwhile.
        max_overflow=0,
        pool_timeout=settings.DB_POOL_TIMEOUT_SECONDS,
        hide_parameters=True,
        connect_args={
            "server_settings": {
                "lock_timeout": str(settings.DB_LOCK_TIMEOUT_MS),
                "idle_in_transaction_session_timeout": str(
                    settings.DB_IDLE_IN_TRANSACTION_TIMEOUT_MS
                ),
                "transaction_timeout": str(settings.DB_TRANSACTION_TIMEOUT_MS),
            }
        },
    )
