"""The WebSocket at /ws: opening, sessions, limits and closing (contracts/socket.md)."""

from __future__ import annotations

import contextlib
import json
import socket as socket_module
import struct
import time
from typing import TYPE_CHECKING, Any

import pytest
from websockets.exceptions import ConnectionClosed, InvalidStatus

from tests.e2e.helpers import (
    DEFAULT_PASSWORD,
    EXPIRED,
    NUL,
    create_game,
    create_guest,
    deactivate_user,
    drop_server_connections,
    unique_email,
)
from tests.e2e.sockets import CONTRACTS, SocketClient
from tests.e2e.stack import FRONTEND_URL, LiveServer, server_environment
from tests.e2e.transcript import PROTOCOL

if TYPE_CHECKING:
    from collections.abc import Callable

    import httpx

    from tests.e2e.helpers import Guest
    from tests.e2e.stack import Database, ServerLogView

    OpenSocket = Callable[..., SocketClient]
    NewGuest = Callable[..., Guest]

SOMETHING = "00000000-0000-4000-8000-000000000100"


def _closing(reason: str, action: str, retry_after_ms: int = 0) -> dict[str, Any]:
    return {
        "type": "closing",
        "reason": reason,
        "action": action,
        "retry_after_ms": retry_after_ms,
    }


def _error(code: str, about: str | None) -> dict[str, Any]:
    return {"type": "error", "code": code, "about": about}


# --- Opening -----------------------------------------------------------------


@pytest.mark.parametrize(
    "origin", [None, "null", "http://evil.example", f"{FRONTEND_URL}.evil.example"]
)
def test_another_origin_gets_403(open_socket: OpenSocket, origin: str | None) -> None:
    with pytest.raises(InvalidStatus) as refused:
        open_socket(origin=origin)
    assert refused.value.response.status_code == 403


def test_hello_gets_a_welcome(open_socket: OpenSocket, new_guest: NewGuest) -> None:
    user = new_guest()
    socket = open_socket()

    assert socket.is_quiet(), "the server spoke before hello"

    assert socket.hello(user.session_id) == {
        "type": "welcome",
        "protocol": 5,
        "user_id": user.id,
        "room_id": None,
        "game_id": None,
        "queue": {"type": "idle"},
    }


def test_welcome_tells_what_the_user_is_in(
    open_socket: OpenSocket, new_guest: NewGuest, db: Database
) -> None:
    ana, beto, carla = new_guest(), new_guest(), new_guest()
    room = create_game(db, ana.id, status="lobby")
    game = create_game(db, beto.id, carla.id, None)
    create_game(db, carla.id, status="finished")
    db.execute(
        "UPDATE game_seats SET bot_reason = 'left' WHERE user_id = %s", (carla.id,)
    )

    def ids(user: Guest) -> tuple[str | None, str | None]:
        welcome = open_socket().hello(user.session_id)
        return welcome["room_id"], welcome["game_id"]

    assert ids(ana) == (room, None)
    assert ids(beto) == (game, game)
    assert ids(carla) == (None, None)  # Who left has no seat any more.


@pytest.mark.parametrize(
    "first",
    [
        '{"type": "ping"}',
        "not JSON",
        '{"type": "hello", "protocol": 5}',
        '{"type": "hello", "protocol": 5, "token": "x", "more": 1}',
        '{"type": "hello", "protocol": "2", "token": "x"}',
        b'{"type": "hello", "protocol": 5, "token": "x"}',
    ],
)
def test_anything_but_hello_first_closes(
    open_socket: OpenSocket, first: str | bytes
) -> None:
    socket = open_socket()
    socket.socket.send(first)
    assert socket.closing() == _closing("hello_expected", "reconnect")


def test_a_socket_that_never_says_hello_is_closed(
    open_socket: OpenSocket, server_log: ServerLogView
) -> None:
    assert open_socket().closing() == _closing("hello_expected", "reconnect")
    closed = server_log.wait_for(lambda e: e["message"] == "socket_closed")
    assert 4.5 < closed["duration_s"] < 7


