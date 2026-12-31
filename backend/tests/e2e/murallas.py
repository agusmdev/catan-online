"""Murallas y Estandartes for the tests (contracts/murallas.md): positions that games of bots
seldom reach, and its points counted from a state alone.

The positions start from an example of the contract, so they do not change with the bots.
The numbers of the rules that tests need are here and nowhere else.
"""

from __future__ import annotations

import json
from typing import Any

from tests.e2e import engine
from tests.e2e.player import GOODS, RESOURCES, cards
from tests.e2e.stack import BACKEND_DIR

Json = Any

MURALLAS = {"type": "murallas"}
# R-MWIN-1. A ruin is worth so much less than a city.
_POINTS = {"laurels": 1, "landmarks": 2, "thriving": 1}
_RUIN_LOSES = 1
# R-EDICT-1: four of each kind, which its good pays.
EDICTS = {
    "tile": ("road_crew", "masons", "good_seam", "full_kilns"),
    "ale": ("market_day", "toll", "town_feast", "caravan"),
    "steel": ("alarm_bell", "levy", "ambush", "scouts"),
}
# R-EDICT-2: what they cost in their good, and more without the quarter that it pays.
_FREE_EDICTS = ("full_kilns", "alarm_bell")
_WITHOUT_QUARTER = 1
EVERY_EDICT = tuple(card for cards_ in EDICTS.values() for card in cards_)

_CONTRACTS = BACKEND_DIR.parent / "contracts"
_BOARD = json.loads((_CONTRACTS / "board.json").read_text(encoding="utf-8"))
# In the example. Seat 0 has the cities 44 and 45, and the raid has named 44.
DESERT = 12
_BESIDE_BOTH_OPPONENTS = (1, 4)
_GROUND_OF_THE_TARGET = 16


# --- What a state says ---------------------------------------------------------


def good_of(edict: str) -> str:
    return next(good for good, deck in EDICTS.items() if edict in deck)


def edict_cost(state: Json, seat: int, edict: str) -> dict[str, int]:
    part, good = state["expansion"], good_of(edict)
    quarter = dict(zip(EDICTS, part["quarters"].values(), strict=True))[good]
    own = {c for c, b in enumerate(state["buildings"]) if b and b["seat"] == seat}
    has_quarter = own & {*quarter} - {*part["ruins"]}
    price = (edict not in _FREE_EDICTS) + (0 if has_quarter else _WITHOUT_QUARTER)
    return {good: price}


def counts(state: Json, seat: int) -> dict[str, int]:
    """What the seat has that only this expansion has, as the statistics name it."""
    part = state["expansion"]
    cities = [
        corner
        for corner, building in enumerate(state["buildings"])
        if building == {"seat": seat, "piece": "city"}
    ]
    standing = [corner for corner in cities if corner not in part["ruins"]]
    return {
        "laurels": part["laurels"][seat],
        "landmarks": sum(c in standing for c in part["landmarks"].values()),
        "thriving": sum(
            all(corner in open_ for open_ in part["quarters"].values())
            for corner in standing
        ),
        "ruins": len(cities) - len(standing),
    }


def points(state: Json, seat: int) -> tuple[int, int]:
    """What the ruins of a seat cost it, and what else the expansion gives."""
    own = counts(state, seat)
    extra = sum(worth * own[what] for what, worth in _POINTS.items())
    return _RUIN_LOSES * own["ruins"], extra


def events_of(update: Json) -> list[Json]:
    """The events of the expansion in a message, without their wrapping."""
    events = update["events"]
    return [one["event"]["event"] for one in events if one["type"] == "expansion"]


# --- Moves ---------------------------------------------------------------------


def kind_of(move: Json) -> str:
    """Its name, and for an edict that of the edict."""
    if move["type"] != "expansion":
        return str(move["type"])
    what = move["move"]["move"]
    return str(what["edict"]["type"] if what["type"] == "proclaim" else what["type"])


def pick(view: Json, kind: str) -> Json:
    """The first legal move of this name."""
    moves = engine.legal(view)["moves"]
    return next(move for move in moves if kind_of(move) == kind)


# --- Positions -----------------------------------------------------------------


def main() -> Json:
    """The action phase of seat 0, for three players with two cities each, in the middle of a
    campaign. A banner stands on the desert, and so the robber cannot go there."""
    text = (_CONTRACTS / "examples/engine/State/murallas_main.json").read_text("utf-8")
    state = json.loads(text)
    part = state["expansion"]
    assert state["board"]["hexes"][DESERT] == {"type": "desert"}
    assert part["raid"]["target"] == 44
    state["robber"] = 3
    part["banners"] = [
        {"hex": 0, "seat": 2, "rank": 1},
        {"hex": _BESIDE_BOTH_OPPONENTS[0], "seat": 0, "rank": 2},
        {"hex": DESERT, "seat": 1, "rank": 1},
        {"hex": _GROUND_OF_THE_TARGET, "seat": 2, "rank": 3},
    ]
    part["raid"] |= {"day": 2, "attacks": 1, "scouted": False}
    part["turn"] |= {"worked": [], "proclaimed": False, "masons": False}
    hand = cards(wood=3, brick=1, wool=2, wheat=3, ore=2, tile=2, ale=2, steel=2)
    return deal(state, hand)


