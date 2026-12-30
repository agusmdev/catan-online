"""The signed-in sockets of this process."""

import itertools
import time
import uuid
from collections.abc import Collection
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from app.modules.play.connection import Connection

if TYPE_CHECKING:
    from app.modules.play.audiences import Follower

# In all server processes together: ``Roll.limit_sockets``.
MAX_SOCKETS_PER_USER = 5

_numbers = itertools.count()


@dataclass(eq=False)
class Client:
    """A socket after a good ``hello``."""

    connection: Connection
    user_id: uuid.UUID
    # The fingerprint of its token.
    session: str
    number: int = field(default_factory=lambda: next(_numbers))
    opened_at: float = field(default_factory=time.time)
    # Only ``Audiences`` changes it.
    following: "Follower | None" = None
    # The room it follows. Only ``RoomWatch`` changes it.
    room_id: uuid.UUID | None = None
    # The game it watches without a seat, late. Only ``Gallery`` changes it.
    watches: uuid.UUID | None = None
    # Whether it was last told that the user is in the queue. After `welcome` only
    # ``Matchmaker`` changes this and ``game_id``.
    waits: bool = False
    # The running game that it was last told of, in `welcome` or in `matched`.
    game_id: uuid.UUID | None = None


class Clients:
    def __init__(self) -> None:
        self._by_user: dict[uuid.UUID, set[Client]] = {}

    def __len__(self) -> int:
        return sum(len(clients) for clients in self._by_user.values())

    def all(self) -> list[Client]:
        return [client for clients in self._by_user.values() for client in clients]

    def of_user(self, user_id: uuid.UUID) -> Collection[Client]:
        return self._by_user.get(user_id, ())

    def add(self, client: Client) -> None:
        self._by_user.setdefault(client.user_id, set()).add(client)

    def remove(self, client: Client) -> None:
        clients = self._by_user[client.user_id]
        clients.discard(client)
        if not clients:
            del self._by_user[client.user_id]
