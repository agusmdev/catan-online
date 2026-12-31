"""Several server processes on one database: the people of a table are in different ones.

``one`` and ``other`` are two real servers. A table has seats 0 and 2 on ``one``, and
seats 1 and 3 on ``other``.
"""

from __future__ import annotations

import itertools
import json
import os
import signal
import socket as socket_module
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING, Any

import httpx
import psycopg
import pytest
from websockets.exceptions import InvalidStatus

from tests.e2e import engine, murallas
from tests.e2e.helpers import create_room, guest_session, join_room
from tests.e2e.positions import last_moment, position
from tests.e2e.sockets import SocketClient, open_sockets
from tests.e2e.stack import (
    BACKEND_DIR,
    PATIENCE_S,
    LiveServer,
    server_environment,
    unlimited_environment,
)
from tests.e2e.table import Table, pass_time, start_game
from tests.e2e.test_metrics import free_ports, wait_for

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from tests.e2e.helpers import Guest
    from tests.e2e.stack import Database

    NewGuest = Callable[..., Guest]
    Connect = Callable[..., SocketClient]
    Deal = Callable[..., Table]

REPLACED = {
    "type": "closing",
    "reason": "replaced",
    "action": "stop",
    "retry_after_ms": 0,
}
# The connections with which the servers of this database hear each other. The other
# workers of the run have databases of their own in the same Postgres.
LINES = "application_name LIKE 'live-%%' AND datname = current_database()"
STRANGERS = 3
# Until a process has surely told the others who is there. Nothing here shows it.
TOLD_S = 1.5
SOCKETS = 20


@pytest.fixture(scope="module")
def one(fast_server: LiveServer) -> LiveServer:
    return fast_server


@pytest.fixture(scope="module")
def other(database: Database) -> Iterator[LiveServer]:
    live = LiveServer(
        {
            **unlimited_environment(database.url),
            "WS_UNSIGNED_PER_ADDRESS": str(STRANGERS),
            "WS_SOCKETS_PER_ADDRESS": str(SOCKETS),
            "DB_LOCK_TIMEOUT_MS": "1000",
            "DB_TRANSACTION_TIMEOUT_MS": "2500",
        }
    )
    live.start()
    try:
        yield live
    finally:
        live.stop()


@pytest.fixture
def connect(one: LiveServer, other: LiveServer) -> Iterator[Connect]:
    """Factory: a signed-in socket on one of the servers."""
    with open_sockets(one) as here, open_sockets(other) as there:

        def _connect(user: Guest, server: LiveServer) -> SocketClient:
            socket = SocketClient(server.base_url)
            (here if server is one else there).append(socket)
            socket.hello(user.session_id)
            return socket

        yield _connect


@pytest.fixture
def deal(
    connect: Connect,
    one: LiveServer,
    other: LiveServer,
    new_guest: NewGuest,
    db: Database,
) -> Deal:
    """Factory: a game over both servers, with everybody there."""

    def _deal(state: Any = None, players: int = 4, **columns: Any) -> Table:
        users = [new_guest(f"Seat {seat}") for seat in range(players)]
        is_fixed = players == 3 and "expansion" not in columns
        mode = "fixed" if is_fixed else "variable"
        ids = [user.id for user in users]
        game_id = start_game(db, ids, mode, state=state, **columns)
        servers = [one, other, one, other]
        sockets = [
            connect(user, server) for user, server in zip(users, servers, strict=False)
        ]
        table = Table(game_id, sockets)
        table.users = users
        settle(table)
        return table

    return _deal


def settle(table: Table) -> None:
    """Forget who arrived. A note may still be on its way to the other server."""
    time.sleep(0.5)
    for socket in table.viewers.values():
        socket.drain()


# --- One table in two processes ----------------------------------------------


