"""Murallas y Estandartes on the server (contracts/murallas.md): its rooms, its clocks, people
who leave or come back in the middle of a campaign, and its finished games. Whole games over
sockets are in ``test_murallas_games.py``."""

from __future__ import annotations

import json
from collections import Counter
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
from tests.e2e.murallas import MURALLAS
from tests.e2e.past_games import count_from_states, play_a_game, store
from tests.e2e.player import cards
from tests.e2e.sockets import SocketClient, open_sockets
from tests.e2e.stack import PATIENCE_S, LiveServer, quick_environment
from tests.e2e.table import Table, pass_time, start_game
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
    assert len(state["players"]) == len(state["expansion"]["laurels"]) == players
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


# --- Clocks --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("phase", "position", "seconds"),
    [
        ("first_player", murallas.new_game, SHORT_S),
        ("setup_settlement", lambda: murallas.setup("setup_settlement"), TURN_S),
        ("setup_road", lambda: murallas.setup("setup_road"), SHORT_S),
        ("roll", murallas.roll, SHORT_S),
        ("main", murallas.main, TURN_S),
        ("discard", murallas.discard, SHORT_S),
        ("move_robber", murallas.move_robber, SHORT_S),
        ("steal", murallas.steal, SHORT_S),
        ("road_building", murallas.road_building, SHORT_S),
    ],
    ids=lambda value: value if isinstance(value, str) else "",
)
def test_the_time_runs_out_in_every_phase(
    deal: Deal,
    quick_server: tuple[LiveServer, Database],
    phase: str,
    position: Callable[[], Any],
    seconds: int,
) -> None:
    """From the turn on with a banner on the desert (O-MTIME-1)."""
    server, db = quick_server
    mark = server.log.mark()
    state = position()
    table = deal(state)
    assert table.phase["type"] == phase
    must_act = table.views[0]["public"]["must_act"]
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
    if phase == "move_robber":
        ways = murallas.hexes_for_the_robber(state)
        assert murallas.DESERT not in ways
        free = [hex_ for hex_ in ways if not murallas.has_building(state, 0, hex_)]
        assert defaults[0]["hex"] == free[0]
        assert table.views[1]["public"]["robber"] == free[0]
    if phase == "discard":
        for seat, move in defaults.items():
            hand = state["players"][seat]["resources"]
            assert move["cards"] == _largest_first(hand)
    assert not [e for e in server.log.events(mark) if e["level"] == "ERROR"]


