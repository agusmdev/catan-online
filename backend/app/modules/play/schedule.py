"""When the server must act next in a game: ``Game.deadline``.

It is the earliest of the clocks, the graces, the end of an empty game and the next move
of a bot. ``timers.py`` looks for the games where it has passed. Whoever changes who is
here, who plays or whose turn it is ends with ``reschedule``, in the same transaction.

The time of a bot has no column of its own. If ``Game.deadline`` is earlier than
everything that has one, it is a bot's.
"""

import random
from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any

from pydantic import Secret

from app.core.config import settings
from app.engine.contract import State
from app.modules.games import (
    Game,
    GameKind,
    LockedGame,
    Position,
    RunningClock,
    StoppedClock,
    phase_of,
)
from app.modules.play.clocks import (
    Clock,
    bot_plays,
    clocks_after_move,
    clocks_for,
    is_unexpected,
    may_play,
    stored_clocks,
    stored_stopped_clock,
)

_BUILDING_PHASES = {"main", "setup_settlement", "setup_road", "road_building"}


def clock_ends(deadline: datetime) -> datetime:
    """When the default move is played (WS-CLOCK-2)."""
    return deadline + timedelta(seconds=settings.CLOCK_TOLERANCE_SECONDS)


def empty_ends(game: Game) -> datetime | None:
    """When a private game without people is stopped (WS-AWAY-6)."""
    if game.kind != GameKind.PRIVATE or game.empty_since is None:
        return None
    return game.empty_since + timedelta(seconds=settings.EMPTY_GAME_SECONDS)


def _without_bots(game: Game, clocks: Mapping[int, Clock]) -> datetime | None:
    times = [
        empty_ends(game),
        # Due at once, whatever else happens first: nobody may wait for them for ever.
        game.started_at if any(is_unexpected(seat) for seat in game.seats) else None,
        *(seat.grace_starts_at for seat in game.seats),
        *(seat.grace_ends_at for seat in game.seats),
        *(
            clock_ends(clock.deadline)
            for clock in clocks.values()
            if isinstance(clock, RunningClock)
        ),
    ]
    return min((time for time in times if time is not None), default=None)


def bot_time(game: Game) -> datetime | None:
    """When a bot moves next, or None if the game waits for nothing of a bot."""
    others = _without_bots(game, stored_clocks(game))
    if game.deadline is None or (others is not None and others <= game.deadline):
        return None
    return game.deadline


def pause(game: Game, phase: Any) -> timedelta:
    """How long a bot takes. Only from what everyone knows, and before the bot has
    looked at its cards (WS-HIDE-4).
    """
    if not any(may_play(seat) for seat in game.seats):
        seconds = settings.BOT_ALONE_PAUSE_SECONDS
    elif phase["type"] in _BUILDING_PHASES:
        seconds = settings.BOT_BUILD_PAUSE_SECONDS
    else:
        seconds = settings.BOT_PAUSE_SECONDS
    return timedelta(seconds=seconds * random.uniform(0.7, 1.3))


def _next_bot_time(
    game: Game, phase: Any, awaited: list[int], now: datetime, old: datetime | None
) -> datetime | None:
    """``old``, if it is earlier: otherwise people could put a bot off for ever."""
    bots = {seat.seat for seat in game.seats if bot_plays(seat)}
    offer = phase["type"] == "main" and phase["trade"]["offer"] is not None
    if not (bots if offer else bots & set(awaited)):
        return None
    new = now + pause(game, phase)
    return min(old, new) if old else new


def _earliest(*times: datetime | None) -> datetime | None:
    return min((time for time in times if time is not None), default=None)


def position_after(
    game: Game,
    before: Any,
    state: Secret[State],
    awaited: list[int],
    now: datetime,
    *,
    by_bot: bool,
) -> Position:
    """Everything to store with a move that led from the phase ``before`` to ``state``."""
    after = phase_of(state)
    clocks, stopped = clocks_after_move(game, before, after, awaited, now)
    old = None if by_bot else bot_time(game)
    bot_at = _next_bot_time(game, after, awaited, now, old)
    deadline = _earliest(_without_bots(game, clocks), bot_at)
    return Position(state, awaited, deadline, clocks, stopped)


def reschedule(
    locked: LockedGame,
    now: datetime,
    old_bot_time: datetime | None,
    *,
    clocks: dict[int, Clock] | None = None,
    stopped: StoppedClock | None = None,
) -> None:
    """Start, pause and continue clocks after a change that is not a move.

    ``old_bot_time`` is ``bot_time`` from before the change. ``clocks`` and ``stopped``
    replace the stored ones.
    """
    game = locked.game
    bot_at = _next_bot_time(
        game, phase_of(locked.state), game.awaited_seats, now, old_bot_time
    )
    _store(locked, now, bot_at, clocks, stopped)


def wait_for_people(locked: LockedGame, now: datetime, until: datetime | None) -> None:
    """No bot has anything to do before ``until``, or until something happens."""
    _store(locked, now, until)


def _store(
    locked: LockedGame,
    now: datetime,
    bot_at: datetime | None,
    clocks: dict[int, Clock] | None = None,
    stopped: StoppedClock | None = None,
) -> None:
    game = locked.game
    known = stored_clocks(game) if clocks is None else clocks
    new = clocks_for(game, phase_of(locked.state), game.awaited_seats, known, now)
    locked.set_clocks(
        new,
        deadline=_earliest(_without_bots(game, new), bot_at),
        stopped_clock=stopped or stored_stopped_clock(game),
    )
