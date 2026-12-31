"""Plays a seat from its own view only: mostly the engine's bot, to finish in about 350
moves, and now and then a move of its own, for the bluffs and offers a bot never makes.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from tests.e2e import engine

if TYPE_CHECKING:
    import random

RESOURCES = ("wood", "brick", "wool", "wheat", "ore")
COSTS = {
    "city": {"wheat": 2, "ore": 3},
    "settlement": {"wood": 1, "brick": 1, "wool": 1, "wheat": 1},
    "development": {"wool": 1, "wheat": 1, "ore": 1},
    "road": {"wood": 1, "brick": 1},
}

Move = dict[str, Any]


def cards(**counts: int) -> dict[str, int]:
    return {resource: counts.get(resource, 0) for resource in RESOURCES}


def _sample(hand: dict[str, int], count: int, rng: random.Random) -> dict[str, int]:
    pool = [resource for resource in RESOURCES for _ in range(hand[resource])]
    picked = rng.sample(pool, count)
    return cards(**{resource: picked.count(resource) for resource in RESOURCES})


def can_pay(hand: dict[str, int], price: dict[str, int]) -> bool:
    return all(hand[resource] >= price[resource] for resource in price)


def choose(view: Any, rng: random.Random) -> Move | None:
    """Return a move for the seat of this view, or None to wait for others."""
    if rng.random() < 0.85:
        move: Move | None = engine.bot(view, rng.randbytes(8))
        return move
    return _improvise(view, rng)


def _improvise(view: Any, rng: random.Random) -> Move | None:
    legal = engine.legal(view)
    by_type: dict[str, list[Move]] = {}
    for move in legal["moves"]:
        by_type.setdefault(move["type"], []).append(move)
    limit = legal["limit"]
    if limit is not None and limit["type"] == "discard":
        return {
            "type": "discard",
            "cards": _sample(limit["cards"], limit["count"], rng),
        }
    if view["seat"] not in view["public"]["must_act"]:
        return _answer(view, by_type, limit, rng)

    if "end_turn" not in by_type or view["public"]["phase"]["type"] == "expansion":
        # Any choice will do, but knights and cards before the roll are rarer.
        if "roll_dice" in by_type and rng.random() < 0.8:
            return {"type": "roll_dice"}
        return rng.choice(legal["moves"])

    if (offered := _finish_offer(view, by_type, rng)) is not None:
        return offered
    for kind, chance in (
        ("build_city", 1),
        ("build_settlement", 1),
        ("play_road_building", 0.7),
        ("play_year_of_plenty", 0.7),
        ("play_monopoly", 0.7),
        ("play_knight", 0.7),
        ("buy_development", 0.7),
        ("build_road", 0.45),
    ):
        if kind in by_type and rng.random() < chance:
            return rng.choice(by_type[kind])
    hand = view["own"]["resources"]
    if limit is not None and rng.random() < 0.5:
        return _offer(hand, rng)
    return _useful_supply_trade(hand, by_type, rng) or {"type": "end_turn"}


def _offer(hand: dict[str, int], rng: random.Random) -> Move:
    """Offer one card for another. Half of the time it is a bluff if it can be."""
    held = [resource for resource in RESOURCES if hand[resource]]
    missing = [resource for resource in RESOURCES if not hand[resource]]
    give = rng.choice(missing if missing and (not held or rng.random() < 0.5) else held)
    get = rng.choice([resource for resource in RESOURCES if resource != give])
    return {"type": "offer_trade", "give": cards(**{give: 1}), "get": cards(**{get: 1})}


def _finish_offer(view: Any, by_type: Any, rng: random.Random) -> Move | None:
    if view["public"]["phase"]["trade"]["offer"] is None:
        return None
    if "confirm_trade" in by_type:
        return rng.choice(by_type["confirm_trade"])
    return by_type["cancel_offer"][0]


def _answer(view: Any, by_type: Any, limit: Any, rng: random.Random) -> Move | None:
    """Answer the open offer of the active player, once."""
    phase = view["public"]["phase"]
    if phase["type"] != "main" or phase["trade"]["offer"] is None:
        return None
    answers = phase["trade"]["offer"].get("answers", [])
    proposals = phase["trade"]["proposals"]
    if any(item["seat"] == view["seat"] for item in [*answers, *proposals]):
        return None
    if "accept_trade" in by_type and rng.random() < 0.8:
        return by_type["accept_trade"][0]
    if limit is not None and rng.random() < 0.2:
        give = rng.choice([r for r in RESOURCES if limit["cards"][r]])
        get = rng.choice([r for r in RESOURCES if r != give])
        return {
            "type": "propose_trade",
            "turn": phase["turn"]["number"],
            "give": cards(**{give: 1}),
            "get": cards(**{get: 1}),
        }
    return by_type["decline_trade"][0] if "decline_trade" in by_type else None


def _useful_supply_trade(
    hand: dict[str, int], by_type: Any, rng: random.Random
) -> Move | None:
    trades = by_type.get("trade_supply", [])
    for goal in ("city", "settlement", "development"):
        cost = cards(**COSTS[goal])
        missing = {r for r in RESOURCES if hand[r] < cost[r]}
        useful = [
            trade
            for trade in trades
            if trade["get"] in missing
            and hand[trade["give"]] - trade["rate"] >= cost[trade["give"]]
        ]
        if useful:
            return min(useful, key=lambda trade: (trade["rate"], rng.random()))
    return None
