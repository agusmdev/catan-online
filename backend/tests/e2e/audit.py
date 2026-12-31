"""Search every byte a viewer received for what they may not know.

Two independent checks:

1. The stored moves are replayed with the engine. Every socket must have received
   exactly the messages of its script, in order and byte by byte (transcript.py): not one
   more, nor another key, order, space or value. Only the time of the clocks is free,
   and it must be the same for everyone and lie between cause and arrival. A spectator
   must get each move by the whole delay later than the first player.
2. The true state is compared with what the viewer got, without asking the engine what a
   viewer may see: hands, bought and stolen cards, victory points, deck and entropy. In
   Murallas the hands have goods too, and there what a viewer got must stay the same when
   the others hold other goods (INV-M6).
"""

from __future__ import annotations

import json
import re
from collections import Counter
from typing import TYPE_CHECKING, Any

from tests.e2e import engine
from tests.e2e.player import GOODS, RESOURCES, can_pay, cards
from tests.e2e.sockets import check
from tests.e2e.stack import spectator_delay
from tests.e2e.transcript import text_of

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from tests.e2e.sockets import SocketClient
    from tests.e2e.stack import Database
    from tests.e2e.table import Viewer

DEVELOPMENTS = {
    "knight",
    "victory_point",
    "road_building",
    "year_of_plenty",
    "monopoly",
}


# More than any list has: a slice from here is empty.
MAX_MESSAGES = 1_000_000

_LONG_HEX = re.compile(r"[0-9a-fA-F]{16,}")
_UUID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")


class Leak(AssertionError):
    """A viewer received something they may not know."""


class Replay:
    """The game as it really was: every state and every delivery."""

    def __init__(
        self, db: Database, game_id: str, people: list[Any], start: Any = None
    ) -> None:
        """``start`` is the first state of a game that did not begin with a new one."""
        self.game_id = game_id
        # The public profile of each seat, as `Person` of the contract.
        self.people = people
        config, expansion, entropy, self.final_state = db.fetch_one(
            "SELECT config, expansion, initial_entropy, state FROM games WHERE id = %s",
            (game_id,),
        )
        self.states: list[Any] = [
            start or engine.new_game(config, bytes(entropy), expansion)
        ]
        self.moves: list[Any] = [None]
        self.events: list[dict[Viewer, Any]] = [{}]
        self.entropy = [bytes(entropy)]
        self.client_move_ids: dict[str, int] = {}
        rows = db.fetch_all(
            "SELECT seq, seat, origin, client_move_id, move, entropy FROM game_moves "
            "WHERE game_id = %s ORDER BY seq",
            (game_id,),
        )
        for seq, seat, origin, client_move_id, move, drawn in rows:
            assert seq == len(self.states), "a gap in the stored moves"
            applied = engine.apply(self.states[-1], seat, move, bytes(drawn))
            self.states.append(applied["state"])
            self.moves.append((seat, origin, move))
            self.events.append(
                {item.get("seat"): item["events"] for item in applied["deliveries"]}
            )
            self.entropy.append(bytes(drawn))
            self.client_move_ids[str(client_move_id)] = seat
        assert self.states[-1] == self.final_state, "the replay ends in another state"
        self.checked_public: dict[int, Any] = {}
        # With several server processes, one knows the latest moves only since somebody
        # watched the game there: `recent` may then be shorter.
        self.short_logs = False
        self._views: dict[tuple[int, Viewer], Any] = {}

    def view(self, seq: int, viewer: Viewer) -> Any:
        """What the engine shows this viewer after move ``seq``."""
        key = (seq, viewer)
        if key not in self._views:
            self._views[key] = engine.view(self.states[seq], viewer)
        return self._views[key]


def audit(
    replay: Replay,
    sockets: Sequence[tuple[Viewer, SocketClient]],
    secrets: Sequence[str],
) -> Counter[str]:
    """Check what every socket received. ``secrets`` may be in no message at all.

    Return how often each kind of secret was at stake, so that a caller can tell that
    the search had something to find.
    """
    at_stake: Counter[str] = Counter()
    # Any 8 bytes of the entropy, in hexadecimal.
    drawn = {
        text[i : i + 16]
        for text in (entropy.hex() for entropy in replay.entropy)
        for i in range(0, len(text), 16)
    }
    times: dict[object, int] = {}
    # When the first player saw each move.
    shown: dict[object, float] = {}
    # The spectators last, to compare them with that.
    for viewer, socket in sorted(sockets, key=lambda pair: pair[0] is None):
        every_text = "\n".join(socket.received)
        if any(secret in every_text for secret in secrets):
            raise Leak(f"viewer {viewer} received a secret string")
        # Ids are UUIDs, so no 16 hexadecimal digits in a row belong in a message.
        for digits in _LONG_HEX.findall(every_text):
            if any(chunk in digits.lower() for chunk in drawn):
                raise Leak(f"viewer {viewer} received entropy")
        for move_id in set(_UUID.findall(every_text)) & replay.client_move_ids.keys():
            if replay.client_move_ids[move_id] != viewer:
                raise Leak(f"viewer {viewer} received the move id of another seat")
        _check_script(replay, viewer, socket, times, shown)
        for text in socket.received:
            check_facts(replay, viewer, json.loads(text), text, at_stake)
    return at_stake


