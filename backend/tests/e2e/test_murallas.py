"""Murallas y Estandartes on the server (contracts/murallas.md): its rooms, its clocks, people
who leave or come back while a city or a banner waits for them, and its finished games. Whole
games over sockets are in ``test_murallas_games.py``."""

from __future__ import annotations

import json
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any

import httpx
import psycopg
import pytest

from tests.e2e import engine, murallas
from tests.e2e.helpers import (
    ROOM_SETTINGS,
    assert_error,
    create_game,
    create_room,
    guest_session,
    join_room,
)
from tests.e2e.murallas import MURALLAS, phase_of
from tests.e2e.past_games import count_from_states, play_a_game, store
from tests.e2e.sockets import SocketClient, open_sockets
from tests.e2e.stack import PATIENCE_S, LiveServer, quick_environment
from tests.e2e.table import Table, let_play, pass_time, start_game, watch_game
from tests.e2e.test_replay import expected_steps, read_replay

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from tests.e2e.helpers import Guest
    from tests.e2e.past_games import PastGame
    from tests.e2e.stack import Database

    Deal = Callable[..., Table]

TURN_S = 60
SHORT_S = 30
TABLES = (3, 4, 5, 6)


# --- Rooms -------------------------------------------------------------------


@pytest.mark.parametrize("players", TABLES)
def test_people_and_bots_start_from_a_room(
    new_guest: Callable[..., Guest], db: Database, players: int
) -> None:
    host, friend = new_guest(), new_guest()
    room = create_room(host.client, expansion=MURALLAS, players=players, bots="medium")
    path = f"/rooms/{room['room_id']}"
    join_room(friend.client, room)
    assert friend.client.put(f"{path}/ready", json={"ready": True}).is_success
    for seat in range(2, players):
        assert host.client.put(f"{path}/seats/{seat}/bot", json={}).is_success
    started = host.client.post(f"{path}/start")
    assert started.status_code == 200, started.text

    ((expansion, state),) = db.fetch_all(
        "SELECT expansion, state FROM games WHERE id = %s", (room["room_id"],)
    )
    assert expansion == MURALLAS
    assert state["expansion"]["type"] == "murallas"
    assert len(state["players"]) == len(state["expansion"]["hands"]) == players
    assert len(state["board"]["hexes"]) == (19 if players < 5 else 30)


def test_a_room_changes_to_murallas_and_back(new_guest: Callable[..., Guest]) -> None:
    host, friend = new_guest(), new_guest()
    room = create_room(host.client, players=6, bots="easy")
    join_room(friend.client, room)
    path = f"/rooms/{room['room_id']}/settings"
    for expansion, players in ((MURALLAS, 6), (MURALLAS, 3), (None, 4), (MURALLAS, 5)):
        settings = {**room["settings"], "expansion": expansion, "players": players}
        changed = host.client.put(path, json=settings)
        assert changed.status_code == 200, changed.text
        shown = friend.client.get(f"/rooms/{room['room_id']}").json()
        assert shown["settings"] == settings
        people = [s for s in shown["seats"] if s["occupant"]["type"] == "person"]
        assert (len(shown["seats"]), len(people)) == (players, 2)


@pytest.mark.parametrize("wrong", [{"board": "fixed"}, {"players": 2}, {"players": 7}])
def test_a_room_refuses_what_cannot_be_played(
    new_guest: Callable[..., Guest], wrong: dict[str, Any]
) -> None:
    """R-MUR-1, both for a new room and for one that is changed."""
    host = new_guest()
    settings = {**ROOM_SETTINGS, "expansion": MURALLAS}
    refused = host.client.post("/rooms", json={**settings, **wrong})
    assert_error(refused, 422, "validation_error")

    room = create_room(host.client, expansion=MURALLAS)
    path = f"/rooms/{room['room_id']}"
    refused = host.client.put(f"{path}/settings", json={**settings, **wrong})
    assert_error(refused, 422, "validation_error")
    assert host.client.get(path).json()["settings"] == settings


def test_no_ranked_game_is_murallas(db: Database) -> None:
    with pytest.raises(psycopg.errors.CheckViolation):
        create_game(db, kind="ranked", expansion=json.dumps(MURALLAS))


# --- Three people at a table ---------------------------------------------------


