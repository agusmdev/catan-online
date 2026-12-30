"""What the database keeps of sessions and tokens, and for how long."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

import httpx

from tests.e2e.helpers import (
    assert_error,
    create_guest,
    fingerprint,
    login,
    unique_email,
    wait_for_emails,
)
from tests.e2e.stack import PATIENCE_S, LiveServer, quick_environment

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.e2e.helpers import RegisteredUser
    from tests.e2e.stack import Database

TABLES = ("session", "password_reset_token", "email_verification_token")


def test_a_copy_of_the_database_signs_nobody_in(
    api: httpx.Client,
    register_user: Callable[..., RegisteredUser],
    make_client: Callable[..., httpx.Client],
    db: Database,
) -> None:
    user = register_user()
    assert login(api, user.email, user.password).status_code == 200
    api.post("/auth/password/reset", json={"email": user.email})
    user.client.post("/auth/email/verify")
    wait_for_emails(db)

    stored = {table: _ids(db, table, user.id) for table in TABLES}

    assert fingerprint(user.session_id) in stored["session"]
    for session in stored["session"]:
        assert_error(make_client(session).get("/users/me"), 401, "invalid_session")
    for reset in stored["password_reset_token"]:
        body = {"token": reset, "new_password": "of-the-thief"}
        assert_error(
            api.post("/auth/password/confirm", json=body), 400, "invalid_token"
        )
    for verify in stored["email_verification_token"]:
        confirmed = api.post("/auth/email/verify/confirm", json={"token": verify})
        assert_error(confirmed, 400, "invalid_token")
    # The prefix of our tokens would be in a token that is stored as it is.
    assert all(
        len(one) == 64 and "_" not in one for ids in stored.values() for one in ids
    )


def test_what_ended_is_deleted_while_two_servers_run(
    quick_server: tuple[LiveServer, Database],
) -> None:
    first, db = quick_server
    second = LiveServer(quick_environment(db.url))
    second.start()
    marks = [(server, server.log.mark()) for server in (first, second)]
    try:
        with httpx.Client(base_url=first.base_url, timeout=PATIENCE_S) as api:
            alive = create_guest(api)["id"]
            me = {"authorization": f"Bearer {alive}"}
            user_id = api.get("/users/me", headers=me).json()["id"]
            login(api, unique_email(), "wrong-pass")
            db.execute("UPDATE counted_attempt SET expires_at = now()")
            # More than one step of the sweep.
            for table in TABLES:
                used = "" if table == "session" else ", used_at"
                db.execute(
                    f"INSERT INTO {table} "
                    f"(id, user_id, expires_at, created_at, updated_at{used}) "
                    "SELECT 'ended-' || n, %s, now() - interval '1 minute', now(), "
                    f"now(){', NULL' if used else ''} FROM generate_series(1, 1200) n",
                    (user_id,),
                )
                if used:
                    db.execute(
                        f"INSERT INTO {table} "
                        "(id, user_id, expires_at, used_at, created_at, updated_at) "
                        "VALUES ('used', %s, now() + interval '1 hour', now(), now(), "
                        "now()), ('open', %s, now() + interval '1 hour', NULL, now(), "
                        "now())",
                        (user_id, user_id),
                    )

            deadline = time.monotonic() + PATIENCE_S
            while time.monotonic() < deadline and _ended(db):
                time.sleep(0.1)

            assert _ended(db) == 0
            assert _ids(db, "password_reset_token", user_id) == ["open"]
            assert _ids(db, "session", user_id) == [fingerprint(alive)]
            assert api.get("/users/me", headers=me).status_code == 200
        for server, mark in marks:
            assert not [e for e in server.log.events(mark) if e["level"] == "ERROR"]
    finally:
        second.stop()


def _ids(db: Database, table: str, user_id: str) -> list[str]:
    rows = db.fetch_all(f"SELECT id FROM {table} WHERE user_id = %s", (user_id,))
    return [id_ for (id_,) in rows]


def _ended(db: Database) -> int:
    counts = [
        f"(SELECT count(*) FROM {table} WHERE id LIKE 'ended-%%' OR id = 'used')"
        for table in TABLES
    ]
    attempts = "(SELECT count(*) FROM counted_attempt WHERE expires_at <= now())"
    return db.fetch_one(f"SELECT {' + '.join([*counts, attempts])} WHERE %s", (True,))[
        0
    ]