def _check_script(
    replay: Replay,
    viewer: Viewer,
    socket: SocketClient,
    times: dict[object, int],
    shown: dict[object, float],
) -> None:
    received = zip(socket.received, socket.arrived, strict=True)
    for number, (text, arrived) in enumerate(received):
        if number == len(socket.script):
            raise Leak(f"viewer {viewer} received one message too many: {text[:200]}")
        expected = socket.script[number]
        if isinstance(expected.moment, tuple):  # A move: every player reads it at once.
            if viewer is not None:
                first = shown.get(expected.moment, arrived)
                shown[expected.moment] = min(first, arrived)
            elif arrived < (due := shown[expected.moment] + spectator_delay()):
                raise Leak(
                    f"a spectator saw move {expected.moment[1]} too early, "
                    f"by {due - arrived:.3f} s"
                )
        clocks = json.loads(text).get("clocks")
        time = clocks.get("server_time") if isinstance(clocks, dict) else None
        if time is not None:
            if type(time) is not int:
                raise Leak(f"viewer {viewer}: a time that is no whole number")
            if not expected.since * 1000 - 1 <= time <= arrived * 1000 + 1:
                raise Leak(f"viewer {viewer}, message {number}: an impossible time")
            if viewer is None and time > (arrived - spectator_delay()) * 1000 + 1:
                raise Leak(f"a spectator's message {number} shows a later time")
            if times.setdefault(expected.moment, time) != time:
                raise Leak(f"viewer {viewer}, message {number}: a time of its own")
        right = text_of(expected, replay, time)
        if replay.short_logs and '_snapshot"' in text[:35]:
            sent, full = json.loads(text), json.loads(right)
            full["recent"] = full["recent"][-len(sent["recent"]) or MAX_MESSAGES :]
            right = json.dumps(full, separators=(",", ":"))
        if text != right:
            at = next(
                (
                    i
                    for i, (a, b) in enumerate(zip(text, right, strict=False))
                    if a != b
                ),
                min(len(text), len(right)),
            )
            raise Leak(
                f"viewer {viewer}, message {number}, character {at}: received "
                f"{text[max(0, at - 40) : at + 40]!r}, not "
                f"{right[max(0, at - 40) : at + 40]!r}"
            )
    if len(socket.received) < len(socket.script):
        raise Leak(f"viewer {viewer} did not receive everything")


def check_facts(
    replay: Replay, viewer: Viewer, message: Any, text: str, at_stake: Counter[str]
) -> None:
    """The second check alone, for one message."""
    # Against the schema as well: it knows the ranges and the forbidden combinations.
    check(message)
    if "view" in message:
        _check_view(replay, message["seq"], viewer, message["view"], text, at_stake)
    if "events" in message:
        _check_events(replay, viewer, message["seq"], message["events"], at_stake)


def _check_view(
    replay: Replay,
    seq: int,
    viewer: Viewer,
    view: Any,
    text: str,
    at_stake: Counter[str],
) -> None:
    state = replay.states[seq]
    if viewer is None:
        # The names of cards and hands that a spectator has no use for.
        if '"victory_point"' in text or '"own"' in text:
            raise Leak("a spectator received the cards of a player")
    else:
        truth = state["players"][viewer]
        assert view["seat"] == viewer
        assert view["own"]["resources"] == truth["resources"]
        assert view["own"]["development"] == truth["development"]
    if replay.checked_public.get(seq) != view["public"]:
        _check_public(replay, seq, view["public"])
        # The public part is the same for every viewer, so one search is enough.
        replay.checked_public[seq] = view["public"]
    if state.get("expansion", {}).get("type") == "murallas":
        _check_goods(replay, seq, viewer, view, at_stake)
    hidden = state.get("expansion", {}).get("hidden", [])
    for hex_, content in enumerate(hidden):
        # Nobody ever learns what lies on a hex that no ship has charted (O-VOY-101).
        if content and view["public"]["board"]["hexes"][hex_] != {"type": "uncharted"}:
            raise Leak(f"what lies on the uncharted hex {hex_}")
        at_stake["uncharted"] += content is not None
    if '"hidden"' in text:
        raise Leak("the hidden hexes")
    if state["phase"]["type"] != "finished":
        for seat, player in enumerate(state["players"]):
            if seat != viewer:
                at_stake["hands"] += sum(player["resources"].values()) > 0
                at_stake["victory_points"] += _hidden_points(state, seat) > 0


