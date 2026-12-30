"""News of friends and invitations over the socket: WS-NEWS of contracts/socket.md."""

from __future__ import annotations

import json
import time
from datetime import datetime
from typing import TYPE_CHECKING, Any

import pytest

from tests.e2e.helpers import assert_error, befriend, create_room, join_room
from tests.e2e.sockets import SocketClient, open_sockets
from tests.e2e.stack import PATIENCE_S

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.e2e.helpers import Guest, RegisteredUser
    from tests.e2e.stack import Database, LiveServer

    OpenSocket = Callable[..., SocketClient]

NEWS = {"friend_request", "friend_added", "room_invitation", "room_invitation_ended"}


@pytest.fixture
def ana(register_user: Callable[..., RegisteredUser]) -> RegisteredUser:
    return register_user(display_name="Ana")


@pytest.fixture
def beto(register_user: Callable[..., RegisteredUser]) -> RegisteredUser:
    return register_user(display_name="Beto")


def _ask(who: RegisteredUser, whom: RegisteredUser) -> None:
    code = whom.client.get("/friends/code").json()["code"]
    asked = who.client.post("/friends/requests", json={"code": code})
    assert asked.status_code == 200, asked.text


def _invite(who: RegisteredUser, whom: RegisteredUser, room: dict[str, Any]) -> str:
    body = {"room_id": room["room_id"], "user_id": whom.id}
    invited = who.client.post("/friends/invitations", json=body)
    assert invited.status_code == 200, invited.text
    return invited.json()["id"]


def _items(who: RegisteredUser, path: str) -> list[dict[str, Any]]:
    response = who.client.get(path)
    assert response.status_code == 200, response.text
    return response.json()["items"]


def _ms(time: str) -> int:
    return int(datetime.fromisoformat(time).timestamp() * 1000)


def _person(profile: dict[str, Any]) -> dict[str, Any]:
    """The public profile of an HTTP answer, as the socket has it."""
    return {"user_id" if key == "id" else key: value for key, value in profile.items()}


def _shown(item: dict[str, Any]) -> dict[str, Any]:
    """An invitation of the HTTP list, as the socket has it."""
    return {
        "type": "room_invitation",
        "invitation_id": item["id"],
        "player": _person(item["player"]),
        "settings": item["settings"],
        "people": item["people"],
        "sent_at": _ms(item["sent_at"]),
        "expires_at": _ms(item["expires_at"]),
    }


def _more_news(socket: SocketClient) -> list[Any]:
    """Wait a moment, and return the news since the last one read."""
    news = []
    try:
        while True:
            message = socket.next(timeout=0.5)
            if message["type"] in NEWS:
                news.append(message)
    except TimeoutError:
        return news


def test_a_request_and_its_answer(
    open_socket: OpenSocket, ana: RegisteredUser, beto: RegisteredUser
) -> None:
    asks, tab, other_tab = open_socket(ana), open_socket(beto), open_socket(beto)

    _ask(ana, beto)

    (item,) = _items(beto, "/friends/requests")
    request = {
        "type": "friend_request",
        "player": _person(item["player"]),
        "asked_at": _ms(item["asked_at"]),
    }
    assert tab.receive("friend_request") == request
    assert other_tab.receive("friend_request") == request
    # Asking again is the same as once, and who asks hears nothing yet.
    _ask(ana, beto)
    assert _more_news(tab) == []
    assert _more_news(asks) == []

    beto.client.post(f"/friends/requests/{ana.id}/accept")
    for who, socket in ((ana, asks), (beto, tab), (beto, other_tab)):
        (friend,) = _items(who, "/friends")
        assert socket.receive("friend_added") == {
            "type": "friend_added",
            "player": _person(friend["player"]),
            "friends_since": _ms(friend["friends_since"]),
        }

    # Nobody is told that a friendship ended or that a request was declined.
    beto.client.delete(f"/friends/{ana.id}")
    _ask(beto, ana)
    asks.receive("friend_request")
    ana.client.post(f"/friends/requests/{beto.id}/decline")
    assert _more_news(tab) == []
    assert _more_news(asks) == []


def test_an_invitation_from_the_first_to_the_last_word(
    open_socket: OpenSocket,
    ana: RegisteredUser,
    beto: RegisteredUser,
    new_guest: Callable[..., Guest],
) -> None:
    befriend(ana.client, beto.client)
    host, invited = open_socket(ana), open_socket(beto)
    room = create_room(ana.client, players=3)
    path = f"/rooms/{room['room_id']}"

    invitation_id = _invite(ana, beto, room)

    first = invited.receive("room_invitation")
    assert [first] == [_shown(i) for i in _items(beto, "/friends/invitations")]
    assert first["people"] == 1
    # What it does not show changes nothing.
    ana.client.put(f"{path}/colour", json={"colour": "red"})
    _invite(ana, beto, room)
    assert _more_news(invited) == []

    guests = [new_guest("Caro"), new_guest("Dani")]
    join_room(guests[0].client, room)
    assert invited.receive("room_invitation")["people"] == 2
    ended = {"type": "room_invitation_ended", "invitation_id": invitation_id}
    join_room(guests[1].client, room)
    assert invited.receive("room_invitation_ended") == ended
    # A free seat brings it back.
    guests[1].client.post(f"{path}/leave")
    assert invited.receive("room_invitation")["people"] == 2
    new_settings = {**room["settings"], "turn_seconds": 60}
    ana.client.put(f"{path}/settings", json=new_settings)
    assert invited.receive("room_invitation")["settings"] == new_settings

    accepted = beto.client.post(f"/friends/invitations/{invitation_id}/accept")
    assert accepted.status_code == 200, accepted.text
    assert invited.receive("room_invitation_ended") == ended
    assert _more_news(invited) == []

    # Nobody else heard of it, and the messages tell neither the code nor the room.
    assert _more_news(host) == []
    text = "".join(invited.received)
    assert room["code"] not in text
    assert room["room_id"] not in text


