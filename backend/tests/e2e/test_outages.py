"""While no server process is alive nothing runs: every stored deadline moves by that time,
once, however many processes come back together (WS-CLOCK-4)."""

from __future__ import annotations

import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

import httpx
import psycopg
import pytest

from tests.e2e.helpers import guest_session
from tests.e2e.player import cards
from tests.e2e.positions import position
from tests.e2e.sockets import SocketClient
from tests.e2e.stack import PATIENCE_S, LiveServer, alert_environment
from tests.e2e.table import Table, pass_time, start_game, watch_game

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.e2e.stack import Database

TURN_S = 60
GRACE_S = 60
FROZEN_S = 6.5
DOWN_S = 3


# The key of the lock of whoever stores an outage, in `app/modules/play/repository.py`.
_OUTAGE = 4_170_829


# A game loses no time from before it began.
_LONG_AGO = datetime.now(UTC) - timedelta(hours=1)


class Outage:
    """Some servers on a database of their own, and games in the middle of a clock and of
    a grace, both with a few seconds left."""

    def __init__(self, db: Database, servers: int, **env: str) -> None:
        self.db = db
        # Shorter than the outages.
        ended = {"PROCESS_ENDED_SECONDS": "5"}
        self.env = {**alert_environment(db.url), **ended, **env}
        self.servers = [LiveServer(self.env) for _ in range(servers)]
        self.start()
        self.sockets: list[Any] = []
        # Of the last game.
        self.sessions: list[str] = []

    def start(self) -> None:
        with ThreadPoolExecutor(len(self.servers)) as pool:
            list(pool.map(LiveServer.start, self.servers))

    def new_game(self, left: float, state: Any = None) -> Table:
        with httpx.Client(base_url=self.servers[0].base_url, timeout=PATIENCE_S) as api:
            sessions = self.sessions = [guest_session(api) for _ in range(3)]
        sockets = [SocketClient(self.servers[0].base_url) for _ in sessions]
        ids = [
            socket.hello(session)["user_id"]
            for socket, session in zip(sockets, sessions, strict=True)
        ]
        state = state or position("main", players=3)
        game_id = start_game(
            self.db, ids, state=state, turn_seconds=TURN_S, started_at=_LONG_AGO
        )
        table = Table(game_id, sockets)
        table.users = sessions
        sockets[1].socket.close()
        sockets[0].receive(
            "game_status", lambda m: m["players"][1]["control"]["type"] == "grace"
        )
        pass_time(self.db, game_id, TURN_S - left)
        self.sockets += sockets
        return table

    def left(self, table: Table) -> tuple[float, float]:
        """Seconds of the clock of seat 0 and of the grace of seat 1."""
        clock, paused = self.db.fetch_one(
            "SELECT extract(epoch FROM clock_deadline - now())::float, clock_left_ms "
            "FROM game_seats WHERE game_id = %s AND seat = 0",
            (table.game_id,),
        )
        (grace,) = self.db.fetch_one(
            "SELECT extract(epoch FROM grace_ends_at - now())::float "
            "FROM game_seats WHERE game_id = %s AND seat = 1",
            (table.game_id,),
        )
        assert grace is not None, "the bot took the seat"
        return clock if paused is None else paused / 1000, grace

    def continued(self, seconds: float) -> int:
        """How often somebody gave back a time at least this long. A shorter one is no
        second time for the same outage: a server that starts just after another one
        says it too, and so does one that this machine kept waiting later."""
        return sum(
            e["message"] == "games_continued" and e["away_s"] >= seconds
            for server in self.servers
            for e in server.log.events()
        )

    def wait_until_continued(self, seconds: float, more_than: int = 0) -> None:
        deadline = time.monotonic() + PATIENCE_S
        while self.continued(seconds) <= more_than:
            assert time.monotonic() < deadline, "nobody gave the time back"
            time.sleep(0.05)

    def begin(self, silent_s: float) -> None:
        """Kill the servers, which last said that they are alive so long ago. Who starts
        after this does not get to store the outage before ``settle``."""
        for server in self.servers:
            server.kill()
        self.db.execute(
            "UPDATE server_processes SET last_alive_at = now() - %s * interval '1 s', "
            "started_at = %s",
            (silent_s, _LONG_AGO),
        )
        self.db.execute("SELECT pg_advisory_lock(%s)", (_OUTAGE,))

    def let_settle(self) -> None:
        self.db.execute("SELECT pg_advisory_unlock(%s)", (_OUTAGE,))

    def settle(self) -> None:
        if self.continued(1):
            pytest.fail("the servers settled it before anybody was back")
        self.let_settle()
        self.wait_until_continued(1)

    def come_back(self, table: Table, seat: int, server: int = 0) -> SocketClient:
        """The person of this seat asks for the game again."""
        socket = SocketClient(self.servers[server].base_url)
        self.sockets.append(socket)
        socket.hello(table.users[seat])
        socket.send(watch_game(table.game_id))
        return socket

    def seat(self, table: Table, seat: int, columns: str) -> Any:
        """SQL about the seat ``s`` of the game ``g``."""
        row = self.db.fetch_one(
            f"SELECT {columns} FROM game_seats s JOIN games g ON g.id = game_id "
            "WHERE g.id = %s AND seat = %s",
            (table.game_id, seat),
        )
        return row[0] if len(row) == 1 else row

    def end(self) -> None:
        for socket in self.sockets:
            socket.close()
        for server in self.servers:
            server.kill()


