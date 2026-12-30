"""Guests: play without an account, the limits, registering later, the clean-up."""

from __future__ import annotations

import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING

import pytest

from tests.e2e.helpers import (
    DEFAULT_PASSWORD,
    assert_error,
    create_guest,
    login,
    unique_email,
)
from tests.e2e.stack import BACKEND_DIR, server_environment

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    import httpx

    from tests.e2e.helpers import RegisteredUser
    from tests.e2e.stack import Database, ServerLogView

THIRTY_DAYS_S = 30 * 24 * 3600
GUEST_LIMIT_PER_HOUR = 20


@pytest.fixture
def guest(api: httpx.Client, make_client: Callable[..., httpx.Client]) -> httpx.Client:
    """Client of a new guest called Visita."""
    session = create_guest(api, display_name="Visita", avatar="wolf")
    return make_client(session["id"])


def _account(**fields: str) -> dict[str, str]:
    return {"email": unique_email(), "raw_password": DEFAULT_PASSWORD, **fields}


def _from(address: str) -> dict[str, str]:
    # The suite connects from 127.0.0.1, the proxy uvicorn trusts by default.
    return {"X-Forwarded-For": address}


# --- Create -------------------------------------------------------------------


def test_guest_gets_a_session_like_login(
    api: httpx.Client, make_client: Callable[..., httpx.Client]
) -> None:
    response = api.post(
        "/auth/guest", json={"display_name": " Ana  Luz ", "avatar": "bear"}
    )

    assert response.status_code == 201
    session = response.json()
    assert set(session) == {"id", "expires_at", "expires_in"}
    assert THIRTY_DAYS_S - 60 < session["expires_in"] <= THIRTY_DAYS_S
    me = make_client(session["id"]).get("/users/me").json()
    assert me == {
        "id": me["id"],
        "email": None,
        "display_name": "Ana Luz",
        "avatar": "bear",
        "is_guest": True,
        "email_verified_at": None,
        "is_email_verified": False,
        "has_password": False,
    }


def test_guest_without_a_name_gets_defaults(
    api: httpx.Client, make_client: Callable[..., httpx.Client]
) -> None:
    session = create_guest(api)

    me = make_client(session["id"]).get("/users/me").json()
    assert re.fullmatch(r"Invitado \d{4}", me["display_name"])
    assert me["avatar"]


def test_guest_cannot_choose_private_fields(
    api: httpx.Client, make_client: Callable[..., httpx.Client]
) -> None:
    session = create_guest(api, email=unique_email(), raw_password=DEFAULT_PASSWORD)

    me = make_client(session["id"]).get("/users/me").json()
    assert (me["email"], me["is_guest"]) == (None, True)


def test_guest_can_change_name_and_avatar(guest: httpx.Client) -> None:
    response = guest.patch(
        "/users/me", json={"display_name": "Otra Visita", "avatar": "oak"}
    )

    assert response.status_code == 200
    me = guest.get("/users/me").json()
    assert (me["display_name"], me["avatar"], me["is_guest"]) == (
        "Otra Visita",
        "oak",
        True,
    )


# --- What a guest cannot do ----------------------------------------------------


def test_routes_for_accounts_reject_a_guest(guest: httpx.Client) -> None:
    # require_registered_user, the guard for ranked play, protects this route.
    response = guest.post("/auth/email/verify")

    assert_error(
        response,
        403,
        "registration_required",
        "Guests cannot do this. Register first.",
    )


def test_guest_cannot_set_an_email_without_a_password(guest: httpx.Client) -> None:
    response = guest.put("/users/me/email", json={"email": unique_email()})

    assert_error(response, 403, "registration_required")
    me = guest.get("/users/me").json()
    assert (me["email"], me["display_name"]) == (None, "Visita")


# --- Rate limit -----------------------------------------------------------------


def test_guest_creation_is_limited_per_address(
    api: httpx.Client, db: Database, server_log: ServerLogView
) -> None:
    # All at once: the limit must hold for a burst too.
    with ThreadPoolExecutor(8) as pool:
        statuses = list(
            pool.map(
                lambda _: api.post(
                    "/auth/guest", json={}, headers=_from("203.0.113.7")
                ).status_code,
                range(GUEST_LIMIT_PER_HOUR + 5),
            )
        )

    assert sorted(statuses) == [201] * GUEST_LIMIT_PER_HOUR + [429] * 5
    assert db.fetch_one('SELECT count(*) FROM "user"') == (GUEST_LIMIT_PER_HOUR,)
    refused = api.post("/auth/guest", json={}, headers=_from("203.0.113.7"))
    assert_error(refused, 429, "guest_limit_reached")
    # Someone else can still play, and an account can still be made.
    create_guest(api, headers=_from("203.0.113.8"))
    registered = api.post(
        "/auth/register", json=_account(), headers=_from("203.0.113.7")
    )
    assert registered.status_code == 201


