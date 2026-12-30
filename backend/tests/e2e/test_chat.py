"""The chat of a room and its game: who writes, who reads, and what nobody else gets
(WS-TALK-2)."""

from __future__ import annotations

import json
import time
import uuid
from typing import TYPE_CHECKING, Any

import psycopg
import pytest

from tests.e2e.helpers import (
    assert_error,
    at_once,
    create_game,
    create_room,
    delete_account,
    join_room,
    start_room,
)
from tests.e2e.stack import PATIENCE_S, spectator_delay
from tests.e2e.table import start_game, wait_for_spectators, watch_game

if TYPE_CHECKING:
    from collections.abc import Callable

    import httpx

    from tests.e2e.helpers import Guest, RegisteredUser
    from tests.e2e.sockets import SocketClient
    from tests.e2e.stack import Database, ServerLogView

    NewGuest = Callable[..., Guest]
    OpenSocket = Callable[..., SocketClient]

LIMIT = 5


def _write(who: Guest | RegisteredUser, game_id: str, text: str) -> httpx.Response:
    return who.client.post(f"/games/{game_id}/chat", json={"text": text})


def _say(who: Guest | RegisteredUser, game_id: str, text: str) -> dict[str, Any]:
    response = _write(who, game_id, text)
    assert response.status_code == 201, response.text
    return response.json()


def _read(who: Guest | RegisteredUser, game_id: str) -> list[str]:
    response = who.client.get(f"/games/{game_id}/chat")
    assert response.status_code == 200, response.text
    return [message["text"] for message in response.json()["items"]]


def _watch(socket: SocketClient, game_id: str) -> SocketClient:
    socket.send(watch_game(game_id))
    socket.receive("seat_snapshot")
    return socket


def _chat_of(socket: SocketClient) -> list[str]:
    """Everything written that this socket ever got."""
    socket.ping()
    messages = [json.loads(text) for text in socket.received]
    return [m["message"]["text"] for m in messages if m["type"] == "chat"]


def test_the_table_talks(
    new_guest: NewGuest, open_socket: OpenSocket, server_log: ServerLogView
) -> None:
    ana, beto = new_guest("Ana"), new_guest("Beto")
    game_id = start_room(ana.client, beto.client)["room_id"]
    sockets = [_watch(open_socket(user), game_id) for user in (ana, beto)]

    written = _write(beto, game_id, "  ¿Cambias lana? <b>🐑</b>  ")

    assert written.status_code == 201, written.text
    message = written.json()
    assert set(message) == {"id", "player", "text", "sent_at"}
    player = message["player"]
    assert set(player) == {"user_id", "display_name", "avatar", "is_guest"}
    assert (player["user_id"], player["display_name"]) == (str(beto.id), "Beto")
    assert message["text"] == "¿Cambias lana? <b>🐑</b>"
    assert abs(message["sent_at"] - time.time() * 1000) < 60_000
    for socket in sockets:  # Who wrote it too: they may have another tab.
        told = socket.receive("chat")
        assert told["game_id"] == game_id
        assert told["message"] == message

    second = _say(ana, game_id, "Sí")
    page = beto.client.get(f"/games/{game_id}/chat", params={"size": 1}).json()
    assert page["items"] == [second]
    assert (page["total"], page["pages"]) == (2, 2)
    older = beto.client.get(f"/games/{game_id}/chat", params={"size": 1, "page": 2})
    assert older.json()["items"] == [message]
    assert server_log.wide_event_for(written)["action"] == "create"
    assert "Cambias" not in server_log.text()


