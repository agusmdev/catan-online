"""Follow a room over the socket: WS-ROOM and WS-WATCH of contracts/socket.md."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

import pytest

from tests.e2e.helpers import create_room, join_room, seated
from tests.e2e.sockets import SocketClient, open_sockets
from tests.e2e.stack import LiveServer, server_environment

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.e2e.helpers import Guest
    from tests.e2e.stack import Database, ServerLogView

    NewGuest = Callable[..., Guest]
    OpenSocket = Callable[..., SocketClient]

NOT_FOUND = {"type": "error", "code": "not_found", "about": "watch"}


def _watch(socket: SocketClient, room_id: str) -> dict[str, Any]:
    socket.send({"type": "watch", "target": {"type": "room", "room_id": room_id}})
    return socket.receive("room")["room"]


def _connected(room: dict[str, Any]) -> list[bool]:
    return [
        seat["occupant"]["connected"]
        for seat in room["seats"]
        if seat["occupant"]["type"] == "person"
    ]


@pytest.fixture
def ana(new_guest: NewGuest) -> Guest:
    return new_guest("Ana")


@pytest.fixture
def beto(new_guest: NewGuest) -> Guest:
    return new_guest("Beto")


def test_a_member_gets_the_room_of_the_http_answer(
    open_socket: OpenSocket, ana: Guest, beto: Guest, server_log: ServerLogView
) -> None:
    room = create_room(ana.client)
    join_room(beto.client, room)

    shown = _watch(open_socket(ana), room["room_id"])

    assert shown == ana.client.get(f"/rooms/{room['room_id']}").json()
    assert _connected(shown) == [True, False]
    assert open_socket().hello(ana.session_id)["room_id"] == room["room_id"]
    assert room["code"] not in server_log.text()


def test_a_room_of_others_is_not_found(
    open_socket: OpenSocket, ana: Guest, beto: Guest
) -> None:
    room = create_room(ana.client)
    socket = open_socket(beto)
    for room_id in (room["room_id"], beto.id):
        socket.send({"type": "watch", "target": {"type": "room", "room_id": room_id}})
        assert socket.next() == NOT_FOUND
    # It follows nothing: a change of that room does not reach it.
    ana.client.put(f"/rooms/{room['room_id']}/colour", json={"colour": "red"})
    assert socket.is_quiet(1.5)


def test_every_change_reaches_the_members(
    open_socket: OpenSocket, ana: Guest, beto: Guest
) -> None:
    room = create_room(ana.client)
    path = f"/rooms/{room['room_id']}"
    socket = open_socket(ana)
    _watch(socket, room["room_id"])

    def shown(version: int) -> Any:
        # The room may come once more in between, because Ana's own socket is new.
        return socket.receive("room", lambda m: m["room"]["version"] >= version)["room"]

    joined = shown(join_room(beto.client, room)["version"])
    assert seated(joined)[:2] == [ana.id, beto.id]

    answer = beto.client.put(f"{path}/colour", json={"colour": "red"}).json()
    assert shown(answer["version"]) == answer
    answer = beto.client.put(f"{path}/ready", json={"ready": True}).json()
    assert shown(answer["version"]) == answer
    assert answer["version"] > joined["version"]


def test_the_members_see_who_is_connected(
    open_socket: OpenSocket, ana: Guest, beto: Guest
) -> None:
    room = create_room(ana.client)
    room_id = room["room_id"]
    join_room(beto.client, room)
    watching = open_socket(ana)
    version = _watch(watching, room_id)["version"]
    watching.drain()

    # It flickers: three times in and out, faster than anybody could read.
    for _ in range(3):
        tab = open_socket(beto)
        _watch(tab, room_id)
        tab.close()
    tab = open_socket(beto)
    _watch(tab, room_id)

    def all_here(message: dict[str, Any]) -> bool:
        return _connected(message["room"]) == [True, True]

    shown = watching.receive("room", all_here)["room"]
    # Presence is not a change of the room.
    assert shown["version"] == version
    time.sleep(1.2)
    assert sum('"type":"room"' in text for text in watching.received) <= 6

    tab.send({"type": "watch", "target": None})
    gone = watching.receive("room", lambda m: not all_here(m))["room"]
    assert _connected(gone) == [True, False]


@pytest.mark.parametrize("how", ["left", "removed", "closed"])
def test_who_is_out_of_the_room_is_told_why(
    open_socket: OpenSocket, ana: Guest, beto: Guest, how: str
) -> None:
    room = create_room(ana.client)
    path = f"/rooms/{room['room_id']}"
    join_room(beto.client, room)
    host, friend = open_socket(ana), open_socket(beto)
    _watch(host, room["room_id"])
    _watch(friend, room["room_id"])

    if how == "left":
        response = beto.client.post(f"{path}/leave")
    elif how == "removed":
        response = ana.client.delete(f"{path}/players/{beto.id}")
    else:
        response = ana.client.delete(path)
    assert response.is_success, response.text

    ended = {"type": "room_ended", "room_id": room["room_id"], "reason": how}
    assert friend.receive("room_ended") == ended
    if how == "closed":
        assert host.receive("room_ended") == ended
        return
    host.receive("room", lambda m: beto.id not in seated(m["room"]))
    # The socket follows nothing now.
    friend.drain()
    ana.client.put(f"{path}/colour", json={"colour": "blue"})
    assert friend.is_quiet(1.5)


def test_from_the_room_into_the_game(
    open_socket: OpenSocket, ana: Guest, new_guest: NewGuest
) -> None:
    friends = [new_guest(), new_guest()]
    room = create_room(ana.client, players=3)
    path = f"/rooms/{room['room_id']}"
    for friend in friends:
        join_room(friend.client, room)
        assert friend.client.put(f"{path}/ready", json={"ready": True}).is_success
    sockets = [open_socket(guest) for guest in [ana, *friends]]
    for socket in sockets:
        _watch(socket, room["room_id"])

    assert ana.client.post(f"{path}/start").is_success

    for seat, socket in enumerate(sockets):
        game_id = socket.receive("room", lambda m: bool(m["room"]["game_id"]))["room"][
            "game_id"
        ]
        socket.send({"type": "watch", "target": {"type": "game", "game_id": game_id}})
        assert socket.receive("seat_snapshot")["view"]["seat"] == seat


def test_who_stays_away_from_a_waiting_room_leaves_it(
    database: Database, ana: Guest, beto: Guest, new_guest: NewGuest
) -> None:
    carla = new_guest("Carla")
    room = create_room(ana.client)
    for friend in (beto, carla):
        join_room(friend.client, room)
    server = LiveServer(
        {**server_environment(database.url), "ROOM_ABSENCE_SECONDS": "3"}
    )
    server.start()
    try:
        with open_sockets(server) as sockets:
            for guest in (ana, beto):
                sockets.append(SocketClient(server.base_url))
                sockets[-1].hello(guest.session_id)
                _watch(sockets[-1], room["room_id"])

            shown = sockets[0].receive(
                "room", lambda m: carla.id not in seated(m["room"]), timeout=15
            )

            # Beto was connected all the time, and a reload does not cost the seat.
            assert beto.id in seated(shown["room"])
            _watch(sockets[1], room["room_id"])

            # The host goes away too, and the next one is told.
            sockets[0].close()
            told = sockets[1].receive(
                "room", lambda m: m["room"]["host"] == beto.id, timeout=15
            )
            assert seated(told["room"]) == [None, beto.id, None, None]
    finally:
        server.stop()