def deal(state: Json, *hands: dict[str, int]) -> Json:
    """Give the first seats these cards. The supply has the rest of what there was."""
    kinds = (*RESOURCES, *GOODS)
    held = [player["resources"] for player in state["players"]]
    all_ = {k: state["supply"][k] + sum(h.get(k, 0) for h in held) for k in kinds}
    held[: len(hands)] = hands
    for player, hand in zip(state["players"], held, strict=True):
        player["resources"] = hand
    for kind in kinds:
        state["supply"][kind] = all_[kind] - sum(hand.get(kind, 0) for hand in held)
    return state


def with_edict(edict: str) -> Json:
    """``main``, with this edict on the board and something for it to do."""
    state = main()
    part = state["expansion"]
    kind = dict(zip(EDICTS, part["board"], strict=True))[good_of(edict)]
    part["board"][kind] = edict
    part["proclaimed"] = dict.fromkeys(part["proclaimed"], 0)
    part["turn"]["worked"] = [45]
    return state


def before_the_attack(*, holds: bool = True) -> Json:
    """The end of the turn of seat 2 starts a round, and with it the raid attacks the city of
    seat 0. Without its wall and the banner of seat 2 the city falls."""
    state = main()
    state["phase"]["turn"]["active"] = 2
    part = state["expansion"]
    part["raid"]["day"] = 5
    if not holds:
        part["walls"].remove(part["raid"]["target"])
        part["banners"].pop()
    return state


def last_turn() -> Json:
    """The raid has gone home. Seat 0 leads, and its turn comes next."""
    path = _CONTRACTS / "examples/engine/State/murallas_raid_gone.json"
    state = json.loads(path.read_text("utf-8"))
    turn = {**state["phase"]["turn"], "active": 2}
    trade = {"offer": None, "proposals": []}
    state["phase"] = {"type": "main", "turn": turn, "dice": [4, 6], "trade": trade}
    return state


def roll() -> Json:
    state = main()
    state["phase"] = {"type": "roll", "turn": state["phase"]["turn"]}
    return state


def discard() -> Json:
    """After a 7, seats 0 and 1 have too many cards, most of them goods."""
    state = main()
    turn = state["phase"]["turn"]
    state["phase"] = {
        "type": "discard",
        "turn": turn,
        "dice": [3, 4],
        "pending": [0, 1],
    }
    state["expansion"]["walls"] = []
    return deal(state, cards(wood=1, tile=4, ale=4), cards(ore=1, ale=3, steel=5))


def move_robber() -> Json:
    return _played(main(), {"type": "play_knight"})


def steal() -> Json:
    """Seat 0 chooses between both opponents."""
    there = {"type": "move_robber", "hex": _BESIDE_BOTH_OPPONENTS[1]}
    return _played(move_robber(), there)


def road_building() -> Json:
    state = main()
    state["deck"].remove("road_building")
    state["players"][0]["development"]["road_building"] = 1
    return _played(state, {"type": "play_road_building"})


def _played(state: Json, move: Json) -> Json:
    return engine.apply(state, 0, move, bytes(256))["state"]


def new_game() -> Json:
    config = {"mode": "variable", "colours": ["blue", "red", "orange"]}
    return engine.new_game(config, bytes(range(256)) * 4, MURALLAS)


def setup(phase: str) -> Json:
    """The first moment of this phase of a new game."""
    state = new_game()
    for number in range(100):
        if state["phase"]["type"] == phase:
            return state
        view = engine.view(state, None)
        seat = view["public"]["must_act"][0]
        move = engine.legal(engine.view(state, seat))["default"]
        drawn = bytes([0, 0, 0, number * 7 % 251]) * 64
        state = engine.apply(state, seat, move, drawn)["state"]
    raise AssertionError(f"never in {phase}")


def hexes_for_the_robber(state: Json) -> list[int]:
    """Where he may go: over land, to another hex, and to none with a banner (R-BAN-4)."""
    taken = {one["hex"] for one in state["expansion"]["banners"]} | {state["robber"]}
    return [
        number
        for number, hex_ in enumerate(state["board"]["hexes"])
        if hex_["type"] in ("land", "desert") and number not in taken
    ]


def has_building(state: Json, seat: int, number: int) -> bool:
    corners = _BOARD["hexes"][number]["corners"]
    buildings = [state["buildings"][corner] for corner in corners]
    return any(building and building["seat"] == seat for building in buildings)