@contextmanager
def _tables(server: LiveServer, db: Database) -> Iterator[Deal]:
    """Factory: three new people, all watching a game from this position."""
    with (
        open_sockets(server) as sockets,
        httpx.Client(base_url=server.base_url, timeout=PATIENCE_S) as api,
    ):

        def deal(state: Any) -> Table:
            sessions = [guest_session(api) for _ in state["players"]]
            seated = [_connect(server, sockets, session) for session in sessions]
            ids = [socket.user_id for socket in seated]
            game_id = start_game(
                db, ids, state=state, expansion=MURALLAS, turn_seconds=TURN_S
            )
            table = Table(game_id, seated)
            table.users = sessions
            table.reopen = lambda seat: _connect(server, sockets, sessions[seat])
            for socket in table.players:
                socket.drain()
            return table

        yield deal


def _connect(server: LiveServer, sockets: list[SocketClient], session: str) -> Any:
    socket: Any = SocketClient(server.base_url)
    sockets.append(socket)
    socket.user_id = socket.hello(session)["user_id"]
    return socket


@pytest.fixture
def quick_db(quick_server: tuple[LiveServer, Database]) -> Database:
    return quick_server[1]


@pytest.fixture
def deal(quick_server: tuple[LiveServer, Database]) -> Iterator[Deal]:
    with _tables(*quick_server) as factory:
        yield factory


def _clock(message: Any, seat: int) -> Any:
    clocks = message["clocks"]["seats"]
    return next((clock for clock in clocks if clock["seat"] == seat), None)


def _left_s(message: Any, seat: int) -> float:
    clock = _clock(message, seat)
    if clock["type"] == "paused":
        return float(clock["remaining_ms"] / 1000)
    return float((clock["deadline"] - message["clocks"]["server_time"]) / 1000)


def _default(table: Table, seat: int) -> Any:
    return engine.legal(table.views[seat])["default"]


def _setup() -> Any:
    colours = ["blue", "red", "orange"]
    config = {"mode": "variable", "colours": colours}
    state = engine.new_game(config, bytes(range(256)) * 4, MURALLAS)
    for number in range(100):
        if phase_of(state) == "setup_settlement":
            return state
        seat = engine.view(state, None)["public"]["must_act"][0]
        drawn = bytes([0, 0, 0, number * 7 % 251]) * 64
        state = engine.apply(state, seat, {"type": "roll_first"}, drawn)["state"]
    raise AssertionError("the first round of rolls never ends")


def _after(state: Any, *moves: Any) -> Any:
    """Seat 0 plays these moves."""
    for move in moves:
        state = engine.apply(state, 0, move, bytes(256))["state"]
    return state


def _steal() -> Any:
    robber = {"type": "move_robber", "hex": murallas.hex_of_two_opponents()}
    return _after(murallas.main(), murallas.chase(), robber)


# --- Clocks --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("phase", "position", "seats", "seconds"),
    [
        ("setup_settlement", _setup, None, TURN_S),
        ("roll", murallas.before_the_raid, [0], SHORT_S),
        ("main", murallas.main, [0], TURN_S),
        ("sack", murallas.sack, [0, 1, 2], SHORT_S),
        ("retreat", murallas.retreat, [1], SHORT_S),
        (
            "move_robber",
            lambda: _after(murallas.main(), murallas.chase()),
            [0],
            SHORT_S,
        ),
        ("steal", _steal, [0], SHORT_S),
        ("discard", murallas.discard, [0, 1], SHORT_S),
    ],
    ids=lambda value: value if isinstance(value, str) else "",
)
def test_every_decision_has_a_clock_and_a_default(
    deal: Deal,
    quick_server: tuple[LiveServer, Database],
    phase: str,
    position: Callable[[], Any],
    seats: list[int] | None,
    seconds: int,
) -> None:
    """Also those of a player who does not have the turn (O-MTIME-1)."""
    server, db = quick_server
    mark = server.log.mark()
    table = deal(position())
    assert phase_of(table.views[0]["public"]) == phase
    must_act = table.views[0]["public"]["must_act"]
    assert seats in (None, must_act)
    told = table.watch(must_act[0], table.players[must_act[0]])
    assert [clock["seat"] for clock in told["clocks"]["seats"]] == must_act
    for seat in must_act:
        assert _clock(told, seat)["total_ms"] == seconds * 1000
    defaults = {seat: _default(table, seat) for seat in must_act}

    pass_time(db, table.game_id, seconds + 2)

    for seq in range(1, len(must_act) + 1):
        for update in table.collect(seq).values():
            assert update["origin"] == "timer"
    played = db.fetch_all(
        "SELECT seat, move FROM game_moves WHERE game_id = %s AND seq <= %s",
        (table.game_id, len(must_act)),
    )
    assert dict(played) == defaults
    assert not [e for e in server.log.events(mark) if e["level"] == "ERROR"]


