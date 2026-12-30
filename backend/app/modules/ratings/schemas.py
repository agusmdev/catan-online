"""Rating schemas - response models."""

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.database.mixins import OrmBaseModel
from app.user.schemas import PublicProfileResponse


class RatingResponse(BaseModel):
    """With no ranked game yet, ``rating`` is null: show no number, not a low one."""

    user_id: uuid.UUID
    rating: int | None
    games_played: int


class RatingChangeResponse(OrmBaseModel):
    """What one ranked game did. The names are those of ``RatingChange`` on the socket."""

    game_id: uuid.UUID
    before: int
    after: int
    created_at: datetime


class LeaderboardEntryResponse(OrmBaseModel):
    """People with the same rating share a place: 1, 2, 2, 4."""

    place: int
    player: PublicProfileResponse
    rating: int
    games_played: int
    wins: int


class LeaderboardPlaceResponse(BaseModel):
    """Where one player is. ``entry`` is null until they have played enough games."""

    entry: LeaderboardEntryResponse | None
    games_played: int
    games_needed: int