@pytest.mark.parametrize("servers", [1, 2])
def test_a_frozen_machine_gives_the_time_back(
    new_database: Callable[[], Database], servers: int
) -> None:
    """Every process stands still for longer than anybody had left."""
    outage = Outage(new_database(), servers)
    try:
        table = outage.new_game(left=4)
        clock, grace = outage.left(table)
        for server in outage.servers:
            server.freeze()
        time.sleep(FROZEN_S)
        for server in outage.servers:
            server.unfreeze()

        # They are not alive any more (WS-CLOCK-4), so the browsers come back.
        assert table.players[0].closing()["reason"] == "server_restart"
        outage.wait_until_continued(FROZEN_S)
        clock_after, grace_after = outage.left(table)
        time.sleep(1)

        assert outage.db.fetch_one("SELECT seq FROM games") == (0,), "a time-out"
        # Up to 0.4 s before the freeze it said for the last time that it is alive.
        assert abs(clock_after - clock) < 1.5
        assert abs(grace_after - grace) < 1.5
        assert outage.continued(FROZEN_S) == 1
    finally:
        for server in outage.servers:
            server.unfreeze()
        outage.end()


def test_each_game_gets_the_time_back_once(
    new_database: Callable[[], Database],
) -> None:
    """Two servers start together after an outage, and one game is locked for longer
    than they wait for a lock."""
    outage = Outage(new_database(), 2, DB_LOCK_TIMEOUT_MS="300")
    try:
        tables = [outage.new_game(left=30) for _ in range(3)]
        before = [outage.left(table) for table in tables]
        for server in outage.servers:
            server.kill()
        time.sleep(DOWN_S)
        (last,) = outage.db.fetch_all("SELECT id FROM games")[-1]
        with psycopg.connect(outage.db.url) as blocker:
            blocker.execute("SELECT 1 FROM games WHERE id = %s FOR UPDATE", (last,))
            outage.start()
            time.sleep(1.5)
            blocker.rollback()

        outage.wait_until_continued(DOWN_S)
        time.sleep(1)  # A second one would come now.

        for table, (clock, grace) in zip(tables, before, strict=True):
            clock_after, grace_after = outage.left(table)
            # Without the outage in between, less than 5 s passed. It counts from the last
            # sign of life, so up to 0.4 s before the servers were killed, and more on a
            # full machine. Given back twice, it would be 3 s.
            assert clock - 5 < clock_after <= clock + 1
            assert grace - 5 < grace_after <= grace + 1
        assert outage.continued(DOWN_S) == 1
    finally:
        outage.end()


def test_who_left_after_the_last_sign_of_life_comes_back(
    new_database: Callable[[], Database],
) -> None:
    """A server that is killed, or a restored backup, last said some seconds ago that it
    is alive. Who left since then gets more time back than they were away."""
    outage = Outage(new_database(), 1)
    try:
        table = outage.new_game(left=TURN_S)
        outage.servers[0].kill()
        assert outage.db.execute(
            "UPDATE server_processes SET last_alive_at = last_alive_at - interval '4 s'"
        )
        outage.start()

        socket = SocketClient(outage.servers[0].base_url)
        outage.sockets.append(socket)
        socket.hello(outage.sessions[1])
        socket.send(watch_game(table.game_id))

        assert socket.receive("seat_snapshot")["seq"] == 0
        assert outage.db.fetch_one(
            "SELECT grace_ends_at, grace_used_ms FROM game_seats WHERE seat = 1"
        ) == (None, 0)
    finally:
        outage.end()