def test_a_socket_that_leaves_before_hello_is_no_error(
    open_socket: OpenSocket, server_log: ServerLogView
) -> None:
    open_socket().close()
    closed = server_log.wait_for(lambda event: event["message"] == "socket_closed")
    assert closed["user_id"] is None
    assert not [e for e in server_log.events() if e["level"] in ("ERROR", "WARNING")]


def test_an_older_browser_reloads(open_socket: OpenSocket) -> None:
    # Version 1 cannot draw a table of 5 or 6 (WS-VER-3).
    socket = open_socket()
    socket.send({"type": "hello", "protocol": 1, "token": "x"})
    assert socket.closing() == _closing("outdated_client", "reload")


def test_silent_sockets_of_one_address_are_limited(
    open_socket: OpenSocket, new_guest: NewGuest
) -> None:
    here = {"x-forwarded-for": "198.51.100.7"}
    for _ in range(60):
        open_socket(additional_headers=here)

    with pytest.raises(InvalidStatus) as refused:
        open_socket(additional_headers=here)
    assert refused.value.response.status_code == 429
    # Who signed in takes no place, and other addresses are not affected.
    open_socket(new_guest()).ping()


def test_signed_in_sockets_leave_room_for_others(
    open_socket: OpenSocket, new_guest: NewGuest
) -> None:
    """A school behind one address: more people than places."""
    here = {"x-forwarded-for": "198.51.100.8"}
    sockets = [open_socket(new_guest(), additional_headers=here) for _ in range(65)]
    sockets[0].ping()
    sockets[-1].ping()


def test_a_newer_browser_comes_back_later(
    open_socket: OpenSocket, new_guest: NewGuest
) -> None:
    socket = open_socket()
    socket.send(
        {"type": "hello", "protocol": PROTOCOL + 1, "token": new_guest().session_id}
    )
    closing = socket.closing()
    assert 0 <= closing.pop("retry_after_ms") <= 3000
    assert closing == {
        "type": "closing",
        "reason": "server_restart",
        "action": "reconnect",
    }


@pytest.mark.parametrize("token", ["s_unknown", f"s_{NUL}", "ñ"])
def test_an_unknown_token_does_not_sign_in(open_socket: OpenSocket, token: str) -> None:
    socket = open_socket()
    socket.send({"type": "hello", "protocol": 5, "token": token})
    assert socket.closing() == _closing("sign_in_failed", "sign_in")


@pytest.mark.parametrize("state", ["expired", "inactive"])
def test_a_dead_session_does_not_sign_in(
    open_socket: OpenSocket, new_guest: NewGuest, db: Database, state: str
) -> None:
    user = new_guest()
    if state == "expired":
        db.execute("UPDATE session SET expires_at = %s", (EXPIRED,))
    else:
        deactivate_user(db, user.id)
    socket = open_socket()
    socket.send({"type": "hello", "protocol": 5, "token": user.session_id})
    assert socket.closing() == _closing("sign_in_failed", "sign_in")


def test_a_second_hello_is_an_invalid_message(
    open_socket: OpenSocket, new_guest: NewGuest
) -> None:
    user = new_guest()
    socket = open_socket(user)
    socket.send({"type": "hello", "protocol": 5, "token": user.session_id})
    assert socket.next() == _error("invalid_message", None)


def test_no_token_reaches_the_log(
    open_socket: OpenSocket, new_guest: NewGuest, server_log: ServerLogView
) -> None:
    user = new_guest()
    open_socket(user).close()
    wrong = open_socket()
    wrong.send({"type": "hello", "protocol": 5, "token": "s_wrong-but-secret"})
    wrong.closing()
    malformed = open_socket()
    malformed.send({"type": "hello", "protocol": "2", "token": user.session_id})
    malformed.closing()

    closed = server_log.wait_for(lambda event: event.get("user_id") == user.id)
    server_log.wait_for(lambda event: event.get("reason") == "hello_expected")

    assert closed["message"] in ("socket_closed", "request_completed")
    assert user.session_id not in server_log.text()
    assert "wrong-but-secret" not in server_log.text()


# --- Sessions that end -------------------------------------------------------


