"""Friends: requests, answers, codes, limits, the list, and crossing requests."""

from __future__ import annotations

import time
from collections import Counter
from typing import TYPE_CHECKING, Any

import httpx
import pytest

from tests.e2e.helpers import (
    DEFAULT_PASSWORD,
    assert_error,
    at_once,
    befriend,
    create_game,
    create_room,
    deactivate_user,
    delete_account,
    join_room,
    start_room,
    unique_email,
)
from tests.e2e.sockets import SocketClient
from tests.e2e.stack import PATIENCE_S, LiveServer, alert_environment

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.e2e.helpers import Guest, RegisteredUser
    from tests.e2e.stack import Database, ServerLogView

ROUNDS = 4


@pytest.fixture
def ana(register_user: Callable[..., RegisteredUser]) -> RegisteredUser:
    return register_user(display_name="Ana")


@pytest.fixture
def beto(register_user: Callable[..., RegisteredUser]) -> RegisteredUser:
    return register_user(display_name="Beto")


def _code(who: RegisteredUser) -> str:
    return who.client.get("/friends/code").json()["code"]


def _ask(who: RegisteredUser, whom: RegisteredUser) -> httpx.Response:
    return who.client.post("/friends/requests", json={"code": _code(whom)})


def _answer(who: RegisteredUser, whom: RegisteredUser, answer: str) -> httpx.Response:
    return who.client.post(f"/friends/requests/{whom.id}/{answer}")


def _friends(who: RegisteredUser, **params: Any) -> list[str]:
    response = who.client.get("/friends", params=params)
    assert response.status_code == 200, response.text
    return [friend["player"]["display_name"] for friend in response.json()["items"]]


def _requests(who: RegisteredUser, direction: str) -> list[str]:
    response = who.client.get("/friends/requests", params={"direction": direction})
    assert response.status_code == 200, response.text
    return [request["player"]["id"] for request in response.json()["items"]]


def test_ask_and_accept(
    ana: RegisteredUser, beto: RegisteredUser, server_log: ServerLogView
) -> None:
    asked = _ask(ana, beto)

    profile = ana.client.get(f"/users/{beto.id}").json()
    assert asked.json() == {"player": profile, "status": "asked"}
    assert server_log.wide_event_for(asked)["action"] == "ask"
    assert (_requests(ana, "sent"), _requests(ana, "received")) == ([beto.id], [])
    assert (_requests(beto, "sent"), _requests(beto, "received")) == ([], [ana.id])
    assert _friends(ana) == _friends(beto) == []

    # Asking again changes nothing, and only the other one can accept.
    assert _ask(ana, beto).json()["status"] == "asked"
    assert_error(_answer(ana, beto, "accept"), 404, "friend_request_not_found")

    for _ in range(2):  # The second click finds a friend already.
        accepted = _answer(beto, ana, "accept")
        assert accepted.json()["status"] == "friends"
    assert (_friends(ana), _friends(beto)) == (["Beto"], ["Ana"])
    assert _requests(ana, "sent") == _requests(beto, "received") == []
    assert _ask(beto, ana).json()["status"] == "friends"


def test_asking_back_is_accepting(ana: RegisteredUser, beto: RegisteredUser) -> None:
    _ask(ana, beto)
    assert _ask(beto, ana).json()["status"] == "friends"
    assert _friends(ana) == ["Beto"]


def test_decline_makes_the_other_wait(
    ana: RegisteredUser, beto: RegisteredUser, db: Database
) -> None:
    _ask(ana, beto)
    assert _answer(beto, ana, "decline").status_code == 204
    assert _requests(ana, "sent") == _requests(beto, "received") == []
    assert_error(_answer(beto, ana, "decline"), 404, "friend_request_not_found")
    assert_error(_answer(beto, ana, "accept"), 404, "friend_request_not_found")
    assert_error(_ask(ana, beto), 409, "friend_request_too_soon")

    # The wait is 30 days.
    refused = "UPDATE friendships SET refused_at = now() - %s::interval"
    db.execute(refused, ("29 days",))
    assert_error(_ask(ana, beto), 409, "friend_request_too_soon")
    db.execute(refused, ("31 days",))
    assert _ask(ana, beto).json()["status"] == "asked"

    # Who declined may change their mind at once.
    _answer(beto, ana, "decline")
    assert _ask(beto, ana).json()["status"] == "asked"
    assert _answer(ana, beto, "accept").json()["status"] == "friends"


