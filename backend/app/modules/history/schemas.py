"""History schemas - response models.

Everything here is public once a game ended, except ``ReplayStep``: it is for one viewer.
"""

import uuid
from datetime import datetime
from typing import NotRequired, TypedDict

from pydantic import BaseModel

from app.database.mixins import OrmBaseModel
from app.engine.contract import BoardMode, ExpansionChoice, GameEvent, View
from app.modules.games.models import GameKind, MoveOrigin
from app.modules.games.schemas import GameSeatResponse


class FinishedGameResponse(OrmBaseModel):
    """Who played, and how it ended."""

    id: uuid.UUID
    kind: GameKind
    board: BoardMode
    expansion: ExpansionChoice | None
    started_at: datetime
    finished_at: datetime
    winner_seat: int
    seats: list[GameSeatResponse]


class MatchRatingChange(BaseModel):
    before: int
    after: int


class MatchResponse(BaseModel):
    """A game in the history of one person. ``seat`` is theirs: their points, place and
    ``outcome`` are in ``game.seats``. They won if they have place 1 and the outcome
    ``finished``: with another one a bot played on, and a ranked game counts as lost.
    """

    game: FinishedGameResponse
    seat: int
    rating_change: MatchRatingChange | None  # Null in a private game.


class ResourceTotals(TypedDict):
    """Cards over a whole game: more than the 19 that ``ResourceCounts`` allows. Like
    there, a good without cards has no key."""

    wood: int
    brick: int
    wool: int
    wheat: int
    ore: int
    tile: NotRequired[int]
    ale: NotRequired[int]
    steel: NotRequired[int]


class DiceCount(BaseModel):
    total: int  # 2 to 12.
    count: int


class PointsAt(BaseModel):
    """The points of each seat after move ``seq``, until the next entry."""

    seq: int
    turn: int  # 0: before the first turn.
    points: list[int]


class CardsReceived(BaseModel):
    """What came in, but for thefts and trades, which have their own numbers."""

    starting: ResourceTotals
    produced: ResourceTotals
    year_of_plenty: ResourceTotals
    monopoly: ResourceTotals


class TradeCount(BaseModel):
    count: int
    given: ResourceTotals
    received: ResourceTotals


class PointSources(BaseModel):
    """Points, not pieces: a city gives 2."""

    settlements: int
    cities: int
    longest_road: int
    largest_army: int
    victory_point_cards: int
    # Whatever the expansion of the game gave. 0 in the base game.
    expansion: int
    total: int


class MurallasCounts(BaseModel):
    """What a player had at the end of a game with Murallas. Ruins and what is in them
    count only as ``ruins``."""

    laurels: int
    landmarks: int
    thriving: int  # Cities with all three quarters.
    ruins: int


class SeatStatistics(BaseModel):
    seat: int
    received: CardsReceived
    # By the robber. Which card it was stays between the two.
    stolen: int
    lost_to_theft: int
    lost_to_monopoly: ResourceTotals
    discarded: ResourceTotals  # After a 7.
    player_trades: TradeCount
    supply_trades: TradeCount
    points: PointSources
    murallas: MurallasCounts | None  # Null in any other game.


class StatisticsResponse(OrmBaseModel):
    """The same for every reader. ``points_over_time`` has the public points: the
    ``victory_point`` cards count only in its last entry, when they were shown.
    """

    game: FinishedGameResponse
    duration_seconds: int
    turns: int
    moves: int
    dice: list[DiceCount]  # From 2 to 12, without the rolls for the first player.
    points_over_time: list[PointsAt]
    seats: list[SeatStatistics]


class ReplayStep(BaseModel):
    """The game after move ``seq``, as the socket tells it: ``seat_update`` or
    ``spectator_update`` without the clocks. Step 0 is the start, with no events.
    """

    seq: int
    origin: MoveOrigin | None
    events: list[GameEvent]
    view: View


class ReplayResponse(BaseModel):
    """Some steps of a replay. The next ones start at ``steps[-1].seq + 1``, until
    ``last_seq``. ``seat`` is the reader's: with null they see what a spectator sees.
    """

    game_id: uuid.UUID
    rules_version: int
    seat: int | None
    last_seq: int
    steps: list[ReplayStep]
