"""The expansion Mareas on the server (contracts/mareas.md): nobody hears what the fog
hides, and its games end, are counted and can be seen again. The rules themselves are
tested in ``engine/``."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

import pytest

from tests.e2e import engine
from tests.e2e.helpers import create_room
from tests.e2e.past_games import count_from_states, play_a_game, store
from tests.e2e.sockets import SocketClient, open_sockets
from tests.e2e.stack import BACKEND_DIR
from tests.e2e.table import Table, pass_time, start_game

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.e2e.helpers import Guest
    from tests.e2e.stack import Database, LiveServer

SCENARIOS = (
    "dos_orillas",
    "collar",
    "bruma",
    "faros",
    "fortin",
    "ferias",
    "archipielago",
)


def mareas(scenario: str) -> dict[str, str]:
    return {"type": "mareas", "scenario": scenario}


@pytest.mark.parametrize("players", [3, 6])
def test_every_scenario_starts_with_every_table(
    new_guest: Callable[..., Guest], db: Database, players: int
) -> None:
    for scenario in SCENARIOS:
        host = new_guest()
        room = create_room(
            host.client, expansion=mareas(scenario), bots="easy", players=players
        )
        path = f"/rooms/{room['room_id']}"
        for seat in range(1, players):
            host.client.put(f"{path}/seats/{seat}/bot", json={})
        started = host.client.post(f"{path}/start")
        assert started.status_code == 200, started.text
        ((state,),) = db.fetch_all(
            "SELECT state FROM games WHERE id = %s", (room["room_id"],)
        )
        assert state["expansion"]["scene"]["type"] == scenario
        assert len(state["board"]["hexes"]) == (44 if players < 5 else 58)


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_a_whole_game_is_counted_and_seen_again(
    new_guest: Callable[..., Guest], db: Database, scenario: str
) -> None:
    guest = new_guest()
    past = play_a_game(seed=len(scenario), expansion=mareas(scenario))
    game_id = store(db, past, [guest.id, None, None, None])

    counted = guest.client.get(f"/games/{game_id}/statistics")
    assert counted.status_code == 200, counted.text
    expected = count_from_states(past.states, past.moves)
    assert {key: counted.json()[key] for key in expected} == expected

    # What each seat saw, and not a word about what the fog hid at that time.
    for first in range(0, len(past.moves) + 1, 100):
        response = guest.client.get(
            f"/games/{game_id}/replay", params={"from_seq": first, "limit": 100}
        )
        assert response.status_code == 200, response.text
        assert '"hidden":' not in response.text
        for step in response.json()["steps"]:
            state = past.states[step["seq"]]
            assert step["view"] == engine.view(state, 0)
            _shows_no_fog(step["view"]["public"], state)


def _shows_no_fog(public: Any, state: Any) -> None:
    for hidden in state["expansion"]["hidden"]:
        assert public["board"]["hexes"][hidden["hex"]] == {"type": "fog"}
    if state["expansion"]["hidden"]:
        assert "fog" in json.dumps(public)


def test_the_turn_gets_its_time_back_after_the_corsair(
    fast_server: LiveServer, db: Database, new_guest: Callable[..., Guest]
) -> None:
    """WS-CLOCK-3, also when the corsair leaves a choice between ships."""
    examples = BACKEND_DIR.parent / "contracts/examples/engine/State"
    state = json.loads((examples / "mareas_capture_ship.json").read_text())
    turn = {**state["phase"]["turn"], "development_played": False}
    seat = turn["active"]
    # The same table before the knight, with the corsair somewhere else.
    there = state["expansion"]["corsair"]
    hexes = state["board"]["hexes"]
    sea = [hex_ for hex_, content in enumerate(hexes) if content["type"] == "sea"]
    state["expansion"]["corsair"] = next(hex_ for hex_ in sea if hex_ != there)
    trade = {"offer": None, "proposals": []}
    state["phase"] = {"type": "main", "turn": turn, "dice": [1, 6], "trade": trade}
    state["deck"].remove("knight")
    state["players"][seat]["development"]["knight"] += 1

    guests = [new_guest() for _ in state["players"]]
    choice = mareas(state["expansion"]["scene"]["type"])
    with open_sockets(fast_server) as sockets:
        for guest in guests:
            sockets.append(SocketClient(fast_server.base_url))
            sockets[-1].hello(guest.session_id)
        game_id = start_game(
            db,
            [guest.id for guest in guests],
            state=state,
            expansion=choice,
            turn_seconds=60,
        )
        table = Table(game_id, sockets)
        table.watch(seat, sockets[seat])
        pass_time(db, game_id, 20)
        table.play(seat, {"type": "play_knight"})
        corsair = {"type": "move_corsair", "hex": there}
        table.play(seat, _own(corsair))
        assert table.phase["phase"]["phase"]["type"] == "capture_ship"
        pass_time(db, game_id, 10)
        table.play(seat, engine.legal(table.views[seat])["default"])
        assert table.phase["type"] == "main"
        clocks = table.watch(seat, sockets[seat])["clocks"]
    ((mine),) = [one for one in clocks["seats"] if one["seat"] == seat]
    assert mine["total_ms"] == 60_000
    assert 25_000 < mine["deadline"] - clocks["server_time"] <= 40_000


def _own(move: dict[str, Any]) -> dict[str, Any]:
    return {"type": "expansion", "move": {"type": "mareas", "move": move}}