@pytest.mark.parametrize("how", ["logout", "expiry", "deactivation"])
def test_the_end_of_a_session_closes_its_sockets(
    open_socket: OpenSocket,
    new_guest: NewGuest,
    db: Database,
    server_log: ServerLogView,
    how: str,
) -> None:
    user, other = new_guest(), new_guest()
    sockets = [open_socket(user), open_socket(user)]
    bystander = open_socket(other)

    if how == "logout":
        assert user.client.post("/auth/logout").is_success
    elif how == "expiry":
        db.execute(
            "UPDATE session SET expires_at = now() WHERE user_id = %s", (user.id,)
        )
    else:
        deactivate_user(db, user.id)

    ended = time.time()

    for socket in sockets:
        assert socket.closing() == _closing("session_ended", "sign_in")
    closed = server_log.wait_for(lambda e: e.get("reason") == "session_ended")
    assert closed["at"] - ended < 5
    bystander.send({"type": "ping"})
    assert bystander.next() == {"type": "pong"}


def test_a_guest_who_registers_continues_with_the_new_session(
    open_socket: OpenSocket, api: httpx.Client, make_client: Callable[..., httpx.Client]
) -> None:
    guest = create_guest(api)
    socket = open_socket()
    user_id = socket.hello(guest["id"])["user_id"]

    account = make_client(guest["id"]).post(
        "/auth/guest/register",
        json={"email": unique_email(), "raw_password": DEFAULT_PASSWORD},
    )
    assert account.is_success, account.text

    assert socket.closing() == _closing("session_ended", "sign_in")
    assert open_socket().hello(account.json()["id"])["user_id"] == user_id


# --- Messages ----------------------------------------------------------------


def test_ping_gets_pong(open_socket: OpenSocket, new_guest: NewGuest) -> None:
    socket = open_socket(new_guest())
    socket.send({"type": "ping"})
    assert socket.next() == {"type": "pong"}


@pytest.mark.parametrize(
    ("text", "about"),
    [
        ("not JSON", None),
        ("[]", None),
        ("[" * 3000, None),
        ('{"type": "dance"}', None),
        ('{"type": ["ping"]}', None),
        (b'{"type": "ping"}', "ping"),
        ('{"type": "ping", "extra": 1}', "ping"),
        ('{"type": "watch"}', "watch"),
        ('{"type": "watch", "target": {"type": "room", "room_id": "1"}}', "watch"),
        ('{"type": "move", "seat": 0}', "move"),
        ('{"type": "react", "reaction": {"type": "phrase", "key": "hi"}}', "react"),
        ('{"type": "resume_play"}', "resume_play"),
    ],
)
def test_an_invalid_message_is_answered_and_the_socket_stays(
    open_socket: OpenSocket,
    new_guest: NewGuest,
    text: str | bytes,
    about: str | None,
) -> None:
    socket = open_socket(new_guest())
    socket.socket.send(text)
    assert socket.next() == _error("invalid_message", about)
    socket.send({"type": "ping"})
    assert socket.next() == {"type": "pong"}


def test_the_wrong_client_messages_of_the_contract_are_rejected(
    open_socket: OpenSocket, new_guest: NewGuest
) -> None:
    folder = CONTRACTS / "examples/socket"
    user = new_guest()
    for case in json.loads((folder / "invalid.json").read_text()):
        kind, _, name = case["from"].partition("/")
        if kind != "ClientMessage" or name == "hello.json":
            continue
        message = json.loads((folder / case["from"]).read_text())
        *path, key = case["at"].split("/")[1:]
        part = message
        for step in path:
            part = part[step]
        if case.get("remove"):
            del part[key]
        else:
            part[key] = case["set"]
        socket = open_socket(user)
        socket.send(message)
        assert socket.next() == _error("invalid_message", message["type"]), case["why"]
        socket.close()


# --- Limits ------------------------------------------------------------------


def test_a_message_of_4_kb_is_the_largest(
    open_socket: OpenSocket, new_guest: NewGuest
) -> None:
    socket = open_socket(new_guest())
    ping = '{"type": "ping"}'
    socket.socket.send(ping.ljust(4096))
    assert socket.next() == {"type": "pong"}

    socket.socket.send(ping.ljust(5000))
    assert socket.closing() == _closing("message_too_large", "stop")


