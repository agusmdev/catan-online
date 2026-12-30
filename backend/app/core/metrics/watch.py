"""Look at the server every few seconds: fill the gauges, and call a person if needed.

It runs with or without ``METRICS_PORT``, so the alerts reach the log in any case. The
other alerts are logged where they happen (backend/AGENTS.md, "Metrics and alerts").
"""

import asyncio
import math
import time
from collections.abc import Callable
from typing import Any

from loguru import logger
from sqlalchemy import text

from app.core.config import settings
from app.core.metrics import meters, pool
from app.dependencies import get_engine

# A deadline is handled within a second. After an outage the servers may first take
# PROCESS_ENDED_SECONDS to give the lost time back, which is why the alert waits longer.
_OVERDUE_S = 10
_ANSWER_S = 2.0
_REPEAT_S = 3600

# Two partial indexes answer it, however many games ended.
_NUMBERS = text(
    f"""
    SELECT (SELECT count(*) FROM games WHERE status = 'running') AS running,
           (SELECT count(*) FROM queue_entries) AS waiting,
           count(*) AS overdue,
           coalesce(extract(epoch FROM now() - min(deadline)), 0)::float8 AS most_overdue
    FROM games WHERE deadline < now() - interval '{_OVERDUE_S} seconds'
    """
)


class _Alarm:
    """One condition. It is an ERROR line when it begins and then once an hour, and an
    INFO line when it ends."""

    def __init__(self, name: str, rounds: int) -> None:
        self._name = name
        self._rounds = rounds  # In a row, before it counts.
        self._bad = 0
        self._logged_at: float | None = None

    def check(self, is_bad: bool, **fields: Any) -> None:
        if not is_bad:
            self._bad = 0
            if self._logged_at is not None:
                self._logged_at = None
                name = f"{self._name}_ended"
                logger.bind(alert=name).info(name)
            return
        self._bad += 1
        now = time.monotonic()
        if self._bad >= self._rounds and (
            self._logged_at is None or now - self._logged_at >= _REPEAT_S
        ):
            self._logged_at = now
            logger.bind(alert=self._name, **fields).error(self._name)


async def watch(count_sockets: Callable[[], int]) -> None:
    """Do it for ever."""
    meters.open_sockets.set_function(count_sockets)
    unreachable = _Alarm("database_not_answering", rounds=3)
    late = _Alarm("late_deadlines", rounds=3)
    exhausted = _Alarm("database_pool_exhausted", rounds=1)
    timeouts = pool.timeouts
    while True:
        overdue = await _read_numbers()
        if isinstance(overdue, int):
            unreachable.check(False)
            late.check(overdue > 0, games=overdue)
        else:
            unreachable.check(True, reason=overdue)
        before, timeouts = timeouts, pool.timeouts
        exhausted.check(timeouts > before, timeouts=timeouts - before)
        await asyncio.sleep(settings.METRICS_CHECK_SECONDS)


async def _read_numbers() -> int | str:
    """Fill the gauges that come from the database. Return how many games are overdue, or
    why it did not answer."""
    try:
        async with asyncio.timeout(_ANSWER_S), get_engine().connect() as connection:
            row = (await connection.execute(_NUMBERS)).one()
    except Exception as error:
        meters.database_answers.set(0)
        # Unknown, which is not the same as the last number.
        for gauge in meters.FROM_DATABASE:
            gauge.set(math.nan)
        return type(error).__name__
    meters.database_answers.set(1)
    meters.games_running.set(row.running)
    meters.games_overdue.set(row.overdue)
    meters.most_overdue.set(row.most_overdue)
    meters.queue_people.set(row.waiting)
    return row.overdue
