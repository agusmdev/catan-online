"""Rematches: the people of an ended private game meet in one new room."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest

from tests.e2e.helpers import (
    assert_error,
    at_once,
    create_game,
    create_room,
    delete_account,
    join_room,
    new_player,
    seated,
    start_room,
)
from tests.e2e.table import start_game, watch_game

if TYPE_CHECKING:
    from collections.abc import Callable

    import httpx

    from tests.e2e.helpers import Guest, Player
    from tests.e2e.sockets import SocketClient
    from tests.e2e.stack import Database

COLOURS = ("white", "red", "blue", "orange")


@pytest.fixture
def people(api: httpx.Client, make_client: Callable[..., httpx.Client]) -> list[Player]:
    return [new_player(api, make_client) for _ in range(4)]


def _ended(db: Database, *user_ids: str | None, **columns: Any) -> str:
    """Store an ended game. A real one takes minutes to play."""
    columns = {
        "status": "finished",
        "players": len(user_ids),
        "turn_seconds": 45,
        "bots": "hard",
        **columns,
    }
    game_id = create_game(db, *user_ids, **columns)
    for seat in range(len(user_ids)):
        db.execute(
            "UPDATE game_seats SET colour = %s WHERE game_id = %s AND seat = %s",
            (COLOURS[seat], game_id, seat),
        )
    return game_id


def _rematch(who: Player | Guest, game_id: str) -> httpx.Response:
    return who.client.post(f"/rooms/{game_id}/rematch")


def _colours(room: dict[str, Any]) -> list[str | None]:
    return [seat["colour"] for seat in room["seats"]]


def test_the_same_seats_colours_bots_and_settings(
    people: list[Player], db: Database
) -> None:
    ana, beto, caro, _ = people
    game_id = _ended(db, ana.id, None, beto.id, caro.id, board="fixed")

    # The first to ask is the host, in their old seat.
    first = _rematch(beto, game_id)

    assert first.status_code == 200, first.text
    room = first.json()
    assert room["room_id"] != game_id
    assert (room["host"], room["game_id"]) == (beto.id, None)
    assert room["settings"] == {
        "board": "fixed",
        "expansion": None,
        "players": 4,
        "turn_seconds": 45,
        "bots": "hard",
    }
    # Nobody else is in it until they ask.
    assert seated(room) == [None, "bot easy", beto.id, None]
    assert _colours(room) == [None, "red", "blue", None]

    for who in (caro, ana):
        entered = _rematch(who, game_id).json()
        assert entered["room_id"] == room["room_id"]
    assert seated(entered) == [ana.id, "bot easy", beto.id, caro.id]
    assert _colours(entered) == list(COLOURS)
    # Asking again changes nothing.
    assert _rematch(caro, game_id).json()["version"] == entered["version"]


def test_a_seat_or_colour_that_somebody_else_took(
    people: list[Player], db: Database
) -> None:
    ana, beto, caro, dani = people
    game_id = _ended(db, ana.id, beto.id, caro.id)
    room = _rematch(ana, game_id).json()
    join_room(dani.client, room)  # Takes seat 1, where Beto was.
    path = f"/rooms/{room['room_id']}"
    dani.client.put(f"{path}/colour", json={"colour": "red"})

    entered = _rematch(beto, game_id).json()

    assert seated(entered) == [ana.id, dani.id, beto.id]
    assert _colours(entered) == ["white", "red", None]
    assert_error(_rematch(caro, game_id), 409, "room_full")


def test_when_there_is_no_rematch(
    people: list[Player], db: Database, new_guest: Callable[..., Guest]
) -> None:
    ana, beto, *_ = people
    ranked = _ended(db, ana.id, beto.id, None, kind="ranked")
    assert_error(_rematch(ana, ranked), 409, "no_rematch_in_ranked")
    ended = _ended(db, ana.id, beto.id, None)
    stranger = new_guest()
    assert_error(_rematch(stranger, ended), 404, "not_found")

    lobby = create_room(ana.client)
    assert_error(_rematch(ana, lobby["room_id"]), 409, "game_not_ended")
    running = start_room(ana.client)
    assert_error(_rematch(ana, running["room_id"]), 409, "game_not_ended")
    # Who plays another game finishes or leaves that one first.
    assert_error(_rematch(ana, ended), 409, "already_playing")
    assert _rematch(beto, ended).is_success
    assert_error(_rematch(ana, ended), 409, "already_playing")


def test_after_the_rematch_room_closed_or_started(
    people: list[Player], db: Database
) -> None:
    ana, beto, *_ = people
    game_id = _ended(db, ana.id, beto.id, None)
    first = _rematch(ana, game_id).json()
    ana.client.post(f"/rooms/{first['room_id']}/leave")
    # Everybody left it, so the next to ask makes another one.
    second = _rematch(beto, game_id).json()
    assert second["room_id"] != first["room_id"]
    assert second["host"] == beto.id

    path = f"/rooms/{second['room_id']}"
    beto.client.put(f"{path}/seats/0/bot", json={})
    assert beto.client.post(f"{path}/start").status_code == 200
    assert_error(_rematch(ana, game_id), 409, "room_started")
    assert _rematch(beto, game_id).json()["game_id"] == second["room_id"]


def test_a_stopped_game_and_a_deleted_account(
    people: list[Player], db: Database
) -> None:
    ana, beto, *_ = people
    game_id = _ended(db, ana.id, beto.id, None)
    db.execute(
        "UPDATE games SET status = 'aborted', winner_seat = NULL WHERE id = %s",
        (game_id,),
    )
    delete_account(ana)
    room = _rematch(beto, game_id).json()
    assert seated(room) == [None, beto.id, "bot easy"]


def test_three_ask_at_once(people: list[Player], db: Database) -> None:
    three = people[:3]
    for _ in range(4):
        game_id = _ended(db, *(who.id for who in three))
        responses = at_once(
            *(lambda who=who, ended=game_id: _rematch(who, ended) for who in three)
        )
        assert [r.status_code for r in responses] == [200] * 3
        (room_id,) = {r.json()["room_id"] for r in responses}
        room = three[0].client.get(f"/rooms/{room_id}").json()
        assert seated(room) == [who.id for who in three]
        assert db.fetch_one("SELECT count(*) FROM games WHERE status = 'lobby'") == (1,)
        three[0].client.delete(f"/rooms/{room_id}")
        for who in three:
            who.client.post(f"/rooms/{room_id}/leave")


def test_it_counts_as_a_new_room(people: list[Player], db: Database) -> None:
    ana, beto, *_ = people
    game_id = _ended(db, ana.id, beto.id, None)
    db.execute(
        "INSERT INTO room_attempts "
        "(id, kind, client_address, user_id, created_at, updated_at) "
        "SELECT gen_random_uuid(), 'create', '127.0.0.1', %s, now(), now() "
        "FROM generate_series(1, 10)",
        (ana.id,),
    )
    assert_error(_rematch(ana, game_id), 429, "room_limit_reached")
    assert db.fetch_one("SELECT rematch_room_id FROM games") == (None,)


def test_viewers_hear_of_it(
    new_guest: Callable[..., Guest],
    db: Database,
    open_socket: Callable[..., SocketClient],
) -> None:
    ana, beto = new_guest(), new_guest()
    game_id = start_game(db, [ana.id, beto.id, None])
    db.execute(
        "UPDATE games SET status = 'aborted', finished_at = now(), "
        "awaited_seats = '{}' WHERE id = %s",
        (game_id,),
    )
    socket = open_socket(beto)
    socket.send(watch_game(game_id))
    before = socket.receive("seat_snapshot")["outcome"]
    assert before == {"ending": "stopped", "ratings": [], "rematch_room_id": None}

    room = _rematch(ana, game_id).json()

    after = {**before, "rematch_room_id": room["room_id"]}
    assert socket.receive("game_over")["outcome"] == after
    # Who comes later sees it in the snapshot.
    late = open_socket(beto)
    late.send(watch_game(game_id))
    assert late.receive("seat_snapshot")["outcome"] == after
