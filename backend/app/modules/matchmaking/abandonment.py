"""How long somebody who leaves ranked games has to wait before the next one.

A game counts when the person left it, or when a bot still had their seat at the end
(``GameSeat.abandoned_at``). Who lost the connection and took the seat again in time has
nothing to fear. As anybody can have one bad evening, the first one is free.
"""

from datetime import datetime, timedelta

# Only the games abandoned in these days count, so the wait shrinks by itself.
WINDOW = timedelta(days=7)
# After the first one, the second one, and so on. The last value stays.
WAITS = (
    timedelta(0),
    timedelta(minutes=5),
    timedelta(minutes=30),
    timedelta(hours=2),
    timedelta(hours=8),
    timedelta(hours=24),
)


def wait_left(times: int, last: datetime | None, now: datetime) -> timedelta:
    """Return the rest of the wait, which began when they abandoned the last game."""
    if not times or last is None:
        return timedelta(0)
    wait = WAITS[min(times, len(WAITS)) - 1]
    return max(timedelta(0), last + wait - now)
