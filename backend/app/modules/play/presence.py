"""Who plays each seat: people who come, go and come back, and bots that take over.

Sections "Clocks and absent players" of contracts/socket.md. Each function changes a
locked, running game and leaves its clocks and deadline right. The caller tells the news.
"""

import uuid
from datetime import datetime, timedelta

from app.core.config import settings
from app.modules.games import (
    BotPlays,
    BotReason,
    GameSeat,
    LockedGame,
    PersonAway,
    PersonExpected,
    PersonPlays,
    StoppedClock,
    phase_of,
)
from app.modules.play.clocks import (
    PausedClock,
    bot_plays,
    is_unexpected,
    paused,
    raised,
    stored_clocks,
    stored_stopped_clock,
)
from app.modules.play.schedule import bot_time, reschedule

_IDLE_TURNS = 2


def _grace_left(seat: GameSeat) -> timedelta:
    """What the next absence may take (WS-AWAY-1)."""
    left = settings.GRACE_TOTAL_SECONDS - seat.grace_used_ms / 1000
    return timedelta(seconds=max(0.0, min(settings.GRACE_SECONDS, left)))


def _used_ms(seat: GameSeat, now: datetime) -> int:
    """All absences so far, with the one that ends now."""
    if seat.grace_ends_at is None:
        return seat.grace_used_ms
    allowed = _grace_left(seat)
    # An outage counts from the last sign of life. Who left after it gets back more time
    # than they were away (WS-CLOCK-4), but never more than they had.
    unused = min(allowed, max(timedelta(0), seat.grace_ends_at - now))
    return seat.grace_used_ms + (allowed - unused) // timedelta(milliseconds=1)


async def arrive(
    locked: LockedGame, number: int, process_id: uuid.UUID, now: datetime
) -> int:
    """A socket watches from the seat. Return its number (``hold_seat``)."""
    old = bot_time(locked.game)
    seat = locked.seat(number)
    watch_number = await locked.hold_seat(number, process_id)
    if not bot_plays(seat):
        locked.set_control(number, PersonPlays(), grace_used_ms=_used_ms(seat, now))
    reschedule(locked, now, old)
    return watch_number


def go_away(locked: LockedGame, number: int, now: datetime) -> None:
    """The last socket of the person is gone: grace starts."""
    old = bot_time(locked.game)
    locked.free_seat(number)
    seat = locked.seat(number)
    if seat.user_id is None:
        # They deleted their account.
        locked.set_control(number, BotPlays(BotReason.LEFT))
    elif not bot_plays(seat):
        _start_grace(locked, seat, now)
    reschedule(locked, now, old)


def _start_grace(locked: LockedGame, seat: GameSeat, now: datetime) -> None:
    grace = _grace_left(seat)
    if grace:
        locked.set_control(seat.seat, PersonAway(now + grace))
    else:
        locked.set_control(seat.seat, BotPlays(BotReason.DISCONNECTED))


def lose_process(locked: LockedGame, number: int, ended: datetime) -> None:
    """The server process that held the seat ended: the person's clock stops at that
    moment, and grace starts later unless they are back (WS-CLOCK-4).
    """
    old = bot_time(locked.game)
    locked.free_seat(number)
    if not bot_plays(locked.seat(number)):
        starts = ended + timedelta(seconds=settings.GRACE_START_SECONDS)
        locked.set_control(number, PersonExpected(starts))
    reschedule(locked, ended, old)


def take_over(
    locked: LockedGame, number: int, reason: BotReason, now: datetime
) -> None:
    """A bot plays from now on (WS-AWAY-2). Their clock waits for them."""
    old = bot_time(locked.game)
    used = _used_ms(locked.seat(number), now)
    locked.set_control(number, BotPlays(reason), grace_used_ms=used)
    if reason == BotReason.LEFT:
        locked.free_seat(number)
    reschedule(locked, now, old)


def resume(locked: LockedGame, number: int, now: datetime) -> bool:
    """Give the seat back to its person (WS-AWAY-3). False: they already play."""
    game = locked.game
    if not bot_plays(locked.seat(number)):
        return False
    old = bot_time(game)
    locked.set_control(number, PersonPlays())
    clocks = stored_clocks(game)
    stopped = stored_stopped_clock(game)
    if number in clocks:
        clock = paused(clocks[number], now)
        clocks[number] = PausedClock(
            clock.total_ms, *raised(clock.left_ms, clock.raised)
        )
    turn = phase_of(locked.state).get("turn")
    if stopped is not None and turn is not None and turn["active"] == number:
        stopped = StoppedClock(*raised(stopped.left_ms, stopped.raised))
    reschedule(locked, now, old, clocks=clocks, stopped=stopped)
    return True


def pass_time(locked: LockedGame, now: datetime) -> bool:
    """Do what is due about people who are away. Tell whether anything changed."""
    old = bot_time(locked.game)
    changed = False
    for seat in locked.game.seats:
        if seat.user_id is None and (seat.grace_starts_at or seat.grace_ends_at):
            # They deleted their account while they were away.
            locked.set_control(seat.seat, BotPlays(BotReason.LEFT))
            changed = True
        if bot_plays(seat) or seat.process_id is not None:
            continue
        if is_unexpected(seat):
            starts = now + timedelta(seconds=settings.GRACE_START_SECONDS)
            locked.set_control(seat.seat, PersonExpected(starts))
            locked.free_seat(seat.seat)
            changed = True
        if seat.grace_starts_at is not None and seat.grace_starts_at <= now:
            _start_grace(locked, seat, seat.grace_starts_at)
            changed = True
        if seat.grace_ends_at is not None and seat.grace_ends_at <= now:
            used = _used_ms(seat, now)
            locked.set_control(
                seat.seat, BotPlays(BotReason.DISCONNECTED), grace_used_ms=used
            )
            changed = True
    if changed:
        reschedule(locked, now, old)
    return changed


def is_idle(seat: GameSeat) -> bool:
    """Their time ran out in two different turns, one after the other (WS-AWAY-5)."""
    return not bot_plays(seat) and seat.timeouts_in_row >= _IDLE_TURNS
