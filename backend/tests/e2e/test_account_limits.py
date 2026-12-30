"""Many logins and registrations: what they may cost, and how many there may be.

``strict`` is a second server on the same database, with password hashes of the real
cost. So a test sees what they do to others, and that the limits count in both.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import TYPE_CHECKING

import httpx
import pytest

from tests.e2e.helpers import (
    DEFAULT_PASSWORD,
    assert_error,
    create_guest,
    login,
    unique_email,
)
from tests.e2e.stack import PATIENCE_S, LiveServer, server_environment

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from tests.e2e.helpers import Guest, RegisteredUser
    from tests.e2e.stack import Database

LOGINS_PER_PERSON = 10
LOGINS_PER_ADDRESS = 100
REGISTRATIONS_PER_HOUR = 20

HERE = "203.0.113.7"
ELSEWHERE = "203.0.113.8"


@pytest.fixture(scope="module")
def strict(database: Database) -> Iterator[LiveServer]:
    live = LiveServer(
        {
            **server_environment(database.url),
            "PASSWORD_HASH_COST": "standard",
            # A test that cuts the database off only repairs the main server.
            "DB_POOL_PRE_PING": "true",
        }
    )
    live.start()
    try:
        yield live
    finally:
        live.stop()


@pytest.fixture
def other_process(strict: LiveServer) -> Iterator[httpx.Client]:
    with httpx.Client(base_url=strict.base_url, timeout=PATIENCE_S) as client:
        yield client


def _from(address: str) -> dict[str, str]:
    return {"X-Forwarded-For": address}


def _login(
    api: httpx.Client, email: str, password: str, address: str = HERE
) -> httpx.Response:
    body = {"email": email, "password": password}
    return api.post("/auth/login", json=body, headers=_from(address))


def _register(api: httpx.Client, address: str = HERE) -> httpx.Response:
    body = {"email": unique_email(), "raw_password": DEFAULT_PASSWORD}
    return api.post("/auth/register", json=body, headers=_from(address))


# --- What a password costs others -----------------------------------------------


def test_logins_do_not_hold_up_other_requests(
    other_process: httpx.Client, new_guest: Callable[..., Guest]
) -> None:
    """In order and not in seconds, so that a busy machine does not matter."""
    player = _bearer(new_guest())
    with ThreadPoolExecutor(20) as pool:
        logins = [
            pool.submit(
                _login, other_process, unique_email(), "wrong-pass", f"10.0.0.{n}"
            )
            for n in range(20)
        ]
        # They are on their way once the first is answered.
        next(as_completed(logins))
        for _ in range(3):
            assert other_process.get("/users/me", headers=player).status_code == 200
        waiting = sum(not one.done() for one in logins)

    assert waiting >= 5
    assert {one.result().status_code for one in logins} == {401}


def test_too_many_passwords_at_once_get_a_clear_answer(
    other_process: httpx.Client, api: httpx.Client
) -> None:
    known = _register(api, ELSEWHERE)
    assert known.status_code == 201
    with ThreadPoolExecutor(60) as pool:
        answers = list(
            pool.map(
                lambda n: _login(
                    other_process, unique_email(), "wrong-pass", f"10.0.1.{n}"
                ),
                range(60),
            )
        )

    refused = [one for one in answers if one.status_code != 401]
    assert refused
    for one in refused:
        assert_error(one, 503, "too_many_sign_ins")


# --- Logins ---------------------------------------------------------------------


def test_guesses_are_limited_in_all_processes_and_the_owner_still_gets_in(
    api: httpx.Client,
    other_process: httpx.Client,
    register_user: Callable[..., RegisteredUser],
) -> None:
    owner = register_user()
    for email in (owner.email, unique_email()):  # The answers tell nothing.
        for number in range(LOGINS_PER_PERSON):
            guess = _login([api, other_process][number % 2], email, f"guess-{number}")
            assert_error(guess, 401, "authentication_error")
        for process in (api, other_process):
            assert_error(
                _login(process, email.upper(), owner.password),
                429,
                "login_limit_reached",
            )

    assert _login(api, owner.email, owner.password, ELSEWHERE).status_code == 200
    # Others at the address of the guesses are not affected.
    neighbour = register_user()
    assert _login(api, neighbour.email, neighbour.password).status_code == 200


def test_guesses_at_the_same_moment_are_counted(
    api: httpx.Client, register_user: Callable[..., RegisteredUser]
) -> None:
    owner = register_user()
    with ThreadPoolExecutor(15) as pool:
        answers = pool.map(
            lambda n: _login(api, owner.email, f"guess-{n}").status_code, range(15)
        )

        assert sorted(answers) == [401] * LOGINS_PER_PERSON + [429] * 5


def test_the_right_password_starts_the_count_again(
    api: httpx.Client, register_user: Callable[..., RegisteredUser]
) -> None:
    owner = register_user()
    for _ in range(2):
        for number in range(LOGINS_PER_PERSON - 1):
            assert _login(api, owner.email, f"guess-{number}").status_code == 401
        assert _login(api, owner.email, owner.password).status_code == 200


def test_one_address_cannot_try_many_emails(api: httpx.Client, db: Database) -> None:
    for _ in range(LOGINS_PER_ADDRESS):
        assert _login(api, unique_email(), "guess-one").status_code == 401

    refused = _login(api, unique_email(), "guess-one")

    assert_error(refused, 429, "login_limit_reached")
    assert _login(api, unique_email(), "guess-one", ELSEWHERE).status_code == 401
    db.execute("UPDATE counted_attempt SET expires_at = now()")
    assert _login(api, unique_email(), "guess-one").status_code == 401


# --- Registrations ----------------------------------------------------------------


def test_registrations_are_limited_per_address_in_all_processes(
    api: httpx.Client,
    other_process: httpx.Client,
    make_client: Callable[..., httpx.Client],
    db: Database,
) -> None:
    guest = make_client(create_guest(api)["id"])
    assert _register(other_process).status_code == 201
    with ThreadPoolExecutor(8) as pool:
        statuses = pool.map(
            lambda _: _register(api).status_code, range(REGISTRATIONS_PER_HOUR + 2)
        )

        assert sorted(statuses) == [201] * (REGISTRATIONS_PER_HOUR - 1) + [429] * 3
    for process in (api, other_process):
        assert_error(_register(process), 429, "registration_limit_reached")
    # A guest who registers counts too.
    as_guest = guest.post(
        "/auth/guest/register",
        json={"email": unique_email(), "raw_password": DEFAULT_PASSWORD},
        headers=_from(HERE),
    )
    assert_error(as_guest, 429, "registration_limit_reached")
    assert guest.get("/users/me").json()["is_guest"] is True

    assert _register(api, ELSEWHERE).status_code == 201
    db.execute("UPDATE counted_attempt SET expires_at = now()")
    assert _register(api).status_code == 201


def test_the_table_of_attempts_has_no_email(api: httpx.Client, db: Database) -> None:
    """People type their email, and sometimes their password, in the wrong place."""
    email = unique_email("private")
    assert login(api, email, "wrong-pass").status_code == 401

    rows = db.fetch_all("SELECT row_to_json(a)::text FROM counted_attempt a")

    assert rows
    assert not [row for (row,) in rows if "private" in row or "example.com" in row]


def _bearer(guest: Guest) -> dict[str, str]:
    return {"Authorization": f"Bearer {guest.session_id}"}
