"""Plays a seat from its own view only: mostly the engine's bot, to finish in about 350
moves, and now and then a move of its own, for the bluffs and offers a bot never makes.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from tests.e2e import engine

if TYPE_CHECKING:
    import random

RESOURCES = ("wood", "brick", "wool", "wheat", "ore")
# The second kind of card, which only Murallas has (R-GOOD-1).
GOODS = ("tile", "ale", "steel")
COSTS = {
    "city": {"wheat": 2, "ore": 3},
    "settlement": {"wood": 1, "brick": 1, "wool": 1, "wheat": 1},
    "development": {"wool": 1, "wheat": 1, "ore": 1},
    "road": {"wood": 1, "brick": 1},
}

Move = dict[str, Any]


def cards(**counts: int) -> dict[str, int]:
    """A set of cards as the contract writes it: a good has a key only if it is there."""
    goods = {good: counts[good] for good in GOODS if counts.get(good)}
    return {resource: counts.get(resource, 0) for resource in RESOURCES} | goods


def kinds_of(view: Any) -> tuple[str, ...]:
    """The kinds of cards that this game has."""
    return (*RESOURCES, *GOODS) if _is_murallas(view) else RESOURCES


def _is_murallas(view: Any) -> bool:
    return bool(view["public"].get("expansion", {}).get("type") == "murallas")


def _sample(hand: dict[str, int], count: int, rng: random.Random) -> dict[str, int]:
    pool = [kind for kind in (*RESOURCES, *GOODS) for _ in range(hand.get(kind, 0))]
    picked = rng.sample(pool, count)
    return cards(**{kind: picked.count(kind) for kind in picked})


def can_pay(hand: dict[str, int], price: dict[str, int]) -> bool:
    return all(hand.get(kind, 0) >= price[kind] for kind in price)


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
    if _is_murallas(view) and rng.random() < 0.6:
        # Banners that march into each other, and action cards: bots do it rarely.
        own: dict[str, list[Move]] = {}
        for move in by_type.get("expansion", []):
            own.setdefault(move["move"]["move"]["type"], []).append(move)
        if own:
            return rng.choice(own.get("march") or own[rng.choice([*own])])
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
        return _offer(hand, kinds_of(view), rng)
    return _useful_supply_trade(hand, by_type, rng) or {"type": "end_turn"}


def _offer(hand: dict[str, int], kinds: tuple[str, ...], rng: random.Random) -> Move:
    """Offer one card for another. Half of the time it is a bluff if it can be."""
    held = [kind for kind in kinds if hand.get(kind)]
    missing = [kind for kind in kinds if not hand.get(kind)]
    give = rng.choice(missing if missing and (not held or rng.random() < 0.5) else held)
    get = rng.choice([kind for kind in kinds if kind != give])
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
        kinds = kinds_of(view)
        give = rng.choice([kind for kind in kinds if limit["cards"].get(kind)])
        get = rng.choice([kind for kind in kinds if kind != give])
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
            and hand[trade["give"]] - trade["rate"] >= cost.get(trade["give"], 0)
        ]
        if useful:
            return min(useful, key=lambda trade: (trade["rate"], rng.random()))
    return None
