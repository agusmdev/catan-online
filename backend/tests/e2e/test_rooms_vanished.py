"""Rooms that people leave, delete their account in, or forget."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

import pytest

from tests.e2e.helpers import (
    assert_error,
    create_room,
    delete_account,
    join_room,
    new_player,
    seated,
    start_room,
)
from tests.e2e.stack import PATIENCE_S, LiveServer, server_environment

if TYPE_CHECKING:
    from collections.abc import Callable

    import httpx

    from tests.e2e.helpers import Player
    from tests.e2e.stack import Database


@pytest.fixture
def people(
    api: httpx.Client, make_client: Callable[..., httpx.Client]
) -> tuple[Player, Player, Player]:
    ana, beto, carla = (
        new_player(api, make_client, name) for name in ("Ana", "Beto", "Carla")
    )
    return ana, beto, carla


def _get(who: Player, room: dict[str, Any]) -> httpx.Response:
    return who.client.get(f"/rooms/{room['room_id']}")


def _leave(who: Player, room: dict[str, Any]) -> None:
    response = who.client.post(f"/rooms/{room['room_id']}/leave")
    assert (response.status_code, response.text) == (204, "")


def _wait_until(db: Database, query: str, expected: tuple[Any, ...]) -> None:
    deadline = time.monotonic() + PATIENCE_S
    while db.fetch_one(query) != expected:
        assert time.monotonic() < deadline, db.fetch_one(query)
        time.sleep(0.05)


def test_the_longest_present_person_becomes_the_host(
    people: tuple[Player, Player, Player],
) -> None:
    ana, beto, carla = people
    room = create_room(ana.client)
    join_room(beto.client, room)
    join_room(carla.client, room)
    # Carla now has the lowest seat, but Beto came first.
    beto.client.put(f"/rooms/{room['room_id']}/seat", json={"seat": 3})
    carla.client.put(f"/rooms/{room['room_id']}/seat", json={"seat": 1})

    _leave(ana, room)

    after = _get(beto, room).json()
    assert after["host"] == beto.id
    assert seated(after) == [None, carla.id, None, beto.id]
    assert after["version"] > room["version"]
    assert_error(_get(ana, room), 404, "not_found")
    # Who comes back is the newest.
    join_room(ana.client, room)
    _leave(beto, room)
    assert _get(ana, room).json()["host"] == carla.id


def test_a_room_without_people_closes(people: tuple[Player, Player, Player]) -> None:
    ana, beto, _ = people
    room = create_room(ana.client, bots="easy")
    ana.client.put(f"/rooms/{room['room_id']}/seats/1/bot", json={})

    _leave(ana, room)

    response = beto.client.post("/rooms/join", json={"code": room["code"]})
    assert_error(response, 410, "room_closed")


def test_a_deleted_account_leaves_the_room(
    people: tuple[Player, Player, Player],
) -> None:
    ana, beto, carla = people
    room = create_room(ana.client)
    join_room(beto.client, room)
    before = join_room(carla.client, room)

    assert delete_account(ana).status_code == 204

    after = _get(carla, room).json()
    assert after["host"] == beto.id
    assert seated(after) == [None, beto.id, carla.id, None]
    assert after["version"] > before["version"]
    assert _get(beto, room).json() == after


def test_the_seat_of_a_deleted_account_is_free(
    people: tuple[Player, Player, Player],
) -> None:
    ana, beto, carla = people
    room = create_room(ana.client)
    join_room(beto.client, room)
    beto.client.put(f"/rooms/{room['room_id']}/colour", json={"colour": "red"})
    assert delete_account(beto).status_code == 204

    # Nobody looked at the room in between.
    assert seated(join_room(carla.client, room))[:2] == [ana.id, carla.id]
    path = f"/rooms/{room['room_id']}/colour"
    assert carla.client.put(path, json={"colour": "red"}).status_code == 200


def test_a_room_whose_only_person_deleted_the_account_is_closed(
    people: tuple[Player, Player, Player],
) -> None:
    ana, beto, _ = people
    room = create_room(ana.client)
    assert delete_account(ana).status_code == 204

    for _ in range(2):
        response = beto.client.post("/rooms/join", json={"code": room["code"]})
        assert_error(response, 410, "room_closed")


def test_a_started_game_keeps_the_seat_of_a_deleted_host(
    people: tuple[Player, Player, Player], db: Database
) -> None:
    ana, beto, _ = people
    room = start_room(ana.client, beto.client)

    assert delete_account(ana).status_code == 204

    # By the link first: nobody looked at the room in between.
    after = join_room(beto.client, room)
    assert _get(beto, room).json() == after
    assert (after["host"], seated(after)[:2]) == (beto.id, [None, beto.id])
    assert db.fetch_one("SELECT count(*) FROM game_seats") == (3,)


def test_a_restarted_server_cleans_up(
    api: httpx.Client,
    make_client: Callable[..., httpx.Client],
    people: tuple[Player, Player, Player],
    db: Database,
) -> None:
    ana, beto, carla = people
    dani, eva = (new_player(api, make_client, name) for name in ("Dani", "Eva"))
    abandoned, fresh = create_room(ana.client), create_room(beto.client)
    empty = create_room(carla.client)
    forgotten, played = create_room(dani.client), create_room(eva.client)
    said = {"text": "¿Hay alguien?"}
    chat = dani.client.post(f"/games/{forgotten['room_id']}/chat", json=said)
    assert chat.status_code == 201, chat.text
    _leave(dani, forgotten)
    _leave(eva, played)
    db.execute(
        "UPDATE games SET updated_at = now() - "
        "CASE id WHEN %s THEN interval '25 hours' ELSE interval '23 hours' END",
        (abandoned["room_id"],),
    )
    db.execute(
        "UPDATE games SET finished_at = now() - interval '31 days', "
        "started_at = CASE id WHEN %s THEN now() END WHERE status = 'aborted'",
        (played["room_id"],),
    )
    # The only person of a room deletes the account: nobody is left to look at it.
    assert delete_account(carla).status_code == 204

    # Another server on the same database, as after a restart.
    restarted = LiveServer(server_environment(db.url))
    try:
        restarted.start()
        # Closing comes first, and forgetting last.
        _wait_until(db, "SELECT count(*) FROM games", (4,))
        assert db.fetch_one("SELECT count(*) FROM chat_messages") == (0,)
    finally:
        restarted.stop()

    assert_error(_get(ana, abandoned), 404, "not_found")
    assert _get(beto, fresh).json() == fresh
    for room, answer in (
        (abandoned, (410, "room_closed")),
        (empty, (410, "room_closed")),
        (forgotten, (404, "room_not_found")),
        # A game that started stays, for its history.
        (played, (410, "room_closed")),
    ):
        response = beto.client.post("/rooms/join", json={"code": room["code"]})
        assert_error(response, *answer)
