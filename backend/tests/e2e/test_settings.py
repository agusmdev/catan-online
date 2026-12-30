"""What the server demands of its settings before it starts.

FRONTEND_URL, the address players open, tells whether it is online.
"""

from __future__ import annotations

import os
import subprocess
import sys
from typing import TYPE_CHECKING

import httpx
import pytest
from websockets.sync.client import connect
from websockets.typing import Origin

from tests.e2e.stack import BACKEND_DIR, LiveServer, server_environment

if TYPE_CHECKING:
    from tests.e2e.stack import Database

# As docker-compose.yml passes them when .env has nothing but FRONTEND_URL.
NOTHING_SET = {
    "ENVIRONMENT": "local",
    "DEBUG_MODE": "false",
    "DB_URL": "postgresql://app:app@db:5432/app",
    "GOOGLE_CLIENT_ID": "",
    "GOOGLE_CLIENT_SECRET": "",
    "GOOGLE_REDIRECT_URI": "http://localhost:9095/auth/oauth/google/callback",
    "GOOGLE_TEST_SERVER": "",
    "PASSWORD_HASH_COST": "standard",
}
SAFE = {
    "ENVIRONMENT": "production",
    "FRONTEND_URL": "https://comarca.example",
    "DB_URL": "postgresql://app:a-long-secret@db:5432/app",
}


def refusal(settings: dict[str, str]) -> list[str]:
    """Do what the server does first, and return the lines it ends with, if any."""
    done = subprocess.run(
        [sys.executable, "-c", "import app.core.config"],
        cwd=BACKEND_DIR,
        env={**os.environ, **NOTHING_SET, **settings},
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert bool(done.returncode) == bool(done.stderr), done.stderr
    return done.stderr.splitlines()


def test_a_server_online_says_all_that_is_unsafe_in_one_line_each() -> None:
    title, *lines = refusal(
        {
            "FRONTEND_URL": "http://comarca.example",
            "DEBUG_MODE": "true",
            "GOOGLE_CLIENT_ID": "an-id",
        }
    )

    assert title == "The server does not start with these settings:"
    assert [line.split(":")[0] for line in lines] == [
        "- ENVIRONMENT",
        "- FRONTEND_URL",
        "- GOOGLE_REDIRECT_URI",
        "- DEBUG_MODE",
        "- POSTGRES_PASSWORD",
    ]


@pytest.mark.parametrize(
    ("setting", "named"),
    [
        ({"ENVIRONMENT": "local"}, "ENVIRONMENT"),
        ({"ENVIRONMENT": "test"}, "ENVIRONMENT"),
        ({"FRONTEND_URL": "http://8.8.8.8:3000"}, "FRONTEND_URL"),
        ({"FRONTEND_URL": "comarca.example"}, "FRONTEND_URL"),
        ({"DEBUG_MODE": "true"}, "DEBUG_MODE"),
        ({"DB_URL": "postgresql://app:%61pp@db/app"}, "POSTGRES_PASSWORD"),
    ],
)
def test_one_unsafe_setting_is_enough(setting: dict[str, str], named: str) -> None:
    lines = refusal({**SAFE, **setting})

    assert len(lines) == 2, lines
    assert lines[1].startswith(f"- {named}: ")


@pytest.mark.parametrize(
    "address",
    [
        "http://localhost:3000",
        "http://192.168.1.20:3000",
        "http://[fd00::20]:3000",
        "http://mi-pc.local:3000",
    ],
)
def test_nothing_to_set_on_this_computer_and_the_home_network(address: str) -> None:
    assert refusal({"FRONTEND_URL": address}) == []


def test_the_address_of_the_pages_has_no_path() -> None:
    path = refusal({**SAFE, "FRONTEND_URL": "https://comarca.example/juego"})
    assert path[1:] == ["- FRONTEND_URL: write only the address, without a path"]


def test_an_address_with_a_slash_at_the_end_lets_browsers_in(
    database: Database,
) -> None:
    server = LiveServer(
        {
            **server_environment(database.url),
            "FRONTEND_URL": "http://LocalHost:3000/",
        }
    )
    server.start()
    try:
        origin = "http://localhost:3000"
        answer = httpx.get(f"{server.base_url}/health", headers={"Origin": origin})
        assert answer.headers["access-control-allow-origin"] == origin
        socket = f"{server.base_url.replace('http', 'ws', 1)}/ws"
        with connect(socket, origin=Origin(origin)):
            pass  # refused, it would raise
    finally:
        server.stop()


def test_a_server_with_safe_settings_runs(database: Database) -> None:
    server = LiveServer(
        {
            **server_environment(database.url),
            "ENVIRONMENT": "production",
            "PASSWORD_HASH_COST": "standard",
            "FRONTEND_URL": "https://comarca.example",
        }
    )
    server.start()  # it waits until /health answers 200
    server.stop()


def test_too_few_connections_for_the_processes() -> None:
    few = {"DB_CONNECTIONS": "20", "SERVER_PROCESSES": "4"}
    assert refusal(few)[1:] == ["- DB_PLAY_POOL_SIZE must be at least 2"]
    assert refusal({**few, "DB_CONNECTIONS": "120"}) == []
