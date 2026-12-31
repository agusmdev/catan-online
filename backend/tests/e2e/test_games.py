"""One game: its public summary, who may see it, and what never leaves the server."""

from __future__ import annotations

import json
import uuid
from typing import TYPE_CHECKING, Any

import pytest

from tests.e2e.helpers import (
    DEFAULT_PASSWORD,
    SECRET_ENTROPY,
    SECRET_REJECTION,
    SECRET_STATE,
    add_move,
    add_seat,
    assert_error,
    create_game,
    create_guest,
    delete_account,
    unique_email,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    import httpx

    from tests.e2e.helpers import RegisteredUser
    from tests.e2e.stack import Database, ServerLogView


def test_a_room_shows_its_settings_and_seats(
    register_user: Callable[..., RegisteredUser], db: Database
) -> None:
    ana, beto = register_user(display_name="Ana"), register_user(display_name="Beto")
    game_id = create_game(
        db,
        ana.id,
        status="lobby",
        invite_code="CDFGHJKM",
        host_id=ana.id,
        players=4,
        turn_seconds=90,
        bots="hard",
    )
    add_seat(db, game_id, 1, beto.id, "red")
    add_seat(db, game_id, 3, None, "white")

    response = beto.client.get(f"/games/{game_id}")

    assert response.status_code == 200
    room = response.json()
    created_at = room.pop("created_at")
    assert created_at
    seats = room.pop("seats")
    assert room == {
        "id": game_id,
        "status": "lobby",
        "kind": "private",
        "invite_code": "CDFGHJKM",
        "host_id": ana.id,
        "board": "variable",
        "expansion": None,
        "players": 4,
        "turn_seconds": 90,
        "bots": "hard",
        "seq": 0,
        "awaited_seats": [],
        "started_at": None,
        "finished_at": None,
        "winner_seat": None,
    }
    assert [(s["seat"], s["colour"], s["bot_level"]) for s in seats] == [
        (0, None, None),
        (1, "red", None),
        (3, "white", "easy"),
    ]
    assert seats[1] == {
        "seat": 1,
        "player": beto.client.get(f"/users/{beto.id}").json(),
        "bot_level": None,
        "colour": "red",
        "ready": True,
        "points": None,
        "place": None,
        "outcome": None,
        "left": False,
    }
    assert seats[2]["player"] is None


def test_a_running_game_shows_whom_it_waits_for(
    register_user: Callable[..., RegisteredUser], db: Database
) -> None:
    user = register_user()
    game_id = create_game(db, user.id, seq=7, awaited_seats=[0, 2])

    game = user.client.get(f"/games/{game_id}").json()

    assert (game["seq"], game["awaited_seats"]) == (7, [0, 2])


def test_a_finished_game_shows_its_result(
    register_user: Callable[..., RegisteredUser], db: Database
) -> None:
    ana, beto = register_user(), register_user()
    game_id = create_game(db, ana.id, beto.id, status="finished", winner_seat=1)
    db.execute(
        "UPDATE game_seats SET points = 8 - 2 * seat, place = 2 - seat, "
        "outcome = (ARRAY['abandoned', 'finished'])[seat + 1]::seat_outcome"
    )

    game = ana.client.get(f"/games/{game_id}").json()

    assert (game["status"], game["winner_seat"]) == ("finished", 1)
    assert [(s["points"], s["place"], s["outcome"]) for s in game["seats"]] == [
        (8, 2, "abandoned"),
        (6, 1, "finished"),
    ]


def test_a_game_of_others_is_not_found(
    auth_client: httpx.Client,
    register_user: Callable[..., RegisteredUser],
    db: Database,
) -> None:
    game_id = create_game(db, register_user().id)
    missing = uuid.uuid4()

    # The same answer as for a game that does not exist.
    for unseen in (game_id, missing):
        response = auth_client.get(f"/games/{unseen}")
        assert_error(response, 404, "not_found", f"Game {unseen} not found")


@pytest.mark.parametrize(
    "path", ["/games", "/games/00000000-0000-4000-8000-000000000000"]
)
def test_games_need_a_session(
    api: httpx.Client, make_client: Callable[..., httpx.Client], path: str
) -> None:
    assert_error(api.get(path), 401, "http_error", "Not authenticated")
    assert_error(make_client("s_unknown").get(path), 401, "invalid_session")


def test_a_malformed_game_id_is_rejected(auth_client: httpx.Client) -> None:
    body = assert_error(auth_client.get("/games/nope"), 422, "validation_error")
    assert body["detail"][0]["loc"] == ["path", "game_id"]


# --- Players who change ------------------------------------------------------


def test_a_guest_who_registers_keeps_their_games(
    api: httpx.Client, make_client: Callable[..., httpx.Client], db: Database
) -> None:
    guest = make_client(create_guest(api)["id"])
    game_id = create_game(db, guest.get("/users/me").json()["id"])
    before = guest.get(f"/games/{game_id}").json()
    assert before["seats"][0]["player"]["is_guest"] is True

    session = guest.post(
        "/auth/guest/register",
        json={"email": unique_email(), "raw_password": DEFAULT_PASSWORD},
    ).json()

    after = make_client(session["id"]).get(f"/games/{game_id}").json()
    before["seats"][0]["player"]["is_guest"] = False
    assert after == before


def test_a_deleted_account_leaves_its_seat_to_the_others(
    register_user: Callable[..., RegisteredUser], db: Database
) -> None:
    ana, beto = register_user(), register_user()
    game_id = create_game(db, ana.id, beto.id, host_id=ana.id)
    add_move(db, game_id, 1)

    assert delete_account(ana).status_code == 204

    game = beto.client.get(f"/games/{game_id}").json()
    assert game["host_id"] is None
    assert [(s["seat"], s["player"] is None) for s in game["seats"]] == [
        (0, True),
        (1, False),
    ]
    assert game["seats"][0]["bot_level"] is None
    assert db.fetch_one("SELECT count(*) FROM game_moves") == (1,)


# --- Secrets -----------------------------------------------------------------


def test_secret_columns_never_leave_the_server(
    register_user: Callable[..., RegisteredUser],
    db: Database,
    server_log: ServerLogView,
) -> None:
    user = register_user()
    game_id = create_game(db, user.id)
    add_move(db, game_id, 1)
    db.execute(
        "UPDATE game_seats SET last_rejection = %s",
        (json.dumps({"rejection": SECRET_REJECTION}),),
    )

    texts = [
        user.client.get(f"/games/{game_id}").text,
        user.client.get("/games").text,
        user.client.get("/games", params={"order_by": "state"}).text,
        server_log.text(),
    ]

    for text in texts:
        assert SECRET_STATE not in text
        assert SECRET_REJECTION not in text
        assert SECRET_ENTROPY.decode() not in text
        assert SECRET_ENTROPY.hex() not in text


def test_no_response_schema_has_a_secret_field(api: httpx.Client) -> None:
    # Every schema of the API, so that a later endpoint cannot add one either.
    schemas: dict[str, Any] = api.get("/openapi.json").json()["components"]["schemas"]
    assert "GameResponse" in schemas

    secret = {"state", "entropy", "initial_entropy", "deck", "last_rejection"}
    found = {
        name: fields
        for name, schema in schemas.items()
        if (fields := secret & schema.get("properties", {}).keys())
    }
    assert found == {}
