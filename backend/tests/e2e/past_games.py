"""Whole games of the engine's bots, stored as the server stores them, and the numbers of
a game counted from its states and moves alone.

The server counts from the events that everybody saw. This count uses no event: it compares
the true hands before and after each move. So the two agree only if both are right.
"""

from __future__ import annotations

import hashlib
import json
import random
import uuid
from collections import Counter
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from tests.e2e import engine
from tests.e2e.helpers import create_game
from tests.e2e.player import GOODS, RESOURCES, cards
from tests.e2e.stack import BACKEND_DIR
from tests.e2e.table import COLOURS

if TYPE_CHECKING:
    from collections.abc import Sequence

    from tests.e2e.stack import Database

Json = Any

_THEFTS_AT_SEA = ("move_corsair", "steal_at_sea", "move_raider", "raid")
# Ten whole games, which the tests of the engine and of the board replay too.
RECORDED_GAMES = BACKEND_DIR.parent / "contracts" / "games"


@dataclass
class PastGame:
    """States have one item more than moves: the start."""

    config: Json
    entropy: bytes
    states: list[Json]
    moves: list[tuple[int, Json, bytes]] = field(default_factory=list)
    deliveries: list[Json] = field(default_factory=list)
    expansion: Json = None

    def events(self, seq: int, seat: int | None) -> Json:
        """What this viewer was told of a move."""
        if seq == 0:
            return []
        return next(
            delivery["events"]
            for delivery in self.deliveries[seq - 1]
            if delivery.get("seat") == seat
        )


def play_a_game(
    seed: int, players: int = 4, mode: str = "variable", expansion: Json = None
) -> PastGame:
    rng = random.Random(seed)
    config = {"mode": mode, "colours": list(COLOURS[:players])}
    entropy = rng.randbytes(1024 if expansion else 192)
    game = PastGame(
        config,
        entropy,
        [engine.new_game(config, entropy, expansion)],
        expansion=expansion,
    )
    while game.states[-1]["phase"]["type"] != "finished":
        state = game.states[-1]
        waiting = engine.view(state, None)["public"]["must_act"]
        others = [seat for seat in range(players) if seat not in waiting]
        for seat in [*others, *waiting]:
            move = engine.bot(engine.view(state, seat), rng.randbytes(8))
            if move is not None:
                break
        else:
            raise AssertionError("nobody can move")
        # An expansion may need more than a move of the base game (O-EXP-4).
        _play(game, seat, move, rng.randbytes(256 if expansion else 8))
    return game


def replay_a_recorded_game(name: str) -> PastGame:
    """A game of contracts/games, played again. Every state must be the recorded one."""
    recorded = json.loads((RECORDED_GAMES / name).read_text(encoding="utf-8"))
    config, entropy = recorded["new"]["config"], recorded["new"]["entropy"]
    game = PastGame(
        config,
        bytes.fromhex(entropy),
        [engine.new_game(config, bytes.fromhex(entropy))],
    )
    for seq, (seat, move_entropy, move, digest) in enumerate(recorded["moves"], 1):
        _play(game, seat, move, bytes.fromhex(move_entropy))
        state = json.dumps(game.states[-1], separators=(",", ":")).encode()
        assert hashlib.sha256(state).hexdigest()[:12] == digest, (
            f"{name}, seed {recorded['seed']}, move {seq}: not the recorded state"
        )
    assert game.states[-1] == recorded["end"]
    return game


def _play(game: PastGame, seat: int, move: Json, entropy: bytes) -> None:
    after = engine.apply(game.states[-1], seat, move, entropy)
    game.moves.append((seat, move, entropy))
    game.states.append(after["state"])
    game.deliveries.append(after["deliveries"])


