"""Whether this process has more to do than it can.

Then it takes nothing new, so that the games that run go on: ``BusyMiddleware`` refuses
what can wait, and the matchmaker starts no games. Without this a crowd stops everybody:
slow answers make browsers connect again, and who comes back costs more than who plays.

Two things tell it. The event loop comes late to everything (the processor is full), or
operations of the games wait for a database connection (Postgres is). Each process judges
only itself.
"""

import asyncio
import time
from collections import deque

from loguru import logger

from app.core.config import settings
from app.core.metrics import meters, pool

_LOOK_EVERY_S = 0.25
# So many looks together decide: one long pause is not yet a crowd.
_LOOKS = 20
# It is over when the event loop is this much less late, so that it does not flicker.
_CALM = 0.4


class _Busy:
    def __init__(self) -> None:
        self.is_busy = False
        self._late: deque[float] = deque(maxlen=_LOOKS)
        self._crowded: deque[bool] = deque(maxlen=_LOOKS)

    async def watch(self) -> None:
        """Do it for ever."""
        while True:
            planned = time.monotonic() + _LOOK_EVERY_S
            await asyncio.sleep(_LOOK_EVERY_S)
            self._look(max(0.0, time.monotonic() - planned))

    def _look(self, late: float) -> None:
        self._late.append(late)
        self._crowded.append(pool.waiting["play"] >= settings.DB_PLAY_POOL_SIZE)
        mean = sum(self._late) / _LOOKS
        meters.loop_late.set(mean)
        limit = settings.BUSY_LAG_MS / 1000
        crowded = sum(self._crowded) / _LOOKS
        if not self.is_busy and (mean > limit or crowded > 0.5):
            self._change(True, mean, crowded)
        elif self.is_busy and mean <= limit * _CALM and crowded < 0.1:
            self._change(False, mean, crowded)

    def _change(self, is_busy: bool, late: float, crowded: float) -> None:
        self.is_busy = is_busy
        meters.busy.set(is_busy)
        name = "server_busy" if is_busy else "server_busy_ended"
        logger.bind(
            alert=name, late_ms=round(late * 1000), crowded=round(crowded, 2)
        ).log("ERROR" if is_busy else "INFO", name)


busy = _Busy()
