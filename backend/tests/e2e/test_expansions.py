"""Expansions, from the room to the replay (rules.md section 18). What belongs to one of
them alone is in its own file, such as ``test_mareas.py``."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

import httpx
import psycopg
import pytest

from tests.e2e import engine
from tests.e2e.helpers import (
    ROOM_SETTINGS,
    assert_error,
    create_game,
    create_guest,
    create_room,
)
from tests.e2e.past_games import count_from_states, play_a_game, store
from tests.e2e.stack import BACKEND_DIR, LiveServer, server_environment

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.e2e.helpers import Guest
    from tests.e2e.stack import Database

MAREAS = {"type": "mareas", "scenario": "dos_orillas"}
MURALLAS = {"type": "murallas"}
CARAVANAS = {
    "type": "caravanas",
    "scenario": "fair",
    "variants": {"chronicles": False, "truce": False, "harbour_guild": False},
}
VOYAGES = {"type": "voyages", "scenario": "first_light"}
EVERY = pytest.mark.parametrize("choice", [MAREAS, MURALLAS], ids=lambda c: c["type"])


def _expansion_types() -> set[str]:
    """Every expansion of the contract, so that a new one is not forgotten here."""
    path = BACKEND_DIR.parent / "contracts" / "engine.schema.json"
    kinds = json.loads(path.read_text())["$defs"]
    names = [one["$ref"].rsplit("/", 1)[1] for one in kinds["ExpansionChoice"]["oneOf"]]
    return {kinds[name]["properties"]["type"]["const"] for name in names}


@EVERY
def test_a_room_keeps_its_expansion(
    new_guest: Callable[..., Guest], choice: Any
) -> None:
    host = new_guest()
    room = create_room(host.client, expansion=choice, bots="easy")
    assert room["settings"]["expansion"] == choice

    base = {**room["settings"], "expansion": None}
    path = f"/rooms/{room['room_id']}/settings"
    changed = host.client.put(path, json=base).json()
    assert changed["settings"]["expansion"] is None

    # A page from before there were expansions sends no such key.
    del base["expansion"]
    assert host.client.put(path, json=base).json()["settings"]["expansion"] is None


@pytest.mark.parametrize(
    "wrong",
    [
        {"type": "atlantis"},
        {"type": "mareas"},
        {**MAREAS, "scenario": "atlantis"},
        {**MAREAS, "second": MAREAS},
        {**MURALLAS, "scenario": "dos_orillas"},
        [MAREAS, MAREAS],
    ],
)
def test_nobody_can_ask_for_what_does_not_exist(
    new_guest: Callable[..., Guest], wrong: Any
) -> None:
    response = new_guest().client.post(
        "/rooms", json={**ROOM_SETTINGS, "expansion": wrong}
    )
    body = assert_error(response, 422, "validation_error")
    assert body["detail"][0]["loc"][:2] == ["body", "expansion"]


def test_an_expansion_has_a_board_of_its_own(new_guest: Callable[..., Guest]) -> None:
    wrong = {**ROOM_SETTINGS, "board": "fixed", "expansion": MAREAS}
    response = new_guest().client.post("/rooms", json=wrong)
    assert_error(response, 422, "validation_error")


def test_a_server_offers_what_is_complete(db: Database) -> None:
    """All of them are. While a new one is not, this is the place to see it refused with
    409 ``expansion_not_available``, for a new room and for one that changes."""
    # Said here, because a developer may have it on in ``backend/.env``.
    environment = {**server_environment(db.url), "UNFINISHED_EXPANSIONS": "false"}
    server = LiveServer(environment)
    server.start()
    try:
        with httpx.Client(base_url=server.base_url, timeout=30) as client:
            headers = {"Authorization": f"Bearer {create_guest(client)['id']}"}
            chosen = {**ROOM_SETTINGS, "expansion": VOYAGES}
            room = client.post("/rooms", json=chosen, headers=headers).json()
            assert room["settings"]["expansion"] == VOYAGES
            path = f"/rooms/{room['room_id']}/settings"
            every = (CARAVANAS, MAREAS, MURALLAS, VOYAGES)
            assert {one["type"] for one in every} == _expansion_types()
            for complete in every:
                changed = {**ROOM_SETTINGS, "expansion": complete}
                taken = client.put(path, json=changed, headers=headers)
                assert taken.status_code == 200, taken.text
                assert taken.json()["settings"]["expansion"] == complete
    finally:
        server.stop()


@EVERY
def test_a_game_with_an_expansion_starts_from_its_room(
    new_guest: Callable[..., Guest], db: Database, choice: Any
) -> None:
    host = new_guest()
    room = create_room(host.client, expansion=choice, bots="easy")
    for seat in (1, 2, 3):
        host.client.put(f"/rooms/{room['room_id']}/seats/{seat}/bot", json={})
    response = host.client.post(f"/rooms/{room['room_id']}/start")
    assert response.status_code == 200, response.text

    ((expansion, config, state, entropy),) = db.fetch_all(
        "SELECT expansion, config, state, initial_entropy FROM games WHERE id = %s",
        (room["room_id"],),
    )
    assert expansion == choice
    assert "expansion" not in config
    part = state["expansion"]
    assert part["type"] == choice["type"]
    if choice == MAREAS:
        assert part["scene"]["type"] == MAREAS["scenario"]
    first = engine.new_game(config, bytes(entropy), expansion)
    assert first["board"] == state["board"]
    assert engine.view(state, None)["public"]["expansion"]["type"] == choice["type"]


def test_ranked_games_are_the_base_game(db: Database) -> None:
    with pytest.raises(psycopg.errors.CheckViolation):
        create_game(db, kind="ranked", expansion='{"type": "mareas"}')


def test_a_finished_game_can_be_seen_again(
    new_guest: Callable[..., Guest], db: Database
) -> None:
    guest = new_guest()
    past = play_a_game(seed=8, expansion=MAREAS)
    game_id = store(db, past, [guest.id, None, None, None])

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

    (match,) = guest.client.get(f"/users/{guest.id}/games").json()["items"]
    assert match["game"]["expansion"] == MAREAS
