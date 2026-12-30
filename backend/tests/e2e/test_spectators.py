"""Spectators of private games: who may watch, and how late (WS-HIDE-3).

``whole_games.py`` has a spectator in every game too, and ``audit.py`` compares each byte
and each arrival. Here are the ways in and out, and everything around the messages.
"""

from __future__ import annotations

import json
import time
import uuid
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

import psycopg
import pytest

from tests.e2e import transcript
from tests.e2e.audit import Replay, audit
from tests.e2e.helpers import (
    ROOM_SETTINGS,
    assert_error,
    befriend,
    create_game,
    create_room,
    join_room,
    public_profile,
)
from tests.e2e.positions import last_moment
from tests.e2e.sockets import SocketClient, contract, open_sockets
from tests.e2e.stack import (
    PATIENCE_S,
    LiveServer,
    server_environment,
    spectator_delay,
    unlimited_environment,
)
from tests.e2e.table import Table, start_game, wait_for_spectators, watch_game

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    import httpx

    from tests.e2e.helpers import Guest
    from tests.e2e.stack import Database

    NewGuest = Callable[..., Guest]

NOT_FOUND = {"type": "error", "code": "not_found", "about": "watch"}
MOST_PEOPLE = 20


@pytest.fixture
def connect(fast_server: LiveServer) -> Any:
    """Factory: a signed-in socket on the server without a rate limit."""
    with open_sockets(fast_server) as sockets:

        def _connect(user: Guest, own_game: str | None = None) -> SocketClient:
            sockets.append(SocketClient(fast_server.base_url))
            _say_hello(sockets[-1], user, own_game)
            return sockets[-1]

        yield _connect


def _say_hello(socket: SocketClient, user: Guest, own_game: str | None) -> None:
    since = time.time()
    socket.hello(user.session_id)
    person = public_profile(user.client, user.session_id)
    socket.script.append(transcript.welcome(person, own_game, since))


def _wait(done: Callable[[], bool], seconds: float = PATIENCE_S) -> None:
    deadline = time.monotonic() + seconds
    while not done():
        assert time.monotonic() < deadline, "it never happened"
        time.sleep(0.05)


@contextmanager
def _news_is_held(
    db: Database, *, only_the_end: bool = False
) -> Iterator[Callable[[], None]]:
    """What happens from here on, or the end of a game and what comes after it, gets a
    time 100 s later. So there is time to ask the server everything, however slow the
    machine is. Until ``let_go``."""
    late = "NEW.{0} := NEW.{0} + interval '100 s'; RETURN NEW;"
    ends = "WHEN (NEW.news::text LIKE '%%\"ending\"%%')" if only_the_end else ""
    for table, when, condition in (
        ("game_trail", "at", ends),
        ("games", "finished_at", "WHEN (NEW.finished_at IS NOT NULL)"),
    ):
        db.execute(
            f"CREATE FUNCTION hold_{table}() RETURNS trigger LANGUAGE plpgsql AS "
            f"$$ BEGIN {late.format(when)} END $$"
        )
        db.execute(
            f"CREATE TRIGGER hold BEFORE INSERT OR UPDATE OF {when} ON {table} "
            f"FOR EACH ROW {condition} EXECUTE FUNCTION hold_{table}()"
        )

    def let_go() -> None:
        # The server first stores when it told the players.
        _wait(
            lambda: db.fetch_one("SELECT max(at) < now() + '101 s' FROM game_trail")[0]
        )
        db.execute("DROP FUNCTION IF EXISTS hold_game_trail CASCADE")
        db.execute("DROP FUNCTION IF EXISTS hold_games CASCADE")
        db.execute(
            "UPDATE games SET finished_at = finished_at - interval '100 s' "
            "WHERE finished_at > now() + interval '20 s'"
        )
        db.execute(
            "UPDATE game_trail SET at = at - interval '100 s' "
            "WHERE at > now() + interval '20 s'"
        )

    try:
        yield let_go
    finally:
        db.execute("DROP FUNCTION IF EXISTS hold_game_trail CASCADE")
        db.execute("DROP FUNCTION IF EXISTS hold_games CASCADE")