def test_the_table_plays_as_if_in_one_process(deal: Deal, db: Database) -> None:
    table = deal()

    for _ in range(30):  # Each step waits until all four have the same update.
        table.step()

    seq, state = db.fetch_one("SELECT seq, state FROM games")
    assert seq == table.seq
    logs = []
    for viewer, socket in table.viewers.items():
        snapshot = table.watch(viewer, socket)
        assert snapshot["view"] == engine.view(state, viewer)
        logs.append([(move["seq"], move["origin"]) for move in snapshot["recent"]])
    # Both processes know what happened, not only the one that stored it.
    assert logs == [logs[0]] * 4
    assert len(logs[0]) == min(30, seq)


def test_crossing_moves_have_one_order_everywhere(deal: Deal) -> None:
    table = deal()
    sends = [
        (socket, table.message({"type": "roll_first"})) for socket in table.players
    ]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda pair: pair[0].send(pair[1]), sends))

    for seq in range(1, 5):
        seats = {u["events"][0]["seat"] for u in table.collect(seq).values()}
        assert len(seats) == 1, "the viewers saw different orders"


def test_the_newest_tab_is_in_another_process(
    deal: Deal, connect: Connect, other: LiveServer
) -> None:
    table = deal()
    old, new = table.players[0], connect(table.users[0], other)

    table.watch(0, new)

    assert old.closing() == REPLACED
    # Nobody else noticed: the seat was never empty.
    for seat in (1, 2, 3):
        assert table.players[seat].is_quiet()
    table.play(0, {"type": "roll_first"})


def test_what_somebody_writes_reaches_the_seats_everywhere(
    deal: Deal, db: Database, one: LiveServer, other: LiveServer
) -> None:
    table = deal()
    author, blocker = table.users[1], table.users[2]
    # Guests cannot block, but the seat does not matter for who may read.
    db.execute(
        "INSERT INTO blocks (blocker_id, blocked_id, created_at, updated_at) "
        "VALUES (%s, %s, now(), now())",
        (blocker.id, author.id),
    )

    for server, text in ((one, "Desde aquí"), (other, "Desde allá")):
        written = httpx.post(
            f"{server.base_url}/games/{table.game_id}/chat",
            json={"text": text},
            headers={"Authorization": f"Bearer {author.session_id}"},
        )
        assert written.status_code == 201, written.text
        for seat in (0, 1, 3):
            told = table.players[seat].next()
            assert (told["type"], told["message"]["text"]) == ("chat", text)
            assert told["message"]["id"] == written.json()["id"]
            assert told["message"]["player"]["user_id"] == str(author.id)
    assert table.players[2].is_quiet()
    # It moves nothing: the next move comes as an update, and not as a new snapshot.
    table.play(0, {"type": "roll_first"})


def test_who_is_connected_and_reactions(deal: Deal) -> None:
    table = deal()
    reaction = {"type": "phrase", "key": "nice_move"}
    table.players[1].send(
        {"type": "react", "game_id": table.game_id, "reaction": reaction}
    )
    for socket in table.viewers.values():
        said = socket.next()
        assert (said["type"], said["seat"], said["reaction"]) == (
            "reaction",
            1,
            reaction,
        )

    table.players[3].socket.socket.shutdown(socket_module.SHUT_RDWR)
    for viewer in (0, 1, 2):
        status = table.viewers[viewer].receive("game_status")
        connected = [player["connected"] for player in status["players"]]
        assert connected == [True, True, True, False]


def test_the_end_of_a_game_reaches_both(deal: Deal) -> None:
    state, seat, move = last_moment()
    table = deal(state, players=3)

    table.play(seat, move)

    assert table.phase["type"] == "finished"
    for socket in table.viewers.values():
        assert socket.receive("game_over")["outcome"]["ending"] == "won"


