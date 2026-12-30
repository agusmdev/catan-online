"""Blocks: what they stop, and that the blocked person does not notice."""

from __future__ import annotations

import time
import uuid
from typing import TYPE_CHECKING, Any

import pytest

from tests.e2e.helpers import (
    assert_error,
    at_once,
    befriend,
    create_room,
    join_room,
    seated,
)
from tests.e2e.stack import PATIENCE_S

if TYPE_CHECKING:
    from collections.abc import Callable

    import httpx

    from tests.e2e.helpers import Guest, RegisteredUser
    from tests.e2e.stack import Database

    Register = Callable[..., RegisteredUser]


@pytest.fixture
def ana(register_user: Register) -> RegisteredUser:
    return register_user(display_name="Ana")


@pytest.fixture
def beto(register_user: Register) -> RegisteredUser:
    return register_user(display_name="Beto")


def _block(who: RegisteredUser, whom: RegisteredUser | Guest) -> dict[str, Any]:
    response = who.client.put(f"/blocks/{whom.id}")
    assert response.status_code == 200, response.text
    return response.json()


def _ask(who: RegisteredUser, whom: RegisteredUser) -> httpx.Response:
    code = whom.client.get("/friends/code").json()["code"]
    return who.client.post("/friends/requests", json={"code": code})


def _items(who: RegisteredUser, path: str, **params: str) -> list[Any]:
    response = who.client.get(path, params=params)
    assert response.status_code == 200, response.text
    return response.json()["items"]


def _requests(who: RegisteredUser, direction: str) -> list[str]:
    found = _items(who, "/friends/requests", direction=direction)
    return [request["player"]["id"] for request in found]


def test_block_list_and_unblock(
    ana: RegisteredUser, beto: RegisteredUser, new_guest: Callable[..., Guest], db: Any
) -> None:
    guest = new_guest()
    first = _block(ana, beto)
    assert first["player"] == ana.client.get(f"/users/{beto.id}").json()
    assert _block(ana, beto) == first  # Again is the same as once.
    _block(ana, guest)

    blocked = [item["player"]["id"] for item in _items(ana, "/blocks")]
    assert blocked == [guest.id, beto.id]
    assert _items(beto, "/blocks") == []

    for _ in range(2):
        assert ana.client.delete(f"/blocks/{beto.id}").status_code == 204
    assert [item["player"]["id"] for item in _items(ana, "/blocks")] == [guest.id]

    own = ana.client.put(f"/blocks/{ana.id}")
    assert_error(own, 409, "cannot_block_yourself")
    unknown = ana.client.put(f"/blocks/{uuid.uuid4()}")
    assert_error(unknown, 404, "person_not_found")
    as_guest = guest.client.put(f"/blocks/{ana.id}")
    assert_error(as_guest, 403, "registration_required")

    db.execute(
        'WITH u AS (INSERT INTO "user" (id, display_name, avatar, is_active, '
        "created_at, updated_at) SELECT gen_random_uuid(), 'Nadie', 'lion', true, "
        "now(), now() FROM generate_series(1, 199) RETURNING id) "
        "INSERT INTO blocks SELECT %s, id, now(), now() FROM u",
        (ana.id,),
    )
    full = ana.client.put(f"/blocks/{beto.id}")
    assert_error(full, 409, "block_limit_reached")


def test_the_blocked_person_sees_a_request_without_an_answer(
    ana: RegisteredUser, beto: RegisteredUser, register_user: Register
) -> None:
    """Ana blocked Beto, and Caro only does not answer. Beto asks both."""
    caro = register_user(display_name="Caro")
    _block(ana, beto)

    answers = [_ask(beto, whom) for whom in (ana, caro)]

    assert [a.status_code for a in answers] == [200, 200]
    assert [a.json()["status"] for a in answers] == ["asked", "asked"]
    assert _requests(beto, "sent") == [caro.id, ana.id]
    assert (_requests(ana, "received"), _requests(caro, "received")) == ([], [beto.id])
    assert _ask(beto, ana).json()["status"] == "asked"

    # Ana knows why she cannot ask, and nothing makes them friends meanwhile.
    assert_error(_ask(ana, beto), 409, "person_blocked")
    accept = ana.client.post(f"/friends/requests/{beto.id}/accept")
    assert_error(accept, 404, "person_not_found")

    ana.client.delete(f"/blocks/{beto.id}")
    assert _requests(ana, "received") == [beto.id]


