"""Clocks, time-outs, people who are away, and servers that end.

``pass_time`` moves the stored deadlines, so the clocks have their real length and
nothing here depends on how fast the machine is.
"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from typing import TYPE_CHECKING, Any

import httpx
import pytest

from tests.e2e import engine
from tests.e2e.helpers import drop_server_connections, guest_session
from tests.e2e.player import cards
from tests.e2e.positions import position
from tests.e2e.sockets import SocketClient, open_sockets
from tests.e2e.stack import PATIENCE_S, LiveServer, alert_environment, quick_environment
from tests.e2e.table import Table, let_play, pass_time, start_game, watch_game

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from tests.e2e.stack import Database

    Seated = Callable[..., Table]

TURN_S = 60
SHORT_S = 30


class People:
    """Four signed-in people and their sockets on one server."""

    def __init__(self, server: LiveServer, sockets: list[SocketClient]) -> None:
        self.server = server
        self.sockets = sockets
        with httpx.Client(base_url=server.base_url, timeout=PATIENCE_S) as api:
            self.sessions = [guest_session(api) for _ in range(4)]
        self.ids: list[str] = []
        self.ids = [self.connect(seat).user_id for seat in range(4)]

    def connect(self, seat: int, server: LiveServer | None = None) -> Any:
        socket: Any = SocketClient((server or self.server).base_url)
        self.sockets.append(socket)
        socket.user_id = socket.hello(self.sessions[seat])["user_id"]
        return socket

    def http(self, seat: int, server: LiveServer | None = None) -> httpx.Client:
        return httpx.Client(
            base_url=(server or self.server).base_url,
            headers={"Authorization": f"Bearer {self.sessions[seat]}"},
            timeout=15,
        )


@pytest.fixture(scope="module")
def people(quick_server: tuple[LiveServer, Database]) -> Iterator[People]:
    with open_sockets(quick_server[0]) as sockets:
        yield People(quick_server[0], sockets)


@pytest.fixture
def db(quick_server: tuple[LiveServer, Database]) -> Database:
    return quick_server[1]


@pytest.fixture
def seated(people: People, db: Database) -> Seated:
    """Factory: a new game with these four people, all watching."""
    return partial(_deal, people, db)


def _deal(people: People, db: Database, state: Any = None, **columns: Any) -> Table:
    db.execute(  # One running game for each person: end the last one.
        "UPDATE games SET status = 'aborted', finished_at = now(), deadline = NULL, "
        "empty_since = NULL, invite_code = NULL, awaited_seats = '{}' "
        "WHERE status = 'running' AND id IN "
        "(SELECT game_id FROM game_seats WHERE user_id = ANY(%s))",
        (people.ids,),
    )
    columns = {"turn_seconds": TURN_S, **columns}
    game_id = start_game(db, people.ids, state=state, **columns)
    table = Table(game_id, [people.connect(seat) for seat in range(4)])
    for socket in table.players:
        socket.drain()
    return table


def status(socket: SocketClient, **control: Any) -> dict[str, Any]:
    """Wait for a ``game_status`` where seat 0 has this control."""
    return socket.receive(
        "game_status",
        lambda message: (message["players"][0]["control"].items() >= control.items()),
    )


def cut(socket: SocketClient) -> None:
    socket.socket.close()


def clock(message: dict[str, Any], seat: int) -> Any:
    return next((c for c in message["clocks"]["seats"] if c["seat"] == seat), None)


def seconds_left(message: dict[str, Any], seat: int) -> float:
    found = clock(message, seat)
    if found["type"] == "paused":
        return float(found["remaining_ms"] / 1000)
    return float((found["deadline"] - message["clocks"]["server_time"]) / 1000)


def moves(db: Database, game_id: str) -> list[Any]:
    return db.fetch_all(
        "SELECT seat, origin::text, move FROM game_moves WHERE game_id = %s ORDER BY seq",
        (game_id,),
    )


# --- Clocks ------------------------------------------------------------------


@pytest.mark.parametrize(
    "phase",
    [
        "first_player",
        "setup_settlement",
        "setup_road",
        "roll",
        "discard",
        "move_robber",
        "steal",
        "main",
        "road_building",
    ],
)
def test_a_time_out_plays_the_default_move_once(
    seated: Seated, people: People, db: Database, phase: str
) -> None:
    mark = people.server.log.mark()
    table = seated(position(phase))
    must_act = table.views[0]["public"]["must_act"]
    snapshot = table.watch(must_act[0], table.players[must_act[0]])
    defaults = {seat: engine.legal(table.views[seat])["default"] for seat in must_act}
    total = TURN_S if phase in ("main", "setup_settlement") else SHORT_S
    assert [c["seat"] for c in snapshot["clocks"]["seats"]] == must_act
    for seat in must_act:
        assert clock(snapshot, seat)["total_ms"] == total * 1000
        assert total - 15 < seconds_left(snapshot, seat) <= total

    # A little before the end of the tolerance nothing happens yet.
    pass_time(db, table.game_id, total - 16)
    assert moves(db, table.game_id) == []
    pass_time(db, table.game_id, 17)

    for seq in range(1, len(must_act) + 1):
        for update in table.collect(seq).values():
            assert update["origin"] == "timer"
    played = moves(db, table.game_id)
    assert {seat: move for seat, _, move in played[: len(must_act)]} == defaults
    if phase == "road_building":
        # The two free roads share one clock.
        assert table.collect(2)[0]["origin"] == "timer"
        assert table.phase["type"] in ("main", "roll")
    log = people.server.log.events(mark)
    assert not [event for event in log if event["level"] == "ERROR"]
    # The next clock is a new one, and nobody is hurried again.
    time.sleep(0.2)
    assert len(moves(db, table.game_id)) == table.seq


def test_moves_within_a_phase_do_not_restart_its_clock(
    seated: Seated, db: Database
) -> None:
    table = seated(position("main"))
    pass_time(db, table.game_id, 20)
    table.players[0].send(
        table.message(
            {"type": "offer_trade", "give": cards(wood=1), "get": cards(ore=1)}
        )
    )
    update = table.collect(1)[0]
    assert TURN_S - 35 < seconds_left(update, 0) <= TURN_S - 20


def test_the_turn_gets_its_time_back_after_the_robber(
    seated: Seated, db: Database
) -> None:
    state = position("main")
    if not state["players"][0]["development"]["knight"]:
        state["deck"].remove("knight")
        state["players"][0]["development"]["knight"] = 1
    table = seated(state)
    pass_time(db, table.game_id, 20)

    table.players[0].send(table.message({"type": "play_knight"}))
    update = table.collect(1)[0]
    assert clock(update, 0)["total_ms"] == SHORT_S * 1000
    pass_time(db, table.game_id, 10)
    while table.phase["type"] != "main":
        move = engine.legal(table.views[0])["default"]
        table.players[0].send(table.message(move))
        update = table.collect(table.seq + 1)[0]

    assert clock(update, 0)["total_ms"] == TURN_S * 1000
    assert TURN_S - 35 < seconds_left(update, 0) <= TURN_S - 20


def test_several_discards_have_their_own_clocks(seated: Seated, db: Database) -> None:
    state = position("main")
    state["phase"] = {
        "type": "discard",
        "turn": state["phase"]["turn"],
        "dice": [3, 4],
        "pending": [0, 1, 2, 3],
    }
    table = seated(state)
    db.execute(  # Seat 2 alone has no time left.
        "WITH g AS (UPDATE games SET deadline = now() WHERE id = %s RETURNING id) "
        "UPDATE game_seats SET clock_deadline = now() - interval '2 s' "
        "FROM g WHERE game_id = g.id AND seat = 2",
        (table.game_id,),
    )
    update = table.collect(1)[0]
    assert update["origin"] == "timer"
    assert [c["seat"] for c in update["clocks"]["seats"]] == [0, 1, 3]
    table.players[1].send(
        table.message({"type": "discard", "cards": cards(wood=2, brick=2, wool=1)})
    )
    assert table.collect(2)[0]["origin"] == "player"


def test_a_game_without_a_timer_has_no_clocks(seated: Seated) -> None:
    table = seated(position("main"), turn_seconds=None)
    assert table.watch(0, table.players[0])["clocks"]["seats"] == []


def test_a_move_at_the_moment_of_the_time_out(seated: Seated, db: Database) -> None:
    """One of the two counts, whoever is first, and the clock goes on."""
    for _ in range(5):
        table = seated(position("roll"))
        message = table.message({"type": "roll_dice"})
        with ThreadPoolExecutor(2) as pool:
            pool.submit(pass_time, db, table.game_id, SHORT_S + 2)
            pool.submit(table.players[0].send, message)
        update = table.collect(1)[0]
        table.players[0].send({"type": "ping"})
        answer = next(
            m
            for m in iter(table.players[0].next, None)
            if m["type"].startswith("move_")
        )
        if update["origin"] == "player":
            assert answer["type"] == "move_accepted"
        else:
            assert update["origin"] == "timer"
            assert answer["rejection"] == {"type": "server", "reason": "out_of_date"}
        assert [move for _, _, move in moves(db, table.game_id)] == [
            {"type": "roll_dice"}
        ]


# --- Idle people -------------------------------------------------------------


def test_time_outs_in_two_turns_bring_a_bot_and_resume_ends_it(
    seated: Seated, db: Database
) -> None:
    table = seated(position("roll"))
    others = table.players[1]
    pass_time(db, table.game_id, SHORT_S + 2)
    others.receive("seat_update", lambda m: m["origin"] == "timer")
    # The rest of this turn is the same turn: a second time-out changes nothing.
    db.execute("UPDATE game_seats SET clock_total_ms = clock_total_ms")
    _run_out_until(table, db, lambda: _turn(db, table.game_id) != _first_turn(table))
    assert _seat(db, table.game_id, 0) == (None, 1)

    # Nobody moves: the turn comes back, and seat 0 times out in it.
    _run_out_until(table, db, lambda: _seat(db, table.game_id, 0) == ("idle", 2))
    told = status(others, type="bot")
    assert told["players"][0]["control"] == {"type": "bot", "reason": "idle"}
    assert told["players"][0]["connected"] is True

    for socket in (table.players[0], others):
        socket.drain()  # Older messages also say that the person plays.
    table.players[0].send({"type": "resume_play", "game_id": table.game_id})
    for socket in (table.players[0], others):
        told = status(socket, type="player")
        assert told["players"][0]["connected"] is True
    assert _seat(db, table.game_id, 0) == (None, 0)


def _first_turn(table: Table) -> int:
    return int(table.views[0]["public"]["phase"]["turn"]["number"])


def _turn(db: Database, game_id: str) -> int:
    (state,) = db.fetch_one("SELECT state FROM games WHERE id = %s", (game_id,))
    return int(state["phase"]["turn"]["number"])


def _seat(db: Database, game_id: str, seat: int) -> tuple[Any, ...]:
    return db.fetch_one(
        "SELECT bot_reason::text, timeouts_in_row FROM game_seats "
        "WHERE game_id = %s AND seat = %s",
        (game_id, seat),
    )


def _run_out_until(table: Table, db: Database, done: Callable[[], bool]) -> None:
    for _ in range(400):
        if done():
            return
        pass_time(db, table.game_id, TURN_S + 2)
        time.sleep(0.03)
    raise AssertionError("it never happened")


def test_resume_gives_back_the_time_that_was_left(seated: Seated, db: Database) -> None:
    """Under 10 s it is raised to 10 s, once for each clock (WS-AWAY-4)."""
    table = seated(position("main"), turn_seconds=300)
    pass_time(db, table.game_id, 295)
    for expected in (10, 10 - 8):
        # A seat that times out in two turns, seen from its second time-out.
        db.execute(
            "WITH g AS (SELECT id FROM games WHERE id = %s FOR UPDATE) "
            "UPDATE game_seats SET bot_reason = 'idle', clock_deadline = NULL, "
            "clock_left_ms = extract(epoch FROM clock_deadline - now()) * 1000 "
            "FROM g WHERE game_id = g.id AND seat = 0",
            (table.game_id,),
        )
        table.players[0].send({"type": "resume_play", "game_id": table.game_id})
        told = status(table.players[0], type="player")
        assert expected - 2 < seconds_left(told, 0) <= expected
        pass_time(db, table.game_id, 8)


# --- Lost connections --------------------------------------------------------


def test_a_lost_connection_pauses_the_clock_and_coming_back_restores_it(
    seated: Seated, people: People, db: Database
) -> None:
    table = seated(position("main"))
    pass_time(db, table.game_id, 20)

    cut(table.players[0])
    away = status(table.players[1], type="grace")
    assert away["players"][0]["connected"] is False
    left = seconds_left(away, 0)
    assert clock(away, 0)["type"] == "paused"
    assert TURN_S - 35 < left <= TURN_S - 20
    bot_at = away["players"][0]["control"]["bot_at"]
    assert 55_000 < bot_at - away["clocks"]["server_time"] <= 60_000
    pass_time(db, table.game_id, 40)

    snapshot = table.watch(0, people.connect(0))
    assert snapshot["players"][0]["control"] == {"type": "player"}
    assert clock(snapshot, 0)["type"] == "running"
    assert abs(seconds_left(snapshot, 0) - left) < 1
    assert status(table.players[1], type="player")["players"][0]["connected"]
    (used,) = db.fetch_one(
        "SELECT grace_used_ms FROM game_seats WHERE game_id = %s AND seat = 0",
        (table.game_id,),
    )
    assert 40_000 <= used < 55_000


@pytest.mark.parametrize("used_s", [0, 150, 180])
def test_a_bot_takes_over_when_grace_ends(
    seated: Seated, people: People, db: Database, used_s: int
) -> None:
    """60 s, what is left of 180 s, or nothing."""
    table = seated(position("main"))
    db.execute(
        "UPDATE game_seats SET grace_used_ms = %s WHERE game_id = %s AND seat = 0",
        (used_s * 1000, table.game_id),
    )
    cut(table.players[0])
    if used_s < 180:
        away = status(table.players[1], type="grace")
        grace = away["players"][0]["control"]["bot_at"] - away["clocks"]["server_time"]
        allowed = min(60, 180 - used_s) * 1000
        assert allowed - 5000 < grace <= allowed
        pass_time(db, table.game_id, 61)
    told = status(table.players[1], type="bot")
    assert told["players"][0]["control"]["reason"] == "disconnected"
    table.players[1].receive("seat_update", lambda m: m["origin"] == "bot")

    # Coming back does not take the seat; asking for it does (WS-AWAY-3).
    back = people.connect(0)
    snapshot = table.watch(0, back)
    assert snapshot["players"][0]["control"]["reason"] == "disconnected"
    assert snapshot["players"][0]["connected"] is True
    refused = table.refuse(0, {"type": "roll_dice"})
    assert refused == {"type": "server", "reason": "bot_playing"}
    back.send({"type": "resume_play", "game_id": table.game_id})
    status(back, type="player")
    status(table.players[1], type="player")
    # Again: only the sender hears it.
    table.players[1].drain()
    back.send({"type": "resume_play", "game_id": table.game_id})
    status(back, type="player")
    table.players[1].send({"type": "ping"})
    while (message := table.players[1].next())["type"] != "pong":
        assert message["type"] != "game_status"


@pytest.mark.parametrize("server_first", [True, False])
def test_people_get_time_to_come_to_a_new_game(
    people: People, db: Database, seated: Seated, server_first: bool
) -> None:
    seated()  # Ends the game before.
    game_id = start_game(db, people.ids, turn_seconds=TURN_S)
    first = people.connect(1)
    # Whether the server or a person comes first, the others are not forgotten.
    if server_first:
        let_play(db, game_id)
    first.send(watch_game(game_id))
    snapshot = first.receive("seat_snapshot")
    assert snapshot["players"][0]["connected"] is False
    _wait(  # The server found the new game.
        lambda: db.fetch_one(
            "SELECT count(grace_starts_at) FROM game_seats WHERE game_id = %s",
            (game_id,),
        )
        == (3,)
    )
    pass_time(db, game_id, 31)
    away = status(first, type="grace")
    assert clock(away, 0) == {
        "type": "paused",
        "seat": 0,
        "remaining_ms": SHORT_S * 1000,
        "total_ms": SHORT_S * 1000,
    }
    pass_time(db, game_id, 60)
    status(first, type="bot")
    update = first.receive("seat_update", lambda m: m["origin"] == "bot")
    assert update["events"][0]["type"] == "first_player_rolled"


def test_a_deleted_account_leaves_its_seat_to_a_bot(
    people: People, db: Database, seated: Seated
) -> None:
    """Also when the person is away: nobody will ever come back for it."""
    seated()  # Ends the game before.
    with httpx.Client(base_url=people.server.base_url, timeout=PATIENCE_S) as api:
        session = guest_session(api)
        gone = api.get("/users/me", headers={"Authorization": f"Bearer {session}"})
    ids = [gone.json()["id"], *people.ids[1:3]]
    game_id = start_game(db, ids, state=position("main", players=3), turn_seconds=60)
    other = people.connect(1)
    other.send(watch_game(game_id))
    other.receive("seat_snapshot")
    _wait(
        lambda: db.fetch_one(
            "SELECT count(grace_starts_at) FROM game_seats WHERE game_id = %s",
            (game_id,),
        )
        == (2,)
    )
    db.execute('DELETE FROM "user" WHERE id = %s', (ids[0],))
    pass_time(db, game_id, 31)
    told = status(other, type="bot")
    assert told["players"][0]["control"]["reason"] == "left"
    assert other.receive("seat_update")["origin"] == "bot"


# --- Leaving -----------------------------------------------------------------


@pytest.mark.parametrize("kind", ["private", "ranked"])
def test_leaving_is_final(
    seated: Seated, people: People, db: Database, kind: str
) -> None:
    table = seated(position("main"), kind=kind)
    ranked = kind == "ranked"
    with people.http(0) as client:
        path = f"/games/{table.game_id}/leave"
        for _ in range(2):  # Again changes nothing.
            answer = client.post(path)
            assert answer.status_code == 200, answer.text
            assert answer.json() == {
                "game_id": table.game_id,
                "ranked": ranked,
                "counts_as_loss": ranked,
            }
    for socket in table.players:
        told = status(socket, type="bot")
        assert told["players"][0]["control"]["reason"] == "left"
        assert clock(told, 0) is None
    # Their socket follows nothing now, and cannot take the seat back.
    table.players[1].receive("seat_update", lambda m: m["origin"] == "bot")
    table.players[0].send({"type": "ping"})
    assert table.players[0].next() == {"type": "pong"}
    table.players[0].send({"type": "resume_play", "game_id": table.game_id})
    assert table.players[0].next()["code"] == "not_allowed"
    assert people.connect(0).user_id == people.ids[0]


def test_only_a_running_game_of_ones_own_can_be_left(
    seated: Seated, people: People, db: Database
) -> None:
    table = seated()
    others = start_game(db, [None, None, None])
    with people.http(0) as client:
        missing = client.post(f"/games/{others}/leave")
        assert (missing.status_code, missing.json()["error_code"]) == (404, "not_found")
        db.execute(
            "UPDATE games SET status = 'aborted', finished_at = now(), deadline = NULL, "
            "awaited_seats = '{}' WHERE id = %s",
            (table.game_id,),
        )
        over = client.post(f"/games/{table.game_id}/leave")
        assert (over.status_code, over.json()["error_code"]) == (
            409,
            "game_not_running",
        )


def test_bots_finish_a_ranked_game_that_all_four_left(
    seated: Seated, people: People, db: Database
) -> None:
    state = position("main")
    cards_of_0 = state["players"][0]["development"]
    for _ in range(state["deck"].count("victory_point")):  # So that it ends soon.
        state["deck"].remove("victory_point")
        cards_of_0["victory_point"] += 1
    table = seated(state, kind="ranked")
    for seat in range(4):
        with people.http(seat) as client:
            assert client.post(f"/games/{table.game_id}/leave").status_code == 200
    _wait(
        lambda: _status(db, table.game_id) == "finished",
        seconds=60,
    )
    outcomes = db.fetch_all(
        "SELECT DISTINCT outcome::text FROM game_seats WHERE game_id = %s",
        (table.game_id,),
    )
    assert outcomes == [("abandoned",)]


def test_a_private_game_without_people_is_stopped(
    seated: Seated, people: People, db: Database
) -> None:
    table = seated(position("main"))
    more = people.connect(0)
    table.players[0].close()
    # Seat 0 has two sockets, but only one that watches. Then nobody is left.
    for socket in table.players[1:]:
        cut(socket)
    _wait(
        lambda: db.fetch_one(
            "SELECT empty_since IS NOT NULL FROM games WHERE id = %s", (table.game_id,)
        )[0]
    )
    pass_time(db, table.game_id, 601)

    _wait(lambda: _status(db, table.game_id) == "aborted")
    more.send(watch_game(table.game_id))
    assert more.receive("seat_snapshot")["outcome"]["ending"] == "stopped"


def _status(db: Database, game_id: str) -> str:
    return str(
        db.fetch_one("SELECT status::text FROM games WHERE id = %s", (game_id,))[0]
    )


def _wait(done: Callable[[], bool], seconds: float = PATIENCE_S) -> None:
    deadline = time.monotonic() + seconds
    while not done():
        assert time.monotonic() < deadline, "it never happened"
        time.sleep(0.05)


# --- Servers that end --------------------------------------------------------


@pytest.fixture
def alert_people(
    new_database: Callable[[], Database],
) -> Iterator[tuple[People, Database]]:
    """People on a server that notices soon when another one is silent."""
    db = new_database()
    server = LiveServer(alert_environment(db.url))
    server.start()
    try:
        with open_sockets(server) as sockets:
            yield People(server, sockets), db
    finally:
        server.stop()


def test_the_seats_of_a_silent_server_wait_for_their_people(
    alert_people: tuple[People, Database],
) -> None:
    """One of two servers hangs. The other one notices, and so does the first one."""
    people, db = alert_people
    table = _deal(people, db, position("main"))
    second = LiveServer(alert_environment(db.url))
    second.start()
    try:
        old, moved = table.players[0], people.connect(0, second)
        people.sockets.remove(moved)  # Its server is not the one of the others.
        table.watch(0, moved)
        table.players[1].drain()
        # The newest tab has the seat, in whatever process: the old one is not missed.
        cut(old)
        assert table.players[1].is_quiet()
        pass_time(db, table.game_id, 20)
        (before,) = db.fetch_one(
            "SELECT extract(epoch FROM clock_deadline - now())::float "
            "FROM game_seats WHERE game_id = %s AND seat = 0",
            (table.game_id,),
        )
        second.freeze()

        lost = table.players[1].receive(
            "game_status", lambda m: not m["players"][0]["connected"]
        )
        assert lost["players"][0]["control"] == {"type": "player"}
        assert clock(lost, 0)["type"] == "paused"
        left = seconds_left(lost, 0)
        # It stopped when the server last said that it was alive, not when the other one
        # noticed, 5 s later. How long this machine took until here does not matter.
        assert -1 < left - before < 4
        snapshot = table.watch(0, people.connect(0))
        assert clock(snapshot, 0)["type"] == "running"
        assert abs(seconds_left(snapshot, 0) - left) < 1

        table.players[1].drain()
        second.unfreeze()
        # It must not come back and take the seat from the newer tab (WS-TAB-1).
        assert moved.closing()["reason"] == "replaced"
        moved.close()
        # The person sits at the other server now, and nothing happens to them.
        assert table.players[1].is_quiet()
    finally:
        second.kill()


def test_the_seats_of_a_dead_server_do_not_cost_the_others_theirs(
    new_database: Callable[[], Database],
) -> None:
    """To free them takes longer than a server may be silent."""
    db = new_database()
    server = LiveServer(alert_environment(db.url))
    server.start()
    try:
        with open_sockets(server) as sockets:
            people = People(server, sockets)
            for _ in range(4):
                game_id = start_game(db, people.ids[1:], "fixed", turn_seconds=TURN_S)
                db.execute(
                    "WITH dead AS (INSERT INTO server_processes VALUES "
                    "(gen_random_uuid(), now(), now() + interval '1 hour') RETURNING id) "
                    "UPDATE game_seats SET process_id = dead.id FROM dead "
                    "WHERE game_id = %s",
                    (game_id,),
                )
            db.execute(
                "CREATE FUNCTION slow_seat() RETURNS trigger LANGUAGE plpgsql AS "
                "$$ BEGIN PERFORM pg_sleep(0.8); RETURN NEW; END $$"
            )
            db.execute(
                "CREATE TRIGGER slow_seat BEFORE UPDATE OF process_id ON game_seats "
                "FOR EACH ROW EXECUTE FUNCTION slow_seat()"
            )
            db.execute(
                "UPDATE server_processes SET last_alive_at = now() - interval '9 s' "
                "WHERE last_alive_at > now() + interval '1 minute'"
            )
            _wait(
                lambda: not db.fetch_all(
                    "SELECT 1 FROM game_seats WHERE process_id IS NOT NULL"
                ),
                seconds=30,
            )
            time.sleep(1)

            for socket in sockets:
                socket.ping()
    finally:
        server.stop()


def test_a_connection_lost_during_an_outage_is_noticed_later(
    seated: Seated, people: People, db: Database
) -> None:
    table = seated(position("main"))
    with people.http(1) as client:
        assert client.get("/users/me").status_code == 200
        with drop_server_connections(db, client):
            cut(table.players[0])
            time.sleep(0.3)
    # In the database: on a slow machine the outage may take so long that the server
    # closes every socket, and then nobody here gets a message about it.
    _wait(
        lambda: (
            db.fetch_one(
                "SELECT process_id IS NULL AND num_nonnulls(grace_starts_at, "
                "grace_ends_at) = 1 FROM game_seats WHERE game_id = %s AND seat = 0",
                (table.game_id,),
            )[0]
        )
    )


@pytest.mark.parametrize("ending", ["stop", "kill"])
def test_a_restart_loses_no_time(
    new_database: Callable[[], Database], ending: str
) -> None:
    """The only server ends in the middle of a clock, of grace, and of a bot's pause."""
    db = new_database()
    environment = {**quick_environment(db.url), "BOT_PAUSE_SECONDS": "3"}
    server = LiveServer(environment)
    server.start()
    with open_sockets(server) as sockets:
        people = People(server, sockets)
        table = Table(
            start_game(
                db,
                people.ids[:3],
                state=position("main", players=3),
                turn_seconds=TURN_S,
            ),
            [people.connect(seat) for seat in range(3)],
        )
        cut(table.players[1])
        away = table.players[0].receive(
            "game_status",
            lambda m: m["players"][1]["control"]["type"] == "grace",
        )
        pass_time(db, table.game_id, 20)
        bots = start_game(db, [None, None, None])
        db.execute(  # A bot's pause that ends long after the restart, and not before.
            "UPDATE games SET deadline = now() + interval '4 s' WHERE id = %s", (bots,)
        )
        (before,) = db.fetch_one("SELECT now()")
        if ending == "stop":
            server.stop()
        else:
            server.kill()
        sockets.clear()
    grace_before = away["players"][1]["control"]["bot_at"] / 1000 - 20
    time.sleep(1)

    again = LiveServer(environment)
    again.start()
    try:
        with open_sockets(again) as sockets:
            people.sockets = sockets
            mine = people.connect(0, again)
            snapshot = table.watch(0, mine)
            assert clock(snapshot, 0)["type"] == "running"
            # Its clock stood still while nobody was there.
            assert TURN_S - 35 < seconds_left(snapshot, 0) <= TURN_S - 18
            again.log.wait_for(lambda e: e["message"] == "games_continued")
            grace, bot = (
                db.fetch_one(
                    "SELECT extract(epoch FROM grace_ends_at)::float FROM game_seats "
                    "WHERE game_id = %s AND seat = 1",
                    (table.game_id,),
                )[0],
                db.fetch_one("SELECT deadline FROM games WHERE id = %s", (bots,))[0],
            )
            assert grace > grace_before + 1
            assert (bot - before).total_seconds() > 5
            _wait(lambda: len(moves(db, bots)) > 0)
            table.players[0].send(table.message({"type": "end_turn"}))
            assert table.players[0].receive("move_accepted")["seq"] == 1
    finally:
        again.stop()