def store(
    db: Database, game: PastGame, user_ids: Sequence[str | None], **columns: Any
) -> str:
    """Store the finished game, with these people in its seats and bots for None."""
    last = game.states[-1]
    game_id = create_game(
        db,
        *user_ids,
        **{
            "status": "finished",
            "players": len(user_ids),
            "board": game.config["mode"],
            "config": json.dumps(game.config),
            "expansion": json.dumps(game.expansion) if game.expansion else None,
            "initial_entropy": game.entropy,
            "state": json.dumps(last),
            "seq": len(game.moves),
            "winner_seat": last["phase"]["turn"]["active"],
            "started_at": "2026-01-01 10:00:00+00",
            "finished_at": "2026-01-01 10:20:30+00",
            **columns,
        },
    )
    rows = [
        {
            "seq": seq,
            "seat": seat,
            "origin": origin_of(seq),
            "id": str(uuid.uuid4()) if origin_of(seq) == "player" else None,
            "move": move,
            "entropy": entropy.hex(),
        }
        for seq, (seat, move, entropy) in enumerate(game.moves, 1)
    ]
    db.execute(
        "INSERT INTO game_moves "
        "(game_id, seq, seat, origin, client_move_id, move, entropy, created_at) "
        "SELECT %s, seq, seat, origin::move_origin, id, move, decode(entropy, 'hex'), now() "
        "FROM json_to_recordset(%s) AS "
        "row (seq int, seat int, origin text, id uuid, move json, entropy text)",
        (game_id, json.dumps(rows)),
    )
    return game_id


def origin_of(seq: int) -> str:
    return ("player", "timer", "bot")[seq % 3]


# --- The other count ---------------------------------------------------------


def count_from_states(states: list[Json], moves: list[tuple[int, Json, bytes]]) -> Json:
    """The fields of GET /games/{id}/statistics that depend on the moves."""
    seats = range(len(states[0]["players"]))
    counted: dict[str, list[Counter[str]]] = {}

    def add(kind: str, seat: int, some: dict[str, int]) -> None:
        counted.setdefault(kind, [Counter() for _ in seats])[seat].update(some)

    # On the fixed board the hands of the start have them already (R-FIX-7).
    for seat in seats:
        add("starting", seat, states[0]["players"][seat]["resources"])
    times = [Counter[str]() for _ in seats]
    dice: Counter[int] = Counter()
    over_time = [{"seq": 0, "turn": 0, "points": _public_points(states[0])}]
    for seq, (seat, move, entropy) in enumerate(moves, 1):
        before, after = states[seq - 1], states[seq]
        changes = [_change(before, after, other) for other in seats]
        gains = [{r: n for r, n in change.items() if n > 0} for change in changes]
        losses = [{r: -n for r, n in change.items() if n < 0} for change in changes]
        kind = move["type"]
        if kind == "roll_dice":
            # Only a 7 leads to the robber, and that phase does not keep the dice.
            rolled = _dice_of(after["phase"])
            if _is_murallas(after):
                # A game that a laurel ends, or a roll that sacks a city, keeps no dice.
                drawn = _draw_dice(entropy)
                assert rolled in (None, drawn), seq
                rolled = drawn
            dice[sum(rolled) if rolled else 7] += 1
        if kind in ("roll_first", "place_settlement"):
            for other in seats:
                add("starting", other, gains[other])
        elif kind == "roll_dice":
            plundered = _plundered(before, after)
            for other in seats:
                # What raiders took hides a card that came with the same roll.
                got = Counter(changes[other]) + plundered[other]
                add("produced", other, +got)
        elif kind == "expansion" and _is_murallas(after):
            purpose = _purpose_in_murallas(move["move"]["move"])
            for other in seats:
                if purpose == "theft":
                    times[other]["stolen"] += sum(gains[other].values())
                    times[other]["lost_to_theft"] += sum(losses[other].values())
                elif purpose == "barter":
                    # Cards go both ways, but nobody agreed: it is no trade to count.
                    add("confirm_trade given", other, losses[other])
                    add("confirm_trade received", other, gains[other])
                elif purpose == "produced":
                    add("produced", other, gains[other])
        elif kind == "expansion":
            paid = _EXPANSION_COSTS.get(move["move"]["move"]["type"], {})
            for name, some in _by_purpose(move["move"]["move"], changes[seat], paid):
                add(name, seat, some)
            if move["move"]["move"]["type"] in _THEFTS_AT_SEA:
                for other in seats:
                    times[other]["stolen"] += sum(gains[other].values())
                    times[other]["lost_to_theft"] += sum(losses[other].values())
        elif kind == "play_year_of_plenty":
            add("year_of_plenty", seat, gains[seat])
        elif kind == "play_monopoly":
            for other in seats:
                add("monopoly", other, gains[other])
                add("lost_to_monopoly", other, losses[other])
        elif kind == "discard":
            add("discarded", seat, losses[seat])
        elif kind in ("move_robber", "steal"):
            for other in seats:
                times[other]["stolen"] += sum(gains[other].values())
                times[other]["lost_to_theft"] += sum(losses[other].values())
        elif kind in ("confirm_trade", "trade_supply"):
            for other in (seat, move["seat"]) if "seat" in move else (seat,):
                times[other][kind] += 1
                add(f"{kind} given", other, losses[other])
                add(f"{kind} received", other, gains[other])
        if _is_mareas(after) and (cost := _cost_of(move)) is not None:
            # Fog that lifts gives a card (R-MAR-52): what the piece cost comes on top.
            change = {r: n + cost.get(r, 0) for r, n in changes[seat].items()}
            add("produced", seat, {r: n for r, n in change.items() if n > 0})
        points = _public_points(after)
        if after["phase"]["type"] == "finished" and not _is_murallas(after):
            points = [engine.view(after, other)["own"]["points"] for other in seats]
        if points != over_time[-1]["points"]:
            turn = after["phase"].get("turn", {"number": 0})["number"]
            over_time.append({"seq": seq, "turn": turn, "points": points})

    def total(kind: str, seat: int) -> dict[str, int]:
        return cards(**counted[kind][seat]) if kind in counted else cards()

    def trades(kind: str, seat: int) -> Json:
        return {
            "count": times[seat][kind],
            "given": total(f"{kind} given", seat),
            "received": total(f"{kind} received", seat),
        }

    received = ("starting", "produced", "year_of_plenty", "monopoly")
    return {
        "turns": states[-1]["phase"]["turn"]["number"],
        "moves": len(moves),
        "dice": [{"total": n, "count": dice[n]} for n in range(2, 13)],
        "points_over_time": over_time,
        "seats": [
            {
                "seat": seat,
                "received": {kind: total(kind, seat) for kind in received},
                "stolen": times[seat]["stolen"],
                "lost_to_theft": times[seat]["lost_to_theft"],
                "lost_to_monopoly": total("lost_to_monopoly", seat),
                "discarded": total("discarded", seat),
                "player_trades": trades("confirm_trade", seat),
                "supply_trades": trades("trade_supply", seat),
                "points": _sources(states[-1], seat),
            }
            for seat in seats
        ],
    }


