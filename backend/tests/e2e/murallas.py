"""Positions of Murallas y Estandartes (contracts/murallas.md) that whole games seldom
reach, or only by chance: a raid about to attack, several people who each give up a city, and
a banner that can displace another one or chase the robber.

They start from an example of the contract, so they do not change with the bots.
"""

from __future__ import annotations

import json
from typing import Any

from tests.e2e import engine
from tests.e2e.player import GOODS, RESOURCES, cards
from tests.e2e.stack import BACKEND_DIR

Json = Any

MURALLAS = {"type": "murallas"}
_CONTRACTS = BACKEND_DIR.parent / "contracts"
_BOARD = json.loads((_CONTRACTS / "board.json").read_text(encoding="utf-8"))
_NOTHING_HOLDS = {
    "actions_played": 0,
    "free_rally_used": False,
    "road_crew": False,
    "market_day": False,
}


def own(kind: str, **what: Any) -> Json:
    """A move of the expansion."""
    move = {"type": kind, **what}
    return {"type": "expansion", "move": {"type": "murallas", "move": move}}


def kind_of(move: Json) -> str:
    return str(move["move"]["move"]["type"] if "move" in move else move["type"])


def phase_of(game: Json) -> str:
    """The name of the phase of a state, or of the public part of a view."""
    phase = game["phase"]
    if phase["type"] == "expansion":
        phase = phase["phase"]["phase"]
    return str(phase["type"])


def main() -> Json:
    """The action phase of seat 0, for three players with two standing cities each. Seat 0
    has a ready banner that can march against one of seat 1, which has two places to go, and
    the robber is beside it."""
    text = (_CONTRACTS / "examples/engine/State/murallas_main.json").read_text("utf-8")
    state = json.loads(text)
    part = state["expansion"]
    part |= {"walls": [44], "ruins": [], "safe": [], "turn": dict(_NOTHING_HOLDS)}
    there, (here, *ways_out) = _crossing(state)
    edges = {
        corner: edge
        for corner in (here, *ways_out)
        for edge, item in enumerate(_BOARD["edges"])
        if set(item["corners"]) == {there, corner}
    }
    state["roads"][edges[here]] = 0
    for corner in ways_out:
        state["roads"][edges[corner]] = 1
    part["banners"] = [
        {"corner": corner, "seat": seat, "rank": rank, "ready": True, "today": "idle"}
        for corner, seat, rank in sorted([(here, 0, 2), (there, 1, 1)])
    ]
    state["robber"] = _BOARD["corners"][here]["hexes"][0]
    return state


def march() -> Json:
    """The move of seat 0 in ``main`` that displaces the banner of seat 1."""
    here, there = (_banner_of(main(), seat) for seat in (0, 1))
    return own("march", origin=here, to=there)


def chase() -> Json:
    """The move of seat 0 in ``main`` that drives the robber away."""
    return own("chase_robber", corner=_banner_of(main(), 0))


def hex_of_two_opponents() -> int:
    """Where the robber leaves a choice of whom to rob."""
    owners = {
        number: {
            building["seat"]
            for corner in item["corners"]
            if (building := main()["buildings"][corner])
        }
        for number, item in enumerate(_BOARD["hexes"])
    }
    return next(number for number, seats in owners.items() if {1, 2} <= seats)


def before_the_raid() -> Json:
    """Seat 0 is about to roll. The raid is a day away and nobody defends: if it comes, all
    three have to choose a city."""
    state = main()
    state["phase"] = {"type": "roll", "turn": state["phase"]["turn"]}
    state["expansion"] |= {"walls": [], "banners": [], "raid": {"day": 5, "attacks": 1}}
    return state


def sack(dice: tuple[int, int] = (2, 3)) -> Json:
    """All three owe a choice, and then these dice are resolved."""
    state = before_the_raid()
    state["expansion"] |= {"walls": [44], "raid": {"day": 0, "attacks": 2}}
    phase = {"type": "sack", "dice": list(dice), "pending": [0, 1, 2]}
    return _in_phase(state, phase)


def retreat() -> Json:
    """Seat 1 chooses where its banner withdraws, in the turn of seat 0."""
    state: Json = engine.apply(main(), 0, march(), bytes(256))["state"]
    assert phase_of(state) == "retreat"
    return state


def discard() -> Json:
    """After a 7, seats 0 and 1 have more goods than resources, and too many cards."""
    state = main()
    turn = state["phase"]["turn"]
    state["phase"] = {
        "type": "discard",
        "turn": turn,
        "dice": [3, 4],
        "pending": [0, 1],
    }
    state["expansion"]["walls"] = []
    for seat, hand in enumerate(
        (cards(wood=1, tile=4, ale=4), cards(ore=1, ale=3, steel=5), cards(wool=2))
    ):
        state["players"][seat]["resources"] = hand
    for kind in (*RESOURCES, *GOODS):
        held = sum(player["resources"].get(kind, 0) for player in state["players"])
        state["supply"][kind] = (19 if kind in RESOURCES else 14) - held
    return state


def _in_phase(state: Json, phase: Json) -> Json:
    state["phase"] = {
        "type": "expansion",
        "turn": state["phase"]["turn"],
        "phase": {"type": "murallas", "phase": phase},
    }
    return state


def _banner_of(state: Json, seat: int) -> int:
    banners = state["expansion"]["banners"]
    return int(next(one["corner"] for one in banners if one["seat"] == seat))


def _crossing(state: Json) -> tuple[int, list[int]]:
    """A corner and its three neighbours, with no piece on them or between them."""
    for corner, item in enumerate(_BOARD["corners"]):
        near = item["neighbours"]
        if (
            len(near) == 3
            and not any(state["buildings"][one] for one in (corner, *near))
            and all(state["roads"][edge] is None for edge in item["edges"])
        ):
            return corner, near
    raise AssertionError("the example has no such corner")