def test_size_counts_bytes_not_characters(
    open_socket: OpenSocket, new_guest: NewGuest
) -> None:
    socket = open_socket(new_guest())
    socket.socket.send('{"type": "' + "ñ" * 2100 + '"}')
    assert socket.closing()["reason"] == "message_too_large"


def test_a_huge_message_is_cut_off(
    open_socket: OpenSocket, new_guest: NewGuest
) -> None:
    # uvicorn stops reading it, so there is no `closing`. The next one works.
    user = new_guest()
    socket = open_socket(user)
    socket.socket.send("x" * 1_000_000)
    with pytest.raises(ConnectionClosed) as closed:
        socket.next()
    assert closed.value.rcvd is not None
    assert closed.value.rcvd.code == 1009
    open_socket(user)


def test_a_flood_is_limited_and_then_closed(
    open_socket: OpenSocket, new_guest: NewGuest
) -> None:
    socket = open_socket(new_guest())
    with contextlib.suppress(ConnectionClosed):  # It closes while we still send.
        for _ in range(90):
            socket.send({"type": "ping"})

    answers = [socket.next()]
    while answers[-1]["type"] != "closing":
        answers.append(socket.next())
    pongs = [answer for answer in answers if answer["type"] == "pong"]
    # `hello` was the first of the burst of 20. A slow machine refills one or two.
    assert 19 <= len(pongs) <= 22
    assert answers.count(_error("rate_limited", "ping")) == 50
    assert answers[-1] == _closing("rate_limited", "reconnect", 30_000)


def test_a_limited_socket_recovers(
    open_socket: OpenSocket, new_guest: NewGuest
) -> None:
    socket = open_socket(new_guest())
    move = {
        "type": "move",
        "game_id": SOMETHING,
        "expected_seq": 0,
        "client_move_id": SOMETHING,
        "move": {"type": "roll_dice"},
    }
    for _ in range(25):
        socket.send({"type": "ping"})
    socket.send(move)
    socket.socket.send("not JSON")

    rejected = socket.receive("move_rejected")
    assert rejected["rejection"] == {"type": "server", "reason": "rate_limited"}
    socket.receive("error", lambda error: error == _error("rate_limited", None))
    # About a move there is only one error (WS-MOVE-7).
    socket.socket.send('{"type": "move"}')
    assert socket.receive("error", lambda e: e["about"] == "move") == _error(
        "invalid_message", "move"
    )
    time.sleep(1)
    socket.send(move)
    rejected = socket.receive("move_rejected")
    assert rejected["rejection"]["reason"] != "rate_limited"


def test_a_sixth_socket_replaces_the_oldest(
    open_socket: OpenSocket, new_guest: NewGuest
) -> None:
    user = new_guest()
    bystander = open_socket(new_guest())
    first, *others = [open_socket(user) for _ in range(6)]

    assert first.closing() == _closing("replaced", "stop")
    for socket in [*others, bystander]:
        socket.send({"type": "ping"})
        assert socket.next() == {"type": "pong"}


# --- The connection itself ---------------------------------------------------


def test_the_server_pings_and_drops_a_silent_socket(
    server: LiveServer, new_guest: NewGuest, server_log: ServerLogView
) -> None:
    """The settings of uvicorn: a wrong name would be ignored without a word."""
    hello = json.dumps(
        {"type": "hello", "protocol": 5, "token": new_guest().session_id}
    ).encode()
    # Bare TCP, because the client library answers pings by itself.
    with socket_module.create_connection(("127.0.0.1", server.port), 60) as raw:
        raw.sendall(
            b"GET /ws HTTP/1.1\r\nHost: x\r\nUpgrade: websocket\r\n"
            b"Connection: Upgrade\r\nSec-WebSocket-Version: 13\r\n"
            b"Sec-WebSocket-Key: AAAAAAAAAAAAAAAAAAAAAA==\r\n"
            b"Origin: " + FRONTEND_URL.encode() + b"\r\n\r\n"
        )
        assert raw.recv(4096).startswith(b"HTTP/1.1 101 ")
        opened = time.monotonic()
        # A text frame with a 16-bit length and a mask of zeros.
        raw.sendall(b"\x81\xfe" + len(hello).to_bytes(2) + bytes(4) + hello)
        assert b'"welcome"' in raw.recv(4096)

        assert raw.recv(1) == b"\x89", "not a ping frame"
        pinged = time.monotonic() - opened
        while raw.recv(4096):
            pass
    closed = server_log.wait_for(lambda e: e["message"] == "socket_closed")
    assert 18 < closed["duration_s"] < 23
    # The ping came in the middle of that.
    assert 8 < pinged < closed["duration_s"] - 5