def test_withdraw(ana: RegisteredUser, beto: RegisteredUser, db: Database) -> None:
    _ask(ana, beto)
    path = f"/friends/requests/{beto.id}"
    not_mine = beto.client.delete(f"/friends/requests/{ana.id}")
    assert_error(not_mine, 404, "friend_request_not_found")
    assert ana.client.delete(path).status_code == 204
    assert_error(ana.client.delete(path), 404, "friend_request_not_found")
    assert _requests(beto, "received") == []

    # Not again and again: each request would tell the other person.
    assert_error(_ask(ana, beto), 409, "friend_request_too_soon")
    db.execute("UPDATE friendships SET asked_at = now() - interval '25 hours'")
    assert _ask(ana, beto).json()["status"] == "asked"


def test_remove(ana: RegisteredUser, beto: RegisteredUser) -> None:
    befriend(ana.client, beto.client)
    assert ana.client.delete(f"/friends/{beto.id}").status_code == 204
    assert _friends(ana) == _friends(beto) == []
    assert_error(ana.client.delete(f"/friends/{beto.id}"), 409, "not_friends")
    # The one who was removed waits. The other one does not.
    assert_error(_ask(beto, ana), 409, "friend_request_too_soon")
    assert _ask(ana, beto).json()["status"] == "asked"


def test_people_who_shared_a_room_or_a_game(
    ana: RegisteredUser, beto: RegisteredUser, db: Database
) -> None:
    def ask(who: RegisteredUser, whom: RegisteredUser) -> httpx.Response:
        return who.client.post("/friends/requests", json={"user_id": whom.id})

    assert_error(ask(ana, beto), 403, "no_shared_game")
    room = create_room(ana.client)
    join_room(beto.client, room)
    assert ask(ana, beto).json()["status"] == "asked"
    beto.client.post(f"/rooms/{room['room_id']}/leave")
    # Who was asked may always ask back.
    assert ask(beto, ana).json()["status"] == "friends"

    beto.client.delete(f"/friends/{ana.id}")
    assert_error(ask(beto, ana), 403, "no_shared_game")
    create_game(db, ana.id, beto.id, status="finished", kind="ranked")
    assert ask(beto, ana).json()["status"] == "asked"


def test_the_friend_code(ana: RegisteredUser, beto: RegisteredUser) -> None:
    code = _code(ana)
    assert len(code) == 12
    assert _code(ana) == code
    typed = f" {code[:4]}-{code[4:8]}-{code[8:]} ".lower()
    found = beto.client.post("/friends/code/lookup", json={"code": typed})
    assert found.json() == beto.client.get(f"/users/{ana.id}").json()
    own = ana.client.post("/friends/requests", json={"code": code})
    assert_error(own, 409, "cannot_befriend_yourself")

    renewed = ana.client.post("/friends/code").json()["code"]
    assert renewed != code
    assert _code(ana) == renewed
    for path in ("/friends/code/lookup", "/friends/requests"):
        old = beto.client.post(path, json={"code": code})
        assert_error(old, 404, "friend_code_not_found")


@pytest.mark.parametrize("both", [True, False])
def test_a_request_names_one_person(auth_client: httpx.Client, both: bool) -> None:
    user_id = "00000000-0000-4000-8000-000000000001"
    body = {"code": "CDFG", "user_id": user_id} if both else {}
    response = auth_client.post("/friends/requests", json=body)
    assert_error(response, 422, "validation_error")


