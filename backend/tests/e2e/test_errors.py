"""The error contract: every error is a status code plus JSON ``{detail, error_code}``."""

from __future__ import annotations

import json
import socket as socket_module
import time
from typing import TYPE_CHECKING, Any

import psycopg
import pytest

from tests.e2e.helpers import (
    DEFAULT_PASSWORD,
    EXPIRED,
    LONE_SURROGATE,
    NUL,
    assert_error,
    deactivate_user,
    drop_server_connections,
    login,
    unique_email,
)
from tests.e2e.stack import FRONTEND_URL

if TYPE_CHECKING:
    from collections.abc import Callable

    import httpx

    from tests.e2e.helpers import RegisteredUser
    from tests.e2e.stack import Database, LiveServer, ServerLogView

# Every route that needs a valid session: (method, path, JSON body).
PROTECTED_ROUTES: list[tuple[str, str, dict[str, Any] | None]] = [
    ("GET", "/users/me", None),
    ("PATCH", "/users/me", {"display_name": "x"}),
    ("DELETE", "/users/me", None),
    ("POST", "/auth/logout/all", None),
    ("POST", "/auth/email/verify", None),
    ("GET", "/users/00000000-0000-4000-8000-000000000000", None),
    (
        "POST",
        "/auth/guest/register",
        {"email": "a@example.com", "raw_password": DEFAULT_PASSWORD},
    ),
]


def test_unknown_path_is_404(api: httpx.Client) -> None:
    assert_error(api.get("/no-such-path"), 404, "http_error", "Not Found")


def test_wrong_method_is_405(api: httpx.Client) -> None:
    assert_error(api.delete("/health"), 405, "http_error", "Method Not Allowed")


def test_validation_error_lists_each_invalid_field(api: httpx.Client) -> None:
    response = api.post("/auth/register", json={"email": "not-an-email"})

    body = assert_error(response, 422, "validation_error")
    invalid_fields = {issue["loc"][-1] for issue in body["detail"]}
    assert invalid_fields == {"email", "raw_password"}
    assert all(issue["msg"] for issue in body["detail"])


def test_malformed_json_body_is_422(api: httpx.Client) -> None:
    response = api.post(
        "/auth/login",
        content=b"{not json",
        headers={"content-type": "application/json"},
    )

    body = assert_error(response, 422, "validation_error")
    assert body["detail"][0]["type"] == "json_invalid"


@pytest.mark.parametrize(("method", "path", "body"), PROTECTED_ROUTES)
def test_protected_route_without_credentials_is_401(
    api: httpx.Client, method: str, path: str, body: dict[str, Any] | None
) -> None:
    response = api.request(method, path, json=body)

    assert_error(response, 401, "http_error", "Not authenticated")


@pytest.mark.parametrize(("method", "path", "body"), PROTECTED_ROUTES)
def test_protected_route_with_unknown_session_is_401(
    make_client: Callable[..., httpx.Client],
    method: str,
    path: str,
    body: dict[str, Any] | None,
) -> None:
    token = "s_this-session-does-not-exist"
    response = make_client(token).request(method, path, json=body)

    assert_error(response, 401, "invalid_session", "Invalid session")
    # The error never echoes the bearer token back.
    assert token not in response.text


def test_logout_without_credentials_is_401(api: httpx.Client) -> None:
    # Logout accepts an unknown session (see test_auth), but not a missing one.
    assert_error(api.post("/auth/logout"), 401, "http_error", "Not authenticated")


def test_malformed_authorization_header_is_401(api: httpx.Client) -> None:
    response = api.get("/users/me", headers={"Authorization": "Basic dXNlcjpwdw=="})

    assert_error(response, 401, "http_error", "Not authenticated")


def test_expired_session_is_401_session_expired(
    register_user: Callable[..., RegisteredUser], db: Database
) -> None:
    user = register_user()
    db.execute(
        "UPDATE session SET expires_at = %s WHERE user_id = %s", (EXPIRED, user.id)
    )

    assert_error(
        user.client.get("/users/me"), 401, "session_expired", "Session expired"
    )


