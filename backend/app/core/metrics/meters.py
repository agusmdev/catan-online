"""What is counted, and the one-line hooks that count it.

All hooks of one move together cost under 20 microseconds. They take no names, emails,
ids or cards, and every label has a small, fixed set of values.
"""

import math
import time
from collections.abc import Iterable
from contextvars import ContextVar
from typing import Any, get_args

from prometheus_client import (
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    ProcessCollector,
    disable_created_metrics,
)

disable_created_metrics()
registry = CollectorRegistry()
ProcessCollector(registry=registry)  # Memory, processor time, open files.

# The end of every HELP text says how to add up several server processes.
_OWN = " Of this server process: use sum()."
_ALL = " Of all server processes together: use max(), never sum()."
_SECONDS = (0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5)

# --- Moves --------------------------------------------------------------------

_committed = Histogram(
    "comarca_move_committed_seconds",
    "From receiving a person's move until it is stored." + _OWN,
    buckets=_SECONDS,
    registry=registry,
)
_delivered = Histogram(
    "comarca_move_delivered_seconds",
    "From receiving a person's move until the last viewer in this server process was "
    "sent it. `viewers`: whether this process also received the move." + _OWN,
    ["viewers"],
    buckets=_SECONDS,
    registry=registry,
)
_delivered_here = _delivered.labels("same_process")
_delivered_elsewhere = _delivered.labels("other_process")
_refused = Counter(
    "comarca_moves_refused",
    "Moves answered with a refusal, by who refused: the rules or the server." + _OWN,
    ["by", "code"],
    registry=registry,
)
# A counter that appears with its first event shows no increase: alerts need the zero.
_refused.labels("server", "server_error")

# By the clock of the machine, because other processes read it too.
_received_at: ContextVar[float | None] = ContextVar("move_received_at", default=None)


def message_received() -> None:
    """A message of a browser arrived: it may be a move."""
    _received_at.set(time.time())


def received_at() -> float | None:
    """When the move being played arrived. None: a bot or a timer plays it."""
    return _received_at.get()


def move_committed(news: Iterable[Any]) -> None:
    """The transaction that made these news is stored."""
    _observe_move(_committed, news)


def move_delivered(news: Iterable[Any]) -> None:
    """Every viewer in the process that received the move has the news."""
    _observe_move(_delivered_here, news)


def move_delivered_elsewhere(received: float | None) -> None:
    """Every viewer in this process has a move that another process received."""
    if received is not None:
        _delivered_elsewhere.observe(max(0, time.time() - received))


def _observe_move(histogram: Histogram, news: Iterable[Any]) -> None:
    received = _received_at.get()
    if received is not None and any(item.move is not None for item in news):
        histogram.observe(max(0, time.time() - received))


def move_refused(rejection: Any) -> None:
    by = rejection["type"]
    code = rejection["error"]["code"] if by == "rules" else rejection["reason"]
    _refused.labels(by, code).inc()


# --- The engine and logins ----------------------------------------------------

_engine_faults = Counter(
    "comarca_engine_faults",
    "Failed calls of the rules engine. `trap`: it stopped halfway." + _OWN,
    ["kind"],
    registry=registry,
)
_failed_logins = Counter(
    "comarca_failed_logins",
    "Logins with a wrong email or password." + _OWN,
    registry=registry,
)


def expect_engine_faults(kinds: Any) -> None:
    """Show every kind of this ``Literal`` from the start, with zero."""
    for kind in get_args(kinds):
        _engine_faults.labels(kind)


def engine_failed(kind: str) -> None:
    _engine_faults.labels(kind).inc()


def login_failed() -> None:
    _failed_logins.inc()


# --- Garbage (app/core/garbage.py) --------------------------------------------

_garbage = Histogram(
    "comarca_garbage_pause_seconds",
    "How long the process stood still to look for garbage. `generation`: 0 is among new "
    "objects, 2 among all." + _OWN,
    ["generation"],
    buckets=_SECONDS,
    registry=registry,
)
_garbage_by_generation = [_garbage.labels(str(number)) for number in range(3)]
_garbage_since = 0.0


def garbage_pause(phase: str, info: dict[str, int]) -> None:
    """For ``gc.callbacks``."""
    global _garbage_since
    if phase == "start":
        _garbage_since = time.perf_counter()
    else:
        took = time.perf_counter() - _garbage_since
        _garbage_by_generation[info["generation"]].observe(took)


# --- Too much to do (app/core/busy.py) -----------------------------------------

loop_late = Gauge(
    "comarca_event_loop_late_seconds",
    "How late the process comes to what it planned, on average over 5 s. Of this server "
    "process: use max().",
    registry=registry,
)
busy = Gauge(
    "comarca_busy",
    "1 while the process refuses what is new. Of this server process: use max().",
    registry=registry,
)
_refused_when_busy = Counter(
    "comarca_refused_when_busy",
    "Requests refused because the process was too busy." + _OWN,
    registry=registry,
)


def refused_when_busy() -> None:
    _refused_when_busy.inc()


# --- Set by watch.py ----------------------------------------------------------

open_sockets = Gauge(
    "comarca_open_sockets", "Signed-in sockets." + _OWN, registry=registry
)
database_answers = Gauge(
    "comarca_database_answers",
    "1 if the database answered the last check, else 0. Of this server process: use "
    "min().",
    registry=registry,
)
games_running = Gauge(
    "comarca_games_running", "Running games." + _ALL, registry=registry
)
games_overdue = Gauge(
    "comarca_games_overdue",
    "Games whose deadline passed long ago, and nothing happened." + _ALL,
    registry=registry,
)
most_overdue = Gauge(
    "comarca_games_most_overdue_seconds",
    "How long ago the oldest of these deadlines passed." + _ALL,
    registry=registry,
)
queue_people = Gauge(
    "comarca_queue_people", "People in the ranked queue." + _ALL, registry=registry
)
# What only the database knows. A gauge begins with 0, and a server that has not looked yet
# would say that the database is down and nobody plays.
FROM_DATABASE = (games_running, games_overdue, most_overdue, queue_people)
for _gauge in (database_answers, *FROM_DATABASE):
    _gauge.set(math.nan)

# --- Database pools (pool.py) -------------------------------------------------

pool_size = Gauge(
    "comarca_database_pool_size",
    "Connections that a pool may open." + _OWN,
    ["pool"],
    registry=registry,
)
pool_in_use = Gauge(
    "comarca_database_pool_in_use",
    "Connections in use." + _OWN,
    ["pool"],
    registry=registry,
)
pool_waiting = Gauge(
    "comarca_database_pool_waiting",
    "Operations that wait now for a connection." + _OWN,
    ["pool"],
    registry=registry,
)
pool_wait = Histogram(
    "comarca_database_pool_wait_seconds",
    "How long operations waited for a connection, without those that got one at once."
    + _OWN,
    ["pool"],
    buckets=(*_SECONDS, 10, 20),
    registry=registry,
)
pool_timeouts = Counter(
    "comarca_database_pool_timeouts",
    "Operations that gave up waiting for a connection." + _OWN,
    ["pool"],
    registry=registry,
)
