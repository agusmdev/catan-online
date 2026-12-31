"""News for people about friends and invitations: WS-NEWS of contracts/socket.md.

A change sends a note with NOTIFY inside its transaction, on the line between the server
processes (``modules/play/line.py``), so every process hears it at the commit. A note has
only ids. The process with a socket of that person (``live.py``) then reads what the HTTP
answer would show them, and sends it.
"""

import uuid
from datetime import datetime
from typing import Literal, cast

from app.modules.friends.models import RoomInvitation
from app.modules.games import Game
from app.modules.play.clocks import to_ms
from app.modules.play.line import Note, write
from app.modules.play.messages import (
    Person,
    ServerFriendAdded,
    ServerFriendRequest,
    ServerRoomInvitation,
    ServerRoomInvitationEnded,
)
from app.user.models import User

FriendMessage = ServerFriendRequest | ServerFriendAdded
InvitationMessage = ServerRoomInvitation | ServerRoomInvitationEnded


def friend_note(user_id: uuid.UUID, person_id: uuid.UUID) -> str:
    """For ``user_id``: something is new between them and this person."""
    return _write({"user": str(user_id), "person": str(person_id)})


def invitation_note(
    user_id: uuid.UUID, invitation_id: uuid.UUID, changed_at: float | None = None
) -> str:
    """For ``user_id``, who is invited: look at this invitation again. ``changed_at`` is
    when its room changed, if that was before this note."""
    note: Note = {"user": str(user_id), "invitation": str(invitation_id)}
    return _write(note if changed_at is None else {**note, "at": changed_at})


def _write(note: Note) -> str:
    return write({"kind": "friends", **note})


def friend_request(person: User, asked_at: datetime) -> ServerFriendRequest:
    return {
        "type": "friend_request",
        "player": _person(person),
        "asked_at": to_ms(asked_at),
    }


def friend_added(person: User, friends_since: datetime) -> ServerFriendAdded:
    return {
        "type": "friend_added",
        "player": _person(person),
        "friends_since": to_ms(friends_since),
    }


def room_invitation(
    invitation: RoomInvitation, inviter: User, room: Game, people: int, ends: datetime
) -> ServerRoomInvitation:
    return {
        "type": "room_invitation",
        "invitation_id": str(invitation.id),
        "player": _person(inviter),
        "settings": {
            "board": room.board,
            "expansion": room.expansion,
            "players": cast("Literal[2, 3, 4, 5, 6]", room.players),
            "turn_seconds": room.turn_seconds,
            "bots": room.bots.value if room.bots else None,
        },
        "people": people,
        "sent_at": to_ms(invitation.sent_at),
        "expires_at": to_ms(ends),
    }


def invitation_ended(invitation_id: uuid.UUID) -> ServerRoomInvitationEnded:
    return {"type": "room_invitation_ended", "invitation_id": str(invitation_id)}


def _person(user: User) -> Person:
    return {
        "user_id": str(user.id),
        "display_name": user.display_name,
        "avatar": user.avatar.value,
        "is_guest": user.is_guest,
    }