def _watch(client: httpx.Client, room: dict[str, Any]) -> httpx.Response:
    return client.post("/rooms/watch", json={"code": room["code"]})


def _allow(client: httpx.Client, room: dict[str, Any], allowed: bool) -> httpx.Response:
    path = f"/rooms/{room['room_id']}/spectators"
    return client.put(path, json={"allowed": allowed})


def _start(room: dict[str, Any], host: Guest, *friends: Guest) -> None:
    path = f"/rooms/{room['room_id']}"
    for friend in friends:
        ready = friend.client.put(f"{path}/ready", json={"ready": True})
        assert ready.status_code == 200, ready.text
    started = host.client.post(f"{path}/start")
    assert started.status_code == 200, started.text


def test_a_whole_game_from_the_link_to_the_end(
    fast_server: LiveServer, db: Database, new_guest: NewGuest, connect: Any
) -> None:
    ana, beto, carla, dora = guests = [new_guest(f"Guest {n}") for n in range(4)]
    room = create_room(ana.client, players=3, board="fixed", turn_seconds=None)
    path = f"/rooms/{room['room_id']}"
    for friend in (beto, carla):
        join_room(friend.client, room)
    beto.client.put(f"{path}/ready", json={"ready": True})

    # Off until the host says so, and then everybody has to agree again.
    assert_error(_watch(dora.client, room), 403, "spectators_not_allowed")
    assert_error(_allow(beto.client, room, True), 403, "not_room_host")
    allowed = _allow(ana.client, room, True)
    assert allowed.json() == {
        "public": False,
        "allowed": True,
        "delay_ms": int(spectator_delay() * 1000),
        "limit": MOST_PEOPLE,
        "watching": 0,
        "people": [],
    }
    seats = beto.client.get(path).json()["seats"]
    assert [seat["occupant"]["ready"] for seat in seats] == [False] * 3
    look = dora.client.post("/rooms/preview", json={"code": room["code"]}).json()
    assert (look["started"], look["can_watch"]) == (False, True)
    assert look["is_player"] is False

    # Before the start, and for as long as the delay after it, there is nothing to see.
    assert _watch(dora.client, room).json() == {
        "game_id": room["room_id"],
        "delay_ms": int(spectator_delay() * 1000),
        "opens_in_ms": None,
        "is_player": False,
    }
    early = connect(dora)
    early.send(watch_game(room["room_id"]))
    assert early.next() == NOT_FOUND
    _start(room, ana, beto, carla)
    started = time.time()
    early.send(watch_game(room["room_id"]))
    assert early.next() == NOT_FOUND
    left = _watch(dora.client, room).json()["opens_in_ms"]
    assert 0 < left <= spectator_delay() * 1000 + 250
    # A player needs no other way in, and does not become a spectator.
    assert _watch(beto.client, room).json()["is_player"] is True
    look = beto.client.post("/rooms/preview", json={"code": room["code"]}).json()
    assert (look["started"], look["is_player"]) == (True, True)
    assert db.fetch_all("SELECT user_id::text FROM game_spectators") == [(dora.id,)]

    seated = [connect(user, room["room_id"]) for user in guests[:3]]
    table = Table(room["room_id"], seated, seed=11)
    wait_for_spectators()
    watcher = connect(dora)
    table.watch_late(watcher)
    assert watcher.arrived[-1] >= started + spectator_delay()
    _wait(lambda: beto.client.get(f"{path}/spectators").json()["watching"] == 1)
    assert beto.client.get(f"{path}/spectators").json()["people"] is None
    assert_error(dora.client.get(f"{path}/spectators"), 404, "not_found")

    with _news_is_held(db, only_the_end=True) as let_go:
        assert table.play_to_the_end()

        # The people in the game know the end, and may already play again.
        for socket in table.players:
            assert socket.receive("game_over")["outcome"]["ending"] == "won"
        since = time.time()
        rematch = ana.client.post(f"{path}/rematch").json()
        assert _allow(ana.client, rematch, True).json()["allowed"] is True
        outcome = {
            "ending": "won",
            "ratings": [],
            "rematch_room_id": rematch["room_id"],
        }
        again = {"type": "game_over", "game_id": table.game_id, "outcome": outcome}
        for socket in [*table.players, watcher]:
            socket.script.append(transcript.fixed(again, since))

        # For everybody else it still runs, wherever they ask.
        code = {"code": room["code"]}
        assert_error(dora.client.post("/rooms/join", json=code), 409, "room_started")
        look = dora.client.post("/rooms/preview", json=code).json()
        assert (look["started"], look["can_watch"]) == (True, True)
        assert _watch(dora.client, room).json()["opens_in_ms"] == 0
        assert_error(dora.client.get(f"/games/{table.game_id}"), 404, "not_found")
        assert_error(dora.client.get(path), 404, "not_found")
        snapshot = _snapshot(connect(dora), table.game_id)
        assert snapshot["outcome"] is None
        assert snapshot["seq"] < table.seq
        assert '"ending"' not in "".join(watcher.received)

        let_go()
    table.catch_up()
    for socket in table.players:
        socket.ping()
    people = [public_profile(user.client, user.session_id) for user in guests[:3]]
    at_stake = audit(
        Replay(db, table.game_id, people),
        table.sockets,
        [user.session_id for user in guests] + [room["code"], rematch["code"]],
    )
    assert at_stake["hands"], at_stake
    assert at_stake["thefts"], at_stake
    # Now the end is no news any more.
    assert_error(dora.client.post("/rooms/join", json=code), 410, "room_closed")
    assert_error(_watch(dora.client, room), 410, "room_closed")
    last = _snapshot(connect(dora), table.game_id)
    assert (last["seq"], last["outcome"]) == (table.seq, outcome)