def test_session_of_deactivated_user_is_401_inactive_user(
    register_user: Callable[..., RegisteredUser], db: Database
) -> None:
    user = register_user()
    deactivate_user(db, user.id)

    response = user.client.get("/users/me")

    assert_error(response, 401, "inactive_user", "User is not allowed to login")


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("GET", "/no-such-path", None),
        ("GET", "/users/me", None),
        ("POST", "/auth/login", {}),
    ],
    ids=["404", "401", "422"],
)
def test_error_responses_carry_cors_headers(
    api: httpx.Client, method: str, path: str, body: dict[str, Any] | None
) -> None:
    # Without them, the browser hides the error body from the frontend.
    response = api.request(method, path, json=body, headers={"Origin": FRONTEND_URL})

    assert response.status_code >= 400
    assert response.headers["access-control-allow-origin"] == FRONTEND_URL


def test_unknown_session_401_carries_cors_headers(
    make_client: Callable[..., httpx.Client],
) -> None:
    client = make_client("s_unknown")

    response = client.get("/users/me", headers={"Origin": FRONTEND_URL})

    assert_error(response, 401, "invalid_session")
    assert response.headers["access-control-allow-origin"] == FRONTEND_URL


# Every input that reaches a text column or a text comparison in Postgres:
# (method, path, JSON body). Postgres text cannot store a NUL character.
NUL_INPUTS: list[tuple[str, str, dict[str, Any] | None]] = [
    ("POST", "/auth/login", {"email": f"a{NUL}@example.com", "password": "x"}),
    ("GET", "/friends?search=%00", None),
    ("POST", "/friends/code/lookup", {"code": NUL}),
    ("POST", "/friends/requests", {"code": NUL}),
]


@pytest.mark.parametrize(("method", "path", "body"), NUL_INPUTS)
def test_nul_character_is_rejected_with_422(
    auth_client: httpx.Client, method: str, path: str, body: dict[str, Any] | None
) -> None:
    response = auth_client.request(method, path, json=body)

    assert_error(
        response, 422, "validation_error", "Text must not contain NUL characters"
    )
    # Nothing was stored, and the connection stays usable.
    assert auth_client.get("/users/me").json()["display_name"] == "E2E User"


@pytest.mark.parametrize(
    ("path", "body"),
    [
        ("/auth/password/confirm", {"token": NUL, "new_password": "long-enough"}),
        ("/auth/email/verify/confirm", {"token": NUL}),
    ],
)
def test_a_nul_character_in_a_link_makes_it_invalid(
    api: httpx.Client, path: str, body: dict[str, Any]
) -> None:
    # Only the fingerprint of a token reaches the database.
    assert_error(api.post(path, json=body), 400, "invalid_token")


def test_register_with_a_nul_character_creates_no_account(api: httpx.Client) -> None:
    email = unique_email()

    response = api.post(
        "/auth/register",
        json={"email": email, "raw_password": DEFAULT_PASSWORD, "display_name": NUL},
    )

    body = assert_error(response, 422, "validation_error")
    assert body["detail"][0]["type"] == "display_name_characters"
    assert_error(login(api, email, DEFAULT_PASSWORD), 401, "authentication_error")


def _escaped_json(document: object) -> dict[str, Any]:
    # httpx's own json= writes UTF-8, which cannot carry half a surrogate pair.
    return {
        "content": json.dumps(document),
        "headers": {"content-type": "application/json"},
    }


# Every endpoint with text in its body: (method, path, JSON body).
TEXT_BODIES: list[tuple[str, str, dict[str, str]]] = [
    ("POST", "/auth/guest", {"display_name": "Ana", "avatar": "lion"}),
    (
        "POST",
        "/auth/register",
        {"email": "a@example.com", "raw_password": "x" * 8, "display_name": "Ana"},
    ),
    (
        "POST",
        "/auth/guest/register",
        {"email": "a@example.com", "raw_password": "x" * 8, "display_name": "Ana"},
    ),
    ("POST", "/auth/login", {"email": "a@example.com", "password": "x" * 8}),
    ("POST", "/auth/password/reset", {"email": "a@example.com"}),
    ("POST", "/auth/password/confirm", {"token": "t", "new_password": "x" * 8}),
    ("POST", "/auth/email/verify/confirm", {"token": "t"}),
    (
        "PATCH",
        "/users/me",
        {"email": "a@example.com", "display_name": "Ana", "avatar": "lion"},
    ),
]