_BOARD = json.loads(
    (BACKEND_DIR.parent / "contracts" / "board.json").read_text(encoding="utf-8")
)


def hex_corners(hexes: int, number: int) -> list[int]:
    board = _BOARD if hexes == len(_BOARD["hexes"]) else _BOARD["large"]
    return board["hexes"][number]["corners"]


# Cards that a move of an expansion pays while it may also bring some.
_EXPANSION_COSTS = {"recruit": {"wool": 1, "ore": 1}}


def _by_purpose(
    move: Json, change: dict[str, int], paid: dict[str, int]
) -> list[tuple[str, dict[str, int]]]:
    """Under which numbers of the statistics the cards of a move of an expansion go."""
    got = +(Counter(change) + Counter(paid))
    match move["type"]:
        case "choose_good" | "take_gift" | "recruit" | "ride":
            return [("produced", got)]
        case "ask_favour" | "buy_with_coins" | "buy" | "buy_card":
            return [("trade_supply received", got)]
        case "sell":
            return [("trade_supply given", {move["resource"]: 1})]
    return []


def _dice_of(phase: Json) -> Json:
    """The dice of a turn, also while a phase of an expansion comes before ``main``."""
    if phase["type"] == "expansion":
        return phase["phase"]["phase"].get("dice")
    return phase.get("dice")


def _plundered(before: Json, after: Json) -> list[Counter[str]]:
    """The card that each seat lost when raiders sailed away (CF-FIRE-2)."""
    lost = [Counter[str]() for _ in before["players"]]
    old, new = (
        state.get("expansion", {}).get("table", {}).get("raiders", [])
        for state in (before, after)
    )
    for hex_, (was, is_) in enumerate(zip(old, new, strict=True)):
        if was == 2 and is_ == 0:
            for seat in {
                building["seat"]
                for corner in hex_corners(len(old), hex_)
                if (building := before["buildings"][corner])
            }:
                hand = before["players"][seat]["resources"]
                most = max(RESOURCES, key=lambda resource: hand[resource])
                lost[seat].update({most: 1} if hand[most] else {})
    return lost