def _snapshot(socket: SocketClient, game_id: str) -> Any:
    socket.send(watch_game(game_id))
    snapshot = socket.receive("spectator_snapshot")
    contract("SpectatorGameMessage").validate(snapshot)
    return snapshot


def _table(
    db: Database, connect: Any, players: list[Guest], spectators: list[Guest]
) -> tuple[Table, dict[str, Any]]:
    """A game that spectators may watch at once, with its room."""
    game_id = start_game(
        db,
        [player.id for player in players],
        spectators=[spectator.id for spectator in spectators],
        host_id=players[0].id,
        invite_code="CDFGHJKM",
        turn_seconds=60,
    )
    table = Table(game_id, [connect(player) for player in players])
    return table, {"room_id": game_id, "code": "CDFGHJKM"}


def test_clocks_people_and_reactions_are_late_too(
    db: Database, new_guest: NewGuest, connect: Any
) -> None:
    players, eva = [new_guest() for _ in range(3)], new_guest()
    game_id = start_game(
        db, [player.id for player in players], spectators=[eva.id], turn_seconds=60
    )
    watcher = connect(eva)
    first = _snapshot(watcher, game_id)
    watcher.read_along()
    table = Table(game_id, [connect(player) for player in players])
    # Who came, and since when a clock runs, is news as well.
    assert [player["connected"] for player in first["players"]] == [False] * 3
    assert first["clocks"]["server_time"] <= (time.time() - spectator_delay()) * 1000

    table.play(0, {"type": "roll_first"})
    moved = time.time()
    said = {"type": "emote", "key": "laugh"}
    table.players[2].send({"type": "react", "game_id": game_id, "reaction": said})
    table.players[0].receive("reaction")
    _wait(lambda: len(watcher.received) >= 7)
    watcher.stop_reading()

    received = [json.loads(text) for text in watcher.received[2:]]
    kinds = [message["type"] for message in received]
    assert kinds == ["game_status"] * 3 + ["spectator_update", "reaction"]
    assert watcher.arrived[-2] >= moved + spectator_delay()
    # Word for word what the players got: the same clocks, at the same moment of the game.
    update = next(t for t in table.players[1].received if '"seat_update"' in t[:30])
    clocks = json.loads(update)["clocks"]
    assert received[3]["clocks"] == clocks
    assert len(clocks["seats"]) == 2
    again = _snapshot(watcher, game_id)
    assert again["clocks"]["seats"] == clocks["seats"]
    assert [player["connected"] for player in again["players"]] == [True] * 3
    # And a spectator can do nothing but watch.
    watcher.send(table.message({"type": "roll_first"}))
    refusal = watcher.receive("move_rejected")["rejection"]
    assert refusal == {"type": "server", "reason": "not_a_player"}
    for kind in ({"type": "resume_play"}, {"type": "react", "reaction": said}):
        watcher.send({**kind, "game_id": game_id})
        assert watcher.receive("error")["code"] == "not_allowed"