@pytest.mark.parametrize(("method", "path", "body"), TEXT_BODIES)
def test_text_that_is_not_unicode_is_rejected_with_422(
    auth_client: httpx.Client, method: str, path: str, body: dict[str, str]
) -> None:
    def send(document: object) -> httpx.Response:
        return auth_client.request(method, path, **_escaped_json(document))

    for field, value in body.items():
        response = send({**body, field: value + LONE_SURROGATE})

        refused = assert_error(response, 422, "validation_error")
        assert refused["detail"] == [
            {
                "type": "string_unicode",
                "loc": ["body", field],
                "msg": "Text must be valid Unicode",
            }
        ]
    whole_body = send(LONE_SURROGATE)
    refused = assert_error(whole_body, 422, "validation_error")
    assert [issue["loc"] for issue in refused["detail"]] == [["body"]]


def test_login_with_invalid_unicode_does_not_tell_if_the_email_exists(
    api: httpx.Client, register_user: Callable[..., RegisteredUser]
) -> None:
    known, unknown = (
        api.post(
            "/auth/login",
            **_escaped_json({"email": email, "password": f"abc{LONE_SURROGATE}"}),
        )
        for email in (register_user().email, unique_email())
    )

    assert_error(known, 422, "validation_error")
    assert known.json() == unknown.json()


@pytest.mark.parametrize(
    ("content", "location"),
    [
        (rb'{"display_name": "\ud83d\ude00\ude00"}', ["body", "display_name"]),
        (rb'{"\udfff": "Ana"}', ["body"]),
        (rb'{"extra": [{"deep": "\ud800"}]}', ["body", "extra", 0, "deep"]),
        (b'{"display_name": "\xff\xfe"}', ["body"]),
        (b'{"display_name": "\xed\xa0\x80"}', ["body", "display_name"]),
        (r'{"display_name": "\ud800"}'.encode("utf-16"), ["body", "display_name"]),
    ],
    ids=["after-a-pair", "key", "nested", "not-utf-8", "raw-surrogate", "utf-16"],
)
def test_invalid_unicode_is_found_wherever_it_is(
    api: httpx.Client, content: bytes, location: list[str | int]
) -> None:
    response = api.post(
        "/auth/guest", content=content, headers={"content-type": "application/json"}
    )

    body = assert_error(response, 422, "validation_error")
    assert [issue["loc"] for issue in body["detail"]] == [location]


