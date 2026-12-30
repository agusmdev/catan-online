"""Health check, API docs and CORS: the parts every client depends on."""

from __future__ import annotations

import subprocess
import sys
from typing import TYPE_CHECKING

import httpx
import psycopg
import pytest

from tests.e2e.helpers import create_guest, create_room
from tests.e2e.stack import (
    BACKEND_DIR,
    FRONTEND_URL,
    PATIENCE_S,
    LiveServer,
    server_environment,
)

if TYPE_CHECKING:
    from collections.abc import Iterator

    from tests.e2e.stack import Database


def test_health_reports_the_api_and_the_rules_engine_run(api: httpx.Client) -> None:
    response = api.get("/health")

    assert response.status_code == 200
    engine = response.json()["engine"]
    assert (engine["status"], engine["rules_version"]) == ("ok", 1)


def test_openapi_schema_describes_the_api(api: httpx.Client) -> None:
    response = api.get("/openapi.json")

    assert response.status_code == 200
    schema = response.json()
    # The API title is the APP_NAME setting (see server_environment in stack.py).
    assert schema["info"]["title"] == "backend-e2e"
    assert {"/auth/register", "/auth/login", "/users/me"} <= schema["paths"].keys()


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/docs/oauth2-redirect"])
def test_api_docs_pages_are_served(api: httpx.Client, path: str) -> None:
    response = api.get(path)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")


def test_cors_preflight_allows_the_frontend_origin(api: httpx.Client) -> None:
    response = api.options(
        "/auth/login",
        headers={
            "Origin": FRONTEND_URL,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == FRONTEND_URL
    assert response.headers["access-control-allow-credentials"] == "true"
    allowed_headers = response.headers["access-control-allow-headers"].lower()
    assert "authorization" in allowed_headers


def test_cors_preflight_rejects_an_unknown_origin(api: httpx.Client) -> None:
    response = api.options(
        "/auth/login",
        headers={
            "Origin": "http://evil.example",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_cors_headers_are_on_regular_responses(api: httpx.Client) -> None:
    response = api.get("/health", headers={"Origin": FRONTEND_URL})

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == FRONTEND_URL


def test_an_answer_of_the_api_is_data_and_never_a_page(api: httpx.Client) -> None:
    for response in (api.get("/health"), api.get("/no-such-path")):
        headers = response.headers
        assert headers["x-content-type-options"] == "nosniff"
        assert headers["referrer-policy"] == "no-referrer"
        assert headers["content-security-policy"] == (
            "default-src 'none'; frame-ancestors 'none'"
        )
        assert "strict-transport-security" not in headers


# --- Online -------------------------------------------------------------------


@pytest.fixture(scope="module")
def online(database: Database) -> Iterator[LiveServer]:
    """A server as the Dockerfile starts it, with the settings of one online."""
    env = {
        **server_environment(database.url),
        "ENVIRONMENT": "production",
        "PASSWORD_HASH_COST": "standard",
        "FRONTEND_URL": "https://comarca.example",
    }
    role = (sys.executable, "-m", "app.database.server_role")
    # The user is there already at every start but the first.
    subprocess.run([*role, "true"], cwd=BACKEND_DIR, env=env, check=True, timeout=60)
    server = LiveServer(env, through=role)
    server.start()
    yield server
    server.stop()


def test_a_server_online_shows_only_what_players_need(online: LiveServer) -> None:
    with httpx.Client(base_url=online.base_url, timeout=PATIENCE_S) as client:
        for path in ("/docs", "/redoc", "/openapi.json", "/docs/oauth2-redirect"):
            assert client.get(path).status_code == 404, path
        for origin, allowed in (
            ("https://comarca.example", "https://comarca.example"),
            ("http://localhost:3000", None),
        ):
            answer = client.get("/health", headers={"Origin": origin})
            assert answer.headers.get("access-control-allow-origin") == allowed
            hsts = answer.headers["strict-transport-security"]
            assert hsts == "max-age=31536000"


def test_the_server_is_no_superuser_of_the_database(online: LiveServer) -> None:
    with httpx.Client(base_url=online.base_url, timeout=PATIENCE_S) as client:
        guest = create_guest(client)
        client.headers["Authorization"] = f"Bearer {guest['id']}"
        create_room(client, players=3)  # it writes, and tells the other processes
        assert client.delete("/users/me").status_code == 204

    url = online.environment()["DB_URL"]
    with psycopg.connect(url, autocommit=True) as connection:
        name = connection.execute("SELECT current_user").fetchone()
        assert name == ("app_server",)
        for forbidden in (
            "COPY (SELECT 1) TO PROGRAM 'true'",
            "SELECT pg_read_file('/etc/passwd')",
            "CREATE TABLE more (id int)",
            'DROP TABLE "user"',
            "ALTER ROLE app_server SUPERUSER",
            "SELECT rolpassword FROM pg_authid",
        ):
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                connection.execute(forbidden)
