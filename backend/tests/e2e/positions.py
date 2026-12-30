"""Interesting positions, far from the first move, made by the engine."""

from __future__ import annotations

import random
from typing import Any

from tests.e2e import engine
from tests.e2e.player import cards, choose


def position(
    phase: str, seed: int = 1, players: int = 4, **hands: dict[str, int]
) -> Any:
    """Play a game inside the engine until this phase, with seat 0 active, then deal
    everyone a hand of 2 of each, or the one given as ``seat_<n>``. Nobody has cards
    in the phases before the first turn.
    """
    rng = random.Random(seed)
    colours = ["blue", "red", "orange", "white"][:players]
    config = {"mode": "variable", "colours": colours}
    state = engine.new_game(config, rng.randbytes(192))
    for _ in range(5000):
        at = state["phase"]
        if at["type"] == phase and at.get("turn", {"active": 0})["active"] == 0:
            break
        if at["type"] == "finished":  # Rare phases may need another game.
            state = engine.new_game(config, rng.randbytes(192))
        for seat in rng.sample(range(players), players):
            move = choose(engine.view(state, seat), rng)
            if move is not None:
                state = engine.apply(state, seat, move, rng.randbytes(8))["state"]
                break
    else:
        raise AssertionError(f"never in {phase}")
    if "turn" not in state["phase"]:
        return state
    if phase == "main":
        state["phase"]["trade"] = {"offer": None, "proposals": []}
    for seat, player in enumerate(state["players"]):
        player["resources"] = hands.get(
            f"seat_{seat}", cards(wood=2, brick=2, wool=2, wheat=2, ore=2)
        )
    for resource in state["supply"]:
        held = sum(player["resources"][resource] for player in state["players"])
        state["supply"][resource] = 19 - held
    return state


def last_moment(seed: int = 1) -> tuple[Any, int, dict[str, Any]]:
    """A position of three players, and the seat and move that end the game from it,
    whatever is drawn."""
    rng = random.Random(seed)
    config = {"mode": "fixed", "colours": ["blue", "red", "orange"]}
    while True:
        state = engine.new_game(config, rng.randbytes(192))
        while state["phase"]["type"] != "finished":
            for seat in rng.sample(range(3), 3):
                move = choose(engine.view(state, seat), rng)
                if move is not None:
                    before = state
                    entropy = rng.randbytes(8)
                    state = engine.apply(state, seat, move, entropy)["state"]
                    break
        if move["type"].startswith("build_"):
            return before, seat, move


def almost_won(players: int = 3) -> Any:
    """A position where the ``end_turn`` of seat 0 makes seat 1 win. Seat 2 is second,
    and the others share the place after that.
    """
    state = position("main", players=players)
    for building in state["buildings"]:
        if building is not None and building["seat"] == 1:
            building["piece"] = "city"
    next(b for b in state["buildings"] if b and b["seat"] == 2)["piece"] = "city"
    state["buildings"][state["buildings"].index(None)] = {"seat": 1, "piece": "city"}
    cards_of_1 = state["players"][1]["development"]
    while "victory_point" in state["deck"]:
        state["deck"].remove("victory_point")
        cards_of_1["victory_point"] += 1
    return state