@pytest.mark.parametrize("path", ["/auth/login", "/no-such-path"])
def test_a_deep_body_costs_no_memory(
    api: httpx.Client, server: LiveServer, path: str
) -> None:
    # Small enough to be read, and thousands of values thousands of levels down.
    depth = 9_000
    values = ",".join(["1"] * ((64 * 1024 - 2 * depth) // 2))
    content = "[" * depth + values + "]" * depth
    before = server.peak_memory_mb()

    for _ in range(3):
        response = api.post(
            path, content=content, headers={"content-type": "application/json"}
        )
        assert response.status_code in (400, 404, 422), response.text[:200]

    assert server.peak_memory_mb() - before < 100


def test_an_escaped_emoji_is_valid_text(api: httpx.Client) -> None:
    # Two halves that belong together, as many JSON encoders write an emoji.
    password = r"\ud83d\ude00" * 8
    content = f'{{"email": "{unique_email()}", "raw_password": "{password}"}}'

    response = api.post(
        "/auth/register", content=content, headers={"content-type": "application/json"}
    )

    assert response.status_code == 201


def test_validation_error_never_repeats_the_input(api: httpx.Client) -> None:
    password = "short-7"

    response = api.post(
        "/auth/register", json={"email": unique_email(), "raw_password": password}
    )

    assert_error(response, 422, "validation_error")
    assert password not in response.text
    # Not JSON, and not text either: nothing to echo, nothing to fail on.
    binary = api.post(
        "/auth/guest", content=b"\xff\xfe", headers={"content-type": "text/plain"}
    )
    assert_error(binary, 422, "validation_error")


@pytest.mark.parametrize("chunked", [False, True], ids=["declared", "chunked"])
def test_a_body_over_64_kib_is_413(
    api: httpx.Client, server_log: ServerLogView, chunked: bool
) -> None:
    def post(size: int) -> httpx.Response:
        start, end = b'{"display_name": "Ana", "extra": "', b'"}'
        content = start + b"x" * (size - len(start) - len(end)) + end
        return api.post(
            "/auth/guest",
            # An iterator has no known length: httpx sends it in chunks.
            content=iter([content[:1000], content[1000:]]) if chunked else content,
            headers={"content-type": "application/json", "Origin": FRONTEND_URL},
        )

    assert post(64 * 1024).status_code == 201
    refused = post(64 * 1024 + 1)

    assert_error(refused, 413, "request_too_large", "The request body is too large")
    # The browser can read it, and it is in the logs.
    assert refused.headers["access-control-allow-origin"] == FRONTEND_URL
    assert server_log.wide_event_for(refused)["status_code"] == 413


def test_a_body_that_never_ends_is_408_and_the_connection_closes(
    server: LiveServer, server_log: ServerLogView
) -> None:
    head = (
        "POST /auth/login HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\n"
        f"Origin: {FRONTEND_URL}\r\nContent-Length: 1000\r\n\r\n{{"
    ).encode()
    address = ("127.0.0.1", server.port)
    with (
        socket_module.create_connection(address, 30) as silent,
        socket_module.create_connection(address, 30) as slow,
    ):
        silent.sendall(head)
        slow.sendall(head)
        opened = time.monotonic()
        # A byte now and then does not buy more time.
        while time.monotonic() - opened < 8:
            slow.sendall(b" ")
            time.sleep(1)
        ended = []
        for connection in (silent, slow):
            answer = b""
            while more := connection.recv(4096):
                answer += more
            assert answer.startswith(b"HTTP/1.1 408 ")
            assert b'"request_timeout"' in answer
            assert b"access-control-allow-origin" in answer
            ended.append(time.monotonic() - opened)
        # Against each other, because a machine that stands still delays both.
        assert ended[0] > 9
        assert ended[1] - ended[0] < 2
    server_log.wait_for(lambda e: e.get("status_code") == 408)


def test_a_request_does_not_wait_for_a_lock_for_ever(
    auth_client: httpx.Client, db: Database, server_log: ServerLogView
) -> None:
    with psycopg.connect(db.url) as other:
        other.execute('SELECT 1 FROM "user" FOR UPDATE')
        # The client gives up after its own timeout, so an answer is the proof.
        blocked = auth_client.patch("/users/me", json={"display_name": "Later"})
        other.rollback()

    assert_error(blocked, 500, "internal_server_error")
    assert "lock timeout" in server_log.wide_event_for(blocked)["error_message"]
    again = auth_client.patch("/users/me", json={"display_name": "Later"})
    assert again.status_code == 200


def test_unhandled_error_is_a_json_500_the_frontend_can_read(
    register_user: Callable[..., RegisteredUser], db: Database
) -> None:
    user = register_user()
    with drop_server_connections(db, user.client):
        response = user.client.get("/users/me", headers={"Origin": FRONTEND_URL})

    assert_error(response, 500, "internal_server_error", "Internal Server Error")
    assert response.headers["access-control-allow-origin"] == FRONTEND_URL
    # The server recovers, and keeps the connection open: the next request
    # goes over the same TCP connection (uvicorn closes it after a crash).
    follow_up = user.client.get("/users/me")
    assert follow_up.status_code == 200
    stream = follow_up.extensions["network_stream"]
    assert stream is response.extensions["network_stream"]