def test_a_block_ends_what_there_was(
    ana: RegisteredUser, beto: RegisteredUser, register_user: Register
) -> None:
    befriend(ana.client, beto.client)
    room = create_room(beto.client)
    invite = {"room_id": room["room_id"], "user_id": ana.id}
    invitation = beto.client.post("/friends/invitations", json=invite).json()
    assert len(_items(ana, "/friends/invitations", direction="received")) == 1

    _block(ana, beto)

    assert _items(ana, "/friends") == _items(beto, "/friends") == []
    assert _items(ana, "/friends/invitations", direction="received") == []
    accept = ana.client.post(f"/friends/invitations/{invitation['id']}/accept")
    assert_error(accept, 404, "invitation_not_found")
    # The answers of somebody who is no longer a friend, whatever the reason.
    again = beto.client.post("/friends/invitations", json=invite)
    assert_error(again, 409, "not_friends")
    assert_error(_ask(beto, ana), 409, "friend_request_too_soon")

    # The blocker's own request goes away too.
    caro = register_user(display_name="Caro")
    _ask(ana, caro)
    _block(ana, caro)
    assert _requests(ana, "sent") == _requests(caro, "received") == []


def test_a_block_against_a_request(ana: RegisteredUser, beto: RegisteredUser) -> None:
    """In any order, Ana sees nothing, and there is no friendship."""
    code = ana.client.get("/friends/code").json()["code"]
    for _ in range(4):
        responses = at_once(
            lambda: ana.client.put(f"/blocks/{beto.id}"),
            lambda: beto.client.post("/friends/requests", json={"code": code}),
        )
        assert [r.status_code for r in responses] == [200, 200]
        assert _requests(ana, "received") == []
        assert _requests(beto, "sent") == [ana.id]
        ana.client.delete(f"/blocks/{beto.id}")


def test_a_private_room_of_a_third_person_is_open_to_both(
    ana: RegisteredUser, beto: RegisteredUser, new_guest: Callable[..., Guest]
) -> None:
    _block(ana, beto)
    host = new_guest()
    room = create_room(host.client)
    join_room(beto.client, room)

    # Ana can see that Beto is there before entering.
    preview = ana.client.post("/rooms/preview", json={"code": room["code"]})
    assert "Beto" in preview.text
    assert seated(join_room(ana.client, room)) == [host.id, beto.id, ana.id, None]


# --- The ranked queue --------------------------------------------------------


def _queue(db: Database, person: RegisteredUser, waited: float = 0) -> None:
    assert person.client.post("/queue").status_code == 200
    _wait(db, person, waited)


def _wait(db: Database, person: RegisteredUser, seconds: float) -> None:
    db.execute(
        "UPDATE queue_entries SET joined_at = joined_at - %s * interval '1 second' "
        "WHERE user_id = %s",
        (seconds, person.id),
    )


def _tables(db: Database) -> list[set[str]]:
    rows = db.fetch_all(
        "SELECT array_agg(user_id::text) FROM game_seats JOIN games ON id = game_id "
        "WHERE kind = 'ranked' GROUP BY game_id"
    )
    return [set(row[0]) for row in rows]


def _until_a_game(db: Database) -> set[str]:
    deadline = time.monotonic() + PATIENCE_S
    while not (tables := _tables(db)):
        assert time.monotonic() < deadline, "no game started"
        time.sleep(0.05)
    (table,) = tables
    return table


@pytest.mark.parametrize("blocker_first", [True, False])
def test_the_queue_finds_other_company(
    ana: RegisteredUser,
    beto: RegisteredUser,
    register_user: Register,
    open_socket: Callable[..., Any],
    db: Database,
    blocker_first: bool,
) -> None:
    """Four are here, but Ana blocked Beto. The fifth makes a table without one of them,
    although the two are neighbours by rating."""
    others = [register_user() for _ in range(3)]
    for person in (ana, beto, *others):
        open_socket(person)
    _block(ana, beto)
    first, second = (ana, beto) if blocker_first else (beto, ana)
    for person in (first, second, *others[:2]):
        _queue(db, person)
    time.sleep(2.2)  # Two rounds of the queue.
    assert _tables(db) == []

    _queue(db, others[2])

    table = _until_a_game(db)
    assert {person.id for person in others} < table
    assert len(table & {ana.id, beto.id}) == 1


def test_a_block_does_not_stop_the_only_table(
    ana: RegisteredUser,
    beto: RegisteredUser,
    register_user: Register,
    open_socket: Callable[..., Any],
    db: Database,
) -> None:
    """Three are here for long, and nobody else comes."""
    people = [ana, beto, register_user()]
    _block(beto, ana)
    for person in people:
        open_socket(person)
        _queue(db, person, 40)
    _wait(db, ana, 20)  # Both of them must have waited a minute.
    time.sleep(2.2)
    assert _tables(db) == []

    _wait(db, beto, 20)

    assert _until_a_game(db) == {person.id for person in people}