def _largest_first(hand: dict[str, int]) -> dict[str, int]:
    """Half of the hand, one card at a time from what there is most of. The order of the
    keys is that of ties."""
    left, gone = dict(hand), Counter[str]()
    for _ in range(sum(hand.values()) // 2):
        most = max(left, key=lambda kind: left[kind])
        left[most] -= 1
        gone[most] += 1
    return cards(**gone)


def test_what_a_player_does_in_their_turn_buys_no_time(
    deal: Deal, quick_db: Database
) -> None:
    """A workshop, a banner, a march and an edict (WS-CLOCK-3)."""
    table = deal(murallas.with_edict("alarm_bell"))
    pass_time(quick_db, table.game_id, 20)
    told = table.watch(0, table.players[0])
    assert TURN_S - 35 < _left_s(told, 0) <= TURN_S - 20
    deadline = _clock(told, 0)["deadline"]

    for kind in ("make", "recruit", "march", "alarm_bell", "march"):
        table.play(0, murallas.pick(table.views[0], kind))
        for seat in (0, 1):
            told = table.watch(seat, table.players[seat])
            (clock,) = told["clocks"]["seats"]
            assert (clock["seat"], clock["total_ms"]) == (0, TURN_S * 1000)
            assert clock["deadline"] == deadline, kind


def test_the_turn_gets_its_time_back_after_the_robber(
    deal: Deal, quick_db: Database
) -> None:
    table = deal(murallas.main())
    pass_time(quick_db, table.game_id, 20)
    table.play(0, {"type": "play_knight"})
    banners = table.views[0]["public"]["expansion"]["banners"]
    for banner in banners:
        there = {"type": "move_robber", "hex": banner["hex"]}
        assert table.refuse(0, there)["error"]["rule"] == "R-BAN-4"
    pass_time(quick_db, table.game_id, 10)
    while table.phase["type"] != "main":
        table.play(0, _default(table, 0))

    told = table.watch(0, table.players[0])
    assert _clock(told, 0)["total_ms"] == TURN_S * 1000
    assert TURN_S - 35 < _left_s(told, 0) <= TURN_S - 20


@pytest.mark.parametrize("holds", [True, False], ids=["holds", "falls"])
def test_an_attack_belongs_to_the_move_that_starts_the_round(
    deal: Deal, quick_db: Database, holds: bool
) -> None:
    """Also when the time ran out. The next player then has a whole clock, and everybody
    was told the same."""
    table = deal(murallas.before_the_attack(holds=holds))
    raid = table.views[0]["public"]["expansion"]["raid"]
    pass_time(quick_db, table.game_id, TURN_S + 2)

    updates = table.collect(1)
    events = [murallas.events_of(update) for update in updates.values()]
    assert events == [events[0]] * 3
    attack = next(one for one in events[0] if one["type"] == "raid_attacked")
    assert attack["held"] == holds
    assert (attack["strength"], attack["defence"]) == (
        raid["strength"],
        raid["defence"],
    )
    after = table.views[0]["public"]["expansion"]
    assert after["raid"]["campaign"] == raid["campaign"] + 1
    assert (raid["target"] in after["ruins"]) == (not holds)
    for update in updates.values():
        assert update["origin"] == "timer"
        assert [clock["seat"] for clock in update["clocks"]["seats"]] == [0]
        assert _clock(update, 0)["total_ms"] == SHORT_S * 1000
        assert SHORT_S - 5 < _left_s(update, 0) <= SHORT_S


def test_who_leads_wins_once_the_raid_has_gone_home(deal: Deal) -> None:
    """With fewer points than a game needs before that (R-MWIN-3)."""
    table = deal(murallas.last_turn())
    first = engine.view(murallas.new_game(), None)["public"]
    table.play(2, {"type": "end_turn"})
    for socket in table.players:
        assert socket.receive("game_over")["outcome"]["ending"] == "won"
    assert table.phase["winner"] == 0
    results = {one["seat"]: one["points"] for one in table.phase["results"]}
    assert results[0] < first["expansion"]["points_to_win"]


# --- Away, back and gone ---------------------------------------------------------


def test_a_bot_goes_on_for_who_leaves(
    deal: Deal, quick_server: tuple[LiveServer, Database]
) -> None:
    """Seat 0 leaves for good in its turn. The bot finishes it, and the others play on."""
    server, db = quick_server
    table = deal(murallas.main())
    table.play(0, murallas.pick(table.views[0], "make"))
    left = httpx.post(
        f"{server.base_url}/games/{table.game_id}/leave",
        headers={"Authorization": f"Bearer {table.users[0]}"},
        timeout=PATIENCE_S,
    )
    assert left.is_success, left.text

    update = table.players[1].receive(
        "seat_update", lambda m: m["view"]["public"]["must_act"] == [1]
    )
    moves = db.fetch_all(
        "SELECT seat, origin::text FROM game_moves WHERE game_id = %s AND seq > 1 "
        "AND seq <= %s",
        (table.game_id, update["seq"]),
    )
    assert set(moves) == {(0, "bot")}
    assert _clock(update, 1)["type"] == "running"


def test_who_comes_back_finds_their_turn_as_it_was(
    deal: Deal, quick_db: Database
) -> None:
    table = deal(murallas.with_edict("masons"))
    for kind in ("make", "masons"):
        table.play(0, murallas.pick(table.views[0], kind))
    before = table.views[0]
    pass_time(quick_db, table.game_id, 10)

    table.players[0].socket.close()
    away = table.players[1].receive(
        "game_status", lambda m: m["players"][0]["control"]["type"] == "grace"
    )
    assert _clock(away, 0)["type"] == "paused"
    left = _left_s(away, 0)
    pass_time(quick_db, table.game_id, 40)  # Less than the grace of 60 s.

    assert table.reopen is not None
    told = table.watch(0, table.reopen(0))
    assert told["view"] == before
    assert told["view"]["public"]["expansion"]["turn"]["masons"]
    assert _clock(told, 0)["type"] == "running"
    assert abs(_left_s(told, 0) - left) < 2
    for socket in table.players:
        socket.drain()
    table.play(0, murallas.pick(told["view"], "open_quarter"))


def test_a_restart_in_the_middle_of_a_campaign(
    new_database: Callable[[], Database],
) -> None:
    db = new_database()
    environment = quick_environment(db.url)
    server = LiveServer(environment)
    server.start()
    try:
        with _tables(server, db) as deal:
            state = murallas.before_the_attack()
            state["expansion"]["raid"]["ambushed"] = True
            table = deal(state)
            pass_time(db, table.game_id, 20)
    finally:
        server.kill()

    again = LiveServer(environment)
    again.start()
    try:
        with open_sockets(again) as sockets:
            seated = [_connect(again, sockets, user) for user in table.users]
            back = Table(table.game_id, seated)
            assert back.views == table.views
            for socket in seated:
                socket.drain()
            told = back.watch(2, back.players[2])
            assert [clock["seat"] for clock in told["clocks"]["seats"]] == [2]
            assert TURN_S - 35 < _left_s(told, 2) <= TURN_S - 19
            raid = told["view"]["public"]["expansion"]["raid"]
            back.players[2].send(back.message({"type": "end_turn"}))
            events = murallas.events_of(back.collect(1)[0])
            attack = next(one for one in events if one["type"] == "raid_attacked")
            assert attack["corner"] == raid["target"]
            assert attack["strength"] == raid["strength"]
    finally:
        again.stop()


# --- Finished games ----------------------------------------------------------------


def _worth_counting(past: PastGame) -> set[str]:
    """What this game has for the statistics to count."""
    last = past.states[-1]
    seats = range(len(last["players"]))
    counts = [murallas.counts(last, seat) for seat in seats]
    found = {what for own in counts for what, count in own.items() if count}
    found |= {murallas.kind_of(move) for _, move, _ in past.moves}
    first, end = (
        engine.view(state, None)["public"] for state in (past.states[0], last)
    )
    needed = [public["expansion"]["points_to_win"] for public in (first, end)]
    winner = end["phase"]["results"][end["phase"]["winner"]]
    if needed[0] > winner["points"] >= needed[1]:
        found.add("won by who led")  # R-MWIN-3
    return found


WANTED = {
    *("laurels", "landmarks", "thriving", "ruins", "won by who led"),
    *("make", "toll", "town_feast", "caravan", "good_seam", "trade_supply"),
}


@pytest.fixture(scope="module")
def past_games() -> list[PastGame]:
    """Whole games of bots, with 3 to 6 players, that together have all of it."""
    games: list[PastGame] = []
    missing = set(WANTED)
    for seed in range(1, 121):
        players = TABLES[seed % 4]
        game = play_a_game(seed=seed, players=players, expansion=MURALLAS)
        if (new := _worth_counting(game) & missing) or seed <= len(TABLES):
            games.append(game)
            missing -= new
        if not missing and seed >= len(TABLES):
            return games
    raise AssertionError(f"no game of 120 has {missing}")


def test_the_statistics_count_goods_tolls_and_what_a_city_won(
    new_guest: Callable[..., Guest], db: Database, past_games: list[PastGame]
) -> None:
    guest = new_guest()
    assert {len(past.states[0]["players"]) for past in past_games} == {*TABLES}
    for past in past_games:
        others = len(past.states[0]["players"]) - 1
        game_id = store(db, past, [guest.id, *[None] * others])
        counted = guest.client.get(f"/games/{game_id}/statistics")
        assert counted.status_code == 200, counted.text
        expected = count_from_states(past.states, past.moves)
        assert counted.json().keys() == {*expected, "game", "duration_seconds"}
        assert {key: counted.json()[key] for key in expected} == expected
    matches = guest.client.get(f"/users/{guest.id}/games").json()["items"]
    assert [match["game"]["expansion"] for match in matches] == (
        [MURALLAS] * len(past_games)
    )


def test_a_replay_shows_each_reader_their_own_cards_only(
    new_guest: Callable[..., Guest], db: Database, past_games: list[PastGame]
) -> None:
    """Byte for byte what the seat, or somebody who left it, was told of every move."""
    past = min(past_games, key=lambda game: len(game.moves))
    one, left = new_guest(), new_guest()
    others = len(past.states[0]["players"]) - 2
    game_id = store(db, past, [one.id, left.id, *[None] * others])
    db.execute(
        "UPDATE game_seats SET bot_reason = 'left', outcome = 'abandoned' "
        "WHERE game_id = %s AND seat = 1",
        (game_id,),
    )
    for reader, seat in ((one, 0), (left, None)):
        about, text = read_replay(reader.client, game_id)
        assert (about["seat"], about["last_seq"]) == (seat, len(past.moves))
        assert text == expected_steps(past, seat)