def _fill_the_trail(db: Database, watched: list[str], others: list[str]) -> None:
    """What an evening leaves behind: some games that people still watch, and in which
    nothing happened for long, and after them 3000 changes of others, mixed and with
    their moves. Postgres chooses its way by all of that, once it has counted it."""
    trail = (
        "INSERT INTO game_trail (game_id, seq, news, at) "
        "SELECT (%s::uuid[])[1 + mod(n, %s)::int], {seq}, '[]', "
        "now() - interval '1 hour' FROM generate_series(0, %s) AS n"
    )
    db.execute(trail.format(seq="NULL"), (watched, len(watched), 299))
    db.execute(trail.format(seq="1 + n / %s"), (others, len(others), len(others), 2999))
    db.execute(
        "INSERT INTO game_moves (game_id, seq, seat, origin, move, entropy, created_at) "
        """SELECT game_id, seq, 0, 'bot', '{"type": "end_turn"}', '', at """
        "FROM game_trail WHERE seq IS NOT NULL"
    )
    db.execute("ANALYZE game_trail")
    db.execute("ANALYZE game_moves")


def _rows_read(db: Database) -> int:
    """How many rows of the trail anybody has read so far. A server says it once a
    second."""
    db.execute("SELECT pg_stat_clear_snapshot()")
    return db.fetch_one(
        "SELECT seq_tup_read + (SELECT sum(idx_tup_read) FROM pg_stat_user_indexes i "
        "WHERE i.relid = t.relid) FROM pg_stat_user_tables t WHERE relname = 'game_trail'"
    )[0]


def test_a_look_reads_only_what_is_new(
    db: Database, new_guest: NewGuest, connect: Any
) -> None:
    """The server looks four times a second, for as long as anybody watches. So a look
    must not take longer after every game that was played."""
    eva, players = new_guest(), [new_guest() for _ in range(3)]
    watched = [
        start_game(db, seats, "fixed", spectators=[eva.id], turn_seconds=60)
        for seats in ([player.id for player in players], *[[None] * 3] * 3)
    ]
    _fill_the_trail(db, watched, [create_game(db) for _ in range(8)])
    watchers = [connect(eva) for _ in watched]
    for watcher, game_id in zip(watchers, watched, strict=True):
        _snapshot(watcher, game_id)
    time.sleep(2)  # So that opening the games is counted.

    before = _rows_read(db)
    time.sleep(5)

    # 20 looks with nothing new. One that goes through the others reads 3000 each time, so
    # 60,000. The server also deletes what no spectator needs any more, now and then, and
    # that goes through everything once for each server.
    assert _rows_read(db) - before < 15_000
    # And they did look.
    watchers[0].read_along()
    table = Table(watched[0], [connect(player) for player in players])
    table.play(0, {"type": "roll_first"})
    _wait(lambda: '"spectator_update"' in "".join(watchers[0].received))