def test_a_raid_gives_everybody_a_clock_at_once(deal: Deal) -> None:
    """From the roll itself: the event die brings the raid once in three times."""
    for _ in range(60):
        table = deal(murallas.before_the_raid())
        table.players[0].send(table.message({"type": "roll_dice"}))
        update = table.collect(1)[2]
        if phase_of(table.views[0]["public"]) == "sack":
            break
    else:
        raise AssertionError("the raid never attacked")
    assert table.views[0]["public"]["must_act"] == [0, 1, 2]
    for seat in (0, 1, 2):
        assert _clock(update, seat)["total_ms"] == SHORT_S * 1000
        assert SHORT_S - 1 < _left_s(update, seat) <= SHORT_S


def test_the_clocks_of_a_sack_do_not_depend_on_each_other(
    deal: Deal, quick_db: Database
) -> None:
    table = deal(murallas.sack())
    pass_time(quick_db, table.game_id, 20)

    table.play(2, _default(table, 2))
    told = table.watch(1, table.players[1])
    assert [clock["seat"] for clock in told["clocks"]["seats"]] == [0, 1]
    for seat in (0, 1):
        assert _left_s(told, seat) <= SHORT_S - 20
    table.play(0, _default(table, 0))
    # Only who does not have the turn is still asked, and the time runs out for them.
    pass_time(quick_db, table.game_id, 12)
    update = table.collect(3)[0]

    assert update["origin"] == "timer"
    assert phase_of(table.views[0]["public"]) == "main"
    # The turn has not started its clock before, so it is a whole one.
    assert [clock["seat"] for clock in update["clocks"]["seats"]] == [0]
    assert _clock(update, 0)["total_ms"] == TURN_S * 1000
    assert TURN_S - 1 < _left_s(update, 0) <= TURN_S


@pytest.mark.parametrize("by_timer", [False, True], ids=["answered", "timed out"])
def test_the_turn_gets_its_time_back_after_a_retreat(
    deal: Deal, quick_db: Database, by_timer: bool
) -> None:
    """The opponent thinks on a clock of their own. To march does not buy time, and it does
    not cost any (WS-CLOCK-3)."""
    table = deal(murallas.main())
    pass_time(quick_db, table.game_id, 20)

    table.play(0, murallas.march())
    assert phase_of(table.views[0]["public"]) == "retreat"
    told = table.watch(1, table.players[1])
    assert _clock(told, 0) is None
    assert _clock(told, 1)["total_ms"] == SHORT_S * 1000
    if by_timer:
        pass_time(quick_db, table.game_id, SHORT_S + 2)
        update = table.collect(2)[0]
        assert update["origin"] == "timer"
    else:
        pass_time(quick_db, table.game_id, 10)
        table.play(1, _default(table, 1))
        update = table.watch(0, table.players[0])

    assert phase_of(table.views[0]["public"]) == "main"
    assert _clock(update, 0)["total_ms"] == TURN_S * 1000
    assert TURN_S - 35 < _left_s(update, 0) <= TURN_S - 20


def test_the_turn_gets_its_time_back_after_a_chase(
    deal: Deal, quick_db: Database
) -> None:
    table = deal(murallas.main())
    pass_time(quick_db, table.game_id, 20)

    table.play(0, murallas.chase())
    robber = {"type": "move_robber", "hex": murallas.hex_of_two_opponents()}
    table.play(0, robber)
    assert phase_of(table.views[0]["public"]) == "steal"
    pass_time(quick_db, table.game_id, 10)
    table.play(0, _default(table, 0))

    assert phase_of(table.views[0]["public"]) == "main"
    told = table.watch(0, table.players[0])
    assert _clock(told, 0)["total_ms"] == TURN_S * 1000
    assert TURN_S - 35 < _left_s(told, 0) <= TURN_S - 20


