"""Rooms: of two requests at the same time, one wins and the other gets a typed error."""

from __future__ import annotations

from collections import Counter
from typing import TYPE_CHECKING, Any

import pytest

from tests.e2e.helpers import (
    at_once,
    create_room,
    delete_account,
    join_room,
    new_player,
    seated,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    import httpx

    from tests.e2e.helpers import Player
    from tests.e2e.stack import Database

ROUNDS = 4


@pytest.fixture
def people(api: httpx.Client, make_client: Callable[..., httpx.Client]) -> list[Player]:
    return [new_player(api, make_client) for _ in range(6)]


def _outcomes(responses: list[httpx.Response]) -> Counter[Any]:
    """Count the successes (True) and each error code."""
    return Counter(r.is_success or r.json()["error_code"] for r in responses)


def _join(who: Player, room: dict[str, Any]) -> Callable[[], httpx.Response]:
    return lambda: who.client.post("/rooms/join", json={"code": room["code"]})


def _put(
    who: Player, room: dict[str, Any], what: str, body: dict[str, Any]
) -> Callable[[], httpx.Response]:
    return lambda: who.client.put(f"/rooms/{room['room_id']}/{what}", json=body)


def _leave(who: Player, room: dict[str, Any]) -> Callable[[], httpx.Response]:
    return lambda: who.client.post(f"/rooms/{room['room_id']}/leave")


def test_the_last_place(people: list[Player]) -> None:
    host, friend, *others = people
    room = create_room(host.client, players=3)
    join_room(friend.client, room)

    responses = at_once(*(_join(who, room) for who in others))

    assert _outcomes(responses) == {True: 1, "room_full": 3}


def test_one_seat_and_one_colour(people: list[Player]) -> None:
    host, *friends = people[:3]
    room = create_room(host.client)
    for friend in friends:
        room = join_room(friend.client, room)
    for colour in ("red", "blue", "orange"):
        free = seated(room).index(None)
        seats = at_once(*(_put(f, room, "seat", {"seat": free}) for f in friends))
        colours = at_once(
            *(_put(f, room, "colour", {"colour": colour}) for f in friends)
        )
        assert _outcomes(seats) == {True: 1, "seat_not_available": 1}
        assert _outcomes(colours) == {True: 1, "colour_taken": 1}
        room = host.client.get(f"/rooms/{room['room_id']}").json()


def test_changes_at_once_all_count(people: list[Player]) -> None:
    host, *friends = people[:4]
    room = create_room(host.client)
    for friend in friends:
        room = join_room(friend.client, room)

    responses = at_once(*(_put(f, room, "ready", {"ready": True}) for f in friends))

    versions = sorted(response.json()["version"] for response in responses)
    assert versions == [room["version"] + n for n in (1, 2, 3)]
    after = host.client.get(f"/rooms/{room['room_id']}").json()
    assert [seat["occupant"]["ready"] for seat in after["seats"]] == [False] + [
        True
    ] * 3


def _start(who: Player, room: dict[str, Any]) -> Callable[[], httpx.Response]:
    return lambda: who.client.post(f"/rooms/{room['room_id']}/start")


def _ready_room(host: Player, friend: Player) -> dict[str, Any]:
    """Two people and a bot: all it takes to start."""
    room = create_room(host.client, players=3, bots="easy")
    join_room(friend.client, room)
    _put(friend, room, "ready", {"ready": True})()
    return _put(host, room, "seats/2/bot", {})().json()


def test_start_against_leave(
    api: httpx.Client, make_client: Callable[..., httpx.Client]
) -> None:
    for _ in range(ROUNDS):
        host, friend = (new_player(api, make_client) for _ in range(2))
        room = _ready_room(host, friend)

        responses = at_once(_start(host, room), _leave(friend, room))

        after = host.client.get(f"/rooms/{room['room_id']}").json()
        if responses[0].is_success:
            assert _outcomes(responses) == {True: 1, "room_started": 1}
            assert seated(after)[1] == friend.id
        else:
            assert _outcomes(responses) == {True: 1, "seats_empty": 1}
            assert after["game_id"] is None


def test_start_twice(people: list[Player]) -> None:
    host, friend = people[:2]
    room = _ready_room(host, friend)
    responses = at_once(*[_start(host, room)] * 3)
    assert _outcomes(responses) == {True: 1, "room_started": 2}


def test_start_against_joining_another_room(
    api: httpx.Client, make_client: Callable[..., httpx.Client], people: list[Player]
) -> None:
    other = create_room(people[0].client)
    for _ in range(ROUNDS):
        host, friend = (new_player(api, make_client) for _ in range(2))
        room = _ready_room(host, friend)

        responses = at_once(_start(host, room), _join(friend, other))

        # In the game or in the other room, never in both.
        lost = "already_playing" if responses[0].is_success else "seats_empty"
        assert _outcomes(responses) == {True: 1, lost: 1}
        assert friend.client.get("/games").json()["total"] == 1
        _leave(friend, other)()


def test_everybody_leavesat_once(people: list[Player], db: Database) -> None:
    for _ in range(ROUNDS):
        room = create_room(people[0].client)
        for friend in people[1:4]:
            join_room(friend.client, room)
        responses = at_once(*(_leave(who, room) for who in people[:4]))
        assert _outcomes(responses) == {True: 4}
    assert db.fetch_one("SELECT count(*) FROM games WHERE status = 'lobby'") == (0,)
    assert db.fetch_one("SELECT count(*) FROM game_seats") == (0,)


def test_one_person_in_two_roomsat_once(people: list[Player], db: Database) -> None:
    host, other_host, friend = people[:3]
    rooms = [create_room(host.client), create_room(other_host.client)]
    for _ in range(ROUNDS):
        responses = at_once(*(_join(friend, room) for room in rooms))
        assert _outcomes(responses) == {True: 2}
        seats = "SELECT count(*) FROM game_seats WHERE user_id = %s"
        assert db.fetch_one(seats, (friend.id,)) == (1,)


def test_two_people_swap_rooms(people: list[Player]) -> None:
    host, other_host, friend, other_friend = people[:4]
    first, second = create_room(host.client), create_room(other_host.client)
    for _ in range(ROUNDS):
        join_room(friend.client, first)
        join_room(other_friend.client, second)
        # Each needs both rooms: with locks in another order they would wait for ever.
        responses = at_once(_join(friend, second), _join(other_friend, first))
        assert _outcomes(responses) == {True: 2}


def test_the_host_leaves_while_the_next_one_deletes_the_account(
    api: httpx.Client, make_client: Callable[..., httpx.Client], people: list[Player]
) -> None:
    last = people[0]
    for _ in range(ROUNDS):
        host, heir = (new_player(api, make_client) for _ in range(2))
        room = create_room(host.client)
        join_room(heir.client, room)
        join_room(last.client, room)

        responses = at_once(_leave(host, room), lambda heir=heir: delete_account(heir))

        assert _outcomes(responses) == {True: 2}
        after = last.client.get(f"/rooms/{room['room_id']}").json()
        assert after["host"] == last.id
        assert seated(after) == [None, None, last.id, None]


def test_wrong_codes_at_once_cannot_pass_the_limit(people: list[Player]) -> None:
    room = {"code": "CDFGHJKM"}

    responses = []
    for _ in range(6):
        responses += at_once(*[_join(people[0], room)] * 6)

    assert _outcomes(responses) == {"room_not_found": 30, "too_many_wrong_codes": 6}