def test_the_host_ends_it(db: Database, new_guest: NewGuest, connect: Any) -> None:
    ana, beto, carla, dora, eva = [new_guest(f"Guest {n}") for n in range(5)]
    table, room = _table(db, connect, [ana, beto, carla], [dora, eva])
    path = f"/rooms/{room['room_id']}/spectators"
    sockets = {who.id: connect(who) for who in (dora, eva)}
    for socket in sockets.values():
        _snapshot(socket, table.game_id)
        socket.drain()

    def people() -> list[str]:
        return [person["id"] for person in ana.client.get(path).json()["people"]]

    # The host's server hears it from the one that has the sockets.
    _wait(lambda: people() == [dora.id, eva.id])

    assert_error(beto.client.delete(f"{path}/{dora.id}"), 403, "not_room_host")
    assert_error(ana.client.delete(f"{path}/{beto.id}"), 404, "player_not_in_room")
    for _ in range(2):  # Doing it again changes nothing.
        assert ana.client.delete(f"{path}/{dora.id}").status_code == 204
    assert sockets[dora.id].receive("error") == NOT_FOUND
    sockets[dora.id].send(watch_game(table.game_id))
    assert sockets[dora.id].receive("error") == NOT_FOUND
    assert_error(_watch(dora.client, room), 403, "removed_from_room")

    # The other one watches on, until nobody may.
    table.play(0, {"type": "roll_first"})
    assert sockets[eva.id].receive("spectator_update")["seq"] == 1
    assert _allow(ana.client, room, False).json()["allowed"] is False
    assert sockets[eva.id].receive("error") == NOT_FOUND
    table.play(1, {"type": "roll_first"})
    wait_for_spectators()
    for socket in sockets.values():
        socket.ping()
        assert "spectator_update" not in [m["type"] for m in socket._skipped]
    assert_error(_watch(eva.client, room), 403, "spectators_not_allowed")
    assert_error(_allow(ana.client, room, True), 409, "spectators_too_late")
    _wait(lambda: beto.client.get(path).json()["watching"] == 0)


def test_who_left_the_game_sees_it_late_and_without_cards(
    db: Database, new_guest: NewGuest, connect: Any
) -> None:
    ana, beto, carla = players = [new_guest() for _ in range(3)]
    table, room = _table(db, connect, players, [new_guest()])
    path = f"/rooms/{room['room_id']}/spectators"

    # A second tab of who plays is that seat again, never a spectator.
    tab = connect(beto)
    table.watch(1, tab)
    assert tab.received[-1].startswith('{"type":"seat_snapshot"')
    with _news_is_held(db) as let_go:
        left = beto.client.post(f"/games/{table.game_id}/leave")
        assert left.is_success, left.text
        assert tab.receive("game_status", lambda m: _reason(m) == "left")

        tab.send(watch_game(table.game_id))
        assert tab.receive("error") == NOT_FOUND  # Like anybody: only with the link.
        assert _watch(beto.client, room).json()["is_player"] is False
        snapshot = _snapshot(tab, table.game_id)
        assert _reason(snapshot) is None, "they left less than the delay ago"
        let_go()
        assert tab.receive("game_status", lambda m: _reason(m) == "left")
    assert_error(beto.client.get(path), 404, "not_found")


def _reason(message: Any) -> str | None:
    control = message["players"][1]["control"]
    return control.get("reason")


def test_a_crowd_takes_no_lock_and_has_a_limit(
    db: Database,
    register_user: Callable[..., Any],
    new_guest: NewGuest,
    connect: Any,
) -> None:
    players = [new_guest() for _ in range(3)]
    crowd = [register_user() for _ in range(MOST_PEOPLE + 1)]
    table, room = _table(db, connect, players, [crowd[0]])

    # Somebody holds the lock of the game, as a move does: a spectator who had to wait
    # for it would also make a move wait.
    with psycopg.connect(db.url) as move, move.cursor() as cursor:
        cursor.execute("SELECT 1 FROM games WHERE id = %s FOR UPDATE", (table.game_id,))
        for person in crowd[:-1]:
            assert _watch(person.client, room).status_code == 200
            _snapshot(connect(person), table.game_id)
        # Another tab of somebody who watches is no other person.
        _snapshot(connect(crowd[0]), table.game_id)

    late = crowd[-1]
    path = f"/rooms/{room['room_id']}/spectators"
    count = players[1].client.get
    _wait(lambda: count(path).json()["watching"] == MOST_PEOPLE)
    assert_error(_watch(late.client, room), 409, "too_many_spectators")
    db.execute("INSERT INTO game_spectators VALUES (%s, %s)", (table.game_id, late.id))
    socket = connect(late)
    socket.send(watch_game(table.game_id))
    assert socket.next() == NOT_FOUND


