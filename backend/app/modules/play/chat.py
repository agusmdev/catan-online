"""Bring what people write to each other to their sockets (WS-TALK-2).

``modules/chat`` sends ``chat_note`` in the transaction that stores a message, so every
server process hears of it, this one too.
"""

import uuid
from collections.abc import Iterable
from typing import TYPE_CHECKING

from app.modules.play.clients import Client, Clients
from app.modules.play.line import Note, write
from app.modules.play.messages import ChatMessage

if TYPE_CHECKING:
    from app.modules.play.messages import ServerChat


def chat_note(
    game_id: uuid.UUID, readers: Iterable[uuid.UUID], message: ChatMessage
) -> str:
    """200 characters are 2400 bytes at most, so it always fits."""
    return write(
        {
            "kind": "chat",
            "game": str(game_id),
            "readers": [str(user_id) for user_id in readers],
            "message": message,
        }
    )


def bring_chat(note: Note, clients: Clients) -> None:
    game_id = uuid.UUID(note["game"])
    said: ServerChat = {
        "type": "chat",
        "game_id": note["game"],
        "message": note["message"],
    }
    for reader in note["readers"]:
        for client in clients.of_user(uuid.UUID(reader)):
            if _is_at_table(client, game_id):
                client.connection.send(said)


def _is_at_table(client: Client, game_id: uuid.UUID) -> bool:
    """It follows the waiting room, or the game from a seat."""
    follower = client.following
    return client.room_id == game_id or (
        follower is not None
        and follower.game_id == game_id
        and follower.seat is not None
    )