@pytest.mark.parametrize("moment", ["usual", "slow start", "killed at the start"])
def test_who_is_back_on_either_new_server_gets_the_time_back_once(
    new_database: Callable[[], Database], moment: str
) -> None:
    """After an outage two servers start together, and one of them gives the time back.
    Whoever came back before that has theirs already, also on the other server."""
    times = {"PROCESS_ALIVE_SECONDS": "2", "PROCESS_ENDED_SECONDS": "30"}
    outage = Outage(new_database(), 2, **times)
    try:
        tables = [outage.new_game(left=40) for _ in outage.servers]
        for server in outage.servers:
            server.kill()
        # Two servers that start for the first time can say it too, on a slow machine.
        earlier = outage.continued(0)
        stored = [_deadline(outage.db, table) for table in tables]
        outage.db.execute("UPDATE server_processes SET last_alive_at = now()")
        # Nobody can settle it while this holds the lock for that.
        outage.db.execute("SELECT pg_advisory_lock(%s)", (_OUTAGE,))
        if moment == "killed at the start":
            # The server of the players had let them in, and not yet said that it runs.
            outage.db.execute(
                "UPDATE server_processes SET last_alive_at = to_timestamp(0) "
                "WHERE id IN (SELECT process_id FROM game_seats WHERE seat = 0)"
            )
        if moment == "slow start":
            # They let people in before they know when the others ended.
            outage.db.execute(
                "CREATE FUNCTION slow_join() RETURNS trigger LANGUAGE plpgsql AS "
                "$$ BEGIN IF NOT EXISTS (SELECT 1 FROM server_processes p "
                "WHERE p.id = NEW.id) THEN PERFORM pg_sleep(1.5); END IF; "
                "RETURN NEW; END $$"
            )
            outage.db.execute(
                "CREATE TRIGGER slow_join BEFORE INSERT ON server_processes "
                "FOR EACH ROW EXECUTE FUNCTION slow_join()"
            )
        first, last = outage.db.fetch_one(
            "SELECT extract(epoch FROM min(s))::float, extract(epoch FROM max(s))::float "
            "FROM (SELECT greatest(started_at, last_alive_at) s FROM server_processes) x"
        )
        outage.start()

        sockets = [
            outage.come_back(table, 0, server) for server, table in enumerate(tables)
        ]
        if outage.continued(0) > earlier:
            pytest.fail("the servers settled it before anybody was back")
        outage.let_settle()
        returned = [_time_left(socket) for socket in sockets]
        outage.wait_until_continued(0, more_than=earlier)

        for table, before, (deadline, now) in zip(
            tables, stored, returned, strict=True
        ):
            # What they had when their server last said that it was alive. A slow machine
            # takes a moment from the start of the clock to the snapshot.
            assert before - last - 1 < deadline - now < before - first + 0.1
            # It runs since then, and nobody moves it again.
            assert abs(_deadline(outage.db, table) - deadline) < 0.1
    finally:
        outage.end()


def _time_left(socket: SocketClient) -> tuple[float, float]:
    """The deadline of seat 0 and the time of the server, from the snapshot."""
    clocks = socket.receive("seat_snapshot")["clocks"]
    (clock,) = [clock for clock in clocks["seats"] if clock["seat"] == 0]
    assert clock["type"] == "running"
    return clock["deadline"] / 1000, clocks["server_time"] / 1000


def _is_answered(socket: SocketClient) -> bool:
    """Whether the server showed the game, although the outage is not settled."""
    try:
        socket.receive("seat_snapshot", timeout=2)
    except TimeoutError:
        return False
    return True


def _wait(done: Callable[[], bool], what: str) -> None:
    deadline = time.monotonic() + PATIENCE_S
    while not done():
        assert time.monotonic() < deadline, what
        time.sleep(0.05)


def _deadline(db: Database, table: Table) -> float:
    """When the time of seat 0 is over."""
    return db.fetch_one(
        "SELECT extract(epoch FROM clock_deadline)::float FROM game_seats "
        "WHERE game_id = %s AND seat = 0",
        (table.game_id,),
    )[0]