def test_a_seven_after_a_sack_asks_for_goods_too(deal: Deal) -> None:
    """The dice wait for the cities (R-EVENT-2). Then who holds too much discards."""
    state = murallas.discard()
    state["phase"] = murallas.sack((3, 4))["phase"]
    table = deal(state)
    for seat in (1, 2, 0):
        table.play(seat, _default(table, seat))
    assert phase_of(table.views[0]["public"]) == "discard"
    assert table.views[0]["public"]["must_act"] == [0, 1]
    for seat in (1, 0):
        move = _default(table, seat)
        assert any(good in move["cards"] for good in ("tile", "ale", "steel"))
        table.play(seat, move)
    assert phase_of(table.views[0]["public"]) == "move_robber"


def test_bots_take_their_time_to_give_up_a_city(
    fast_server: LiveServer, db: Database, new_guest: Callable[..., Guest]
) -> None:
    """One after the other, with the pause of a server that is not in a hurry, so that
    people see what happens. The person is still asked meanwhile."""
    guest = new_guest()
    with open_sockets(fast_server) as sockets:
        socket = _connect(fast_server, sockets, guest.session_id)
        people = [guest.id, None, None]
        game_id = start_game(
            db, people, state=murallas.sack(), expansion=MURALLAS, turn_seconds=TURN_S
        )
        let_play(db, game_id)
        socket.send(watch_game(game_id))
        message = socket.receive("seat_snapshot")
        while message["seq"] < 2:
            message = socket.receive("seat_update")
        assert message["origin"] == "bot"
        assert message["view"]["public"]["must_act"] == [0]
        assert _clock(message, 0)["type"] == "running"
        ((seats, apart),) = db.fetch_all(
            "SELECT array_agg(seat ORDER BY seq), "
            "extract(epoch FROM max(created_at) - min(created_at))::float "
            "FROM game_moves WHERE game_id = %s",
            (game_id,),
        )
    assert sorted(seats) == [1, 2]
    assert apart > 0.5


# --- Away, back and gone ---------------------------------------------------------

WAITING = pytest.mark.parametrize(
    "position", [murallas.sack, murallas.retreat], ids=["sack", "retreat"]
)


@WAITING
def test_a_bot_answers_for_who_leaves(
    deal: Deal,
    quick_server: tuple[LiveServer, Database],
    position: Callable[[], Any],
) -> None:
    """Seat 1 owes a choice in the turn of seat 0, and leaves for good."""
    server, db = quick_server
    table = deal(position())
    before = phase_of(table.views[0]["public"])
    left = httpx.post(
        f"{server.base_url}/games/{table.game_id}/leave",
        headers={"Authorization": f"Bearer {table.users[1]}"},
        timeout=PATIENCE_S,
    )
    assert left.is_success, left.text

    update = table.players[0].receive("seat_update")
    assert update["origin"] == "bot"
    ((seat, move),) = db.fetch_all(
        "SELECT seat, move FROM game_moves WHERE game_id = %s AND seq = 1",
        (table.game_id,),
    )
    assert seat == 1
    assert murallas.kind_of(move) == {"sack": "yield_city"}.get(before, before)
    public = update["view"]["public"]
    # The others still choose for themselves.
    assert public["must_act"] == ([0, 2] if before == "sack" else [0])
    assert phase_of(public) == ("sack" if before == "sack" else "main")


@WAITING
def test_who_comes_back_can_still_choose(
    deal: Deal, quick_db: Database, position: Callable[[], Any]
) -> None:
    table = deal(position())
    before = table.views[1]
    pass_time(quick_db, table.game_id, 10)

    table.players[1].socket.close()
    away = table.players[0].receive(
        "game_status", lambda m: m["players"][1]["control"]["type"] == "grace"
    )
    assert _clock(away, 1)["type"] == "paused"
    left = _left_s(away, 1)
    pass_time(quick_db, table.game_id, 40)  # Less than the grace of 60 s.

    assert table.reopen is not None
    told = table.watch(1, table.reopen(1))
    assert told["view"] == before
    assert told["seq"] == 0
    assert _clock(told, 1)["type"] == "running"
    assert abs(_left_s(told, 1) - left) < 2
    for socket in table.players:
        socket.drain()
    move = engine.legal(told["view"])["moves"][-1]
    table.play(1, move)


