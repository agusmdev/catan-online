"""News of a game, already written for each viewer."""

import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from app.modules.play.messages import (
    Clocks,
    SeatGameMessage,
    ServerGameOver,
    ServerGameStatus,
    ServerReaction,
    SpectatorGameMessage,
)

# Seats of the largest table, for news that goes out without a look at the game.
MOST_PLAYERS = 6


@dataclass(frozen=True)
class MoveTold:
    """What a move tells besides the views. ``events`` are secret, by viewer: a seat,
    or None for spectators. The rest is public."""

    origin: str
    events: Mapping[int | None, Any]
    clocks: Clocks
    # If the move ended the game.
    over: ServerGameOver | None


@dataclass(frozen=True)
class SeatTaken:
    """A socket plays the seat now. Older ones, with a lower number, must close
    (WS-TAB-1)."""

    seat: int
    watch_number: int


@dataclass(frozen=True)
class News:
    game_id: uuid.UUID
    # The number of the move these news are about. None: they are not about a move.
    # A viewer whose snapshot already shows the move does not get them.
    seq: int | None
    # Each seat's own messages: never give one seat those of another. News of a move
    # that another server process stored are only for who watches in this one.
    to_seats: Mapping[int, Sequence[SeatGameMessage]]
    to_spectators: Sequence[SpectatorGameMessage]
    # The person of this seat left the game: after these news their socket follows
    # nothing (WS-WATCH-2).
    leaver: int | None = None
    # With ``seq``.
    move: MoveTold | None = None
    taken: SeatTaken | None = None

    def messages_for(
        self, seat: int | None
    ) -> Sequence[SeatGameMessage] | Sequence[SpectatorGameMessage]:
        return self.to_spectators if seat is None else self.to_seats[seat]


def for_everyone(
    game_id: uuid.UUID,
    players: int,
    message: ServerGameStatus | ServerGameOver | ServerReaction,
    leaver: int | None = None,
) -> News:
    """Tell all viewers the same. What a spectator may know, everyone may."""
    to_seats = dict.fromkeys(range(players), [message])
    return News(game_id, None, to_seats, [message], leaver)


def seat_taken(game_id: uuid.UUID, seat: int, watch_number: int) -> News:
    """Nobody gets a message, but older tabs close, in every server process."""
    nothing: dict[int, Sequence[SeatGameMessage]] = dict.fromkeys(
        range(MOST_PLAYERS), ()
    )
    return News(game_id, None, nothing, (), taken=SeatTaken(seat, watch_number))