def test_guests_have_no_friends(
    ana: RegisteredUser, new_guest: Callable[..., Guest]
) -> None:
    guest = new_guest()
    for method, path in [
        ("GET", "/friends"),
        ("GET", "/friends/code"),
        ("GET", "/friends/invitations"),
        ("POST", "/friends/code"),
    ]:
        refused = guest.client.request(method, path)
        assert_error(refused, 403, "registration_required")
    join_room(guest.client, create_room(ana.client))
    ask = {"user_id": guest.id}
    refused = ana.client.post("/friends/requests", json=ask)
    assert_error(refused, 409, "person_is_guest")

    account = {"email": unique_email(), "raw_password": "correct-horse-battery"}
    registered = guest.client.post("/auth/guest/register", json=account)
    guest.client.headers["Authorization"] = f"Bearer {registered.json()['id']}"
    assert guest.client.get("/friends").json()["total"] == 0
    assert ana.client.post("/friends/requests", json=ask).json()["status"] == "asked"


def test_people_who_are_gone(
    ana: RegisteredUser, beto: RegisteredUser, db: Database
) -> None:
    code = _code(beto)
    befriend(ana.client, beto.client)
    deactivate_user(db, beto.id)
    assert _friends(ana) == []
    ask = ana.client.post("/friends/requests", json={"code": code})
    assert_error(ask, 404, "friend_code_not_found")
    ask = ana.client.post("/friends/requests", json={"user_id": beto.id})
    assert_error(ask, 404, "person_not_found")

    db.execute('UPDATE "user" SET is_active = true')
    assert _friends(ana) == ["Beto"]
    assert delete_account(beto).status_code == 204
    assert _friends(ana) == []
    ask = ana.client.post("/friends/requests", json={"user_id": beto.id})
    assert_error(ask, 404, "person_not_found")


def _add_people(db: Database, asked_by: str, status: str, asked: str, n: int) -> None:
    """Insert people to whom a user sent a request this long ago."""
    db.execute(
        'WITH people AS (INSERT INTO "user" (id, email, display_name, avatar, '
        "is_active, created_at, updated_at) SELECT gen_random_uuid(), "
        "gen_random_uuid() || '@example.com', 'Persona ' || n, 'lion', true, now(), "
        "now() FROM generate_series(1, %s) n RETURNING id) "
        "INSERT INTO friendships (low_id, high_id, status, asked_by_id, asked_at, "
        "friends_since, created_at, updated_at) "
        "SELECT least(id, %s::uuid), greatest(id, %s::uuid), %s::friendship_status, "
        "%s::uuid, now() - %s::interval, "
        "CASE WHEN %s = 'friends' THEN now() END, now(), now() FROM people",
        (n, asked_by, asked_by, status, asked_by, asked, status),
    )


def test_limits_on_requests(
    ana: RegisteredUser, beto: RegisteredUser, db: Database
) -> None:
    _add_people(db, ana.id, "asked", "3 days", 30)
    assert_error(_ask(ana, beto), 409, "too_many_open_requests")
    # Answering is not asking.
    _ask(beto, ana)
    assert _ask(ana, beto).json()["status"] == "friends"
    beto.client.delete(f"/friends/{ana.id}")

    # Requests of today count, whatever became of them. Older ones do not.
    db.execute("UPDATE friendships SET status = 'ended' WHERE status = 'asked'")
    _add_people(db, beto.id, "ended", "25 hours", 5)
    _add_people(db, beto.id, "ended", "23 hours", 18)
    assert _ask(beto, ana).json()["status"] == "asked"
    beto.client.delete(f"/friends/requests/{ana.id}")
    _add_people(db, beto.id, "friends", "1 hour", 1)
    db.execute(
        "UPDATE friendships SET asked_at = now() - interval '24 hours 1 minute' "
        "WHERE %s IN (low_id, high_id)",
        (ana.id,),
    )
    assert _ask(beto, ana).json()["status"] == "asked"  # number 20
    _add_people(db, ana.id, "friends", "1 hour", 1)
    stranger = db.fetch_one(
        "INSERT INTO friend_codes SELECT id, 'CDFGHJKMNPQR', now(), now() "
        "FROM \"user\" WHERE display_name = 'Persona 1' AND NOT EXISTS (SELECT 1 "
        'FROM friendships WHERE %s IN (low_id, high_id) AND "user".id IN '
        "(low_id, high_id)) LIMIT 1 RETURNING code",
        (beto.id,),
    )
    last = beto.client.post("/friends/requests", json={"code": stranger[0]})
    assert_error(last, 429, "friend_request_limit_reached")