def _is_murallas(state: Json) -> bool:
    return bool(state.get("expansion", {}).get("type") == "murallas")


def _draw_dice(entropy: bytes) -> list[int]:
    """The two dice of a roll (O-RAND-1, O-MRAND-2)."""
    return [int.from_bytes(entropy[at : at + 4]) % 6 + 1 for at in (0, 4)]


def _purpose_in_murallas(move: Json) -> str | None:
    """What it means that cards changed hands with this move."""
    kind = move["type"]
    if kind == "play_action":
        kind = move["action"]["type"]
    match kind:
        case "toll":
            return "theft"
        case "forced_barter":
            return "barter"
        # The last city that is given up lets the dice of the roll yield (R-EVENT-2).
        case "yield_city" | "sell_action":
            return "produced"
        case "good_seam" | "full_kilns" | "town_feast" | "caravan":
            return "produced"
    return None


def _points_in_murallas(state: Json, seat: int) -> dict[str, int]:
    """R-MWIN-1, from the pieces alone."""
    part = state["expansion"]
    own = {
        corner: building["piece"]
        for corner, building in enumerate(state["buildings"])
        if building and building["seat"] == seat
    }
    standing = {
        corner
        for corner, piece in own.items()
        if piece == "city" and corner not in part["ruins"]
    }
    landmarks = [mark for mark in part["landmarks"].values() if mark is not None]
    assert all(mark["corner"] in own for mark in landmarks if mark["seat"] == seat)
    pieces = [*own.values()]
    return {
        "settlements": pieces.count("settlement"),
        "cities": pieces.count("city") + len(standing),
        "longest_road": 2 * (state["longest_road"] == seat),
        "largest_army": 0,
        "victory_point_cards": 0,
        "expansion": part["laurels"][seat]
        + 2 * sum(mark["corner"] in standing for mark in landmarks),
    }


def _is_mareas(state: Json) -> bool:
    return state.get("expansion", {}).get("type") == "mareas"


def _cost_of(move: Json) -> dict[str, int] | None:
    """What a move that can lift fog costs, or None for any other move."""
    kind = move["type"]
    if kind == "expansion":
        kind = move["move"]["move"]["type"]
    costs: dict[str, dict[str, int]] = {
        "build_road": {"wood": 1, "brick": 1},
        "build_settlement": {"wood": 1, "brick": 1, "wool": 1, "wheat": 1},
        "place_road": {},
        "build_ship": {"wood": 1, "wool": 1},
        "place_ship": {},
        "move_ship": {},
    }
    return costs.get(kind)


def _change(before: Json, after: Json, seat: int) -> dict[str, int]:
    old, new = (state["players"][seat]["resources"] for state in (before, after))
    kinds = (*RESOURCES, *GOODS)
    return {kind: new.get(kind, 0) - old.get(kind, 0) for kind in kinds}


def _public_points(state: Json) -> list[int]:
    if _is_murallas(state):
        seats = range(len(state["players"]))
        return [sum(_points_in_murallas(state, seat).values()) for seat in seats]
    players = engine.view(state, None)["public"]["players"]
    return [player["public_points"] for player in players]


def _sources(state: Json, seat: int) -> dict[str, int]:
    if _is_murallas(state):
        sources = _points_in_murallas(state, seat)
        return {**sources, "total": sum(sources.values())}
    own = [b["piece"] for b in state["buildings"] if b and b["seat"] == seat]
    hidden = state["players"][seat]["development"]["victory_point"]
    turn = state["phase"]["turn"]
    if turn["active"] == seat:
        hidden += turn["bought"]["victory_point"]
    sources = {
        "settlements": own.count("settlement"),
        "cities": 2 * own.count("city"),
        "longest_road": 2 * (state["longest_road"] == seat),
        "largest_army": 2 * (state["largest_army"] == seat),
        "victory_point_cards": hidden,
    }
    total = engine.view(state, seat)["own"]["points"]
    return {**sources, "expansion": total - sum(sources.values()), "total": total}
