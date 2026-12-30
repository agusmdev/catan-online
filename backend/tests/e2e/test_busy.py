"""A server with more to do than it can: what is new waits, and running games go on."""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING

import httpx
import pytest

from tests.e2e.helpers import ROOM_SETTINGS, assert_error, guest_session, public_profile
from tests.e2e.sockets import SocketClient, open_sockets
from tests.e2e.stack import (
    FRONTEND_URL,
    PATIENCE_S,
    LiveServer,
    unlimited_environment,
)
from tests.e2e.table import Table, start_game, watch_game

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from tests.e2e.stack import Database

NOBODY = "00000000-0000-4000-8000-000000000000"


@pytest.fixture(scope="module")
def own_server(
    new_database: Callable[[], Database],
) -> Iterator[tuple[LiveServer, Database]]:
    database = new_database()
    # A healthy server is a few milliseconds late, also on a full machine.
    server = LiveServer({**unlimited_environment(database.url), "BUSY_LAG_MS": "150"})
    server.start()
    try:
        yield server, database
    finally:
        server.stop()


def test_a_busy_server_refuses_only_what_can_wait(
    own_server: tuple[LiveServer, Database],
) -> None:
    server, db = own_server
    with (
        httpx.Client(base_url=server.base_url, timeout=PATIENCE_S) as api,
        open_sockets(server) as sockets,
    ):
        sessions = [guest_session(api) for _ in range(3)]
        users = [public_profile(api, session)["user_id"] for session in sessions]
        game_id = start_game(db, users, "fixed")
        for session in sessions:
            sockets.append(client := SocketClient(server.base_url))
            client.hello(session)
        table = Table(game_id, sockets)
        me = {"Authorization": f"Bearer {sessions[0]}", "Origin": FRONTEND_URL}

        # The machine gives it no processor for a while, as when others take it all.
        server.freeze()
        time.sleep(5)
        server.unfreeze()
        deadline = time.monotonic() + PATIENCE_S
        while (new := api.post("/rooms", json=ROOM_SETTINGS, headers=me)).is_success:
            assert time.monotonic() < deadline, "the server did not notice"
            time.sleep(0.05)

        assert_error(new, 503, "server_busy")
        assert new.headers["retry-after"] == "10"
        # Or the browser could not read why.
        assert new.headers["access-control-allow-origin"] == FRONTEND_URL
        for method, path in (
            ("POST", "/auth/guest"),
            ("POST", "/auth/register"),
            ("POST", "/queue"),
            ("POST", "/rooms/watch"),
            ("POST", f"/rooms/{NOBODY}/start"),
            ("POST", f"/rooms/{NOBODY}/rematch"),
            ("GET", "/ratings?page=1"),
            ("GET", f"/users/{users[0]}/games"),
            ("GET", f"/games/{NOBODY}/statistics"),
            ("GET", f"/games/{NOBODY}/replay"),
        ):
            refused = api.request(method, path, headers=me)
            assert_error(refused, 503, "server_busy")

        # Who plays goes on, also after loading the page again.
        for path in ("/users/me", "/games", "/health"):
            assert api.get(path, headers=me).status_code == 200
        table.play(0, {"type": "roll_first"})
        table.watch(1, table.players[1])
        table.play(1, {"type": "roll_first"})

        # And then it takes everybody again.
        deadline = time.monotonic() + PATIENCE_S
        while (new := api.post("/rooms", json=ROOM_SETTINGS, headers=me)).status_code:
            if new.status_code != 503:
                break
            assert time.monotonic() < deadline, "it stayed busy"
            time.sleep(0.2)
        assert_error(new, 409, "already_playing")
    alerts = [event.get("alert") for event in server.log.events()]
    assert [a for a in alerts if a and a.startswith("server_busy")] == [
        "server_busy",
        "server_busy_ended",
    ]


def test_everybody_gets_in_when_a_crowd_comes_at_once(
    own_server: tuple[LiveServer, Database],
) -> None:
    """As after a restart: many more people than the door lets in together."""
    server, db = own_server
    with (
        httpx.Client(base_url=server.base_url, timeout=PATIENCE_S) as api,
        open_sockets(server) as sockets,
    ):
        sessions = [guest_session(api) for _ in range(30)]
        users = [public_profile(api, session)["user_id"] for session in sessions]
        games = [start_game(db, users[i : i + 3], "fixed") for i in range(0, 30, 3)]
        sockets += [SocketClient(server.base_url) for _ in sessions]

        def come_back(number: int) -> int:
            socket = sockets[number]
            socket.hello(sessions[number])
            socket.send(watch_game(games[number // 3]))
            return socket.receive("seat_snapshot")["view"]["seat"]

        with ThreadPoolExecutor(len(sessions)) as crowd:
            seats = list(crowd.map(come_back, range(len(sessions))))
        assert seats == [0, 1, 2] * 10
