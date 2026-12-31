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

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.e2e.helpers import Guest
    from tests.e2e.stack import Database

SCENARIOS = (
    "dos_orillas",
    "collar",
    "bruma",
    "faros",
    "guarida",
    "ferias",
    "archipielago",
)


def mareas(scenario: str) -> dict[str, str]:
    return {"type": "mareas", "scenario": scenario}


@pytest.mark.parametrize("players", [3, 6])
def test_every_scenario_starts_with_every_table(
    new_guest: Callable[..., Guest], db: Database, players: int
) -> None:
    host = new_guest()
    for scenario in SCENARIOS:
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
        host.client.post(f"{path}/leave")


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
        assert "hidden" not in response.text
        for step in response.json()["steps"]:
            state = past.states[step["seq"]]
            assert step["view"] == engine.view(state, 0)
            _shows_no_fog(step["view"]["public"], state)


def _shows_no_fog(public: Any, state: Any) -> None:
    for hidden in state["expansion"]["hidden"]:
        assert public["board"]["hexes"][hidden["hex"]] == {"type": "fog"}
    if state["expansion"]["hidden"]:
        assert "fog" in json.dumps(public)
