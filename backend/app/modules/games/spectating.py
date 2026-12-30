"""Who may watch a game without a seat, and how late (WS-HIDE-3)."""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import ColumnElement, and_, func

from app.core.config import settings
from app.modules.games.models import Game, GameStatus

# People for each game. Each move costs the server one message for each of them.
MAX_SPECTATORS = 20
# The players must be the first by the whole delay, and not all of them get a message in
# the moment when their server sends it.
_WAY_TO_PLAYERS = timedelta(milliseconds=250)
# The delay counts from the moment when the players were told, which nobody knows when a
# change is stored. Until their server says so, its time is this much later. A server that
# hangs for longer counts as ended, and has no players any more.
NOT_TOLD_YET = timedelta(seconds=15)
# How long after the end somebody may still open the game to see it.
WATCHED_AFTER_END = timedelta(hours=1)


def delay_ms() -> int:
    return int(settings.SPECTATOR_DELAY_SECONDS * 1000)


def lag() -> timedelta:
    """The age at which something may be shown to a spectator."""
    return timedelta(seconds=settings.SPECTATOR_DELAY_SECONDS) + _WAY_TO_PLAYERS


def is_still_shown(game: Game) -> bool:
    """The game ended, and its spectators do not know it yet. Nobody else may tell them."""
    return (
        game.spectators_allowed
        and game.started_at is not None
        and game.finished_at is not None
        and game.finished_at > datetime.now(UTC) - lag()
    )


def hides_its_end_from(game: Game, user_id: uuid.UUID) -> bool:
    """The game ended, and this person must not notice: they have no seat, or left it for
    good. Every answer to them stays as it was while the game ran, until its spectators
    see the end."""
    seat = next((seat for seat in game.seats if seat.user_id == user_id), None)
    return is_still_shown(game) and (seat is None or seat.left)


def still_shown() -> ColumnElement[bool]:
    """``is_still_shown`` as a condition on ``Game``."""
    return and_(
        Game.spectators_allowed,
        Game.started_at.is_not(None),
        Game.finished_at > func.now() - lag(),
    )


def end_is_public() -> ColumnElement[bool]:
    """A condition on ``Game``: it ended, and is not ``is_still_shown`` any more."""
    return and_(
        Game.status.in_([GameStatus.FINISHED, GameStatus.ABORTED]),
        # NULL would make all of it NULL: a room that closed has no start.
        ~and_(
            Game.spectators_allowed,
            Game.started_at.is_not(None),
            Game.finished_at > func.now() - lag(),
        ),
    )
