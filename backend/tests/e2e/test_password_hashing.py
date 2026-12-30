"""PASSWORD_HASH_COST: strong by default, and never weak outside a test suite.

The suite's own server hashes with the minimal cost. These tests start servers
with other settings, on the same database.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING

import httpx
import pytest

from tests.e2e.helpers import DEFAULT_PASSWORD, login, unique_email
from tests.e2e.stack import PATIENCE_S, LiveServer, server_environment

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from tests.e2e.helpers import RegisteredUser
    from tests.e2e.stack import Database

# What argon2-cffi recommends (RFC 9106, low memory): 64 MiB, 3 passes, 4 lanes.
STANDARD_HASH = "$argon2id$v=19$m=65536,t=3,p=4$"


@contextmanager
def _production_client(database: Database) -> Iterator[httpx.Client]:
    """A client of a production server that nobody told what a hash costs."""
    env = {**server_environment(database.url), "ENVIRONMENT": "production"}
    del env["PASSWORD_HASH_COST"]
    server = LiveServer(env)
    server.start()
    try:
        with httpx.Client(base_url=server.base_url, timeout=PATIENCE_S) as client:
            yield client
    finally:
        server.stop()


def test_production_hashes_are_strong_and_old_hashes_keep_working(
    api: httpx.Client, register_user: Callable[..., RegisteredUser], db: Database
) -> None:
    made_here = register_user()
    email = unique_email()

    with _production_client(db) as production:
        registered = production.post(
            "/auth/register",
            json={
                "email": email,
                "raw_password": DEFAULT_PASSWORD,
                "display_name": "Ada",
            },
        )
        assert registered.status_code == 201, registered.text
        assert login(production, email, DEFAULT_PASSWORD).status_code == 200
        # A hash made with another cost.
        old = login(production, made_here.email, made_here.password)
        assert old.status_code == 200
        assert login(production, email, "not-the-password").status_code == 401

    stored = db.fetch_one('SELECT password FROM "user" WHERE email = %s', (email,))[0]
    assert stored.startswith(STANDARD_HASH)
    assert login(api, email, DEFAULT_PASSWORD).status_code == 200


def test_login_takes_as_long_for_an_unknown_email_as_for_a_wrong_password(
    db: Database,
) -> None:
    # The real cost: a minimal hash takes less time than the noise of a busy machine.
    with _production_client(db) as production:
        email = unique_email()
        account = {"raw_password": DEFAULT_PASSWORD, "display_name": "Ada"}
        registered = production.post("/auth/register", json={"email": email, **account})
        assert registered.status_code == 201, registered.text

        unknown, wrong = [], []
        # In turns, so a busy moment hits both. The fastest of each counts: other
        # work on the machine only adds time.
        for _ in range(10):
            for times, address in ((unknown, unique_email()), (wrong, email)):
                response = login(production, address, "wrong-password")
                assert response.status_code == 401
                times.append(response.elapsed.total_seconds())

    # Without the password check, an unknown email answers in a tenth of the time.
    assert min(unknown) > min(wrong) / 2


@pytest.mark.parametrize("environment", ["production", "local"])
def test_server_refuses_weak_hashes_outside_tests(
    database: Database, environment: str
) -> None:
    server = LiveServer(
        {**server_environment(database.url), "ENVIRONMENT": environment}
    )

    with pytest.raises(RuntimeError) as stopped:
        server.start()

    output = str(stopped.value)
    assert "PASSWORD_HASH_COST=minimal needs ENVIRONMENT=test" in output
    assert database.url not in output
