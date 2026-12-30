"""Closes abandoned rooms while the server runs.

What to close is in the database, so a restart loses nothing: the first sweep runs
at the start. Several servers can sweep at once, because each room is locked and
looked at again before it changes.
"""

import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from loguru import logger

from app.dependencies import get_db_session
from app.modules.rooms.dependencies import get_room_service
from app.modules.rooms.repository import RoomRepository

SWEEP_INTERVAL_S = 60


async def _sweep_forever() -> None:
    while True:
        try:
            async for session in get_db_session():
                await get_room_service(repo=RoomRepository(session)).sweep()
        except Exception:
            # For example, the database is away. The next sweep tries again.
            logger.exception("The sweep of abandoned rooms failed")
        await asyncio.sleep(SWEEP_INTERVAL_S)


@asynccontextmanager
async def sweeper_lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    task = asyncio.create_task(_sweep_forever())
    yield
    task.cancel()
    with suppress(asyncio.CancelledError):
        await task
