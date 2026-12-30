"""How a ranked game changes the ratings: Elo, over every pair of players.

A game of 3 or 4 is read as one duel between each two players, won by the one with the
better place. The expected score of a duel is that of Elo (A. Elo, "The Rating of
Chessplayers", 1978), and a player's change is the mean over their duels:

    expected(a, b) = 1 / (1 + 10 ** ((b - a) / 400))
    change(a) = K / (players - 1) * sum(score(a, b) - expected(a, b) for each b)

``K`` is that of FIDE: 40 in the first 30 games, so that a new player soon gets near
their level, and then 20.

Why not Weng-Lin (OpenSkill) or TrueSkill: they learn faster, but they keep two numbers
for each player, and the one people see (mean minus uncertainty) can move against the
result. Here the rating is the one whole number that people see, that ``ratings`` stores
and that the socket sends as ``before`` and ``after``. Anybody can check a change by hand.

A player who did not finish the game lost every duel, also against others who did not:
leaving is a loss, whatever the bot did with the seat afterwards. So four players who all
leave all lose, and the changes of a game need not add up to 0.
"""

from collections.abc import Sequence
from dataclasses import dataclass

INITIAL_RATING = 1000
NEW_PLAYER_GAMES = 30
_K_NEW, _K = 40, 20


@dataclass(frozen=True)
class Standing:
    """How one player began and ended a game."""

    rating: int  # At the start.
    games_played: int
    place: int  # 1 is the winner. Equal places are a tie.
    finished: bool  # False: they left, or a bot had their seat at the end.


def rating_changes(standings: Sequence[Standing]) -> list[int]:
    """Return what to add to the rating of each player, in the same order."""
    return [
        _change(own, [other for other in standings if other is not own])
        for own in standings
    ]


def _change(own: Standing, others: Sequence[Standing]) -> int:
    k = _K_NEW if own.games_played < NEW_PLAYER_GAMES else _K
    total = sum(_score(own, other) - _expected(own, other) for other in others)
    change = round(k * total / len(others))
    # A loss must cost something, also when nothing else was expected.
    return change if own.finished else min(change, -1)


def _score(own: Standing, other: Standing) -> float:
    if not own.finished:
        return 0
    if not other.finished or own.place < other.place:
        return 1
    return 0.5 if own.place == other.place else 0


def _expected(own: Standing, other: Standing) -> float:
    return 1 / (1 + 10 ** ((other.rating - own.rating) / 400))
