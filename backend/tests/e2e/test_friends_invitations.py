"""Invitations of friends to a waiting room."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest

from tests.e2e.helpers import (
    ROOM_SETTINGS,
    assert_error,
    at_once,
    befriend,
    create_room,
    join_room,
    seated,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    import httpx

    from tests.e2e.helpers import Guest, RegisteredUser
    from tests.e2e.stack import Database


@pytest.fixture
def friends(register_user: Callable[..., RegisteredUser]) -> list[RegisteredUser]:
    """Ana, who is a friend of Beto and of Caro."""
    ana, beto, caro = (register_user(display_name=n) for n in ("Ana", "Beto", "Caro"))
    befriend(ana.client, beto.client)
    befriend(ana.client, caro.client)
    return [ana, beto, caro]


def _invite(
    who: RegisteredUser | Guest, whom: RegisteredUser, room: dict[str, Any]
) -> httpx.Response:
    body = {"room_id": room["room_id"], "user_id": whom.id}
    return who.client.post("/friends/invitations", json=body)


def _open(who: RegisteredUser, direction: str = "received") -> list[Any]:
    response = who.client.get("/friends/invitations", params={"direction": direction})
    assert response.status_code == 200, response.text
    return response.json()["items"]


def _answer(who: RegisteredUser, invitation: Any, answer: str) -> httpx.Response:
    return who.client.post(f"/friends/invitations/{invitation['id']}/{answer}")


def test_invite_and_accept(friends: list[RegisteredUser]) -> None:
    ana, beto, _ = friends
    room = create_room(ana.client)

    invited = _invite(ana, beto, room)

    assert invited.status_code == 200, invited.text
    assert invited.json()["player"]["id"] == beto.id
    (invitation,) = _open(beto)
    assert invitation["player"]["id"] == ana.id
    assert (invitation["settings"], invitation["people"]) == (ROOM_SETTINGS, 1)
    assert _open(ana, "sent") == [invited.json()]
    # With these somebody could enter or watch without accepting.
    text = beto.client.get("/friends/invitations").text
    assert room["code"] not in text
    assert room["room_id"] not in text
    # Again is the same as once.
    assert _invite(ana, beto, room).json() == invited.json()

    # It takes the friend out of the room where they waited, like a code.
    own = create_room(beto.client)
    entered = _answer(beto, invitation, "accept")
    assert entered.status_code == 200, entered.text
    assert seated(entered.json()) == [ana.id, beto.id, None, None]
    assert beto.client.get(f"/rooms/{own['room_id']}").status_code == 404
    assert _open(beto) == _open(ana, "sent") == []
    assert _answer(beto, invitation, "accept").json()["room_id"] == room["room_id"]
    assert_error(_answer(beto, invitation, "decline"), 404, "invitation_not_found")
    assert_error(_invite(ana, beto, room), 409, "already_in_room")


def test_decline(friends: list[RegisteredUser]) -> None:
    ana, beto, caro = friends
    room = create_room(ana.client)
    invitation = _invite(ana, beto, room).json()

    assert_error(_answer(caro, invitation, "accept"), 404, "invitation_not_found")
    assert_error(_answer(caro, invitation, "decline"), 404, "invitation_not_found")
    assert _answer(beto, invitation, "decline").status_code == 204
    assert _open(beto) == _open(ana, "sent") == []
    assert_error(_answer(beto, invitation, "accept"), 404, "invitation_not_found")
    assert_error(_invite(ana, beto, room), 409, "invitation_declined")


def test_who_may_invite(
    friends: list[RegisteredUser], new_guest: Callable[..., Guest]
) -> None:
    ana, beto, caro = friends
    room = create_room(ana.client)
    assert_error(_invite(beto, ana, room), 404, "not_found")
    guest = new_guest()
    join_room(guest.client, room)
    assert_error(_invite(guest, beto, room), 403, "registration_required")
    join_room(beto.client, room)
    assert_error(_invite(beto, caro, room), 409, "not_friends")
    # Any member may, not only the host.
    befriend(beto.client, caro.client)
    assert _invite(beto, caro, room).is_success
    # The invitation goes with the friendship, and with the person who sent it.
    (invitation,) = _open(caro)
    beto.client.post(f"/rooms/{room['room_id']}/leave")
    assert _open(caro) == []
    assert_error(_answer(caro, invitation, "accept"), 404, "invitation_not_found")
    _invite(ana, caro, room)
    assert len(_open(caro)) == 1
    caro.client.delete(f"/friends/{ana.id}")
    assert _open(caro) == []


def test_it_ends_with_the_room(
    friends: list[RegisteredUser], new_guest: Callable[..., Guest], db: Database
) -> None:
    ana, beto, caro = friends
    room = create_room(ana.client, players=3, bots="easy")
    path = f"/rooms/{room['room_id']}"
    invitation = _invite(ana, beto, room).json()

    # Bots make place for people, so the room is not full.
    for seat in (1, 2):
        ana.client.put(f"{path}/seats/{seat}/bot", json={})
    assert len(_open(beto)) == 1
    guests = [new_guest(), new_guest()]
    for guest in guests:
        join_room(guest.client, room)
    assert _open(beto) == _open(ana, "sent") == []
    assert_error(_answer(beto, invitation, "accept"), 409, "room_full")
    assert_error(_invite(ana, caro, room), 409, "room_full")

    guests[0].client.post(f"{path}/leave")
    ana.client.put(f"{path}/seats/1/bot", json={})
    guests[1].client.put(f"{path}/ready", json={"ready": True})
    assert len(_open(beto)) == 1
    assert ana.client.post(f"{path}/start").status_code == 200
    assert _open(beto) == []
    assert_error(_answer(beto, invitation, "accept"), 409, "room_started")
    assert_error(_invite(ana, caro, room), 409, "room_started")

    db.execute("TRUNCATE games CASCADE")  # Also what its bot has played by now.
    room = create_room(ana.client)
    closed = _invite(ana, beto, room).json()
    ana.client.delete(f"/rooms/{room['room_id']}")
    assert _open(beto) == []
    assert_error(_answer(beto, closed, "accept"), 404, "invitation_not_found")


def test_it_lasts_an_hour(friends: list[RegisteredUser], db: Database) -> None:
    ana, beto, _ = friends
    room = create_room(ana.client)
    invitation = _invite(ana, beto, room).json()
    earlier = "UPDATE room_invitations SET sent_at = now() - %s::interval"
    db.execute(earlier, ("59 minutes",))
    assert len(_open(beto)) == 1
    db.execute(earlier, ("61 minutes",))
    assert _open(beto) == []
    assert_error(_answer(beto, invitation, "accept"), 404, "invitation_not_found")
    # A new one is possible.
    assert _invite(ana, beto, room).is_success
    assert len(_open(beto)) == 1


def test_a_limit_per_hour(friends: list[RegisteredUser], db: Database) -> None:
    """Two friends in turn replace each other's invitation, and each one counts."""
    ana, beto, caro = friends
    befriend(beto.client, caro.client)
    room = create_room(ana.client)
    join_room(beto.client, room)
    for _ in range(2):
        for who in (ana, beto):
            assert _invite(who, caro, room).status_code == 200
        assert _invite(beto, caro, room).status_code == 200  # Again does not count.
    # The other 28 of each.
    db.execute(
        "INSERT INTO room_attempts (id, kind, client_address, user_id, created_at, "
        "updated_at) SELECT gen_random_uuid(), kind, client_address, user_id, "
        "created_at, updated_at FROM room_attempts, generate_series(1, 14) "
        "WHERE kind::text = 'invite'"
    )

    assert_error(_invite(ana, caro, room), 429, "invitation_limit_reached")
    # With one less, Ana's takes the place of Beto's, who cannot send another.
    db.execute(
        "DELETE FROM room_attempts WHERE id = (SELECT id FROM room_attempts "
        "WHERE user_id = %s AND kind::text = 'invite' LIMIT 1)",
        (ana.id,),
    )
    assert _invite(ana, caro, room).status_code == 200
    assert_error(_invite(beto, caro, room), 429, "invitation_limit_reached")
    assert len(_open(caro)) == 1
    # Other limits count for themselves.
    assert create_room(beto.client)
    join_room(beto.client, room)

    db.execute("UPDATE room_attempts SET created_at = now() - interval '61 minutes'")
    assert _invite(beto, caro, room).status_code == 200


