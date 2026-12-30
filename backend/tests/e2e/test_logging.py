"""Wide events (one canonical log line per request) and secret redaction.

The server runs with LOG_FORMAT=json; ``server_log`` reads what it printed.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from tests.e2e.helpers import (
    assert_error,
    drop_server_connections,
    password_reset_token,
    unique_email,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    import httpx

    from tests.e2e.helpers import RegisteredUser
    from tests.e2e.stack import Database, ServerLogView


def test_each_request_emits_exactly_one_wide_event(
    register_user: Callable[..., RegisteredUser], server_log: ServerLogView
) -> None:
    user = register_user()

    response = user.client.patch("/users/me", json={"display_name": "Logged"})

    event = server_log.wide_event_for(response)
    assert event["level"] == "INFO"
    assert event["method"] == "PATCH"
    assert event["path"] == "/users/me"
    assert event["status_code"] == 200
    assert event["duration_ms"] >= 0
    uuid.UUID(event["request_id"])
    assert event["user_id"] == user.id
    assert event["email"] == user.email
    assert event["action"] == "update"
    assert (event["entity_type"], event["entity_id"]) == ("user", user.id)
    assert "entity_ids" not in event
    assert (event["service"], event["environment"]) == ("backend-e2e", "test")
    same_request = [
        e for e in server_log.events() if e.get("trace_id") == event["trace_id"]
    ]
    assert len(same_request) == 1


def test_wide_event_names_the_route_template(
    api: httpx.Client, server_log: ServerLogView
) -> None:
    response = api.get("/auth/oauth/github/callback")

    event = server_log.wide_event_for(response)
    assert event["path"] == "/auth/oauth/github/callback"
    assert event["path_template"] == "/auth/oauth/{provider}/callback"


def test_client_errors_are_logged_as_warnings(
    api: httpx.Client, server_log: ServerLogView
) -> None:
    response = api.get("/no-such-path")
    assert response.status_code == 404

    event = server_log.wide_event_for(response)
    assert event["level"] == "WARNING"
    assert event["status_code"] == 404


def test_client_ip_is_the_address_the_guest_limit_counts(
    api: httpx.Client, db: Database, server_log: ServerLogView
) -> None:
    # The suite connects from 127.0.0.1, a proxy uvicorn trusts. A proxy appends
    # the real address; what the client wrote comes first and is not believed.
    forwarded = api.post(
        "/auth/guest", json={}, headers={"X-Forwarded-For": "10.6.6.6, 203.0.113.7"}
    )
    real_ip = api.post("/auth/guest", json={}, headers={"X-Real-IP": "10.6.6.6"})

    logged = [
        server_log.wide_event_for(response)["client_ip"]
        for response in (forwarded, real_ip)
    ]
    assert logged == ["203.0.113.7", "127.0.0.1"]
    counted = db.fetch_all(
        "SELECT client_address FROM guest_creation ORDER BY created_at"
    )
    assert [address for (address,) in counted] == logged


def test_trace_id_header_wins_over_request_id(
    api: httpx.Client, server_log: ServerLogView
) -> None:
    trace_id = f"trace-{uuid.uuid4().hex}"

    api.get("/health", headers={"X-Trace-Id": trace_id})

    event = server_log.wait_for(lambda e: e.get("trace_id") == trace_id)
    assert event["path"] == "/health"


def test_sensitive_query_params_are_redacted(
    api: httpx.Client, server_log: ServerLogView
) -> None:
    secret = f"secret-{uuid.uuid4().hex}"

    response = api.get(
        "/auth/oauth/github/callback",
        params={"code": "c", "state": "s", "access_token": secret, "api_key": secret},
    )

    event = server_log.wide_event_for(response)
    # `code` is the one-time OAuth authorization code: a credential too.
    assert event["query_string"] == (
        "code=[REDACTED]&state=s&access_token=[REDACTED]&api_key=[REDACTED]"
    )
    # uvicorn's access line comes after the wide event; wait for it too.
    access_line = server_log.wait_for(
        lambda e: '"GET /auth/oauth/github/callback?' in e["message"]
    )
    assert (
        "code=[REDACTED]&state=s&access_token=[REDACTED]&api_key=[REDACTED]"
        in access_line["message"]
    )
    assert secret not in server_log.text()


def test_harmless_query_params_that_contain_code_are_kept(
    api: httpx.Client, server_log: ServerLogView
) -> None:
    response = api.get("/health", params={"error_code": "x", "zipcode": "12345"})

    event = server_log.wide_event_for(response)
    assert event["query_string"] == "error_code=x&zipcode=12345"


def test_credentials_never_reach_the_logs(
    api: httpx.Client,
    register_user: Callable[..., RegisteredUser],
    db: Database,
    server_log: ServerLogView,
) -> None:
    password = f"pw-{uuid.uuid4().hex}"
    new_password = f"new-pw-{uuid.uuid4().hex}"
    user = register_user(password=password)
    api.post("/auth/password/reset", json={"email": user.email})
    token = password_reset_token(db, user.id)
    api.post(
        "/auth/password/confirm", json={"token": token, "new_password": new_password}
    )
    last = api.post("/auth/login", json={"email": user.email, "password": new_password})
    server_log.wide_event_for(last)  # all earlier output has been read too

    output = server_log.text()
    for secret in (password, new_password, token, user.session_id, last.json()["id"]):
        assert secret not in output


def test_unhandled_error_is_logged_with_its_traceback(
    register_user: Callable[..., RegisteredUser],
    db: Database,
    server_log: ServerLogView,
) -> None:
    user = register_user()
    # A statement that fails, and not an outage: then the search for due games may
    # find the broken connections first, and this request fails without a statement.
    db.execute('ALTER TABLE "user" RENAME COLUMN avatar TO gone')
    try:
        response = user.client.get("/users/me")
    finally:
        db.execute('ALTER TABLE "user" RENAME COLUMN gone TO avatar')

    assert response.status_code == 500
    event = server_log.wide_event_for(response)
    assert event["level"] == "ERROR"
    assert (event["status_code"], event["error"]) == (500, True)
    assert event["error_type"]
    assert event["exception"]["type"] == event["error_type"]
    assert (event["method"], event["path"]) == ("GET", "/users/me")
    # The database error names the statement, never its parameter values.
    assert "[SQL parameters hidden" in event["error_message"]


def test_the_row_that_postgres_quotes_stays_out_of_the_logs(
    register_user: Callable[..., RegisteredUser],
    db: Database,
    server_log: ServerLogView,
) -> None:
    # A failed check comes with "DETAIL: Failing row contains (<every column>)".
    user = register_user()
    db.execute(
        "ALTER TABLE \"user\" ADD CONSTRAINT no_goats CHECK (display_name <> 'Goat')"
    )
    try:
        response = user.client.patch("/users/me", json={"display_name": "Goat"})
    finally:
        db.execute('ALTER TABLE "user" DROP CONSTRAINT no_goats')

    assert_error(response, 500, "internal_server_error", "Internal Server Error")
    event = server_log.wide_event_for(response)
    assert "no_goats" in event["error_message"]
    output = server_log.text()
    assert "Traceback" in output
    for quoted in ("DETAIL", "Failing row", "$argon2"):
        assert quoted not in output


def test_secrets_stay_out_of_the_logs_when_a_request_fails(
    api: httpx.Client,
    register_user: Callable[..., RegisteredUser],
    db: Database,
    server_log: ServerLogView,
) -> None:
    # A 500 logs a traceback and the database error. Neither may show the
    # values the request handled: passwords, password hashes, tokens.
    user = register_user(password=f"LoginSecret-{uuid.uuid4().hex}")
    api.post("/auth/password/reset", json={"email": user.email})
    token = password_reset_token(db, user.id)
    register_password = f"RegisterSecret-{uuid.uuid4().hex}"
    new_password = f"ResetSecret-{uuid.uuid4().hex}"

    requests = [
        ("/auth/login", {"email": user.email, "password": user.password}),
        (
            "/auth/register",
            {"email": unique_email(), "raw_password": register_password},
        ),
        ("/auth/password/confirm", {"token": token, "new_password": new_password}),
    ]
    for path, body in requests:
        # A successful request first, so the server holds a connection to drop.
        assert user.client.get("/users/me").status_code == 200
        with drop_server_connections(db, api):
            failed = api.post(path, json=body)
        assert_error(failed, 500, "internal_server_error")
        server_log.wide_event_for(failed)  # all its output has been read

    output = server_log.text()
    assert "Traceback" in output
    for secret in (user.password, register_password, new_password, token):
        assert secret not in output
    assert "$argon2" not in output


def test_what_the_client_sends_cannot_fill_the_disk(
    api: httpx.Client, server_log: ServerLogView
) -> None:
    long = "a" * 15_000
    # Twice the address, and one id that is not one.
    api.get(f"/{long}", headers={"x-request-id": "long-path"})
    api.get("/health", params={"q": long}, headers={"x-request-id": "long-query"})
    api.get("/health", headers={"x-request-id": long, "x-trace-id": "b" * 65})
    api.get("/health", headers={"x-request-id": 'a "quoted" id'})
    api.get("/health", headers={"x-request-id": "last_One-1.2"})

    last = server_log.wait_for(lambda e: e.get("trace_id") == "last_One-1.2")
    server_log.wait_for(lambda e: f"/{long[:1900]}" in e["message"])
    events = [e for e in server_log.events() if e["message"] == last["message"]]
    assert [e.get("trace_id") for e in events] == [
        "long-path",
        "long-query",
        None,
        None,
        "last_One-1.2",
    ]
    assert events[0]["path"] == f"/{long[:1999]}... (15001 characters)"
    about = [line for line in server_log.lines() if long[:100] in line]
    assert about
    assert max(map(len, about)) < 5_000