def _check_goods(
    replay: Replay, seq: int, viewer: Viewer, view: Any, at_stake: Counter[str]
) -> None:
    state = replay.states[seq]
    if state["phase"]["type"] == "finished":
        return
    others = [seat for seat in range(len(state["players"])) if seat != viewer]
    hands = [state["players"][seat]["resources"] for seat in others]
    at_stake["goods"] += any(hand.get(good) for hand in hands for good in GOODS)
    # To ask the engine takes time, and most states are like the one before.
    if seq % 5 == 0 and not _somebody_showed_cards(state["phase"]):
        other = _with_other_cards(state, others)
        if engine.view(other, viewer) != view:
            raise Leak(f"viewer {viewer} would see other cards of the others")
        at_stake["other cards"] += other != state


def _somebody_showed_cards(phase: Any) -> bool:
    """Who accepts or proposes a trade has the cards for it: they cannot hold others."""
    trade = phase.get("trade") or {"offer": None, "proposals": []}
    answers = (trade["offer"] or {}).get("answers", [])
    return bool(trade["proposals"]) or any(one["accepted"] for one in answers)


def _with_other_cards(state: Any, others: Sequence[int]) -> Any:
    """The same game, but every card of the others is the next one in the row of all."""
    changed = json.loads(json.dumps(state))
    hands = [changed["players"][seat]["resources"] for seat in others]
    kinds = (*RESOURCES, *GOODS)
    pool = [kind for hand in hands for kind in kinds for _ in range(hand.get(kind, 0))]
    pool = pool[1:] + pool[:1]
    for seat, hand in zip(others, hands, strict=True):
        count = sum(hand.values())
        mine, pool = pool[:count], pool[count:]
        changed["players"][seat]["resources"] = cards(**Counter(mine))
    return changed


def _hidden_points(state: Any, seat: int) -> int:
    turn = state["phase"].get("turn")
    bought = turn["bought"] if turn and turn["active"] == seat else {}
    held = state["players"][seat]["development"]["victory_point"]
    return held + bought.get("victory_point", 0)


def _check_public(replay: Replay, seq: int, public: Any) -> None:
    """What everyone receives has no hands, no cards, no hidden points."""
    state = replay.states[seq]
    for path, value in _walk(public):
        if isinstance(value, dict) and "victory_point" in value:
            raise Leak(f"development cards at {path}")
        # Counts of each resource are only ever offers, proposals, exchange rates and
        # what a raider holds, which lies in the open (O-VOY-102).
        if (
            isinstance(value, dict)
            and value.keys() >= set(RESOURCES)
            and not path.startswith(("phase.trade.", "supply"))
            and not path.endswith((".rates", ".hoard"))
        ):
            raise Leak(f"a hand of cards at {path}")
        if isinstance(value, list) and DEVELOPMENTS & {str(item) for item in value}:
            raise Leak(f"cards of the deck at {path}")
    if not set(public["supply"].values()) <= {"none", "one", "two_or_more"}:
        raise Leak("the exact supply")
    for seat, truth in enumerate(state["players"]):
        shown = public["players"][seat]
        total = replay.view(seq, seat)["own"]["points"]
        if shown["public_points"] != total - _hidden_points(state, seat):
            raise Leak(f"the hidden points of seat {seat}")
        assert shown["resource_cards"] == sum(truth["resources"].values())


def _check_events(
    replay: Replay, viewer: Viewer, seq: int, events: Any, at_stake: Counter[str]
) -> None:
    before, after = replay.states[seq - 1], replay.states[seq]
    for event in events:
        match event["type"]:
            case "expansion" if event["event"]["event"]["type"] == "hex_charted":
                was, left = (s["expansion"]["hidden"] for s in (before, after))
                found = event["event"]["event"]
                # Only what this very move charted (O-VOY-101).
                if left[found["hex"]] is not None or was[found["hex"]] is None:
                    raise Leak(f"an event told of the hidden hex {found['hex']}")
                assert found["content"] == was[found["hex"]]
                at_stake["charted"] += 1
            case "theft_seen":
                if viewer not in (event["thief"], event["victim"]):
                    raise Leak(f"viewer {viewer} saw which card was stolen")
            case "theft_hidden":
                assert event.keys() == {"type", "thief", "victim"}
                at_stake["thefts"] += 1
            case "development_bought_seen":
                if viewer != event["seat"]:
                    raise Leak(f"viewer {viewer} saw which card was bought")
            case "development_bought_hidden":
                assert event.keys() == {"type", "seat"}
                at_stake["purchases"] += 1
            case "offer_made":
                active = before["phase"]["turn"]["active"]
                hand = before["players"][active]["resources"]
                # The same words, whether the offer can be paid or not.
                assert event.keys() <= {"type", "seat", "give", "get"}, event
                if viewer != active and not can_pay(hand, event["give"]):
                    at_stake["bluffs"] += 1


def _walk(value: Any, path: str = "") -> Iterator[tuple[str, Any]]:
    yield path, value
    items: Any = ()
    if isinstance(value, dict):
        items = value.items()
    elif isinstance(value, list):
        items = enumerate(value)
    for key, item in items:
        yield from _walk(item, f"{path}.{key}" if path else str(key))
