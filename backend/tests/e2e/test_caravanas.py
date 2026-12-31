"""Caravanas y Fronteras on the server (contracts/caravanas.md): its rooms, and whole games
of every scenario, from the start to the numbers of the finished game."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

import psycopg
import pytest

from tests.e2e import engine
from tests.e2e.helpers import ROOM_SETTINGS, assert_error, create_game, create_room
from tests.e2e.past_games import count_from_states, play_a_game, store
from tests.e2e.sockets import SocketClient, open_sockets
from tests.e2e.stack import BACKEND_DIR
from tests.e2e.table import Table, pass_time, start_game, wait_for_spectators

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.e2e.helpers import Guest
    from tests.e2e.stack import Database, LiveServer

SCENARIOS = {
    "open_road": 4,
    "duel": 2,
    "fair": 3,
    "river_mills": 4,
    "lanterns": 3,
    "coast_fires": 4,
    "workshops": 5,
}


def choice(scenario: str, *variants: str) -> dict[str, Any]:
    names = ("chronicles", "truce", "harbour_guild")
    return {
        "type": "caravanas",
        "scenario": scenario,
        "variants": {name: name in variants for name in names},
    }


def test_a_duel_is_a_room_for_two(
    new_guest: Callable[..., Guest], db: Database
) -> None:
    host = new_guest()
    duel = choice("duel")
    room = create_room(host.client, expansion=duel, players=2, bots="easy")
    assert room["settings"]["players"] == 2
    assert len(room["seats"]) == 2

    host.client.put(f"/rooms/{room['room_id']}/seats/1/bot", json={})
    response = host.client.post(f"/rooms/{room['room_id']}/start")
    assert response.status_code == 200, response.text
    ((players, state),) = db.fetch_all(
        "SELECT players, state FROM games WHERE id = %s", (room["room_id"],)
    )
    assert players == 2 == len(state["players"])
    assert state["expansion"]["table"]["type"] == "duel"


@pytest.mark.parametrize(
    ("expansion", "players"),
    [
        (None, 2),  # R-COMP-1
        (choice("duel"), 3),  # CF-CFG-1
        (choice("fair"), 2),
        (choice("open_road"), 4),  # CF-CFG-2
        (choice("duel"), 1),
    ],
)
def test_a_room_takes_only_what_can_be_played(
    new_guest: Callable[..., Guest], expansion: Any, players: int
) -> None:
    wrong = {**ROOM_SETTINGS, "expansion": expansion, "players": players}
    assert_error(new_guest().client.post("/rooms", json=wrong), 422, "validation_error")


def test_a_room_that_shrinks_to_a_duel_keeps_its_people(
    new_guest: Callable[..., Guest],
) -> None:
    host = new_guest()
    room = create_room(host.client, bots="easy")
    path = f"/rooms/{room['room_id']}"
    host.client.put(f"{path}/seats/3/bot", json={})
    settings = {**room["settings"], "expansion": choice("duel"), "players": 2}
    changed = host.client.put(f"{path}/settings", json=settings)
    assert changed.status_code == 200, changed.text
    taken = [seat["occupant"]["type"] for seat in changed.json()["seats"]]
    assert len(taken) == 2
    assert "person" in taken


def test_the_base_game_is_never_for_two(db: Database) -> None:
    with pytest.raises(psycopg.errors.CheckViolation):
        create_game(db, players=2)


@pytest.mark.parametrize(("scenario", "players"), SCENARIOS.items())
def test_a_finished_game_of_each_scenario_can_be_seen_again(
    new_guest: Callable[..., Guest], db: Database, scenario: str, players: int
) -> None:
    variants = ("truce", "harbour_guild") if scenario == "open_road" else ()
    expansion = choice(scenario, *variants)
    past = play_a_game(seed=8, players=players, expansion=expansion)
    guest = new_guest()
    game_id = store(db, past, [guest.id, *[None] * (players - 1)])

    counted = guest.client.get(f"/games/{game_id}/statistics")
    assert counted.status_code == 200, counted.text
    expected = count_from_states(past.states, past.moves)
    assert {key: counted.json()[key] for key in expected} == expected

    last = len(past.moves)
    replay = guest.client.get(
        f"/games/{game_id}/replay", params={"from_seq": last, "limit": 1}
    )
    assert replay.status_code == 200, replay.text
    assert replay.json()["steps"][0]["view"] == engine.view(past.states[-1], 0)


def test_a_favour_does_not_buy_time(
    fast_server: LiveServer, db: Database, new_guest: Callable[..., Guest]
) -> None:
    """CF-DUEL-5, WS-CLOCK-3: the turn goes on with what it had left."""
    examples = BACKEND_DIR.parent / "contracts/examples/engine/State"
    state = json.loads((examples / "caravanas_duel_main.json").read_text())
    state["expansion"]["table"]["favours"] = [1, 0]
    guests = [new_guest() for _ in range(2)]
    with open_sockets(fast_server) as sockets:
        for guest in guests:
            socket = SocketClient(fast_server.base_url)
            sockets.append(socket)
            socket.hello(guest.session_id)
        game_id = start_game(
            db,
            [guest.id for guest in guests],
            state=state,
            expansion=choice("duel", "chronicles"),
            turn_seconds=60,
        )
        table = Table(game_id, sockets)
        pass_time(db, game_id, 20)
        call = {"type": "caravanas", "move": {"type": "call_settlers"}}
        table.play(0, {"type": "expansion", "move": call})
        assert _clock(table)["total_ms"] == 30_000
        table.play(0, engine.legal(table.views[0])["default"])
        assert table.phase["type"] == "main"
        clock = _clock(table)
        assert clock["total_ms"] == 60_000
        assert clock["left_s"] <= 40


def _clock(table: Table) -> dict[str, float]:
    """The clock of seat 0 now."""
    told = table.watch(0, table.players[0])["clocks"]
    (clock,) = [one for one in told["seats"] if one["seat"] == 0]
    return {**clock, "left_s": (clock["deadline"] - told["server_time"]) / 1000}


def test_nobody_hears_that_the_clock_made_a_bid(
    fast_server: LiveServer, db: Database, new_guest: Callable[..., Guest]
) -> None:
    """CF-LAN-2, WS-HIDE-6: a bid by the clock has no cards, and who still bids would
    know it. Its own seat hears of the clock."""
    examples = BACKEND_DIR.parent / "contracts/examples/engine/State"
    state = json.loads((examples / "caravanas_lanterns_bid.json").read_text())
    bids = state["phase"]["phase"]["phase"]["bids"]
    seats = len(state["players"])
    first, second = [bid["seat"] for bid in bids if bid["cards"] is None][:2]
    guests = [new_guest() for _ in range(seats)]
    with open_sockets(fast_server) as sockets:
        for guest in guests:
            socket = SocketClient(fast_server.base_url)
            sockets.append(socket)
            socket.hello(guest.session_id)
        game_id = start_game(
            db,
            [guest.id for guest in guests],
            state=state,
            expansion=choice("lanterns", "chronicles"),
            turn_seconds=60,
        )
        table = Table(game_id, sockets)
        _run_out(db, game_id, first)
        told = table.collect(1)
        assert told[first]["origin"] == "timer"
        others = {seat: one for seat, one in told.items() if seat != first}
        assert {one["origin"] for one in others.values()} == {"player"}
        # Nor does a page that comes back.
        snapshot = table.watch(second, table.players[second])
        assert snapshot["recent"][-1]["origin"] == "player"
        assert table.watch(first, table.players[first])["recent"][-1]["origin"] == (
            "timer"
        )


def _run_out(db: Database, game_id: str, seat: int) -> None:
    """Only the clock of this seat, as when the others were away for a while."""
    db.execute(
        "UPDATE game_seats SET clock_deadline = clock_deadline - interval '60 s' "
        "WHERE game_id = %s AND seat = %s",
        (game_id, seat),
    )
    db.execute(
        "UPDATE games SET deadline = deadline - interval '60 s' WHERE id = %s",
        (game_id,),
    )


def test_a_spectator_does_not_hear_it_either(
    fast_server: LiveServer, db: Database, new_guest: Callable[..., Guest]
) -> None:
    guests = [new_guest() for _ in range(4)]
    with open_sockets(fast_server) as sockets:
        for guest in guests:
            socket = SocketClient(fast_server.base_url)
            sockets.append(socket)
            socket.hello(guest.session_id)
        *seated, watcher = sockets
        game_id = start_game(
            db,
            [guest.id for guest in guests[:3]],
            expansion=choice("lanterns"),
            spectators=[guests[3].id],
            turn_seconds=60,
        )
        table = Table(game_id, seated)
        while table.phase["type"] != "expansion":
            seat = table.views[0]["public"]["must_act"][0]
            table.play(seat, engine.legal(table.views[seat])["default"])
        wait_for_spectators()
        table.watch_late(watcher)
        _run_out(db, game_id, 0)
        assert table.collect(table.seq + 1)[0]["origin"] == "timer"
        watcher.stop_reading()
        update = watcher.receive("spectator_update")
        assert (update["seq"], update["origin"]) == (table.seq, "player")
        assert table.watch_late(watcher)["recent"][-1]["origin"] == "player"
