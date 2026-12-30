"""A server that nobody told to take accounts with an email and a password."""

from __future__ import annotations

from typing import TYPE_CHECKING

import httpx

from tests.e2e.helpers import (
    DEFAULT_PASSWORD,
    assert_error,
    create_guest,
    login,
    unique_email,
)
from tests.e2e.stack import LiveServer, server_environment

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.e2e.helpers import RegisteredUser
    from tests.e2e.stack import Database


def test_only_who_has_a_password_signs_in_with_one(
    db: Database, register_user: Callable[..., RegisteredUser]
) -> None:
    known = register_user()
    environment = server_environment(db.url)
    del environment["EMAIL_SIGN_UP"]
    server = LiveServer(environment)
    server.start()
    try:
        with httpx.Client(base_url=server.base_url, timeout=30) as client:
            email = unique_email()
            account = {"email": email, "raw_password": DEFAULT_PASSWORD}

            refused = client.post("/auth/register", json=account)
            assert_error(refused, 403, "email_sign_up_off")
            # A taken email reads the same: nothing tells that it has an account.
            taken = client.post(
                "/auth/register", json={**account, "email": known.email}
            )
            assert_error(taken, 403, "email_sign_up_off")

            guest = create_guest(client)
            headers = {"Authorization": f"Bearer {guest['id']}"}
            refused = client.post("/auth/guest/register", json=account, headers=headers)
            assert_error(refused, 403, "email_sign_up_off")
            assert client.get("/users/me", headers=headers).json()["is_guest"]

            assert login(client, email, DEFAULT_PASSWORD).status_code == 401
            assert login(client, known.email, known.password).status_code == 200
    finally:
        server.stop()