# One that starts settles an outage as soon as it can, and none counts as silent.
_TIMES = {"PROCESS_ALIVE_SECONDS": "2", "PROCESS_ENDED_SECONDS": "30"}


_GRACE_ENDS = "extract(epoch FROM grace_ends_at)::float"
_BOT = (
    "UPDATE game_seats SET bot_reason = 'disconnected', grace_ends_at = NULL, "
    "clock_total_ms = NULL, clock_deadline = NULL WHERE seat = %s"
)


def test_who_leaves_again_before_an_outage_is_settled_gets_no_more_grace(
    new_database: Callable[[], Database],
) -> None:
    """Only who was away before it lost some of their grace to it."""
    outage = Outage(new_database(), 1, **_TIMES)
    try:
        table = outage.new_game(left=40)
        outage.begin(silent_s=60)
        # Seat 1 left after the last sign of life, and before the server was killed.
        outage.db.execute(
            "UPDATE game_seats SET grace_ends_at = now() + %s * interval '1 s' "
            "WHERE seat = 1",
            (GRACE_S - 5,),
        )
        before = outage.seat(table, 1, _GRACE_ENDS)
        outage.start()
        socket = outage.come_back(table, 0)
        _is_answered(socket)
        socket.socket.close()
        time.sleep(0.5)
        outage.settle()

        assert outage.seat(table, 1, _GRACE_ENDS) - before > 60
        # First their old server ended, then their socket came back, and then it was gone:
        # only the last of the three starts their grace, the whole of it.
        _wait(
            lambda: outage.seat(table, 0, "grace_ends_at IS NOT NULL"),
            "nobody saw that they left",
        )
        ends = "grace_ends_at <= now() + %s * interval '1 s'" % (GRACE_S + 1)
        assert outage.seat(table, 0, ends)
    finally:
        outage.end()


def test_a_bot_does_not_wait_for_an_outage_that_was_over(
    new_database: Callable[[], Database],
) -> None:
    """A person comes back and ends their turn as soon as they can. The bot after them has
    lost no time. One in a game that nobody touched since has lost all of it."""
    outage = Outage(new_database(), 1, **_TIMES)
    try:
        table = outage.new_game(left=50)
        outage.begin(silent_s=20)
        outage.db.execute(_BOT, (1,))
        # The bots of another game had 30 s left at the last sign of life.
        others = start_game(outage.db, [None, None, None], started_at=_LONG_AGO)
        outage.db.execute(
            "UPDATE games SET deadline = now() + interval '10 s', "
            "updated_at = now() - interval '20 s' WHERE id = %s",
            (others,),
        )
        outage.start()
        socket = outage.come_back(table, 0)
        end_turn = {
            "type": "move",
            "game_id": table.game_id,
            "expected_seq": 0,
            "client_move_id": str(uuid.uuid4()),
            "move": {"type": "end_turn"},
        }
        if was_early := _is_answered(socket):
            socket.send(end_turn)
            socket.receive("move_accepted")
        outage.settle()
        if not was_early:
            socket.receive("seat_snapshot")
            socket.send(end_turn)

        settled = time.monotonic()
        socket.receive("seat_update", lambda m: m["origin"] == "bot")
        assert time.monotonic() - settled < 10
        (left,) = outage.db.fetch_one(
            "SELECT extract(epoch FROM deadline - now())::float FROM games "
            "WHERE id = %s",
            (others,),
        )
        assert 15 < left < 31
    finally:
        outage.end()


@pytest.mark.parametrize(
    "since_offer_s", [6, 1], ids=["it waited", "it had not looked"]
)
def test_people_have_their_whole_time_for_the_offer_of_a_bot_after_an_outage(
    new_database: Callable[[], Database], since_offer_s: int
) -> None:
    """The bot made an offer when the server ended. It waits for answers as long as was
    left, also if it had not even begun to."""
    outage = Outage(new_database(), 1, **_TIMES, BOT_OFFER_SECONDS="6")
    try:
        state = position("main", players=3)
        terms = {"give": cards(wood=1), "get": cards(ore=1)}
        state["phase"]["trade"]["offer"] = {"type": "offer", **terms, "answers": []}
        table = outage.new_game(left=50, state=state)
        outage.begin(silent_s=10)
        outage.db.execute(_BOT, (0,))
        # It made the offer in the moment of the last sign of life.
        outage.db.execute(
            "INSERT INTO game_moves "
            "(game_id, seq, seat, origin, move, entropy, created_at) VALUES (%s, 1, 0, "
            """'bot', '{"type": "offer_trade"}', '', now() - interval '10 s')""",
            (table.game_id,),
        )
        outage.db.execute(
            "UPDATE games SET seq = 1, deadline = now() + %s * interval '1 s'",
            (since_offer_s - 10,),
        )
        outage.start()
        socket = outage.come_back(table, 2)
        _is_answered(socket)
        outage.settle()

        settled = time.monotonic()
        socket.receive("seat_update", lambda m: m["origin"] == "bot")
        assert time.monotonic() - settled > 4
    finally:
        outage.end()