def test_what_is_due_is_done_once_and_seen_everywhere(deal: Deal, db: Database) -> None:
    """Every process finds the same passed deadlines: of a clock, and then of a bot."""
    table = deal(position("main"), turn_seconds=60)
    seen: dict[Any, list[tuple[int, str]]] = {viewer: [] for viewer in table.viewers}

    def read(viewer: Any) -> None:
        update = table.viewers[viewer].receive("seat_update")
        seen[viewer].append((update["seq"], update["origin"]))

    pass_time(db, table.game_id, 62)
    for viewer in table.viewers:
        read(viewer)
    # It is the turn of seat 1, in the other process, and they leave.
    left = table.users[1].client.post(f"/games/{table.game_id}/leave")
    assert left.is_success, left.text
    for viewer in (0, 2, 3):
        read(viewer)
        read(viewer)

    assert seen[1] == [(1, "timer")]
    for viewer in (0, 2, 3):
        assert seen[viewer] == [(1, "timer"), (2, "bot"), (3, "bot")]
    stored = db.fetch_all("SELECT seq, origin::text FROM game_moves ORDER BY seq")
    assert stored[:3] == seen[0]


def test_a_sack_and_a_retreat_wait_for_people_in_both(deal: Deal) -> None:
    """Two phases of Murallas in which somebody acts who does not have the turn."""
    options = {"players": 3, "expansion": murallas.MURALLAS, "turn_seconds": 60}
    table = deal(murallas.sack(), **options)
    choices = [
        (table.players[seat], table.message(engine.legal(view)["default"]))
        for seat, view in table.views.items()
    ]
    with ThreadPoolExecutor(3) as pool:  # All three at the same moment.
        list(pool.map(lambda pair: pair[0].send(pair[1]), choices))
    seats = set()
    for seq in (1, 2, 3):
        told = [update["events"][0] for update in table.collect(seq).values()]
        assert told == [told[0]] * 3, "the viewers saw different orders"
        seats.add(told[0]["event"]["event"]["seat"])
    assert seats == {0, 1, 2}
    assert table.phase["type"] == "main"

    table = deal(murallas.main(), **options)
    table.play(0, murallas.march())  # In one process, and the answer in the other.
    assert murallas.phase_of(table.views[2]["public"]) == "retreat"
    table.play(1, engine.legal(table.views[1])["default"])
    assert table.phase["type"] == "main"


# --- Rooms -------------------------------------------------------------------


def _watch_room(socket: SocketClient, room_id: str) -> None:
    socket.send({"type": "watch", "target": {"type": "room", "room_id": room_id}})


def _connected(message: dict[str, Any]) -> list[bool]:
    return [
        seat["occupant"]["connected"]
        for seat in message["room"]["seats"]
        if seat["occupant"]["type"] == "person"
    ]


def test_a_room_over_two_processes(
    connect: Connect, one: LiveServer, other: LiveServer, new_guest: NewGuest
) -> None:
    """The requests go to a third one, the server of the other tests."""
    ana, beto = new_guest("Ana"), new_guest("Beto")
    room = create_room(ana.client)
    join_room(beto.client, room)
    path = f"/rooms/{room['room_id']}"
    here, there = connect(ana, one), connect(beto, other)
    for socket in (here, there):
        _watch_room(socket, room["room_id"])

    # Each learns that the other one is there, and HTTP says the same.
    for socket in (here, there):
        socket.receive("room", lambda m: _connected(m) == [True, True])
    shown = ana.client.get(path).json()
    assert _connected({"room": shown}) == [True, True]

    changed = beto.client.put(f"{path}/colour", json={"colour": "red"}).json()
    for socket in (here, there):
        socket.receive("room", lambda m: m["room"]["version"] == changed["version"])

    assert ana.client.delete(f"{path}/players/{beto.id}").is_success
    assert there.receive("room_ended")["reason"] == "removed"
    here.receive("room", lambda m: _connected(m) == [True])


