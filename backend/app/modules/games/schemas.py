"""Game schemas - request and response models.

Everything here may reach a browser. Never add the state, entropy or cards: a
player gets those only as a ``View`` of the engine.
"""

import uuid
from datetime import datetime
from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

from app.database.mixins import OrmBaseModel
from app.engine.contract import BoardMode, Colour, ExpansionChoice
from app.modules.games.expansion_rules import is_playable, players_of
from app.modules.games.models import BotLevel, GameKind, GameStatus, SeatOutcome
from app.user.schemas import PublicProfileResponse


class RoomSettings(BaseModel):
    """What the host chooses."""

    board: BoardMode
    # Null, or no such key in a request: the base game.
    expansion: ExpansionChoice | None = None
    players: Literal[2, 3, 4, 5, 6]
    turn_seconds: int | None = Field(ge=30, le=600)
    bots: BotLevel | None

    @model_validator(mode="after")
    def _large_games_are_variable(self) -> Self:
        if self.players > 4 and self.board == "fixed":
            raise ValueError("The fixed board is for 3 or 4 players")
        if self.expansion is not None and self.board == "fixed":
            raise ValueError("An expansion has a board of its own")
        if self.players not in players_of(self.expansion):
            raise ValueError("Another number of players than this game is for")
        if not is_playable(self.expansion):
            raise ValueError("This choice changes nothing in the base game")
        return self


class GameSeatResponse(OrmBaseModel):
    """With no player and no bot level, the player deleted their account."""

    seat: int
    player: PublicProfileResponse | None
    bot_level: BotLevel | None
    colour: Colour | None
    ready: bool
    points: int | None
    place: int | None
    outcome: SeatOutcome | None
    # They gave up the seat for good and a bot plays on, also before there is an outcome.
    left: bool


class GameResponse(RoomSettings, OrmBaseModel):
    """The public summary of a game, for the people who sit in it."""

    id: uuid.UUID
    status: GameStatus
    kind: GameKind
    invite_code: str | None
    host_id: uuid.UUID | None
    seats: list[GameSeatResponse]
    seq: int
    awaited_seats: list[int]
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    winner_seat: int | None