def test_a_game_that_stays_locked_holds_up_no_other(
    new_database: Callable[[], Database],
) -> None:
    outage = Outage(new_database(), 1, **_TIMES)
    try:
        table = outage.new_game(left=50)
        bots = start_game(outage.db, [None, None, None], started_at=_LONG_AGO)
        outage.begin(silent_s=10)
        outage.db.execute("UPDATE games SET deadline = now() WHERE id = %s", (bots,))
        outage.let_settle()
        seq = "SELECT seq FROM games WHERE id = %s"
        with psycopg.connect(outage.db.url) as blocker:
            blocker.execute(
                "SELECT 1 FROM games WHERE id = %s FOR UPDATE", (table.game_id,)
            )
            (played,) = outage.db.fetch_one(seq, (bots,))
            outage.start()
            _wait(
                lambda: outage.db.fetch_one(seq, (bots,))[0] > played,
                "the bots of another game stand still",
            )
            blocker.rollback()

        # The locked one gets its time all the same.
        assert 40 < _seconds_left(outage.come_back(table, 0)) < 61
    finally:
        outage.end()


def _seconds_left(socket: SocketClient) -> float:
    deadline, now = _time_left(socket)
    return deadline - now


def test_a_server_that_dies_while_it_gives_the_time_back(
    new_database: Callable[[], Database],
) -> None:
    """The next one goes on, and no game gets the same time twice."""
    outage = Outage(new_database(), 1, **_TIMES)
    try:
        free, locked = [outage.new_game(left=50) for _ in range(2)]
        outage.begin(silent_s=20)
        began = time.time() - 20
        # They had been away for a while when the last server ended.
        outage.db.execute(
            "UPDATE game_seats SET grace_ends_at = now() + interval '10 s' "
            "WHERE seat = 1"
        )
        before = [outage.seat(table, 1, _GRACE_ENDS) for table in (free, locked)]
        outage.let_settle()
        with psycopg.connect(outage.db.url) as blocker:
            blocker.execute(
                "SELECT 1 FROM games WHERE id = %s FOR UPDATE", (locked.game_id,)
            )
            outage.start()
            _wait(
                lambda: outage.seat(free, 1, _GRACE_ENDS) > before[0] + 15,
                "the free game did not get its time",
            )
            outage.servers[0].kill()
            blocker.rollback()
        outage.start()
        outage.wait_until_continued(1)

        for table, ends in zip((free, locked), before, strict=True):
            moved = outage.seat(table, 1, _GRACE_ENDS) - ends
            assert 20 < moved < time.time() - began + 1
    finally:
        outage.end()


def test_who_sits_again_at_a_server_that_hung_is_not_forgotten(
    new_database: Callable[[], Database],
) -> None:
    """The other server frees the seats of the one that hangs, which takes a while. When
    it is done, somebody has a seat there again."""
    outage = Outage(new_database(), 2)
    try:
        tables = [outage.new_game(left=50) for _ in range(5)]
        table = tables[0]
        outage.db.execute(
            "CREATE FUNCTION slow_seat() RETURNS trigger LANGUAGE plpgsql AS "
            "$$ BEGIN PERFORM pg_sleep(0.8); RETURN NEW; END $$"
        )
        outage.db.execute(
            "CREATE TRIGGER slow_seat BEFORE UPDATE OF process_id ON game_seats "
            "FOR EACH ROW EXECUTE FUNCTION slow_seat()"
        )
        held = "SELECT count(*) FROM game_seats WHERE process_id IS NOT NULL"
        (all_of_them,) = outage.db.fetch_one(held)
        hung = outage.servers[0]
        hung.freeze()
        _wait(
            lambda: outage.db.fetch_one(held)[0] < all_of_them,
            "nobody freed the seats of the server that hangs",
        )
        hung.unfreeze()

        assert table.players[0].closing()["reason"] == "server_restart"
        outage.come_back(table, 0).receive("seat_snapshot")
        # Only this one is left, and the other server had time to forget the first.
        _wait(lambda: outage.db.fetch_one(held)[0] <= 1, "the seats stay taken")
        time.sleep(3)

        assert outage.seat(table, 0, "process_id") is not None
    finally:
        outage.servers[0].unfreeze()
        outage.end()