def test_what_only_spectators_needed_is_forgotten(
    db: Database, database: Database, new_guest: NewGuest, connect: Any
) -> None:
    players, eva = [new_guest() for _ in range(3)], new_guest()
    table, room = _table(db, connect, players, [eva])
    path = f"/rooms/{room['room_id']}/spectators"
    assert players[0].client.delete(f"{path}/{eva.id}").status_code == 204
    counts = (
        "SELECT (SELECT count(*) FROM game_trail), "
        "(SELECT count(*) FROM game_spectators), (SELECT count(*) FROM room_removals)"
    )
    entries, *others = db.fetch_one(counts)
    assert entries
    assert others == [1, 1]
    for socket in table.players:
        socket.close()
    db.execute(
        "UPDATE games SET status = 'aborted', finished_at = now() - interval '3 hours',"
        " invite_code = NULL, awaited_seats = '{}', deadline = NULL, empty_since = NULL"
    )

    # The first sweep comes when a server starts.
    sweeper = LiveServer(server_environment(database.url))
    sweeper.start()
    try:
        deadline = time.monotonic() + PATIENCE_S
        while db.fetch_one(counts) != (0, 0, 0):
            assert time.monotonic() < deadline, db.fetch_one(counts)
            time.sleep(0.05)
    finally:
        sweeper.stop()


def test_a_spectator_in_another_process(
    fast_server: LiveServer, server: LiveServer, db: Database, new_guest: NewGuest
) -> None:
    """The players are in one process and the spectator in another, which plays the
    stored moves again. The host learns there who watches."""
    players, eva = [new_guest() for _ in range(3)], new_guest()
    with open_sockets(fast_server) as here, open_sockets(server) as there:
        game_id = start_game(
            db,
            [player.id for player in players],
            spectators=[eva.id],
            host_id=players[0].id,
            invite_code="CDFGHJKM",
        )
        for player in players:
            here.append(SocketClient(fast_server.base_url))
            _say_hello(here[-1], player, game_id)
        there.append(SocketClient(server.base_url))
        _say_hello(there[0], eva, None)
        table = Table(game_id, here[:3], there[0], seed=5)
        for _ in range(40):
            table.step()
        path = f"{fast_server.base_url}/rooms/{game_id}/spectators"
        _wait(lambda: players[0].client.get(path).json()["watching"] == 1)
        table.catch_up()
        for socket in table.players:
            socket.ping()
        people = [public_profile(user.client, user.session_id) for user in players]
        audit(Replay(db, game_id, people), table.sockets, [eva.session_id])


def test_the_delay_counts_from_when_the_players_were_told(
    fast_server: LiveServer, database: Database, new_guest: NewGuest
) -> None:
    """The server of the players stands still between the commit of a move and telling
    them, for longer than the delay. The spectator is at another server."""
    players, eva = [new_guest() for _ in range(3)], new_guest()
    game_id = start_game(
        database, [player.id for player in players], spectators=[eva.id]
    )
    slow = LiveServer(unlimited_environment(database.url))
    slow.start()
    try:
        with open_sockets(slow) as here, open_sockets(fast_server) as there:
            for player in players:
                here.append(SocketClient(slow.base_url))
                here[-1].hello(player.session_id)
            there.append(SocketClient(fast_server.base_url))
            there[0].hello(eva.session_id)
            table = Table(game_id, list(here), there[0])
            database.execute(
                "CREATE FUNCTION slow_commit() RETURNS trigger LANGUAGE plpgsql AS "
                "$$ BEGIN PERFORM pg_sleep(0.5); RETURN NULL; END $$"
            )
            database.execute(
                "CREATE CONSTRAINT TRIGGER slow_commit AFTER INSERT ON game_moves "
                "DEFERRABLE INITIALLY DEFERRED FOR EACH ROW "
                "EXECUTE FUNCTION slow_commit()"
            )
            here[0].send(table.message({"type": "roll_first"}))
            _wait(
                lambda: bool(
                    database.fetch_all(
                        "SELECT 1 FROM pg_stat_activity WHERE query = 'COMMIT' "
                        "AND state = 'active' AND datname = current_database()"
                    )
                )
            )
            slow.freeze()
            time.sleep(spectator_delay() + 2)
            slow.unfreeze()

            here[1].receive("seat_update")
            told = here[1].arrived[-1]
            there[0].stop_reading()
            there[0].receive("spectator_update")
            assert there[0].arrived[-1] >= told + spectator_delay()
    finally:
        slow.unfreeze()
        database.execute("DROP FUNCTION IF EXISTS slow_commit CASCADE")
        slow.stop()


