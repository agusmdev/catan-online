"""The clocks of a game (WS-CLOCK-3), and how its viewers see them.

Every person who must act has one, also while a bot plays for them: it is then paused,
for when they come back (WS-AWAY-4). Only ``clocks_of`` hides it. Nothing here writes to
the game: ``schedule.py`` stores what these functions return.
"""

from collections.abc import Collection
from datetime import UTC, datetime, timedelta
from typing import Any

from app.core.config import settings
from app.modules.games import (
    BotReason,
    Game,
    GameSeat,
    GameStatus,
    PausedClock,
    RunningClock,
    StoppedClock,
)
from app.modules.play.messages import Clocks, SeatClock

Clock = RunningClock | PausedClock

# Their clock is the time for the turn. Every other phase has the short one. In the voyage
# of an expansion a player has up to three ships to move.
_LONG_PHASES = {"main", "setup_settlement", "voyage"}
_INTERRUPTIONS = {
    "move_robber",
    "steal",
    "capture_ship",
    "road_building",
    "settlers",
}


def to_ms(moment: datetime) -> int:
    return int(moment.timestamp() * 1000)


# --- Who has a clock ---------------------------------------------------------


def may_play(seat: GameSeat) -> bool:
    """A person has this seat, and plays it or can take it back."""
    return seat.user_id is not None and seat.bot_reason != BotReason.LEFT


def bot_plays(seat: GameSeat) -> bool:
    return seat.user_id is None or seat.bot_reason is not None


def is_here(seat: GameSeat) -> bool:
    """The person plays, and a socket watches the game from their seat."""
    return not bot_plays(seat) and seat.process_id is not None


def is_unexpected(seat: GameSeat) -> bool:
    """The person is not here and nothing says how long to wait: the game has just
    started. ``presence.pass_time`` gives them time to come.
    """
    absent = not bot_plays(seat) and seat.process_id is None
    return absent and seat.grace_starts_at is None and seat.grace_ends_at is None


# --- What the clocks are -----------------------------------------------------


def left_ms(clock: Clock, now: datetime) -> int:
    if isinstance(clock, PausedClock):
        return clock.left_ms
    return max(0, (clock.deadline - now) // timedelta(milliseconds=1))


def paused(clock: Clock, now: datetime) -> PausedClock:
    return PausedClock(clock.total_ms, left_ms(clock, now), clock.raised)


def raised(left: int, was_raised: bool) -> tuple[int, bool]:
    """The time of a person who takes their seat back (WS-AWAY-4)."""
    least = int(settings.CLOCK_RESUME_SECONDS * 1000)
    return (left, was_raised) if was_raised or left >= least else (least, True)


def stored_clocks(game: Game) -> dict[int, Clock]:
    clocks: dict[int, Clock] = {}
    for seat in game.seats:
        if seat.clock_total_ms is None:
            continue
        if seat.clock_deadline is not None:
            clocks[seat.seat] = RunningClock(
                seat.clock_total_ms, seat.clock_deadline, seat.clock_raised
            )
        else:
            clocks[seat.seat] = PausedClock(
                seat.clock_total_ms, seat.clock_left_ms or 0, seat.clock_raised
            )
    return clocks


def stored_stopped_clock(game: Game) -> StoppedClock | None:
    if game.stopped_clock_left_ms is None:
        return None
    return StoppedClock(game.stopped_clock_left_ms, game.stopped_clock_raised)


def clocks_for(
    game: Game,
    phase: Any,
    awaited: Collection[int],
    known: dict[int, Clock],
    now: datetime,
) -> dict[int, Clock]:
    """The clock of each person who must act: the known one, or else a full one. It
    runs while they are here.
    """
    if game.turn_seconds is None:
        return {}
    seconds = (
        game.turn_seconds
        if _name(phase) in _LONG_PHASES
        else settings.CLOCK_SHORT_SECONDS
    )
    full = PausedClock(int(seconds * 1000), int(seconds * 1000))
    clocks: dict[int, Clock] = {}
    for seat in game.seats:
        if seat.seat not in awaited or not may_play(seat):
            continue
        clock = known.get(seat.seat, full)
        if not is_here(seat):
            clock = paused(clock, now)
        elif isinstance(clock, PausedClock):
            ends = now + timedelta(milliseconds=clock.left_ms)
            clock = RunningClock(clock.total_ms, ends, clock.raised)
        clocks[seat.seat] = clock
    return clocks


def clocks_after_move(
    game: Game, before: Any, after: Any, awaited: Collection[int], now: datetime
) -> tuple[dict[int, Clock], StoppedClock | None]:
    """The clocks once a move led from the phase ``before`` to ``after``."""
    known: dict[int, Clock] = {}
    stopped: StoppedClock | None = None
    old = stored_clocks(game)
    if _same_phase(before, after):
        known = old
        stopped = stored_stopped_clock(game)
    elif _name(after) in _INTERRUPTIONS:
        if _name(before) in _INTERRUPTIONS:
            stopped = stored_stopped_clock(game)
        elif _goes_back(before, after):
            clock = old.get(before["turn"]["active"])
            stopped = clock and StoppedClock(left_ms(clock, now), clock.raised)
    elif _name(before) in _INTERRUPTIONS and (left := stored_stopped_clock(game)):
        total = clocks_for(game, after, awaited, {}, now)
        known = {
            seat: PausedClock(clock.total_ms, left.left_ms, left.raised)
            for seat, clock in total.items()
        }
    return clocks_for(game, after, awaited, known, now), stopped


def _goes_back(before: Any, after: Any) -> bool:
    """Whether the interruption ``after`` ends in ``before``. A card does, and so do
    settlers called for a favour (CF-DUEL-5). After a 7, or settlers who come with
    doubles, the turn goes on to a `main` that never started.
    """
    if _name(after) == "settlers":
        return before["type"] == "main"
    return after["resume"]["type"] == before["type"]


def _name(phase: Any) -> str:
    """An expansion has phases of its own inside one type (O-EXP-3)."""
    if phase["type"] == "expansion":
        return str(phase["phase"]["phase"]["type"])
    return str(phase["type"])


def _same_phase(before: Any, after: Any) -> bool:
    if _name(before) != _name(after):
        return False  # Between two turns or placements there is always another phase.
    if after["type"] == "first_player":
        # After a tie nobody has rolled yet: a new round, and a new phase.
        return any(roll["dice"] is not None for roll in after["round"])
    return True


# --- As the viewers see them -------------------------------------------------


def clocks_of(game: Game) -> Clocks:
    clocks: list[SeatClock] = []
    if game.status == GameStatus.RUNNING:
        clocks = [
            clock
            for seat in game.seats
            if seat.seat in game.awaited_seats
            and not bot_plays(seat)
            and (clock := _clock_of(seat)) is not None
        ]
    return {"server_time": to_ms(datetime.now(UTC)), "seats": clocks}


def _clock_of(seat: GameSeat) -> SeatClock | None:
    if seat.clock_total_ms is None:
        return None
    if seat.clock_deadline is not None:
        return {
            "type": "running",
            "seat": seat.seat,
            "deadline": to_ms(seat.clock_deadline),
            "total_ms": seat.clock_total_ms,
        }
    return {
        "type": "paused",
        "seat": seat.seat,
        "remaining_ms": seat.clock_left_ms or 0,
        "total_ms": seat.clock_total_ms,
    }