def test_a_removal_that_crosses_a_watch_wins(
    connect: Connect, other: LiveServer, new_guest: NewGuest, database: Database
) -> None:
    """The server reads the room, hears that the player is out, and must not send what it
    read. The window is under a millisecond, so this says it at many moments."""
    ana = new_guest("Ana")
    room_id = create_room(ana.client)["room_id"]
    note = {"kind": "room", "room": room_id, "gone": {ana.id: "removed"}}
    socket = connect(ana, other)
    crossed = 0
    for attempt in range(150):
        _watch_room(socket, room_id)
        time.sleep(attempt % 15 * 0.0004)
        database.execute("SELECT pg_notify('comarca_live', %s)", (json.dumps(note),))
        socket.ping()
    socket.ping()

    kinds = [json.loads(text)["type"] for text in socket.received]
    kinds = [kind for kind in kinds if kind in ("room", "room_ended", "error")]
    # A `watch` is answered first, with the room or an error, and then it ends.
    for first, second in itertools.pairwise(kinds):
        crossed += (first, second) == ("error", "room_ended")
        assert first != "room_ended" or second != "room_ended"
    answers = sum(kind != "room_ended" for kind in kinds)
    assert answers == 150, "a `room` too many, or a `watch` without an answer"
    assert crossed, "no removal crossed a watch"


def test_a_room_that_could_not_be_read_is_sent_later(
    connect: Connect, other: LiveServer, new_guest: NewGuest, database: Database
) -> None:
    ana = new_guest("Ana")
    room = create_room(ana.client)
    socket = connect(ana, other)
    _watch_room(socket, room["room_id"])
    socket.receive("room")
    socket.drain()
    mark = other.log.mark()

    with psycopg.connect(database.url) as blocker:
        blocker.execute("LOCK TABLE game_seats IN ACCESS EXCLUSIVE MODE")
        note = {"kind": "room", "room": room["room_id"], "gone": {}}
        database.execute("SELECT pg_notify('comarca_live', %s)", (json.dumps(note),))
        other.log.wait_for(lambda e: e["message"] == "room_not_sent", since=mark)

    assert socket.receive("room")["room"]["room_id"] == room["room_id"]


# --- Limits ------------------------------------------------------------------


def test_five_sockets_of_a_user_over_both(
    connect: Connect, one: LiveServer, other: LiveServer, new_guest: NewGuest
) -> None:
    user = new_guest()
    sockets = [connect(user, server) for server in (one, other, one, other, one)]
    time.sleep(TOLD_S)  # They tell each other in a moment.

    connect(user, other)

    assert sockets[0].closing() == REPLACED
    for socket in sockets[1:]:
        assert socket.is_quiet(0.1)


def test_strangers_of_an_address_over_both(one: LiveServer, other: LiveServer) -> None:
    with open_sockets(one) as strangers:
        strangers += [SocketClient(one.base_url) for _ in range(STRANGERS)]
        time.sleep(TOLD_S)
        with pytest.raises(InvalidStatus) as refused:
            SocketClient(other.base_url)
        assert refused.value.response.status_code == 429
    time.sleep(TOLD_S)
    with open_sockets(other) as welcome:
        welcome.append(SocketClient(other.base_url))


def test_the_signed_in_sockets_of_an_address_count_in_every_process(
    connect: Connect, one: LiveServer, other: LiveServer, new_guest: NewGuest
) -> None:
    sockets = [connect(new_guest(), one) for _ in range(SOCKETS - 1)]
    time.sleep(TOLD_S)  # A note tells the other process.
    connect(new_guest(), other)

    with pytest.raises(InvalidStatus) as refused:
        SocketClient(other.base_url)
    assert refused.value.response.status_code == 429
    # Other addresses are not affected.
    with open_sockets(other) as elsewhere:
        from_home = {"x-forwarded-for": "198.51.100.9"}
        elsewhere.append(SocketClient(other.base_url, additional_headers=from_home))

    sockets[0].close()
    time.sleep(TOLD_S)
    connect(new_guest(), other).ping()