def test_a_waiting_room_talks_and_its_game_goes_on(
    new_guest: NewGuest, open_socket: OpenSocket
) -> None:
    ana, beto, caro = new_guest("Ana"), new_guest("Beto"), new_guest("Caro")
    room = create_room(ana.client, players=3, bots="easy")
    room_id = room["room_id"]
    path = f"/rooms/{room_id}"
    join_room(beto.client, room)
    sockets = [open_socket(user) for user in (ana, beto)]
    for socket in sockets:
        socket.send({"type": "watch", "target": {"type": "room", "room_id": room_id}})
        socket.receive("room")
    assert_error(_write(caro, room_id, "¿Puedo?"), 404, "not_found")

    message = _say(beto, room_id, "¿Jugamos?")
    for socket in sockets:
        told = socket.receive("chat")
        assert (told["game_id"], told["message"]) == (room_id, message)

    # Beto is taken out and Caro gets the seat: what Beto wrote stays theirs.
    removed = ana.client.delete(f"{path}/players/{beto.id}")
    assert removed.status_code == 200, removed.text
    sockets[1].receive("room_ended")
    join_room(caro.client, room)
    _say(caro, room_id, "Llegué")
    sockets[0].receive("chat")
    assert "Llegué" not in _chat_of(sockets[1])
    assert_error(beto.client.get(f"/games/{room_id}/chat"), 404, "not_found")

    assert caro.client.put(f"{path}/ready", json={"ready": True}).is_success
    assert ana.client.put(f"{path}/seats/2/bot", json={}).is_success
    assert ana.client.post(f"{path}/start").is_success
    _watch(sockets[0], room_id)
    _say(caro, room_id, "Suerte")
    assert sockets[0].receive("chat")["message"]["text"] == "Suerte"
    page = ana.client.get(f"/games/{room_id}/chat").json()
    assert [(m["player"]["display_name"], m["text"]) for m in page["items"]] == [
        ("Caro", "Suerte"),
        ("Caro", "Llegué"),
        ("Beto", "¿Jugamos?"),
    ]


def test_people_say_goodbye_after_the_end(new_guest: NewGuest, db: Database) -> None:
    ana, beto = new_guest(), new_guest()
    game_id = create_game(db, ana.id, beto.id, None, status="finished")

    _say(ana, game_id, "Buena partida")

    assert _read(beto, game_id) == ["Buena partida"]


def test_everybody_else_finds_no_game(
    new_guest: NewGuest, db: Database, api: httpx.Client
) -> None:
    ana, beto, stranger, watcher = (new_guest() for _ in range(4))
    game_id = start_game(db, [ana.id, beto.id, None], spectators=[watcher.id])
    _say(beto, game_id, "Me voy")
    left = beto.client.post(f"/games/{game_id}/leave")
    assert left.status_code == 200, left.text
    closed = create_room(stranger.client)["room_id"]
    _say(stranger, closed, "Hola")
    assert stranger.client.delete(f"/rooms/{closed}").status_code == 204

    for who, which in (
        (stranger, game_id),
        (watcher, game_id),
        (beto, game_id),
        (stranger, closed),
        (stranger, str(uuid.uuid4())),
    ):
        for response in (
            who.client.get(f"/games/{which}/chat"),
            _write(who, which, "Hola"),
        ):
            assert_error(response, 404, "not_found", f"Game {which} not found")
    assert api.get(f"/games/{game_id}/chat").status_code == 401
    # Who stays still reads what was said.
    assert _read(ana, game_id) == ["Me voy"]


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        ("", "chat_text_length"),
        (" \u200b\u200d ", "chat_text_length"),
        ("a" * 201, "chat_text_length"),
        ("una\nlínea", "chat_text_characters"),
        ("\x1b[2J", "chat_text_characters"),
        ("al \u202erevés", "chat_text_characters"),
    ],
)
def test_text_that_is_refused(
    new_guest: NewGuest, db: Database, text: str, problem: str
) -> None:
    ana = new_guest()
    game_id = create_game(db, ana.id, None, None)

    body = assert_error(_write(ana, game_id, text), 422, "validation_error")

    assert [(i["loc"], i["type"]) for i in body["detail"]] == [
        (["body", "text"], problem)
    ]
    assert _read(ana, game_id) == []


def test_the_longest_text_and_emoji_arrive_whole(
    new_guest: NewGuest, open_socket: OpenSocket
) -> None:
    ana = new_guest()
    game_id = start_room(ana.client)["room_id"]
    socket = _watch(open_socket(ana), game_id)
    family = "👨\u200d👩\u200d👧"

    for text in ("🐑" * 200, family):
        assert _say(ana, game_id, text)["text"] == text
        assert socket.receive("chat")["message"]["text"] == text


def test_nobody_writes_too_fast(new_guest: NewGuest, db: Database) -> None:
    ana, beto = new_guest(), new_guest()
    games = [create_game(db, ana.id, beto.id, None, status="finished") for _ in "12"]

    # At once, and in two games: it is one limit for each person.
    burst = at_once(
        *(lambda n=n: _write(ana, games[n % 2], f"Hola {n}") for n in range(LIMIT + 3))
    )

    codes = sorted(response.status_code for response in burst)
    assert codes == [201] * LIMIT + [429] * 3
    refused = next(r for r in burst if r.status_code == 429)
    assert_error(refused, 429, "chat_limit_reached")
    _say(beto, games[0], "Yo sí")
    db.execute("UPDATE chat_messages SET created_at = created_at - interval '10 s'")
    _say(ana, games[0], "Ya puedo")


