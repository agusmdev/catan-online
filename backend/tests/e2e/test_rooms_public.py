"""Public rooms: who puts one in the list, who finds it there, and until when.

``test_spectators.py`` proves that the list does not tell the end of a game too early.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest

from tests.e2e.helpers import assert_error, create_room, join_room

if TYPE_CHECKING:
    from collections.abc import Callable

    import httpx

    from tests.e2e.helpers import Guest, RegisteredUser

    NewGuest = Callable[..., Guest]


def _public(
    host: httpx.Client, room: dict[str, Any], public: bool = True
) -> dict[str, Any]:
    path = f"/rooms/{room['room_id']}/public"
    response = host.put(path, json={"public": public})
    assert response.status_code == 200, response.text
    return response.json()


def _open(host: httpx.Client, **settings: Any) -> dict[str, Any]:
    room = create_room(host, **settings)
    _public(host, room)
    return room


def _page(reader: httpx.Client, **params: Any) -> dict[str, Any]:
    response = reader.get("/rooms/public", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def _codes(reader: httpx.Client, *, started: bool) -> list[str]:
    return [room["code"] for room in _page(reader, started=started)["items"]]


def _fill_with_bots(host: httpx.Client, room: dict[str, Any], *seats: int) -> None:
    for seat in seats:
        response = host.put(f"/rooms/{room['room_id']}/seats/{seat}/bot", json={})
        assert response.status_code == 200, response.text


def _start(host: httpx.Client, room: dict[str, Any]) -> None:
    response = host.post(f"/rooms/{room['room_id']}/start")
    assert response.status_code == 200, response.text


def test_from_the_list_to_a_seat_and_to_the_game(new_guest: NewGuest) -> None:
    ana, beto, carla = (new_guest(name) for name in ("Ana", "Beto", "Carla"))
    room = create_room(ana.client, players=3, bots="easy")
    assert _codes(beto.client, started=False) == []

    answer = _public(ana.client, room)
    assert (answer["public"], answer["allowed"]) == (True, True)
    _fill_with_bots(ana.client, room, 1, 2)
    [found] = _page(beto.client, started=False)["items"]
    assert found.pop("host")["display_name"] == "Ana"
    assert found == {
        "code": room["code"],
        "others": [],
        "bots": 2,
        "board": "variable",
        "expansion": None,
        "players": 3,
        "turn_seconds": 90,
    }
    assert _codes(beto.client, started=True) == []

    join_room(beto.client, room)  # In the place of a bot.
    [found] = _page(carla.client, started=False)["items"]
    assert [person["display_name"] for person in found["others"]] == ["Beto"]
    path = f"/rooms/{room['room_id']}"
    assert beto.client.get(f"{path}/spectators").json()["public"] is True
    beto.client.put(f"{path}/ready", json={"ready": True})
    _start(ana.client, room)

    # Now it is for who wants to watch, and not for the people at the table.
    assert _codes(carla.client, started=False) == []
    assert _codes(carla.client, started=True) == [room["code"]]
    assert _codes(ana.client, started=True) == []
    watch = carla.client.post("/rooms/watch", json={"code": room["code"]})
    assert watch.status_code == 200, watch.text

    # Who leaves the game may watch it as anybody else.
    assert beto.client.post(f"/games/{room['room_id']}/leave").status_code == 200
    assert _codes(beto.client, started=True) == [room["code"]]

    # Without spectators there is nothing to do there.
    ana.client.put(f"{path}/spectators", json={"allowed": False})
    assert _codes(carla.client, started=True) == []


def test_only_the_host_and_only_before_the_start(new_guest: NewGuest) -> None:
    ana, beto, carla = (new_guest(name) for name in ("Ana", "Beto", "Carla"))
    room = create_room(ana.client, players=3, bots="easy")
    path = f"/rooms/{room['room_id']}"
    choice = {"public": True}
    join_room(beto.client, room)
    refused = beto.client.put(f"{path}/public", json=choice)
    assert_error(refused, 403, "not_room_host")
    missing = carla.client.put(f"{path}/public", json=choice)
    assert_error(missing, 404, "not_found")

    # Everybody agrees again, and only when something changed.
    beto.client.put(f"{path}/ready", json={"ready": True})
    _public(ana.client, room)
    assert ana.client.get(path).json()["seats"][1]["occupant"]["ready"] is False
    beto.client.put(f"{path}/ready", json={"ready": True})
    _public(ana.client, room)
    assert ana.client.get(path).json()["seats"][1]["occupant"]["ready"] is True

    # Out of the list again. Spectators are a choice of their own.
    answer = _public(ana.client, room, public=False)
    assert (answer["public"], answer["allowed"]) == (False, True)
    assert _codes(carla.client, started=False) == []

    beto.client.put(f"{path}/ready", json={"ready": True})
    _fill_with_bots(ana.client, room, 2)
    _start(ana.client, room)
    late = ana.client.put(f"{path}/public", json=choice)
    assert_error(late, 409, "room_started")
    assert _codes(carla.client, started=True) == []


def test_who_does_not_find_a_room(
    register_user: Callable[..., RegisteredUser], new_guest: NewGuest
) -> None:
    ana, beto, carla = (register_user(display_name=n) for n in ("Ana", "Beto", "Carla"))
    dora = new_guest("Dora")
    room = _open(ana.client, players=3)
    readers = (beto, carla, dora)
    assert all(_codes(who.client, started=False) == [room["code"]] for who in readers)
    assert _codes(ana.client, started=False) == []  # It is among their own games.

    # A block works both ways, and only for these two.
    ana.client.put(f"/blocks/{beto.id}")
    carla.client.put(f"/blocks/{ana.id}")
    assert _codes(beto.client, started=False) == []
    assert _codes(carla.client, started=False) == []
    assert _codes(dora.client, started=False) == [room["code"]]

    # Nor whom the host took out.
    join_room(dora.client, room)
    ana.client.delete(f"/rooms/{room['room_id']}/players/{dora.id}")
    assert _codes(dora.client, started=False) == []


def test_a_full_or_closed_room_is_not_in_the_list(new_guest: NewGuest) -> None:
    ana, beto, carla, dora = (new_guest(f"Guest {n}") for n in range(4))
    room = _open(ana.client, players=3)
    for friend in (beto, carla):
        join_room(friend.client, room)
    assert _codes(dora.client, started=False) == []
    carla.client.post(f"/rooms/{room['room_id']}/leave")
    assert _codes(dora.client, started=False) == [room["code"]]
    ana.client.delete(f"/rooms/{room['room_id']}")
    assert _codes(dora.client, started=False) == []


@pytest.mark.parametrize("started", [False, True])
def test_the_newest_first_in_pages(new_guest: NewGuest, started: bool) -> None:
    hosts = [new_guest(f"Host {n}") for n in range(3)]
    reader = new_guest("Reader").client
    codes = []
    for host in hosts:
        room = _open(host.client, players=3, bots="easy")
        if started:
            _fill_with_bots(host.client, room, 1, 2)
            _start(host.client, room)
        codes.insert(0, room["code"])
    first = _page(reader, started=started, size=2)
    assert [room["code"] for room in first["items"]] == codes[:2]
    assert (first["total"], first["pages"]) == (3, 2)
    second = _page(reader, started=started, size=2, page=2)
    assert [room["code"] for room in second["items"]] == codes[2:]


def test_a_rematch_starts_out_of_the_list(new_guest: NewGuest, db: Any) -> None:
    ana, beto = new_guest("Ana"), new_guest("Beto")
    room = _open(ana.client, players=3, bots="easy")
    _fill_with_bots(ana.client, room, 1, 2)
    _start(ana.client, room)
    db.execute(
        "UPDATE games SET status = 'aborted', finished_at = now(), deadline = NULL, "
        "awaited_seats = '{}', empty_since = NULL, invite_code = NULL, "
        "closed_code = invite_code WHERE id = %s",
        (room["room_id"],),
    )
    again = ana.client.post(f"/rooms/{room['room_id']}/rematch")
    assert again.status_code == 200, again.text
    assert _codes(beto.client, started=False) == []


def test_it_needs_a_session_and_a_choice(
    api: httpx.Client, new_guest: NewGuest
) -> None:
    refused = api.get("/rooms/public", params={"started": False})
    assert refused.status_code == 401
    unclear = new_guest().client.get("/rooms/public")
    assert_error(unclear, 422, "validation_error")