# --- What nobody without a seat in play may notice ----------------------------


class Ending:
    """A private game with spectators, one move before its end. One of its three players
    left it for good, and is a friend of the one who will win."""

    def __init__(
        self, db: Database, connect: Any, people: list[Any], stranger: Any
    ) -> None:
        state, self.seat, self.move = last_moment()
        order = people[1:]
        order.insert(self.seat, people[0])
        self.wins, self.leaves, self.stays = people
        self.stranger = stranger
        befriend(self.wins.client, self.leaves.client)
        befriend(self.wins.client, self.stays.client)
        befriend(self.wins.client, stranger.client)
        self.code = "CDFGHJKM"
        self.id = start_game(
            db,
            [player.id for player in order],
            "fixed",
            state=state,
            spectators=[],
            spectators_allowed=True,
            is_public=True,
            started_at=datetime.now(UTC) - timedelta(minutes=5),
            host_id=self.wins.id,
            invite_code=self.code,
        )
        self.socket = connect(self.wins)
        self.socket.send(watch_game(self.id))
        self.socket.receive("seat_snapshot")
        # The socket is on another server, which tells the others a moment later.
        _wait(lambda: "in_game" in self.stays.client.get("/friends").text)
        left = self.leaves.client.post(f"/games/{self.id}/leave")
        assert left.status_code == 200, left.text

    def end(self) -> None:
        self.socket.send(
            {
                "type": "move",
                "game_id": self.id,
                "expected_seq": 0,
                "client_move_id": str(uuid.uuid4()),
                "move": self.move,
            }
        )
        self.socket.receive("game_over")

    def answers(self, person: Any) -> dict[str, Any]:
        """Everything that somebody can ask about the game, and changes nothing."""
        room, game = f"/rooms/{self.id}", f"/games/{self.id}"
        code = {"code": self.code}
        other = self.wins.id
        questions: dict[str, tuple[str, str, Any]] = {
            "room": ("GET", room, None),
            "join": ("POST", "/rooms/join", code),
            "preview": ("POST", "/rooms/preview", code),
            "watch": ("POST", "/rooms/watch", code),
            "leave the room": ("POST", f"{room}/leave", None),
            "ready": ("PUT", f"{room}/ready", {"ready": True}),
            "colour": ("PUT", f"{room}/colour", {"colour": "red"}),
            "seat": ("PUT", f"{room}/seat", {"seat": 1}),
            "settings": ("PUT", f"{room}/settings", ROOM_SETTINGS),
            "start": ("POST", f"{room}/start", None),
            "close": ("DELETE", room, None),
            "removed": ("GET", f"{room}/removed", None),
            "take out": ("DELETE", f"{room}/players/{other}", None),
            "spectators": ("GET", f"{room}/spectators", None),
            "public rooms": ("GET", "/rooms/public?started=true", None),
            "public rooms to join": ("GET", "/rooms/public?started=false", None),
            "make public": ("PUT", f"{room}/public", {"public": False}),
            "allow": ("PUT", f"{room}/spectators", {"allowed": True}),
            "stop a spectator": ("DELETE", f"{room}/spectators/{other}", None),
            "rematch": ("POST", f"{room}/rematch", None),
            "invite": (
                "POST",
                "/friends/invitations",
                {"room_id": self.id, "user_id": other},
            ),
            "game": ("GET", game, None),
            "leave the game": ("POST", f"{game}/leave", None),
            "chat": ("GET", f"{game}/chat", None),
            "statistics": ("GET", f"{game}/statistics", None),
            "replay": ("GET", f"{game}/replay", None),
            "my games": ("GET", "/games", None),
            "my history": ("GET", f"/users/{person.id}/games", None),
            "their history": ("GET", f"/users/{other}/games", None),
            "their rating": ("GET", f"/ratings/{other}", None),
            "their profile": ("GET", f"/users/{other}", None),
            "friends": ("GET", "/friends", None),
            "invitations": ("GET", "/friends/invitations", None),
        }
        found = {}
        for name, (method, path, body) in questions.items():
            response = person.client.request(method, path, json=body)
            found[name] = (response.status_code, response.text)
        return found