def test_a_restart_in_the_middle_of_a_sack_and_of_a_retreat(
    new_database: Callable[[], Database],
) -> None:
    db = new_database()
    environment = quick_environment(db.url)
    server = LiveServer(environment)
    server.start()
    tables = []
    try:
        with _tables(server, db) as deal:
            for position in (murallas.sack, murallas.retreat):
                tables.append(deal(position()))
                pass_time(db, tables[-1].game_id, 10)
            tables[0].play(2, _default(tables[0], 2))
    finally:
        server.kill()

    again = LiveServer(environment)
    again.start()
    try:
        with open_sockets(again) as sockets:
            for table, waiting in zip(tables, ([0, 1], [1]), strict=True):
                views = dict(table.views)
                seated = [_connect(again, sockets, user) for user in table.users]
                back = Table(table.game_id, seated)
                assert back.views == views
                assert back.seq == table.seq
                for socket in seated:
                    socket.drain()
                told = back.watch(waiting[0], back.players[waiting[0]])
                assert [c["seat"] for c in told["clocks"]["seats"]] == waiting
                for seat in waiting:
                    assert SHORT_S - 20 < _left_s(told, seat) <= SHORT_S - 9
                    back.play(seat, _default(back, seat))
                assert phase_of(back.views[0]["public"]) == "main"
    finally:
        again.stop()


# --- Finished games ----------------------------------------------------------------


def _worth_counting(past: PastGame) -> bool:
    """Its end has every way to have points of the expansion, and cities in ruins."""
    part = past.states[-1]["expansion"]
    marks = [mark for mark in part["landmarks"].values() if mark]
    standing = [mark for mark in marks if mark["corner"] not in part["ruins"]]
    return bool(standing and any(part["laurels"]) and part["ruins"])


@pytest.fixture(scope="module")
def past() -> PastGame:
    """A whole game of three bots with landmarks, laurels and ruins at its end."""
    for seed in range(1, 41):
        game = play_a_game(seed=seed, players=3, expansion=MURALLAS)
        if _worth_counting(game):
            return game
    raise AssertionError("no game of 40 has all of them at its end")


def _assert_counted(guest: Guest, db: Database, past: PastGame, game_id: str) -> None:
    counted = guest.client.get(f"/games/{game_id}/statistics")
    assert counted.status_code == 200, counted.text
    expected = count_from_states(past.states, past.moves)
    assert counted.json().keys() == {*expected, "game", "duration_seconds"}
    assert {key: counted.json()[key] for key in expected} == expected


def test_landmarks_laurels_and_ruins_are_counted(
    new_guest: Callable[..., Guest], db: Database, past: PastGame
) -> None:
    guest = new_guest()
    game_id = store(db, past, [guest.id, None, None])
    _assert_counted(guest, db, past, game_id)
    (match,) = guest.client.get(f"/users/{guest.id}/games").json()["items"]
    assert match["game"]["expansion"] == MURALLAS


def test_a_replay_shows_each_reader_their_own_cards_only(
    new_guest: Callable[..., Guest], db: Database, past: PastGame
) -> None:
    """Byte for byte what the seat, or somebody who left it, was told of every move."""
    one, left = new_guest(), new_guest()
    game_id = store(db, past, [one.id, None, left.id])
    db.execute(
        "UPDATE game_seats SET bot_reason = 'left', outcome = 'abandoned' "
        "WHERE game_id = %s AND seat = 2",
        (game_id,),
    )
    for reader, seat in ((one, 0), (left, None)):
        about, text = read_replay(reader.client, game_id)
        assert (about["seat"], about["last_seq"]) == (seat, len(past.moves))
        assert text == expected_steps(past, seat)


@pytest.mark.parametrize("players", [4, 5, 6])
def test_a_game_of_every_size_is_counted(
    new_guest: Callable[..., Guest], db: Database, players: int
) -> None:
    guest = new_guest()
    game = play_a_game(seed=1, players=players, expansion=MURALLAS)
    game_id = store(db, game, [guest.id, *[None] * (players - 1)])
    _assert_counted(guest, db, game, game_id)
