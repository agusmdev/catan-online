"""Friend schemas. Everybody here appears as in their public profile."""

import enum
import uuid
from datetime import datetime
from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

from app.modules.games import RoomSettings
from app.user.schemas import PublicProfileResponse

# Offline: no socket is open. The other three have one.
Presence = Literal["offline", "online", "in_room", "in_game"]


class Direction(enum.StrEnum):
    RECEIVED = "received"
    SENT = "sent"


class FriendCodeResponse(BaseModel):
    code: str


class FriendCodeLookup(BaseModel):
    """The code as a person types it: any case, with spaces or hyphens."""

    code: str = Field(max_length=40)


class FriendRequestCreate(BaseModel):
    """One of the two: a friend code, or somebody from a shared room or game."""

    code: str | None = Field(None, max_length=40)
    user_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def one_of_them(self) -> Self:
        if (self.code is None) == (self.user_id is None):
            raise ValueError("Send either code or user_id")
        return self


class FriendRequestResponse(BaseModel):
    """``player`` is the other person."""

    player: PublicProfileResponse
    asked_at: datetime


class FriendRequestResult(BaseModel):
    """``friends`` when the other person had asked first, or already was a friend."""

    player: PublicProfileResponse
    status: Literal["asked", "friends"]


class FriendResponse(BaseModel):
    player: PublicProfileResponse
    friends_since: datetime
    presence: Presence


class InvitationCreate(BaseModel):
    room_id: uuid.UUID
    user_id: uuid.UUID


class InvitationResponse(BaseModel):
    """``player`` is the other person. Neither the code nor the id of the room is
    here: with them one could enter or watch without accepting.
    """

    id: uuid.UUID
    player: PublicProfileResponse
    settings: RoomSettings
    # How many people are in the room.
    people: int
    sent_at: datetime
    expires_at: datetime