def test_a_crowd_of_requests_does_not_hold_up_a_move(
    deal: Deal, one: LiveServer, database: Database
) -> None:
    """Requests that wait for the database hold all the connections that they may."""
    table = deal()
    headers = {"authorization": f"Bearer {table.users[0].session_id}"}

    def ask(_: int) -> int:
        return httpx.get(
            f"{one.base_url}/games", headers=headers, timeout=PATIENCE_S
        ).status_code

    with ThreadPoolExecutor(20) as pool, psycopg.connect(database.url) as blocker:
        blocker.execute("LOCK TABLE session IN ACCESS EXCLUSIVE MODE")
        crowd = [pool.submit(ask, number) for number in range(20)]
        _wait_until(
            lambda: database.fetch_one(
                "SELECT count(*) >= 5 FROM pg_stat_activity "
                "WHERE wait_event_type = 'Lock' AND datname = current_database()"
            )[0]
        )
        for seat in (0, 1, 2):
            table.play(seat, {"type": "roll_first"})
        blocker.rollback()
        for request in crowd:
            request.result()


# --- What breaks -------------------------------------------------------------


def test_a_process_killed_right_after_the_commit(
    one: LiveServer, new_guest: NewGuest, database: Database
) -> None:
    """The move is stored and its server is dead. The others still show it."""
    victim = LiveServer(unlimited_environment(database.url))
    victim.start()
    users = [new_guest() for _ in range(3)]
    game_id = start_game(database, [user.id for user in users])
    # Postgres takes a second for the commit of a move, and the server dies meanwhile.
    database.execute(
        "CREATE FUNCTION slow_commit() RETURNS trigger LANGUAGE plpgsql AS "
        "$$ BEGIN PERFORM pg_sleep(1); RETURN NULL; END $$"
    )
    try:
        with open_sockets(one) as sockets:
            for user in users[1:]:
                sockets.append(SocketClient(one.base_url))
                sockets[-1].hello(user.session_id)
            doomed = SocketClient(victim.base_url)
            doomed.hello(users[0].session_id)
            table = Table(game_id, [doomed, *sockets])
            settle(table)
            database.execute(
                "CREATE CONSTRAINT TRIGGER slow_commit AFTER INSERT ON game_moves "
                "DEFERRABLE INITIALLY DEFERRED FOR EACH ROW "
                "EXECUTE FUNCTION slow_commit()"
            )
            doomed.send(table.message({"type": "roll_first"}))
            _wait_until(
                lambda: database.fetch_all(
                    "SELECT 1 FROM pg_stat_activity "
                    "WHERE query = 'COMMIT' AND state = 'active' "
                    "AND datname = current_database()"
                )
            )
            assert not sockets[0].received[-1].startswith('{"type":"seat_update"')

            victim.kill()

            for socket in sockets:
                assert socket.receive("seat_update")["seq"] == 1
            assert database.fetch_one("SELECT seq FROM games") == (1,)
    finally:
        database.execute("DROP FUNCTION slow_commit CASCADE")


def test_a_process_that_heard_nothing_shows_the_game_again(
    deal: Deal, connect: Connect, one: LiveServer, db: Database
) -> None:
    table = deal()
    moved = connect(table.users[1], one)
    (process,) = db.fetch_one("SELECT process_id FROM game_seats WHERE seat = 3")

    db.allow_connections(False)  # So that it cannot listen again at once.
    try:
        assert db.fetch_all(
            "SELECT pg_terminate_backend(pid, 5000) FROM pg_stat_activity "
            "WHERE application_name = %s",
            (f"live-{process}",),
        )
        # Meanwhile a move is played, and seat 1 opens a newer tab.
        table.players[0].send(table.message({"type": "roll_first"}))
        assert table.players[0].receive("seat_update")["seq"] == 1
        moved.send(
            {"type": "watch", "target": {"type": "game", "game_id": table.game_id}}
        )
        assert moved.receive("seat_snapshot")["seq"] == 1
        assert table.players[3].is_quiet()
    finally:
        db.allow_connections(True)

    snapshot = table.players[3].receive("seat_snapshot")
    assert (snapshot["seq"], snapshot["recent"]) == (1, [])
    assert table.players[1].closing() == REPLACED
    # Now it hears again.
    table.players[2].send(table.message({"type": "roll_first"}, expected_seq=1))
    assert table.players[3].receive("seat_update")["seq"] == 2


