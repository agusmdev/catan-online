"""What a session alone may not do: change the email or password, delete the account."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING

import psycopg
import pytest

from tests.e2e.helpers import (
    assert_error,
    change_email,
    delete_account,
    login,
    password_reset_token,
    unique_email,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    import httpx

    from tests.e2e.helpers import RegisteredUser
    from tests.e2e.stack import Database

NEW_PASSWORD = "a-new-password"
CONFIRMATIONS = 10


def _change_password(client: httpx.Client, old: str) -> httpx.Response:
    body = {"password": old, "new_password": NEW_PASSWORD}
    return client.put("/users/me/password", json=body)


@pytest.fixture
def other_session(
    api: httpx.Client, make_client: Callable[..., httpx.Client]
) -> Callable[[RegisteredUser], httpx.Client]:
    """``other_session(user)``: the same person on another device."""

    def _new(user: RegisteredUser) -> httpx.Client:
        return make_client(login(api, user.email, user.password).json()["id"])

    return _new


def test_a_stolen_session_does_not_take_the_account(
    api: httpx.Client, register_user: Callable[..., RegisteredUser]
) -> None:
    owner = register_user()
    thief = owner.client
    email = unique_email("thief")

    for code, more in (
        ("confirmation_required", {}),
        ("wrong_password", {"password": "guess-one"}),
    ):
        changed = thief.put("/users/me/email", json={"email": email, **more})
        assert_error(changed, 403, code)
        deleted = thief.request("DELETE", "/users/me", json=more)
        assert_error(deleted, 403, code)
    assert_error(_change_password(thief, "guess-one"), 403, "wrong_password")
    assert_error(thief.delete("/users/me"), 403, "confirmation_required")

    assert thief.get("/users/me").json()["email"] == owner.email
    assert login(api, owner.email, owner.password).status_code == 200


def test_guesses_with_a_stolen_session_are_limited_from_anywhere(
    api: httpx.Client, register_user: Callable[..., RegisteredUser]
) -> None:
    owner = register_user()
    for number in range(CONFIRMATIONS):
        guess = owner.client.put(
            "/users/me/email",
            json={"email": unique_email(), "password": f"guess-{number}"},
            headers={"x-forwarded-for": f"203.0.113.{number}"},
        )
        assert_error(guess, 403, "wrong_password")

    assert_error(change_email(owner, unique_email()), 429, "password_limit_reached")
    assert_error(delete_account(owner), 429, "password_limit_reached")
    # The owner still gets in, and can throw the thief out without the password.
    mine = login(api, owner.email, owner.password).json()["id"]
    out = api.post("/auth/logout/others", headers={"authorization": f"Bearer {mine}"})
    assert out.status_code == 200
    assert_error(owner.client.get("/users/me"), 401, "invalid_session")


def test_a_new_email_ends_the_other_sessions(
    register_user: Callable[..., RegisteredUser],
    other_session: Callable[[RegisteredUser], httpx.Client],
) -> None:
    user, bystander = register_user(), register_user()
    other = other_session(user)

    taken = change_email(user, bystander.email)
    assert_error(taken, 400, "duplicate_item")
    assert other.get("/users/me").status_code == 200

    assert change_email(user, unique_email()).status_code == 200
    assert user.client.get("/users/me").status_code == 200
    assert_error(other.get("/users/me"), 401, "invalid_session")
    assert bystander.client.get("/users/me").status_code == 200


def test_a_new_password_replaces_the_old_one_and_ends_the_other_sessions(
    api: httpx.Client,
    register_user: Callable[..., RegisteredUser],
    other_session: Callable[[RegisteredUser], httpx.Client],
    db: Database,
) -> None:
    user = register_user()
    other = other_session(user)
    api.post("/auth/password/reset", json={"email": user.email})
    link = password_reset_token(db, user.id)

    changed = _change_password(user.client, user.password)

    assert (changed.status_code, changed.content) == (204, b"")
    assert user.client.get("/users/me").status_code == 200
    assert_error(other.get("/users/me"), 401, "invalid_session")
    assert_error(login(api, user.email, user.password), 401, "authentication_error")
    assert login(api, user.email, NEW_PASSWORD).status_code == 200
    # A link that was on its way could change it back.
    body = {"token": link, "new_password": "from-the-link"}
    assert_error(api.post("/auth/password/confirm", json=body), 400, "invalid_token")


def test_a_new_password_follows_the_rules_of_every_password(
    register_user: Callable[..., RegisteredUser],
) -> None:
    user = register_user()

    response = user.client.put(
        "/users/me/password", json={"password": user.password, "new_password": "short"}
    )

    body = assert_error(response, 422, "validation_error")
    assert [issue["loc"] for issue in body["detail"]] == [["body", "new_password"]]


def test_a_login_with_the_old_password_does_not_outlive_its_change(
    api: httpx.Client, register_user: Callable[..., RegisteredUser], db: Database
) -> None:
    """The change commits while the login has checked the old password."""
    user = register_user()
    with ThreadPoolExecutor(1) as pool, psycopg.connect(db.url) as change:
        change.execute(
            "UPDATE \"user\" SET password = 'other' WHERE id = %s", (user.id,)
        )
        late = pool.submit(login, api, user.email, user.password)
        while (
            not late.done()
            and not db.fetch_one(
                "SELECT count(*) FROM pg_stat_activity WHERE wait_event_type = 'Lock' "
                "AND datname = current_database()"
            )[0]
        ):
            pass
        change.commit()

        assert_error(late.result(), 401, "authentication_error")


def test_close_the_other_sessions(
    register_user: Callable[..., RegisteredUser],
    other_session: Callable[[RegisteredUser], httpx.Client],
) -> None:
    user, bystander = register_user(), register_user()
    others = [other_session(user), other_session(user)]

    response = user.client.post("/auth/logout/others")

    assert response.json() == {
        "status": "logged_out",
        "message": "Cerraste sesión en tus otros dispositivos",
    }
    for other in others:
        assert_error(other.get("/users/me"), 401, "invalid_session")
    for client in (user.client, bystander.client):
        assert client.get("/users/me").status_code == 200