def test_messages_are_compressed_with_little_memory(server: LiveServer) -> None:
    """The usual compressor keeps 256 KB for each person (app/modules/play/protocol.py)."""
    with SocketClient(server.base_url).socket as socket:
        assert socket.response is not None
        extension = socket.response.headers["Sec-WebSocket-Extensions"]
        parameters = {part.strip() for part in extension.split(";")}
        assert parameters == {
            "permessage-deflate",
            "server_max_window_bits=14",
            "client_max_window_bits=12",
        }
    # A browser that cannot compress gets in too.
    plain = SocketClient(server.base_url, compression=None)
    assert plain.socket.response is not None
    assert "Sec-WebSocket-Extensions" not in plain.socket.response.headers
    plain.close()


def test_who_leaves_during_the_handshake_is_no_error(
    server: LiveServer, server_log: ServerLogView
) -> None:
    """After a restart hundreds come back at once, and some give up before the answer."""
    host, port = server.base_url.removeprefix("http://").split(":")
    request = (
        f"GET /ws HTTP/1.1\r\nHost: {host}\r\nOrigin: {FRONTEND_URL}\r\n"
        "Connection: Upgrade\r\nUpgrade: websocket\r\nSec-WebSocket-Version: 13\r\n"
        "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n\r\n"
    )
    # Not more than one address may have at the door.
    for _ in range(40):
        with socket_module.create_connection((host, int(port))) as line:
            # Gone at once, without a goodbye.
            now = struct.pack("ii", 1, 0)
            line.setsockopt(socket_module.SOL_SOCKET, socket_module.SO_LINGER, now)
            line.sendall(request.encode())
    # The server is well, and done with them.
    with SocketClient(server.base_url).socket as last:
        last.close()
    server_log.wait_for(lambda event: event["message"] == "socket_closed")
    time.sleep(0.5)
    wrong = [e for e in server_log.events() if e["level"] in ("ERROR", "CRITICAL")]
    assert not wrong


def test_an_outage_during_hello_makes_the_browser_reconnect(
    open_socket: OpenSocket, new_guest: NewGuest, db: Database
) -> None:
    user = new_guest()
    signed_in = open_socket(user)
    with drop_server_connections(db, user.client):
        socket = open_socket()
        socket.send({"type": "hello", "protocol": 5, "token": user.session_id})
        with pytest.raises(ConnectionClosed) as closed:
            socket.next()
        assert closed.value.rcvd is not None
        assert closed.value.rcvd.code == 1011
    # An outage is not the end of a session.
    signed_in.send({"type": "ping"})
    assert signed_in.next() == {"type": "pong"}
    open_socket(user)


def test_a_server_that_stops_says_goodbye(
    database: Database, new_guest: NewGuest
) -> None:
    user = new_guest()
    server = LiveServer(server_environment(database.url))
    server.start()
    try:
        socket = SocketClient(server.base_url)
        socket.hello(user.session_id)
    finally:
        server.stop()
    closing = socket.closing()
    assert (closing["reason"], closing["action"]) == ("server_restart", "reconnect")
    assert 0 <= closing["retry_after_ms"] <= 3000
    # A promise: Docker kills what takes too long. An email on its way may add 8 s.
    signal = server.log.wait_for(lambda e: e["message"] == "server_stopping")
    assert server.log.events()[-1]["at"] - signal["at"] < 6