def test_only_the_host_brings_a_removed_person_back(
    friends: list[RegisteredUser],
) -> None:
    ana, beto, caro = friends
    befriend(beto.client, caro.client)
    room = create_room(ana.client)
    path = f"/rooms/{room['room_id']}"
    join_room(beto.client, room)
    _invite(beto, caro, room)
    join_room(caro.client, room)
    assert ana.client.delete(f"{path}/players/{caro.id}").status_code == 200
    # The invitation from before does not work any more, so nobody sees it.
    assert _open(caro) == _open(beto, "sent") == []

    assert_error(_invite(beto, caro, room), 409, "only_host_can_invite")
    assert _open(caro) == []
    assert len(ana.client.get(f"{path}/removed").json()) == 1

    # The host changed their mind: now the friends may invite them again too.
    assert _invite(ana, caro, room).status_code == 200
    assert ana.client.get(f"{path}/removed").json() == []
    assert _invite(beto, caro, room).status_code == 200
    (invitation,) = _open(caro)
    entered = _answer(caro, invitation, "accept")
    assert entered.status_code == 200, entered.text
    assert seated(entered.json()) == [ana.id, beto.id, caro.id, None]


def test_an_invitation_that_fails_lets_nobody_back(
    friends: list[RegisteredUser],
) -> None:
    ana, beto, _ = friends
    room = create_room(ana.client)
    path = f"/rooms/{room['room_id']}"
    _answer(beto, _invite(ana, beto, room).json(), "decline")
    join_room(beto.client, room)
    ana.client.delete(f"{path}/players/{beto.id}")

    assert_error(_invite(ana, beto, room), 409, "invitation_declined")

    assert len(ana.client.get(f"{path}/removed").json()) == 1


def test_two_friends_accept_the_last_seat_at_once(
    friends: list[RegisteredUser], new_guest: Callable[..., Guest]
) -> None:
    ana, beto, caro = friends
    for _ in range(3):
        room = create_room(ana.client, players=3)
        join_room(new_guest().client, room)
        invitations = [(who, _invite(ana, who, room).json()) for who in (beto, caro)]
        responses = at_once(
            *(lambda who=who, i=i: _answer(who, i, "accept") for who, i in invitations)
        )
        assert sorted(r.status_code for r in responses) == [200, 409]
        lost = next(r for r in responses if not r.is_success)
        assert_error(lost, 409, "room_full")


def test_one_friend_is_invited_twice_at_once(friends: list[RegisteredUser]) -> None:
    ana, beto, caro = friends
    befriend(beto.client, caro.client)
    room = create_room(ana.client)
    join_room(beto.client, room)
    responses = at_once(*(lambda w=w: _invite(w, caro, room) for w in (ana, beto)))
    assert all(r.is_success for r in responses)
    assert len(_open(caro)) == 1
