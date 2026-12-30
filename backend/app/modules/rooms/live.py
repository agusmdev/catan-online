"""Where rooms meet the socket: ``modules/play`` listens here, and rooms need not know it."""

import uuid
from collections.abc import Mapping
from collections.abc import Set as AbstractSet
from dataclasses import dataclass, field
from typing import Literal, Protocol

# `reason` of `ServerRoomEnded` in the socket contract.
GoneReason = Literal["left", "removed", "closed"]


@dataclass(frozen=True)
class RoomChange:
    room_id: uuid.UUID
    version: int
    # Who was in the room and no longer is: each gets `room_ended` with this reason.
    gone: Mapping[uuid.UUID, GoneReason] = field(default_factory=dict)


class RoomListener(Protocol):
    def room_changed(self, change: RoomChange) -> None: ...

    def connected_users(self, room_id: uuid.UUID) -> AbstractSet[uuid.UUID]: ...


_listeners: list[RoomListener] = []


def add_listener(listener: RoomListener) -> None:
    _listeners.append(listener)


def remove_listener(listener: RoomListener) -> None:
    _listeners.remove(listener)


async def room_changed(change: RoomChange) -> None:
    """Tell the members who watch this room. Called after the commit, never before.

    The listeners only take note and send later: the caller still has to answer its
    request.
    """
    for listener in _listeners:
        listener.room_changed(change)


async def connected_users(room_id: uuid.UUID) -> AbstractSet[uuid.UUID]:
    """Return the members with a socket that watches this room, or its game."""
    users: set[uuid.UUID] = set()
    for listener in _listeners:
        users |= listener.connected_users(room_id)
    return users
