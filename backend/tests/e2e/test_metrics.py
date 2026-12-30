"""The metrics address, its numbers, and the alerts in the log."""

from __future__ import annotations

import math
import re
import socket as socket_module
import time
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING

import httpx
import psycopg
import pytest

from tests.e2e.helpers import guest_session
from tests.e2e.sockets import SocketClient, open_sockets
from tests.e2e.stack import BACKEND_DIR, PATIENCE_S, LiveServer, quick_environment
from tests.e2e.table import Table, let_play, start_game

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from tests.e2e.stack import Database

RULES = BACKEND_DIR / "app/core/metrics/alerts.rules.yml"
Numbers = dict[str, float]


def free_ports() -> int:
    """Return a port that is free, and the next one too."""
    while True:
        with socket_module.socket() as first, socket_module.socket() as second:
            first.bind(("127.0.0.1", 0))
            port = int(first.getsockname()[1])
            try:
                second.bind(("127.0.0.1", port + 1))
            except (OSError, OverflowError):
                continue
            return port


def scrape(port: int) -> str:
    response = httpx.get(f"http://127.0.0.1:{port}/metrics", timeout=5)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain; version=")
    return response.text


def numbers(port: int) -> Numbers:
    """Every series, by its name and labels as they are written."""
    lines = [line for line in scrape(port).splitlines() if not line.startswith("#")]
    return {name: float(value) for name, value in (li.rsplit(" ", 1) for li in lines)}


def wait_for(
    port: int, done: Callable[[Numbers], bool], seconds: float = PATIENCE_S
) -> Numbers:
    deadline = time.monotonic() + seconds
    while True:
        try:
            if done(found := numbers(port)):
                return found
        except httpx.TransportError:
            found = {}
        assert time.monotonic() < deadline, {
            k: v for k, v in found.items() if "bucket" not in k
        }
        time.sleep(0.05)


class Measured:
    """Two servers on one database, each with its metrics port."""

    def __init__(self, database: Database) -> None:
        self.db = database
        self.ports = (first := free_ports(), first + 1)
        self.servers = [
            LiveServer(
                {
                    **quick_environment(database.url),
                    "METRICS_PORT": str(port),
                    "METRICS_CHECK_SECONDS": "0.1",
                }
            )
            for port in self.ports
        ]


@pytest.fixture(scope="module")
def measured(new_database: Callable[[], Database]) -> Iterator[Measured]:
    pair = Measured(new_database())
    try:
        for server in pair.servers:
            server.start()
        yield pair
    finally:
        for server in pair.servers:
            server.stop()


def test_players_cannot_reach_the_metrics(
    api: httpx.Client, measured: Measured
) -> None:
    # The address of the API never has them, whether they are on or not.
    assert api.get("/metrics").status_code == 404
    on = measured.servers[0].base_url
    assert httpx.get(f"{on}/metrics").status_code == 404
    # The other port has nothing else, and survives what is not a request.
    port = measured.ports[0]
    assert httpx.get(f"http://127.0.0.1:{port}/health").status_code == 404
    assert httpx.post(f"http://127.0.0.1:{port}/metrics").status_code == 404
    with socket_module.create_connection(("127.0.0.1", port)) as raw:
        raw.sendall(b"x" * 100_000)
    scrape(port)


def test_a_table_over_two_processes_is_counted_right(measured: Measured) -> None:
    one, other = measured.servers
    before = [numbers(port) for port in measured.ports]
    with (
        httpx.Client(base_url=one.base_url, timeout=PATIENCE_S) as api,
        open_sockets(one) as here,
        open_sockets(other) as there,
    ):
        guests = [guest_session(api, display_name="Secret Name") for _ in range(3)]
        ids = [
            api.get("/users/me", headers={"Authorization": f"Bearer {g}"}).json()["id"]
            for g in guests
        ]
        game_id = start_game(measured.db, ids, "fixed")
        for session, server in zip(guests, (one, one, other), strict=True):
            client = SocketClient(server.base_url)
            (here if server is one else there).append(client)
            client.hello(session)
        table = Table(game_id, [*here, *there])
        table.play(0, {"type": "roll_first"})  # Received by the first process,
        table.play(2, {"type": "roll_first"})  # and this one by the second.
        table.play(1, {"type": "roll_first"})
        assert table.refuse(0, {"type": "end_turn"})["type"] == "rules"
        login = {"email": "nobody@example.com", "password": "a wrong password"}
        assert api.post("/auth/login", json=login).status_code == 401

        texts = [scrape(port) for port in measured.ports]
        after = [
            wait_for(port, lambda n: n["comarca_games_running"] == 1)
            for port in measured.ports
        ]

    def grew(name: str) -> list[float]:
        return [
            new.get(name, 0) - old.get(name, 0)
            for old, new in zip(before, after, strict=True)
        ]

    assert grew("comarca_move_committed_seconds_count") == [2, 1]
    delivered = "comarca_move_delivered_seconds_count"
    assert grew(delivered + '{viewers="same_process"}') == [2, 1]
    assert grew(delivered + '{viewers="other_process"}') == [1, 2]
    took = grew('comarca_move_delivered_seconds_sum{viewers="other_process"}')
    assert all(0 < seconds < 5 for seconds in took)
    assert [n["comarca_open_sockets"] for n in after] == [2, 1]
    refusals = [name for name in after[0] if name.startswith("comarca_moves_refused")]
    assert sum(sum(grew(name)) for name in refusals) == 1
    assert grew("comarca_failed_logins_total") == [1, 0]
    # What the database knows is the same everywhere.
    assert [n["comarca_queue_people"] for n in after] == [0, 0]
    assert [n["comarca_games_overdue"] for n in after] == [0, 0]
    assert after[0]['comarca_database_pool_size{pool="play"}'] == 5
    assert 'comarca_garbage_pause_seconds_count{generation="2"}' in after[0]
    assert [n["comarca_busy"] for n in after] == [0, 0]

    # Nothing about a person or a game.
    for secret in (*ids, *guests, game_id, "Secret Name", "nobody@example.com"):
        assert all(secret not in text for text in texts)
    measured.db.empty_all()


