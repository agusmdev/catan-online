"""Deletes ended sessions, used tokens and old attempts while the server runs.

Every server process does it. A step deletes few rows and skips those that another
process has, so nobody waits for it, however much there is to delete.
"""

import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from loguru import logger

from app.core.config import settings
from app.dependencies import get_db_session
from app.user.auth.repository import LoginSweepRepository

_ROWS_IN_A_STEP = 500
_PAUSE_S = 0.05


async def _sweep() -> None:
    for kind in LoginSweepRepository.KINDS:
        deleted = _ROWS_IN_A_STEP
        while deleted == _ROWS_IN_A_STEP:
            async for session in get_db_session():
                repo = LoginSweepRepository(session)
                deleted = await repo.delete_ended(kind, _ROWS_IN_A_STEP)
            await asyncio.sleep(_PAUSE_S)


async def _sweep_forever() -> None:
    while True:
        try:
            await _sweep()
        except Exception:
            # For example, the database is away. The next sweep tries again.
            logger.exception("The sweep of ended sessions failed")
        await asyncio.sleep(settings.LOGIN_SWEEP_SECONDS)


@asynccontextmanager
async def login_sweeper_lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    task = asyncio.create_task(_sweep_forever())
    yield
    task.cancel()
    with suppress(asyncio.CancelledError):
        await task
