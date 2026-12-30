"""Delete old guests that never played. Safe to run at any time, for example daily.

Outside Docker, in backend/:  uv run python -m app.user.cleanup_guests
With Docker Compose:          docker compose exec backend python -m app.user.cleanup_guests

A guest is deleted when it is older than GUEST_RETENTION_DAYS, has no session
that still works, and no other table refers to it (see
UserRepository.delete_abandoned_guests).
"""

import asyncio

from loguru import logger

from app.core.logging import configure_logging
from app.dependencies import get_db_session, get_engine
from app.user.auth.repository import (
    EmailVerificationTokenRepository,
    PasswordResetTokenRepository,
)
from app.user.dependencies import get_user_service
from app.user.repository import UserRepository


async def main() -> None:
    try:
        async for session in get_db_session():
            service = get_user_service(
                repo=UserRepository(session),
                email_verification_repo=EmailVerificationTokenRepository(session),
                password_reset_repo=PasswordResetTokenRepository(session),
            )
            deleted = await service.delete_abandoned_guests()
            logger.bind(deleted=deleted).info(f"Deleted {deleted} abandoned guests")
    finally:
        await get_engine().dispose()


if __name__ == "__main__":
    configure_logging()
    asyncio.run(main())
