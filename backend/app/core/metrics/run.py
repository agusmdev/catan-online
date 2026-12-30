"""Start and stop the metrics of this process."""

import asyncio
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager

from app.core.metrics.server import serve
from app.core.metrics.watch import watch


@asynccontextmanager
async def running_metrics(count_sockets: Callable[[], int]) -> AsyncGenerator[None]:
    tasks = [asyncio.create_task(watch(count_sockets)), asyncio.create_task(serve())]
    try:
        yield
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
