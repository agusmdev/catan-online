"""Matchmaking exceptions."""

from datetime import timedelta
from math import ceil

from app.exceptions import HTTPExceptionMixin


class RankedWaitError(HTTPExceptionMixin):
    """The person left ranked games again and again (``abandonment.py``)."""

    error_code = "ranked_wait"
    status_code = 429

    def __init__(self, left: timedelta) -> None:
        seconds = ceil(left.total_seconds())
        super().__init__(
            detail={
                "message": "You left several ranked games. Wait before the next one",
                "wait_seconds": seconds,
            },
            headers={"Retry-After": str(seconds)},
        )
