"""Numbers for Prometheus, and alerts. How to use them: backend/AGENTS.md.

Only the hooks are here, so that any module can import them. ``main.py`` starts
``watch.py`` and ``server.py``.
"""

from app.core.metrics.meters import (
    engine_failed,
    expect_engine_faults,
    garbage_pause,
    login_failed,
    message_received,
    move_committed,
    move_delivered,
    move_delivered_elsewhere,
    move_refused,
    received_at,
    refused_when_busy,
)

__all__ = [
    "engine_failed",
    "expect_engine_faults",
    "garbage_pause",
    "login_failed",
    "message_received",
    "move_committed",
    "move_delivered",
    "move_delivered_elsewhere",
    "move_refused",
    "received_at",
    "refused_when_busy",
]
