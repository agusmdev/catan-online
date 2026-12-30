"""How a socket and an answer say that somebody waits (``QueueWaiting``)."""

from datetime import UTC, datetime, timedelta

from app.modules.play.messages import QueueWaiting


def waiting_since(joined_at: datetime) -> QueueWaiting:
    waited = datetime.now(UTC) - joined_at
    return {
        "type": "waiting",
        "waited_ms": max(0, waited // timedelta(milliseconds=1)),
    }
