"""The expansion Voyages on the server: whole games, their history, clocks and secrets."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

import pytest

from tests.e2e import engine, transcript
from tests.e2e.audit import Replay, audit
from tests.e2e.helpers import create_room, public_profile
from tests.e2e.past_games import count_from_states, play_a_game, store
from tests.e2e.sockets import SocketClient, open_sockets
from tests.e2e.table import Table, pass_time, start_game

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.e2e.helpers import Guest
    from tests.e2e.stack import Database, LiveServer

SCENARIOS = (
    "first_light",
    "watchfires",
    "moon_gardens",
    "four_hearths",
    "whole_horizon",
)


def voyages(scenario: str) -> dict[str, str]:
    return {"type": "voyages", "scenario": scenario}


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_the_history_of_a_game_counts_missions_and_silver(
    new_guest: Callable[..., Guest], db: Database, scenario: str
) -> None:
    guest = new_guest()
    players = 3 + SCENARIOS.index(scenario) % 4
    past = play_a_game(seed=5, players=players, expansion=voyages(scenario))
    game_id = store(db, past, [guest.id, *[None] * (players - 1)])

    counted = guest.client.get(f"/games/{game_id}/statistics")
    assert counted.status_code == 200, counted.text
    expected = count_from_states(past.states, past.moves)
    assert counted.json().keys() == {*expected, "game", "duration_seconds"}
    assert {key: counted.json()[key] for key in expected} == expected
    assert '"hidden"' not in counted.text

    # Every step as this seat saw it, so nothing about a hex before it was charted.
    for first in range(0, len(past.states), 100):
        replay = guest.client.get(
            f"/games/{game_id}/replay", params={"from_seq": first, "limit": 100}
        )
        assert replay.status_code == 200, replay.text
        for step in replay.json()["steps"]:
            seq = step["seq"]
            assert step["view"] == engine.view(past.states[seq], 0), seq
            assert step["events"] == past.events(seq, 0), seq
    assert seq == len(past.moves)


def test_a_room_starts_every_scenario_with_bots(
    new_guest: Callable[..., Guest], db: Database
) -> None:
    host = new_guest()
    for scenario in SCENARIOS:
        choice = voyages(scenario)
        room = create_room(host.client, expansion=choice, players=5, bots="hard")
        for seat in range(1, 5):
            host.client.put(f"/rooms/{room['room_id']}/seats/{seat}/bot", json={})
        started = host.client.post(f"/rooms/{room['room_id']}/start")
        assert started.status_code == 200, started.text
        ((stored, state),) = db.fetch_all(
            "SELECT expansion, state FROM games WHERE id = %s", (room["room_id"],)
        )
        assert stored == choice
        assert state["expansion"]["game"]["scenario"] == scenario
        assert len(state["board"]["hexes"]) == 65
        left = host.client.post(f"/games/{room['room_id']}/leave")
        assert left.is_success, left.text


def _sit_down(
    server: LiveServer, guests: list[Guest], sockets: list[SocketClient]
) -> list[Any]:
    people = [public_profile(guest.client, guest.session_id) for guest in guests]
    for guest, person in zip(guests, people, strict=True):
        since = time.time()
        sockets.append(SocketClient(server.base_url))
        sockets[-1].hello(guest.session_id)
        sockets[-1].script.append(transcript.welcome(person, None, since))
    return people


def test_nobody_receives_what_lies_on_an_uncharted_hex(
    fast_server: LiveServer, db: Database, new_guest: Callable[..., Guest]
) -> None:
    """A whole game over sockets, with a spectator. Every message is searched."""
    guests = [new_guest() for _ in range(4)]
    with open_sockets(fast_server) as sockets:
        people = _sit_down(fast_server, guests, sockets)
        ids = [guest.id for guest in guests]
        choice = voyages("whole_horizon")
        game_id = start_game(db, ids[:3], spectators=ids[3:], expansion=choice)
        table = Table(game_id, sockets[:3], sockets[3], seed=4)
        table.play_to_the_end()
        table.catch_up()
        for socket in sockets:
            socket.stop_reading()
            socket.ping()
        replay = Replay(db, game_id, people[:3])
        at_stake = audit(replay, table.sockets, [guest.session_id for guest in guests])
    for secret in ("uncharted", "charted", "hands", "thefts"):
        assert at_stake[secret], (secret, at_stake)


def _phase(state: Any) -> str:
    phase = state["phase"]
    if phase["type"] == "expansion":
        return str(phase["phase"]["phase"]["type"])
    return str(phase["type"])


def _step(phase: str, kind: str, then: str) -> tuple[Any, Any]:
    """Where seat 0 acts in this phase, and a move of this kind that leads to ``then``."""
    past = play_a_game(seed=11, players=4, expansion=voyages("whole_horizon"))
    for state in past.states:
        if _phase(state) != phase or state["phase"]["turn"]["active"] != 0:
            continue
        for move in engine.legal(engine.view(state, 0))["moves"]:
            if move["type"] != "expansion" or move["move"]["move"]["type"] != kind:
                continue
            if _phase(engine.apply(state, 0, move, bytes(256))["state"]) == then:
                return state, move
    raise AssertionError(f"no {kind} from {phase} to {then}")


def _clock(message: Any) -> Any:
    ((mine),) = [one for one in message["clocks"]["seats"] if one["seat"] == 0]
    return mine


@pytest.mark.parametrize(
    ("phase", "kind", "then", "seconds"),
    [("voyage", "sail", "voyage", 60), ("move_raider", "move_raider", "raid", 30)],
)
def test_a_time_out_ends_the_voyage_or_moves_the_raider(
    fast_server: LiveServer,
    db: Database,
    new_guest: Callable[..., Guest],
    phase: str,
    kind: str,
    then: str,
    seconds: int,
) -> None:
    """The voyage has the time of a turn, because there are ships to move."""
    guests = [new_guest() for _ in range(4)]
    with open_sockets(fast_server) as sockets:
        _sit_down(fast_server, guests, sockets)
        state, _ = _step(phase, kind, then)
        game_id = start_game(
            db,
            [guest.id for guest in guests],
            state=state,
            expansion=voyages("whole_horizon"),
            turn_seconds=60,
        )
        table = Table(game_id, sockets)
        assert _clock(table.watch(0, sockets[0]))["total_ms"] == seconds * 1000
        default = engine.legal(table.views[0])["default"]
        pass_time(db, game_id, seconds + 1)
        assert table.collect(1)[0]["origin"] == "timer"
    ((move,),) = db.fetch_all(
        "SELECT move FROM game_moves WHERE game_id = %s AND seq = 1", (game_id,)
    )
    assert move == default


@pytest.mark.parametrize(
    ("phase", "kind", "then", "left_s", "total_s"),
    [
        # To sail does not buy time.
        ("voyage", "sail", "voyage", 40, 60),
        # Whom to rob is a decision of its own.
        ("move_raider", "move_raider", "raid", 30, 30),
    ],
)
def test_a_move_keeps_the_clock_of_its_phase_and_no_other(
    fast_server: LiveServer,
    db: Database,
    new_guest: Callable[..., Guest],
    phase: str,
    kind: str,
    then: str,
    left_s: int,
    total_s: int,
) -> None:
    guests = [new_guest() for _ in range(4)]
    with open_sockets(fast_server) as sockets:
        _sit_down(fast_server, guests, sockets)
        state, move = _step(phase, kind, then)
        game_id = start_game(
            db,
            [guest.id for guest in guests],
            state=state,
            expansion=voyages("whole_horizon"),
            turn_seconds=60,
        )
        table = Table(game_id, sockets)
        pass_time(db, game_id, 20)
        table.play(0, move)
        told = table.watch(0, sockets[0])
        clock = _clock(told)
        assert clock["total_ms"] == total_s * 1000
        left = (clock["deadline"] - told["clocks"]["server_time"]) / 1000
        assert left_s - 8 < left <= left_s