def test_a_client_cannot_dodge_the_limit_with_a_made_up_address(
    api: httpx.Client,
) -> None:
    # A proxy appends the real address; what the client wrote comes first.
    for number in range(GUEST_LIMIT_PER_HOUR):
        create_guest(api, headers=_from(f"10.1.1.{number}, 203.0.113.7"))

    response = api.post("/auth/guest", json={}, headers=_from("10.9.9.9, 203.0.113.7"))

    assert_error(response, 429, "guest_limit_reached")


def test_an_ipv6_network_counts_as_one_address(api: httpx.Client) -> None:
    for number in range(GUEST_LIMIT_PER_HOUR):
        create_guest(api, headers=_from(f"2001:db8:0:1::{number:x}"))

    same_network = api.post(
        "/auth/guest", json={}, headers=_from("2001:db8:0:1:ffff::1")
    )

    assert_error(same_network, 429, "guest_limit_reached")
    create_guest(api, headers=_from("2001:db8:0:2::1"))


def test_the_limit_ends_after_an_hour_and_forgets_the_address(
    api: httpx.Client, db: Database
) -> None:
    for _ in range(GUEST_LIMIT_PER_HOUR):
        create_guest(api)
    assert_error(api.post("/auth/guest", json={}), 429, "guest_limit_reached")
    db.execute("UPDATE guest_creation SET created_at = now() - interval '61 minutes'")

    create_guest(api)

    assert db.fetch_one("SELECT count(*) FROM guest_creation") == (1,)


# --- Register later ---------------------------------------------------------------


def test_guest_becomes_an_account_with_the_same_id(
    api: httpx.Client,
    guest: httpx.Client,
    make_client: Callable[..., httpx.Client],
) -> None:
    before = guest.get("/users/me").json()
    account = _account()

    response = guest.post("/auth/guest/register", json=account)

    assert response.status_code == 200
    session = response.json()
    assert set(session) == {"id", "expires_at", "expires_in"}
    assert session["expires_in"] > 364 * 24 * 3600
    client = make_client(session["id"])
    after = {
        **before,
        "email": account["email"],
        "is_guest": False,
        "has_password": True,
    }
    assert client.get("/users/me").json() == after
    # The short guest session is replaced, and the password works.
    assert_error(guest.get("/users/me"), 401, "invalid_session")
    logged_in = login(api, account["email"], DEFAULT_PASSWORD)
    assert make_client(logged_in.json()["id"]).get("/users/me").json() == after
    # Now the routes for accounts are open.
    assert client.post("/auth/email/verify").status_code == 200


def test_guest_can_change_the_profile_while_registering(
    guest: httpx.Client, make_client: Callable[..., httpx.Client]
) -> None:
    session = guest.post(
        "/auth/guest/register", json=_account(display_name="Ana", avatar="lion")
    ).json()

    me = make_client(session["id"]).get("/users/me").json()
    assert (me["display_name"], me["avatar"]) == ("Ana", "lion")


def test_guest_cannot_register_with_a_taken_email(
    guest: httpx.Client, register_user: Callable[..., RegisteredUser]
) -> None:
    owner = register_user()

    response = guest.post("/auth/guest/register", json=_account(email=owner.email))

    assert_error(response, 400, "duplicate_item", "Duplicate entry found in User")
    # Still a guest, still signed in.
    assert guest.get("/users/me").json()["is_guest"] is True


def test_guest_registration_validates_like_register(guest: httpx.Client) -> None:
    response = guest.post(
        "/auth/guest/register", json={"email": "nope", "raw_password": "short"}
    )

    body = assert_error(response, 422, "validation_error")
    assert {issue["loc"][-1] for issue in body["detail"]} == {"email", "raw_password"}
    assert guest.get("/users/me").json()["is_guest"] is True


def test_an_account_cannot_register_again(
    api: httpx.Client, register_user: Callable[..., RegisteredUser]
) -> None:
    user = register_user()

    response = user.client.post("/auth/guest/register", json=_account())

    assert_error(
        response, 409, "already_registered", "This account is already registered"
    )
    assert user.client.get("/users/me").json()["email"] == user.email
    assert login(api, user.email, user.password).status_code == 200


