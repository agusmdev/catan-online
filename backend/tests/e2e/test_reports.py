"""Reports about players, and the command with which an operator settles them."""

from __future__ import annotations

import re
import subprocess
import sys
import uuid
from typing import TYPE_CHECKING, Any

import pytest

from tests.e2e.helpers import (
    assert_error,
    at_once,
    create_game,
    create_room,
    join_room,
    start_room,
)
from tests.e2e.stack import BACKEND_DIR, server_environment
from tests.e2e.table import watch_game

if TYPE_CHECKING:
    from collections.abc import Callable

    import httpx

    from tests.e2e.helpers import Guest
    from tests.e2e.sockets import SocketClient
    from tests.e2e.stack import Database


@pytest.fixture
def ana(new_guest: Callable[..., Guest]) -> Guest:
    return new_guest("Ana")


@pytest.fixture
def beto(new_guest: Callable[..., Guest]) -> Guest:
    return new_guest("Beto")


def _report(
    who: Guest, whom: Guest | str, game_id: str, reason: str = "stalling", **body: Any
) -> httpx.Response:
    user_id = whom if isinstance(whom, str) else whom.id
    return who.client.post(
        "/reports",
        json={"game_id": game_id, "user_id": user_id, "reason": reason, **body},
    )


def _operator(db: Database, *arguments: str, code: int = 0) -> str:
    done = subprocess.run(
        [sys.executable, "-m", "app.modules.moderation", *arguments],
        cwd=BACKEND_DIR,
        env=server_environment(db.url),
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert done.returncode == code, done.stderr
    return done.stdout


def test_report_and_settle(ana: Guest, beto: Guest, db: Database) -> None:
    game_id = start_room(ana.client, beto.client)["room_id"]

    sent = _report(ana, beto, game_id, text="  Tarda\x1b[2J siempre  ")

    assert sent.status_code == 201, sent.text
    report = sent.json()
    assert set(report) == {"id", "game_id", "reason", "text", "created_at"}
    assert (report["game_id"], report["text"]) == (game_id, "Tarda\x1b[2J siempre")
    # Once for each person and game. The other one may report too, also after the game.
    assert_error(_report(ana, beto, game_id, "other"), 409, "already_reported")
    # The name may be the reason: the operator sees the one of that moment.
    beto.client.patch("/users/me", json={"display_name": "Otro"})
    ended = create_game(db, beto.id, ana.id, None, status="finished")
    assert _report(beto, ana, ended, "offensive_name", text="  ").json()["text"] is None

    # Each start of the command imports the app, so this uses few.
    settle = ("settle", report["id"])
    assert "upheld" in _operator(db, *settle, "upheld", "--note", "Visto")
    _operator(db, *settle, "dismissed", code=1)  # Somebody was first.
    *listed, count = _operator(db, "list").splitlines()
    assert count == "1 open reports"
    assert len(listed) == 1
    assert all(part in listed[0] for part in (ended, "offensive_name", "Ana"))

    # A report outlives the account it is about.
    assert beto.client.delete("/users/me").status_code == 204
    shown = _operator(db, "show", report["id"])
    assert "\x1b" not in shown
    for line in (
        f"stalling  Beto  game {game_id}",
        "text: Tarda\\x1b[2J siempre",
        f"reporter: {ana.id}",
        "reported: deleted account",
        "settled: upheld on ",
        "note: Visto",
        "game: private, running",
        f": Ana ({ana.id}), playing",
    ):
        assert line in shown
    # A bot takes the seat soon after the account is gone.
    assert re.search(r": deleted account, (playing|left)  <- reported", shown)


def test_the_operator_reads_what_they_wrote(
    ana: Guest, beto: Guest, db: Database
) -> None:
    game_id = start_room(ana.client, beto.client)["room_id"]
    elsewhere = create_game(db, ana.id, beto.id, None, status="finished")
    for who, where, text in (
        (beto, game_id, "Te voy a buscar"),
        (ana, game_id, "Basta"),
        (beto, game_id, "Cobarde"),
        (beto, elsewhere, "Otra partida"),
    ):
        path = f"/games/{where}/chat"
        assert who.client.post(path, json={"text": text}).status_code == 201

    sent = _report(ana, beto, game_id, "chat")

    assert sent.status_code == 201, sent.text
    shown = _operator(db, "show", sent.json()["id"])
    assert f"chat  Beto  game {game_id}" in shown
    *_, first, second = shown.splitlines()
    assert first.endswith("  Te voy a buscar")
    assert second.endswith("  Cobarde")
    assert "Basta" not in shown
    assert "Otra partida" not in shown


def test_sanctions(
    ana: Guest, beto: Guest, open_socket: Callable[..., SocketClient], db: Database
) -> None:
    game_id = start_room(ana.client, beto.client)["room_id"]
    report = _report(ana, beto, game_id, "offensive_name").json()["id"]
    sockets = [open_socket(ana), open_socket(beto)]
    for socket in sockets:
        socket.send(watch_game(game_id))
        socket.receive("seat_snapshot")

    assert "Beto is now Invitado " in _operator(db, "rename", report, "--note", "Feo")
    name = beto.client.get("/users/me").json()["display_name"]
    assert name.startswith("Invitado ")

    assert "in 1 running games" in _operator(db, "deactivate", report)
    sockets[0].receive(
        "game_status",
        lambda m: m["players"][1]["control"] == {"type": "bot", "reason": "left"},
    )
    assert sockets[1].closing()["reason"] == "session_ended"
    assert beto.client.get("/users/me").status_code == 401

    shown = _operator(db, "show", report)
    for part in ("settled: upheld", "note: Feo", "renamed on ", "deactivated on "):
        assert part in shown


def test_who_can_be_reported(
    ana: Guest, beto: Guest, new_guest: Callable[..., Guest], db: Database
) -> None:
    stranger = new_guest()
    game_id = create_game(db, ana.id, beto.id, None)

    assert_error(_report(ana, ana, game_id), 409, "cannot_report_yourself")
    assert_error(_report(ana, stranger, game_id), 404, "person_not_found")
    # Not from outside, and that a game exists is not told.
    assert_error(_report(stranger, ana, game_id), 404, "not_found")
    assert_error(_report(ana, beto, str(uuid.uuid4())), 404, "not_found")
    room = create_room(stranger.client)
    waiting = new_guest()
    join_room(waiting.client, room)
    assert_error(_report(waiting, stranger, room["room_id"]), 404, "not_found")
    assert_error(_report(ana, beto, game_id, "ugly"), 422, "validation_error")
    long = _report(ana, beto, game_id, text="x" * 501)
    assert_error(long, 422, "validation_error")
    # Who left can still report, and be reported.
    db.execute("UPDATE game_seats SET bot_reason = 'left' WHERE seat < 2")
    assert _report(ana, beto, game_id).status_code == 201


def test_limits(ana: Guest, beto: Guest, db: Database) -> None:
    games = [
        create_game(db, ana.id, beto.id, None, status="finished") for _ in range(11)
    ]
    twice = at_once(*[lambda: _report(ana, beto, games[0])] * 3)
    assert sorted(r.status_code for r in twice) == [201, 409, 409]

    rest = at_once(*[lambda g=g: _report(ana, beto, g) for g in games[1:]])

    assert sorted(r.status_code for r in rest) == [201] * 9 + [429]
    (refused,) = (r for r in rest if r.status_code == 429)
    assert_error(refused, 429, "report_limit_reached")
    db.execute(
        "UPDATE player_reports SET created_at = created_at - interval '1 day' "
        "WHERE game_id = %s",
        (games[0],),
    )
    last = games[1 + rest.index(refused)]
    assert _report(ana, beto, last).status_code == 201