def test_who_left_while_a_process_heard_nothing_sees_no_more_cards(
    deal: Deal, db: Database
) -> None:
    """Seat 3 leaves through one process, and the other, which has their socket, cannot
    hear it. When it hears again it must not show them the seat (WS-WATCH-2)."""
    table = deal()
    (process,) = db.fetch_one("SELECT process_id FROM game_seats WHERE seat = 3")

    db.allow_connections(False)  # So that it cannot listen again at once.
    try:
        assert db.fetch_all(
            "SELECT pg_terminate_backend(pid, 5000) FROM pg_stat_activity "
            "WHERE application_name = %s",
            (f"live-{process}",),
        )
        left = table.users[3].client.post(f"/games/{table.game_id}/leave")
        assert left.is_success, left.text
    finally:
        db.allow_connections(True)

    status = table.players[3].next()
    assert status["type"] == "game_status"
    assert status["players"][3]["control"] == {"type": "bot", "reason": "left"}
    # Seat 1 is in the same process, and still plays.
    assert table.players[1].receive("seat_snapshot")["view"]["seat"] == 1
    reaction = {"type": "phrase", "key": "nice_move"}
    for message in (
        {"type": "react", "game_id": table.game_id, "reaction": reaction},
        {"type": "resume_play", "game_id": table.game_id},
    ):
        table.players[3].send(message)
        assert table.players[3].next() == {
            "type": "error",
            "code": "not_allowed",
            "about": message["type"],
        }


def test_a_database_that_stalls_does_not_freeze_a_process(
    quick_server: tuple[LiveServer, Database],
) -> None:
    """The line gives an answer up after 5 s and opens again, also when others wait to
    use it. That the old connection closes late must not count for the new one."""
    live, db = quick_server
    with httpx.Client(base_url=live.base_url, timeout=PATIENCE_S) as api:
        sessions = [guest_session(api) for _ in range(3)]
    find = f"SELECT pid FROM pg_stat_activity WHERE {LINES}"
    (pid,) = db.fetch_one(find)
    # Postgres stops the process at the other end of the line.
    db.execute(f"COPY (SELECT 1) TO PROGRAM 'kill -STOP {pid}'")
    arriving = []
    try:
        for session in sessions:  # The server tells the others of each, over the line.
            arriving.append(SocketClient(live.base_url))
            hello = {"type": "hello", "protocol": 2, "token": session}
            arriving[-1].send(hello)
            time.sleep(0.5)
        _wait_until(lambda: len(db.fetch_all(find)) == 2, seconds=PATIENCE_S)
        time.sleep(1)
        for _ in range(3):  # Before the fix its event loop never came back.
            health = httpx.get(f"{live.base_url}/health", timeout=10).json()
            assert health["listening"]
    finally:
        db.execute(f"COPY (SELECT 1) TO PROGRAM 'kill -CONT {pid}'")
        for socket in arriving:
            socket.close()


def test_a_transaction_that_does_not_end_gives_the_game_back(
    deal: Deal, database: Database
) -> None:
    """A server can hang in the middle of a statement, with the game locked: Postgres
    then waits for ever, and does not count it as idle."""
    table = deal()
    database.execute(
        "CREATE FUNCTION hang() RETURNS trigger LANGUAGE plpgsql AS "
        "$$ BEGIN IF NEW.seat = 1 THEN PERFORM pg_sleep(60); END IF; RETURN NEW; END $$"
    )
    try:
        database.execute(
            "CREATE TRIGGER hang BEFORE INSERT ON game_moves "
            "FOR EACH ROW EXECUTE FUNCTION hang()"
        )
        assert table.refuse(1, {"type": "roll_first"}) == {
            "type": "server",
            "reason": "server_error",
        }
        table.play(0, {"type": "roll_first"})
    finally:
        database.execute("DROP FUNCTION hang CASCADE")


# --- Running several ---------------------------------------------------------