def test_deleting_a_guest_while_it_registers_is_never_a_500(
    api: httpx.Client, make_client: Callable[..., httpx.Client], db: Database
) -> None:
    outcomes = set()
    for number in range(15):
        client = make_client(create_guest(api, headers=_from(f"10.2.2.{number}"))["id"])
        with ThreadPoolExecutor(2) as pool:
            registering = pool.submit(
                client.post, "/auth/guest/register", json=_account()
            )
            deleting = pool.submit(client.delete, "/users/me")
        registered, deleted = registering.result(), deleting.result()
        outcomes.add((registered.status_code, deleted.status_code))
        if registered.status_code != 200:
            assert_error(registered, 401, "invalid_session")
        if deleted.status_code == 403:
            assert_error(deleted, 403, "confirmation_required")

    # Registering may win or lose. The guest may also be registered before the delete is
    # looked at: its old session is gone, or it is an account that needs the password.
    assert outcomes <= {(401, 204), (200, 204), (200, 401), (200, 403)}


# --- Clean-up command ----------------------------------------------------------------


def _clean_up(db: Database) -> str:
    done = subprocess.run(
        [sys.executable, "-m", "app.user.cleanup_guests"],
        cwd=BACKEND_DIR,
        env=server_environment(db.url),
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    return done.stdout + done.stderr


@pytest.fixture
def seat_table(db: Database) -> Iterator[str]:
    """A table of games, as a later feature will add it."""
    db.execute(
        'CREATE TABLE "e2e Seat" (id int, "player Id" uuid '
        'REFERENCES "user" (id) ON DELETE CASCADE)'
    )
    yield '"e2e Seat"'
    db.execute('DROP TABLE "e2e Seat"')


@pytest.fixture
def invited_by(db: Database) -> Iterator[str]:
    """A column of the user table that refers to the user table."""
    db.execute(
        'ALTER TABLE "user" ADD "invited By" uuid '
        'REFERENCES "user" (id) ON DELETE SET NULL'
    )
    yield '"invited By"'
    db.execute('ALTER TABLE "user" DROP "invited By"')


def test_clean_up_keeps_a_guest_that_another_user_refers_to(
    api: httpx.Client,
    register_user: Callable[..., RegisteredUser],
    make_client: Callable[..., httpx.Client],
    db: Database,
    invited_by: str,
) -> None:
    host, stranger = (
        make_client(create_guest(api)["id"]).get("/users/me").json()["id"]
        for _ in range(2)
    )
    friend = register_user().id
    db.execute(f'UPDATE "user" SET {invited_by} = %s WHERE id = %s', (host, friend))
    db.execute("UPDATE \"user\" SET created_at = now() - interval '31 days'")
    db.execute("UPDATE session SET expires_at = now() - interval '1 day'")

    output = _clean_up(db)

    assert "Deleted 1 abandoned guests" in output
    left = {str(row[0]) for row in db.fetch_all('SELECT id FROM "user"')}
    assert left == {host, friend}
    assert stranger not in left


def test_clean_up_deletes_only_old_guests_that_never_played(
    api: httpx.Client,
    register_user: Callable[..., RegisteredUser],
    make_client: Callable[..., httpx.Client],
    db: Database,
    seat_table: str,
) -> None:
    ids = {}
    for name in ("abandoned", "logged out", "played", "recent", "active"):
        client = make_client(create_guest(api)["id"])
        ids[name] = client.get("/users/me").json()["id"]
        if name == "logged out":
            client.post("/auth/logout")
    ids["account"] = register_user().id
    db.execute(f"INSERT INTO {seat_table} VALUES (1, %s), (2, NULL)", (ids["played"],))
    db.execute(
        "UPDATE \"user\" SET created_at = now() - interval '31 days' WHERE id <> %s",
        (ids["recent"],),
    )
    db.execute(
        "UPDATE session SET expires_at = now() - interval '1 day' WHERE user_id <> %s",
        (ids["active"],),
    )

    output = _clean_up(db)

    assert "Deleted 2 abandoned guests" in output
    left = {str(row[0]) for row in db.fetch_all('SELECT id FROM "user"')}
    assert left == {ids[name] for name in ("played", "recent", "active", "account")}
    assert "Deleted 0 abandoned guests" in _clean_up(db)