@pytest.fixture
def ending(db: Database, register_user: Callable[..., Any], connect: Any) -> Ending:
    people = [register_user(display_name=name) for name in ("Ana", "Beto", "Caro")]
    return Ending(db, connect, people, register_user(display_name="Dora"))


@pytest.mark.parametrize("who", ["leaves", "leaves as the host", "stranger"])
def test_no_answer_tells_the_end_before_the_spectators_see_it(
    ending: Ending, db: Database, who: str
) -> None:
    person = getattr(ending, who.split()[0])
    if "host" in who:
        db.execute("UPDATE games SET host_id = %s", (person.id,))
    # The first `watch` says how long until it opens, and the others 0.
    ending.answers(person)
    before = ending.answers(person)
    assert before["friends"][1].count('"in_game"') == 1
    assert before["public rooms"][1].count(ending.code) == 1

    with _news_is_held(db, only_the_end=True) as let_go:
        ending.end()

        after = ending.answers(person)
        told = {name for name in before if after[name] != before[name]}
        assert told == set(), {name: (before[name], after[name]) for name in told}
        # The players may know, and play again. Their friends see them in the game.
        again = ending.wins.client.post(f"/rooms/{ending.id}/rematch")
        assert again.status_code == 200, again.text
        assert ending.answers(person) == before
        # Who played on sees all of it at once.
        room = ending.wins.client.get(f"/rooms/{ending.id}")
        assert_error(room, 404, "not_found")
        game = ending.wins.client.get(f"/games/{ending.id}").json()
        assert game["status"] == "finished"
        let_go()

    _wait(
        lambda: person.client.post("/rooms/join", json={"code": ending.code}).is_error
    )
    _wait(lambda: '"in_room"' in person.client.get("/friends").text)
    assert_error(person.client.get(f"/rooms/{ending.id}"), 404, "not_found")
    joined = person.client.post("/rooms/join", json={"code": ending.code})
    assert_error(joined, 410, "room_closed")


def test_the_socket_of_the_room_does_not_tell_the_end_either(
    ending: Ending, db: Database, connect: Any
) -> None:
    socket = connect(ending.leaves)
    socket.send({"type": "watch", "target": {"type": "room", "room_id": ending.id}})
    room = socket.receive("room")["room"]
    # And once more a second later, because somebody came: they themselves.
    assert socket.receive("room")["room"] == room

    with _news_is_held(db, only_the_end=True) as let_go:
        ending.end()

        # The server looks every 5 s whether a room has another version.
        with pytest.raises(TimeoutError):
            pytest.fail(f"heard {socket.next(timeout=7)}")
        socket.send({"type": "watch", "target": {"type": "room", "room_id": ending.id}})
        assert socket.receive("room")["room"] == room
        let_go()

    ended = {"type": "room_ended", "room_id": ending.id, "reason": "closed"}
    assert socket.receive("room_ended") == ended


def test_the_friend_who_plays_too_sees_the_end_at_once(
    ending: Ending, db: Database
) -> None:
    def shown() -> str:
        (friend,) = ending.stays.client.get("/friends").json()["items"]
        return friend["presence"]

    assert shown() == "in_game"
    with _news_is_held(db, only_the_end=True):
        ending.end()
        assert shown() == "online"