def test_the_supervisor_replaces_its_processes(
    database: Database, new_guest: NewGuest
) -> None:
    """One that dies comes back, a restart is one short reconnection, and one that
    cannot hear the others makes room for another."""
    with socket_module.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    base_url = f"http://127.0.0.1:{port}"
    metrics = free_ports()
    env = {
        **server_environment(database.url),
        "SERVER_PROCESSES": "2",
        "METRICS_PORT": str(metrics),
        "PROCESS_DEAF_SECONDS": "1",
    }
    command = [sys.executable, "-m", "app.modules.play.supervisor", "--port", str(port)]
    supervisor = subprocess.Popen(
        command, cwd=BACKEND_DIR, env=env, stdout=subprocess.DEVNULL
    )
    try:

        def children() -> set[int]:
            path = f"/proc/{supervisor.pid}/task/{supervisor.pid}/children"
            with open(path) as file:
                return {int(pid) for pid in file.read().split()}

        # One dies, here while it starts, which saves the time of another start.
        _wait_until(lambda: len(children()) == 2, seconds=PATIENCE_S)
        victim = min(children())
        # Linux knows when a process started to a hundredth of a second, and below the next
        # one must not have the same time as its neighbour.
        time.sleep(0.05)
        os.kill(victim, signal.SIGKILL)
        _wait_until(lambda: len(children() - {victim}) == 2, seconds=PATIENCE_S)
        before = children()
        _wait_until(lambda: _processes(base_url), seconds=PATIENCE_S)
        user = new_guest()
        # Each has a metrics port of its own, also the one that was replaced.
        started = "process_start_time_seconds"
        old = [wait_for(metrics + n, lambda _: True, 90)[started] for n in range(2)]
        assert old[0] != old[1]

        sockets = [SocketClient(base_url) for _ in range(4)]
        for socket in sockets:
            socket.hello(user.session_id)
        supervisor.send_signal(signal.SIGHUP)
        for socket in sockets:
            closing = socket.closing(timeout=90)
            assert (closing["reason"], closing["action"]) == (
                "server_restart",
                "reconnect",
            )
            # The new ones are already there: nobody waits, and nobody is sent away
            # twice.
            time.sleep(0.5 if socket is sockets[0] else 0)
            again = SocketClient(base_url)
            again.hello(user.session_id)
            assert again.is_quiet(0.1)
            again.close()
        assert not children() & before
        for n, then in enumerate(old):  # The new ones took over the ports.
            wait_for(metrics + n, lambda now, then=then: now[started] > then)
        with httpx.Client(base_url=base_url, timeout=PATIENCE_S) as api:
            guest_session(api)

        # Postgres lets everybody in but the lines of these two.
        before = children()
        database.execute(
            "CREATE FUNCTION deafen() RETURNS event_trigger LANGUAGE plpgsql AS $$ "
            "BEGIN IF EXISTS (SELECT 1 FROM deafened WHERE name = "
            "current_setting('application_name')) THEN RAISE 'deaf'; END IF; END $$"
        )
        database.execute(
            "CREATE TABLE deafened AS SELECT application_name AS name "
            f"FROM pg_stat_activity WHERE {LINES}"
        )
        database.execute(
            "CREATE EVENT TRIGGER deafen ON login EXECUTE FUNCTION deafen()"
        )
        database.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
            "WHERE application_name IN (SELECT name FROM deafened)"
        )
        _wait_until(lambda: not children() & before, seconds=PATIENCE_S)
    finally:
        database.execute("DROP EVENT TRIGGER IF EXISTS deafen")
        database.execute("DROP FUNCTION IF EXISTS deafen")
        database.execute("DROP TABLE IF EXISTS deafened")
        supervisor.terminate()
        assert supervisor.wait(30) == 0


def _processes(base_url: str) -> int:
    try:
        return int(httpx.get(f"{base_url}/health", timeout=2).json()["processes"])
    except httpx.TransportError:
        return 0


def _wait_until(done: Callable[[], object], seconds: float = PATIENCE_S) -> None:
    deadline = time.monotonic() + seconds
    while not done():
        assert time.monotonic() < deadline, "it never happened"
        time.sleep(0.02)