def test_a_game_that_stands_still_calls_a_person(measured: Measured) -> None:
    """The engine has no library for its rules version, so no timer can go on."""
    game_id = start_game(measured.db, [None, None, None], "fixed", rules_version=999)
    let_play(measured.db, game_id)
    measured.db.execute("UPDATE games SET deadline = now() - interval '1 minute'")
    fault = 'comarca_engine_faults_total{kind="unknown_version"}'
    try:
        # The first look may have the time of a moment just before the UPDATE.
        wait_for(
            measured.ports[0],
            lambda n: (
                n["comarca_games_overdue"] == 1
                and n["comarca_games_most_overdue_seconds"] >= 60
            ),
        )
        for port in measured.ports:
            wait_for(port, lambda n: n["comarca_games_overdue"] == 1)
        # Whichever process found the game first.
        deadline = time.monotonic() + PATIENCE_S
        while not sum(numbers(port)[fault] for port in measured.ports):
            assert time.monotonic() < deadline
        log = measured.servers[0].log
        alert = log.wait_for(lambda event: event.get("alert") == "late_deadlines")
        assert (alert["level"], alert["message"]) == ("ERROR", "late_deadlines")
        assert alert["games"] == 1
    finally:
        measured.db.empty_all()
    log.wait_for(lambda event: event.get("alert") == "late_deadlines_ended")
    # One line for all that time, not one in each round.
    assert [e.get("alert") for e in log.events()].count("late_deadlines") == 1


def test_before_the_first_look_the_numbers_are_unknown(
    new_database: Callable[[], Database],
) -> None:
    """And not zero games in a database that does not answer."""
    server = Measured(new_database()).servers[0]
    port = int(server.env["METRICS_PORT"])
    with psycopg.connect(server.env["DB_URL"]) as other, ThreadPoolExecutor(1) as pool:
        other.execute("LOCK TABLE games IN ACCESS EXCLUSIVE MODE")
        started = pool.submit(server.start)
        try:
            # The first look waits for the lock for up to 2 s.
            first = wait_for(port, lambda _: True)
            for name in ("comarca_games_running", "comarca_database_answers"):
                assert math.isnan(first[name]), name
            wait_for(port, lambda n: n["comarca_database_answers"] == 0)
            other.rollback()
            wait_for(port, lambda n: n["comarca_games_running"] == 0)
        finally:
            other.rollback()
            started.result()
            server.stop()


def test_an_outage_calls_a_person(measured: Measured) -> None:
    log, port = measured.servers[1].log, measured.ports[1]
    measured.db.allow_connections(False)
    try:
        measured.db.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
            "WHERE datname = current_database() AND pid <> pg_backend_pid()"
        )
        # The numbers of the database are unknown now, and the rest is still there.
        down = wait_for(port, lambda n: n["comarca_database_answers"] == 0)
        assert math.isnan(down["comarca_games_running"])
        alert = log.wait_for(lambda e: e.get("alert") == "database_not_answering")
        assert alert["level"] == "ERROR"
    finally:
        measured.db.allow_connections(True)
    wait_for(port, lambda n: n["comarca_database_answers"] == 1)
    log.wait_for(lambda e: e.get("alert") == "database_not_answering_ended")


def test_the_rules_ask_for_metrics_that_exist(measured: Measured) -> None:
    """Also before the first event: a counter that is not there yet cannot increase."""
    found = numbers(measured.ports[0])
    series = {name.split("{")[0] for name in found}
    asked = set(re.findall(r"comarca_\w+", RULES.read_text()))
    assert asked
    assert asked <= series
    assert 'comarca_engine_faults_total{kind="trap"}' in found
    assert 'comarca_moves_refused_total{by="server",code="server_error"}' in found