def test_the_list(ana: RegisteredUser, db: Database) -> None:
    _add_people(db, ana.id, "friends", "1 day", 5)
    _add_people(db, ana.id, "asked", "1 day", 2)
    names = [f"Persona {n}" for n in range(1, 6)]
    assert _friends(ana) == names
    assert _friends(ana, order_by="-display_name") == names[::-1]
    assert _friends(ana, search="NA 3") == ["Persona 3"]
    page = ana.client.get("/friends", params={"size": 2, "page": 3}).json()
    assert [f["player"]["display_name"] for f in page["items"]] == ["Persona 5"]
    assert (page["total"], page["pages"]) == (5, 3)
    sent = {"direction": "sent", "size": 1, "page": 2}
    page = ana.client.get("/friends/requests", params=sent).json()
    assert (len(page["items"]), page["total"]) == (1, 2)
    for order_by in ("email", "nope", "display_name,-display_name"):
        response = ana.client.get("/friends", params={"order_by": order_by})
        assert_error(response, 422, "validation_error")
    assert_error(ana.client.get("/friends?size=101"), 422, "validation_error")


def test_presence(
    ana: RegisteredUser,
    beto: RegisteredUser,
    open_socket: Callable[..., SocketClient],
) -> None:
    def presence() -> str:
        return ana.client.get("/friends").json()["items"][0]["presence"]

    befriend(ana.client, beto.client)
    room = create_room(beto.client)
    # A seat alone does not mean that somebody is there.
    assert presence() == "offline"
    open_socket(beto)
    assert presence() == "in_room"
    beto.client.post(f"/rooms/{room['room_id']}/leave")
    assert presence() == "online"
    start_room(beto.client)
    assert presence() == "in_game"


def test_presence_through_another_server(
    new_database: Callable[[], Database],
) -> None:
    """Beto's socket is on one server, and Ana asks both, also after that one died."""
    # As in production. With less, a full machine makes both look dead.
    environment = {
        **alert_environment(new_database().url),
        "PROCESS_ENDED_SECONDS": "15",
    }
    servers = here, there = LiveServer(environment), LiveServer(environment)
    try:
        for server in servers:
            server.start()
        with (
            httpx.Client(base_url=here.base_url, timeout=PATIENCE_S) as ana,
            httpx.Client(base_url=there.base_url, timeout=PATIENCE_S) as ana_there,
            httpx.Client(base_url=here.base_url, timeout=PATIENCE_S) as beto,
        ):
            tokens = [_register(client) for client in (ana, beto)]
            ana_there.headers["Authorization"] = f"Bearer {tokens[0]}"
            befriend(ana, beto)

            def presence() -> set[str]:
                """What each living server says."""
                return {
                    client.get("/friends").json()["items"][0]["presence"]
                    for client in asked
                }

            asked = [ana, ana_there]
            assert presence() == {"offline"}
            for server in servers:
                socket = SocketClient(server.base_url)
                socket.hello(tokens[1])
                _until(lambda: presence() == {"online"})
                room = create_room(beto)
                assert presence() == {"in_room"}
                assert beto.post(f"/rooms/{room['room_id']}/leave").is_success
                socket.close()
                _until(lambda: presence() == {"offline"})

            # A tab on each: the one that is left counts.
            tabs = [SocketClient(server.base_url) for server in servers]
            for tab in tabs:
                tab.hello(tokens[1])
            _until(lambda: presence() == {"online"})
            tabs[1].close()
            time.sleep(0.5)
            assert presence() == {"online"}
            here.kill()
            asked.remove(ana)
            _until(lambda: presence() == {"offline"})
            back = SocketClient(there.base_url)
            back.hello(tokens[1])
            assert presence() == {"online"}
            back.close()
    finally:
        for server in servers:
            server.stop()