def test_who_moves_to_a_server_that_starts_gets_no_time(
    new_database: Callable[[], Database],
) -> None:
    """As in every update without a gap: the old server lives, and said so a while ago."""
    times = {"PROCESS_ALIVE_SECONDS": "20", "PROCESS_ENDED_SECONDS": "60"}
    outage = Outage(new_database(), 1, **times)
    try:
        table = outage.new_game(left=40)
        before = _deadline(outage.db, table)
        outage.db.execute(
            "UPDATE server_processes SET last_alive_at = now() - interval '10 s'"
        )
        outage.servers.append(LiveServer(outage.env))
        outage.servers[1].start()

        deadline, _ = _time_left(outage.come_back(table, 0, server=1))

        assert abs(deadline - before) < 1
    finally:
        outage.end()


def test_the_answer_of_a_server_that_hung_does_not_hide_an_outage(
    new_database: Callable[[], Database],
) -> None:
    """The only server hangs, and wakes after another one started. It says that it is
    there, but nobody was alive for a long time."""
    outage = Outage(new_database(), 1, PROCESS_ALIVE_SECONDS="2")
    try:
        table = outage.new_game(left=40)
        before = outage.seat(table, 1, _GRACE_ENDS)
        outage.servers.append(LiveServer(outage.env))
        outage.servers[0].freeze()
        time.sleep(8)
        # Neither can store the outage yet.
        outage.db.execute("SELECT pg_advisory_lock(%s)", (_OUTAGE,))
        outage.servers[1].start()
        outage.servers[0].unfreeze()
        time.sleep(3)  # They hear each other in much less.
        outage.servers[0].freeze()  # So the other one is the first to look.
        outage.settle()
        outage.servers[0].unfreeze()
        time.sleep(3)  # Now it looks too.

        assert outage.seat(table, 1, _GRACE_ENDS) - before > 8
        assert outage.db.fetch_one("SELECT count(*) FROM outages") == (1,)
    finally:
        outage.servers[0].unfreeze()
        outage.end()


def test_a_bot_keeps_its_pause_whichever_server_ended_first(
    new_database: Callable[[], Database],
) -> None:
    """The server of the only person there had been silent for longer than the other."""
    outage = Outage(new_database(), 2, **_TIMES)
    try:
        table = outage.new_game(left=50)
        outage.begin(silent_s=10)
        outage.db.execute(_BOT, (0,))
        outage.db.execute(
            "UPDATE server_processes SET last_alive_at = now() - interval '18 s' "
            "WHERE id IN (SELECT process_id FROM game_seats)"
        )
        # The bot had 20 s left when the last server ended.
        outage.db.execute("UPDATE games SET deadline = now() + interval '10 s'")
        outage.start()
        outage.settle()

        left, seq = outage.seat(
            table, 0, "extract(epoch FROM deadline - now())::float, seq"
        )
        assert seq == 0
        assert 10 < left < 21
    finally:
        outage.end()


