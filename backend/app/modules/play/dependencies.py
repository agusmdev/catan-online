"""How the socket gets its services.

A socket lives for hours, so FastAPI's ``Depends`` would keep a database session open
for all that time. Every operation opens its own with these functions instead.

Their connections are a share of their own (``DB_PLAY_POOL_SIZE``): however many HTTP
requests come at once, they cannot take the ones that moves need.
"""

import uuid
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from functools import lru_cache
from typing import Any

from sqlalchemy import event
from sqlalchemy.exc import InvalidatePoolError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.core.config import settings
from app.database.base import create_async_sqlalchemy_engine
from app.dependencies import get_engine
from app.modules.games import GameService
from app.modules.mail.repository import OutboxRepository
from app.modules.mail.service import Outbox
from app.modules.play.gallery_repository import GalleryRepository
from app.modules.play.outages import PlayedGameService
from app.modules.play.quick_games import Glance, QuickGameRepository
from app.modules.play.repository import PlayRepository
from app.modules.play.service import PlayService
from app.modules.rooms.dependencies import get_room_service
from app.modules.rooms.repository import RoomRepository
from app.modules.rooms.service import RoomService
from app.user.auth.dependencies import get_auth_service
from app.user.auth.repository import (
    CountedAttemptRepository,
    EmailVerificationTokenRepository,
    GuestCreationRepository,
    PasswordResetTokenRepository,
    SessionRepository,
)
from app.user.dependencies import get_user_service
from app.user.repository import UserRepository


@lru_cache
def play_engine() -> AsyncEngine:
    engine = create_async_sqlalchemy_engine(
        db_url=settings.DB_URL, pool_size=settings.DB_PLAY_POOL_SIZE, name="play"
    )
    event.listen(engine.sync_engine, "checkout", _refuse_closed)
    return engine


def _refuse_closed(connection: Any, _record: object, _proxy: object) -> None:
    """After Postgres restarted, open new connections instead of failing once for each
    old one. asyncpg already knows which are closed, so this asks nobody."""
    if connection.driver_connection.is_closed():
        raise InvalidatePoolError()


@asynccontextmanager
async def _db_session() -> AsyncGenerator[AsyncSession]:
    """Commits at the end, and undoes everything on an error."""
    async with AsyncSession(
        play_engine(), autoflush=False, expire_on_commit=False
    ) as session:
        yield session
        await session.commit()


@asynccontextmanager
async def game_service() -> AsyncGenerator[GameService]:
    # It takes a connection only in `locked`.
    yield PlayedGameService(QuickGameRepository(play_engine()))


async def glance(game_id: uuid.UUID, user_id: uuid.UUID) -> Glance:
    """What the user is to the game. It takes no lock."""
    return await QuickGameRepository(play_engine()).glance(game_id, user_id)


@asynccontextmanager
async def room_service() -> AsyncGenerator[RoomService]:
    async with _db_session() as session:
        yield get_room_service(repo=RoomRepository(session))


@asynccontextmanager
async def gallery_repository() -> AsyncGenerator[GalleryRepository]:
    """With a connection of the HTTP requests: spectators take none from the players."""
    async with AsyncSession(get_engine(), expire_on_commit=False) as session:
        yield GalleryRepository(session)


@asynccontextmanager
async def play_service() -> AsyncGenerator[PlayService]:
    async with _db_session() as session:
        verification = EmailVerificationTokenRepository(session)
        password_reset = PasswordResetTokenRepository(session)
        auth = get_auth_service(
            session_repo=SessionRepository(session),
            password_reset_repo=password_reset,
            email_verification_repo=verification,
            guest_creation_repo=GuestCreationRepository(session),
            attempt_repo=CountedAttemptRepository(session),
            user_service=get_user_service(
                repo=UserRepository(session),
                email_verification_repo=verification,
                password_reset_repo=password_reset,
            ),
            outbox=Outbox(OutboxRepository(session)),
        )
        yield PlayService(PlayRepository(session), auth)