@pytest.mark.parametrize("end", ["decline", "close", "leave", "unfriend"])
def test_how_an_invitation_ends(
    open_socket: OpenSocket, ana: RegisteredUser, beto: RegisteredUser, end: str
) -> None:
    befriend(ana.client, beto.client)
    room = create_room(ana.client)
    path = f"/rooms/{room['room_id']}"
    invitation_id = _invite(ana, beto, room)
    # They come later: the socket does not repeat what the HTTP answer has.
    socket = open_socket(beto)
    assert len(_items(beto, "/friends/invitations")) == 1

    response = {
        "decline": lambda: beto.client.post(
            f"/friends/invitations/{invitation_id}/decline"
        ),
        "close": lambda: ana.client.delete(path),
        "leave": lambda: ana.client.post(f"{path}/leave"),
        "unfriend": lambda: ana.client.delete(f"/friends/{beto.id}"),
    }[end]()

    assert response.is_success, response.text
    assert socket.receive("room_invitation_ended")["invitation_id"] == invitation_id
    assert _items(beto, "/friends/invitations") == []
    assert _more_news(socket) == []


def test_what_changed_before_a_tab_came_is_no_news_to_it(
    open_socket: OpenSocket, ana: RegisteredUser, beto: RegisteredUser, db: Database
) -> None:
    """After every change of a room the server announces its invitations. On a busy
    machine it may get to that only when the next tab is there."""
    befriend(ana.client, beto.client)
    invitation_id = _invite(ana, beto, create_room(ana.client))
    note = {"kind": "friends", "user": beto.id, "invitation": invitation_id}

    def announce(changed_at: float) -> None:
        text = json.dumps({**note, "at": changed_at})
        db.execute("SELECT pg_notify('comarca_live', %s)", (text,))

    before = time.time()
    tab = open_socket(beto)
    announce(before)
    assert _more_news(tab) == []

    announce(time.time())
    assert tab.receive("room_invitation")["invitation_id"] == invitation_id


def test_news_reach_a_person_on_another_server_process(
    fast_server: LiveServer,
    ana: RegisteredUser,
    beto: RegisteredUser,
    db: Database,
) -> None:
    with open_sockets(fast_server) as sockets:
        socket = SocketClient(fast_server.base_url)
        sockets.append(socket)
        socket.hello(beto.session_id)

        _ask(ana, beto)
        assert socket.receive("friend_request")["player"]["user_id"] == ana.id
        beto.client.post(f"/friends/requests/{ana.id}/accept")
        assert socket.receive("friend_added")["player"]["user_id"] == ana.id
        # The list knows who is connected to any of them.
        (friend,) = _items(ana, "/friends")
        assert friend["presence"] == "online"

        # Both processes stop hearing Postgres for a moment. What was sent meanwhile
        # still arrives, and only once.
        db.fetch_all(
            "SELECT pg_terminate_backend(pid, 5000) FROM pg_stat_activity "
            "WHERE application_name LIKE 'live-%%' AND datname = current_database()"
        )
        room = create_room(ana.client)
        invitation_id = _invite(ana, beto, room)
        arrived = socket.receive("room_invitation", timeout=PATIENCE_S)
        assert arrived["invitation_id"] == invitation_id
        ana.client.delete(f"/rooms/{room['room_id']}")
        socket.receive("room_invitation_ended", timeout=PATIENCE_S)
        assert _more_news(socket) == []


def test_an_invitation_that_ended_while_a_server_heard_nothing(
    fast_server: LiveServer, ana: RegisteredUser, beto: RegisteredUser, db: Database
) -> None:
    """Beto accepted in another tab. This one must not go on showing it."""
    befriend(ana.client, beto.client)
    with open_sockets(fast_server) as sockets:
        socket = SocketClient(fast_server.base_url)
        sockets.append(socket)
        socket.hello(beto.session_id)
        invitation_id = _invite(ana, beto, create_room(ana.client))
        socket.receive("room_invitation")

        db.allow_connections(False)
        try:
            db.fetch_all(
                "SELECT pg_terminate_backend(pid, 5000) FROM pg_stat_activity "
                "WHERE application_name LIKE 'live-%%' "
                "AND datname = current_database()"
            )
            db.execute(
                "UPDATE room_invitations SET status = 'accepted' WHERE id = %s",
                (invitation_id,),
            )
        finally:
            db.allow_connections(True)

        ended = socket.receive("room_invitation_ended", timeout=PATIENCE_S)
        assert ended["invitation_id"] == invitation_id
        assert _more_news(socket) == []


def test_a_blocked_person_makes_no_news(
    open_socket: OpenSocket, ana: RegisteredUser, beto: RegisteredUser
) -> None:
    befriend(ana.client, beto.client)
    socket = open_socket(beto)
    room = create_room(ana.client)
    invitation_id = _invite(ana, beto, room)
    socket.receive("room_invitation")

    assert beto.client.put(f"/blocks/{ana.id}").is_success

    # The invitation ends with the friendship, and a new request stays unseen.
    assert socket.receive("room_invitation_ended")["invitation_id"] == invitation_id
    code = beto.client.get("/friends/code").json()["code"]
    asked = ana.client.post("/friends/requests", json={"code": code})
    # As after a refusal, so the answer does not tell of the block.
    assert_error(asked, 409, "friend_request_too_soon")
    assert _items(beto, "/friends/requests") == []
    assert _more_news(socket) == []