def test_a_move_that_stalls_over_an_outage_is_not_stored(
    new_database: Callable[[], Database],
) -> None:
    """It read the game before the outage was stored. The clock that it starts after that
    must not get the time of the outage too."""
    outage = Outage(new_database(), 1, **_TIMES, DB_LOCK_TIMEOUT_MS="20000")
    try:
        table = outage.new_game(left=50)
        socket = outage.come_back(table, 1)
        socket.receive("seat_snapshot")
        end_turn = table.message({"type": "end_turn"})
        with psycopg.connect(outage.db.url) as blocker:
            # The server looks there for the move, after it read the game.
            blocker.execute("LOCK TABLE game_moves IN ACCESS EXCLUSIVE MODE")
            table.players[0].send({**end_turn, "expected_seq": 0})
            _wait(
                lambda: bool(
                    outage.db.fetch_all(
                        "SELECT 1 FROM pg_locks WHERE NOT granted "
                        "AND relation = 'game_moves'::regclass"
                    )
                ),
                "the move does not wait",
            )
            outage.db.execute(
                "INSERT INTO outages (began_at, ended_at) "
                "VALUES (now() - interval '20 s', now())"
            )
            blocker.rollback()
        answer = table.players[0].next()
        while answer["type"] not in ("move_accepted", "move_rejected"):
            answer = table.players[0].next()
        if answer["type"] == "move_rejected":
            # The browser sends it again.
            assert answer["rejection"] == {"type": "server", "reason": "server_error"}
            assert outage.db.fetch_one("SELECT seq FROM games") == (0,)
            table.players[0].send({**end_turn, "expected_seq": 0})
            table.players[0].receive("move_accepted")
        # Whoever locks the game next settles it, if nobody did.
        outage.come_back(table, 2).receive("seat_snapshot")

        left = outage.seat(
            table,
            1,
            "coalesce(clock_left_ms / 1000.0, "
            "extract(epoch FROM clock_deadline - now()))::float",
        )
        assert 25 < left <= 30.5
    finally:
        outage.end()


def test_a_server_that_dies_before_it_settled_an_outage(
    new_database: Callable[[], Database],
) -> None:
    """Somebody was already back there. They lose nothing until the next one starts."""
    outage = Outage(new_database(), 1, **_TIMES)
    try:
        table = outage.new_game(left=40)
        before = _deadline(outage.db, table)
        outage.begin(silent_s=10)
        last = time.time() - 10
        outage.start()
        _is_answered(outage.come_back(table, 0))
        outage.servers[0].kill()
        time.sleep(8)
        outage.start()
        outage.settle()

        assert abs(_seconds_left(outage.come_back(table, 0)) - (before - last)) < 2
    finally:
        outage.end()


def test_an_outage_uses_up_no_grace(new_database: Callable[[], Database]) -> None:
    """Somebody was away for 20 s when the server ended, and is the first to come back."""
    outage = Outage(new_database(), 1, **_TIMES)
    try:
        table = outage.new_game(left=50)
        outage.begin(silent_s=20)
        outage.db.execute(
            "UPDATE game_seats SET grace_ends_at = now() + interval '20 s' "
            "WHERE seat = 1"
        )
        outage.start()
        socket = outage.come_back(table, 1)
        was_early = _is_answered(socket)
        outage.settle()
        if not was_early:
            socket.receive("seat_snapshot")

        assert 19_000 < outage.seat(table, 1, "grace_used_ms") < 25_000
    finally:
        outage.end()


def test_a_game_is_not_empty_since_the_future(
    new_database: Callable[[], Database],
) -> None:
    """The only person there comes back, and leaves before the outage is settled."""
    outage = Outage(new_database(), 1, **_TIMES)
    try:
        table = outage.new_game(left=50)
        outage.begin(silent_s=20)
        outage.db.execute(
            "UPDATE game_seats SET process_id = NULL, "
            "grace_ends_at = now() + interval '40 s' WHERE seat = 2"
        )
        outage.start()
        socket = outage.come_back(table, 0)
        _is_answered(socket)
        socket.socket.close()
        time.sleep(0.5)
        outage.settle()

        _wait(
            lambda: outage.seat(table, 0, "empty_since IS NOT NULL"),
            "nobody saw that they left",
        )
        assert outage.seat(table, 0, "empty_since <= now()")
    finally:
        outage.end()


@pytest.mark.parametrize("is_early", [True, False], ids=["early", "late"])
def test_a_clock_stops_when_the_server_of_its_person_last_said_something(
    new_database: Callable[[], Database], is_early: bool
) -> None:
    """The other server said something 8 s later. When the person comes back does not
    matter."""
    outage = Outage(new_database(), 2, **_TIMES)
    try:
        table = outage.new_game(left=40)
        before = _deadline(outage.db, table)
        outage.begin(silent_s=1)
        outage.db.execute(
            "UPDATE server_processes SET last_alive_at = now() - interval '9 s' "
            "WHERE id IN (SELECT process_id FROM game_seats)"
        )
        last = time.time() - 9
        outage.start()
        if is_early:
            socket = outage.come_back(table, 0)
            outage.settle()
        else:
            outage.settle()
            socket = outage.come_back(table, 0)

        assert abs(_seconds_left(socket) - (before - last)) < 1.5
    finally:
        outage.end()