def _register(client: httpx.Client) -> str:
    """Create an account and sign the client in. Return its token."""
    body = {"email": unique_email(), "raw_password": DEFAULT_PASSWORD}
    response = client.post("/auth/register", json={**body, "display_name": "Persona"})
    assert response.status_code == 201, response.text
    token: str = response.json()["id"]
    client.headers["Authorization"] = f"Bearer {token}"
    return token


def _until(done: Callable[[], bool]) -> None:
    deadline = time.monotonic() + PATIENCE_S
    while not done():
        assert time.monotonic() < deadline, "it never happened"
        time.sleep(0.05)


# --- Races --------------------------------------------------------------------


def _forget(db: Database) -> None:
    db.execute("DELETE FROM friendships")


def test_two_people_ask_each_other_at_once(
    ana: RegisteredUser, beto: RegisteredUser, db: Database
) -> None:
    codes = {ana.id: _code(ana), beto.id: _code(beto)}
    for _ in range(ROUNDS):
        responses = at_once(
            lambda: ana.client.post("/friends/requests", json={"code": codes[beto.id]}),
            lambda: beto.client.post("/friends/requests", json={"code": codes[ana.id]}),
        )
        assert Counter(r.json()["status"] for r in responses) == {
            "asked": 1,
            "friends": 1,
        }
        assert (_friends(ana), _friends(beto)) == (["Beto"], ["Ana"])
        _forget(db)


def test_accept_against_withdraw_and_decline(
    ana: RegisteredUser, beto: RegisteredUser, db: Database
) -> None:
    for round_ in range(ROUNDS):
        _ask(ana, beto)
        other = (
            (lambda: ana.client.delete(f"/friends/requests/{beto.id}"))
            if round_ % 2
            else (lambda: _answer(beto, ana, "decline"))
        )
        accepted, ended = at_once(lambda: _answer(beto, ana, "accept"), other)
        # One of the two wins, and the list agrees with the answers.
        assert accepted.is_success != ended.is_success
        lost = ended if accepted.is_success else accepted
        assert_error(lost, 404, "friend_request_not_found")
        assert _friends(ana) == (["Beto"] if accepted.is_success else [])
        _forget(db)


def test_a_burst_cannot_pass_the_limit(ana: RegisteredUser, db: Database) -> None:
    _add_people(db, ana.id, "ended", "1 hour", 18)
    _add_people(db, ana.id, "friends", "3 days", 6)
    db.execute(
        "INSERT INTO friend_codes SELECT id, 'CDFGHJKMNPQ' || "
        'right(display_name, 1), now(), now() FROM "user" WHERE id IN '
        "(SELECT unnest(ARRAY[low_id, high_id]) FROM friendships "
        "WHERE status = 'friends') AND id <> %s",
        (ana.id,),
    )
    db.execute("DELETE FROM friendships WHERE status = 'friends'")
    responses = at_once(
        *(
            lambda n=n: ana.client.post(
                "/friends/requests", json={"code": f"CDFGHJKMNPQ{n}"}
            )
            for n in range(1, 7)
        )
    )
    outcomes = Counter(r.is_success or r.json()["error_code"] for r in responses)
    assert outcomes == {True: 2, "friend_request_limit_reached": 4}