def test_offensive_words_are_masked(new_guest: NewGuest, db: Database) -> None:
    ana = new_guest()
    game_id = create_game(db, ana.id, None, None)

    for text, stored in (
        ("Qué PUTA suerte, c0ño", "Qué *** suerte, ***"),
        # Across words there is nothing, and what only names may not be is fine.
        ("A no, el diputado calculó: 8 bot", "A no, el diputado calculó: 8 bot"),
    ):
        assert _say(ana, game_id, text)["text"] == stored
        assert _read(ana, game_id)[0] == stored


def test_who_blocked_somebody_does_not_read_them(
    register_user: Callable[..., RegisteredUser],
    new_guest: NewGuest,
    open_socket: OpenSocket,
) -> None:
    ana, beto, caro = register_user(), new_guest("Beto"), new_guest("Caro")
    game_id = start_room(ana.client, beto.client, caro.client)["room_id"]
    sockets = [_watch(open_socket(user), game_id) for user in (ana, beto, caro)]
    _say(beto, game_id, "Antes")
    assert ana.client.put(f"/blocks/{beto.id}").status_code == 200

    _say(beto, game_id, "Después")  # The same answer as always.
    _say(ana, game_id, "Hola")
    _say(caro, game_id, "Buenas")

    for socket in sockets:
        socket.receive("chat", lambda m: m["message"]["text"] == "Buenas")
    assert [_chat_of(socket) for socket in sockets] == [
        ["Antes", "Hola", "Buenas"],
        ["Antes", "Después", "Hola", "Buenas"],
        ["Antes", "Después", "Hola", "Buenas"],
    ]
    assert _read(ana, game_id) == ["Buenas", "Hola"]
    everything = ["Buenas", "Hola", "Después", "Antes"]
    assert _read(beto, game_id) == _read(caro, game_id) == everything
    assert ana.client.delete(f"/blocks/{beto.id}").status_code == 204
    assert _read(ana, game_id) == everything


def test_spectators_and_who_left_get_nothing(
    new_guest: NewGuest, open_socket: OpenSocket, db: Database
) -> None:
    ana, beto, watcher = new_guest(), new_guest(), new_guest()
    game_id = start_game(db, [ana.id, beto.id, None], spectators=[watcher.id])
    seated = _watch(open_socket(ana), game_id)
    gone = _watch(open_socket(beto), game_id)
    wait_for_spectators()
    late = open_socket(watcher)
    late.send(watch_game(game_id))
    late.receive("spectator_snapshot")
    assert beto.client.post(f"/games/{game_id}/leave").status_code == 200

    _say(ana, game_id, "Secreto de la mesa")
    assert seated.receive("chat")["message"]["text"] == "Secreto de la mesa"
    # What comes after it does reach them, so they were listening.
    said = {"type": "phrase", "key": "nice_move"}
    seated.send({"type": "react", "game_id": game_id, "reaction": said})
    late.receive("reaction", timeout=spectator_delay() + PATIENCE_S)

    assert "Secreto" not in "".join(late.received)
    gone.ping()
    assert "Secreto" not in "".join(gone.received)
    trail = db.fetch_all("SELECT news::text FROM game_trail")
    assert any("nice_move" in news for (news,) in trail)
    assert not any("Secreto" in news for (news,) in trail)


def test_messages_go_with_the_account(new_guest: NewGuest, db: Database) -> None:
    ana, beto = new_guest(), new_guest()
    game_id = create_game(db, ana.id, beto.id, None, status="finished")
    _say(ana, game_id, "Hola")
    _say(beto, game_id, "Chau")

    assert delete_account(beto).status_code == 204

    assert _read(ana, game_id) == ["Hola"]


def test_a_message_does_not_wait_for_the_game(
    new_guest: NewGuest, db: Database
) -> None:
    """A move that takes long holds the game, and nobody who talks may care."""
    ana = new_guest()
    game_id = create_game(db, ana.id, None, None)

    with psycopg.connect(db.url) as moving:
        moving.execute("SELECT 1 FROM games WHERE id = %s FOR UPDATE", (game_id,))
        started = time.monotonic()
        _say(ana, game_id, "Hola")
        assert time.monotonic() - started < 1
