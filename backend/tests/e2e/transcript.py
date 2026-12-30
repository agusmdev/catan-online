"""What a socket must have received, message by message and byte by byte.

While a table plays, it writes down what each socket is about to get, as an ``Expected``:
only what the test itself did, such as "the update of move 41". Later ``text_of`` turns
that into the exact text, from the replay of the game and the key order of the contract.
"""

from __future__ import annotations

import functools
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from tests.e2e.stack import spectator_delay

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from tests.e2e.audit import Replay

    # A seat, or None for the spectator.
    Viewer = int | None

CONTRACTS = Path(__file__).resolve().parents[3] / "contracts"
PROTOCOL = 2

Message = dict[str, Any]

# `ServerSeatSnapshot.recent` holds at most 30 moves.
RECENT = 30


@dataclass(eq=False)
class Expected:
    """One message. ``build`` writes it, without the time of its clocks."""

    build: Callable[[Replay], Message]
    # When the test did what causes it, by the clock of this machine.
    since: float
    # Messages with the same moment must show the same time: another time in one of them
    # could carry a secret.
    moment: object = field(default_factory=object)


# --- The messages ------------------------------------------------------------


def welcome(person: Message, game_id: str | None, since: float) -> Expected:
    message = {
        "type": "welcome",
        "protocol": PROTOCOL,
        "user_id": person["user_id"],
        "room_id": game_id,
        "game_id": game_id,
        "queue": {"type": "idle"},
    }
    return Expected(lambda _: message, since)


def fixed(message: Message, since: float) -> Expected:
    """A message that says nothing about the state of the game."""
    return Expected(lambda _: message, since)


def update(viewer: Viewer, seq: int, since: float) -> Expected:
    def build(replay: Replay) -> Message:
        return {
            "type": "spectator_update" if viewer is None else "seat_update",
            "game_id": replay.game_id,
            **_past_move(replay, viewer, seq),
            "view": replay.view(seq, viewer),
            "clocks": _clocks(),
        }

    return Expected(build, since, ("update", seq))


def snapshot(
    viewer: Viewer,
    seq: int,
    connected: Iterable[int],
    since: float,
    left: Iterable[int] = (),
) -> Expected:
    here, gone = set(connected), set(left)

    def build(replay: Replay) -> Message:
        message: Message = {
            "type": "spectator_snapshot" if viewer is None else "seat_snapshot",
            "game_id": replay.game_id,
            "seq": seq,
            "ranked": False,
            "view": replay.view(seq, viewer),
            "clocks": _clocks(),
            "players": _players(replay, here, gone),
            "recent": [
                _past_move(replay, viewer, past)
                for past in range(max(1, seq - RECENT + 1), seq + 1)
            ],
            "outcome": _outcome(replay, seq),
        }
        return message | (
            {"delay_ms": int(spectator_delay() * 1000)} if viewer is None else {}
        )

    return Expected(build, since)


def status(
    seq: int, connected: Iterable[int], since: float, left: Iterable[int] = ()
) -> Expected:
    here, gone = set(connected), set(left)

    def build(replay: Replay) -> Message:
        return {
            "type": "game_status",
            "game_id": replay.game_id,
            "seq": seq,
            "clocks": _clocks(),
            "players": _players(replay, here, gone),
        }

    return Expected(build, since)


def game_over(seq: int, since: float) -> Expected:
    def build(replay: Replay) -> Message:
        return {
            "type": "game_over",
            "game_id": replay.game_id,
            "outcome": _outcome(replay, seq),
        }

    return Expected(build, since)


def _past_move(replay: Replay, viewer: Viewer, seq: int) -> Message:
    return {
        "seq": seq,
        "origin": replay.moves[seq][1],
        "events": replay.events[seq][viewer],
    }


def _clocks() -> Message:
    return {"server_time": 0, "seats": []}


def _players(replay: Replay, connected: set[int], left: set[int]) -> list[Message]:
    return [
        {
            "type": "person",
            "seat": seat,
            "player": person,
            "connected": seat in connected,
            "control": {"type": "bot", "reason": "left"}
            if seat in left
            else {"type": "player"},
        }
        for seat, person in enumerate(replay.people)
    ]


def _outcome(replay: Replay, seq: int) -> Message | None:
    if replay.states[seq]["phase"]["type"] != "finished":
        return None
    return {"ending": "won", "ratings": [], "rematch_room_id": None}


# --- The text ----------------------------------------------------------------


def text_of(expected: Expected, replay: Replay, server_time: int | None) -> str:
    """The exact text: the keys of the contract in its order, and no spaces."""
    message = dict(expected.build(replay))
    if server_time is not None:
        message["clocks"] = {**message["clocks"], "server_time": server_time}
    name = "".join(word.capitalize() for word in message["type"].split("_"))
    ordered = in_contract_order(
        message, {"$ref": f"socket.schema.json#/$defs/Server{name}"}, ""
    )
    return json.dumps(ordered, separators=(",", ":"))


@functools.cache
def _definitions(file: str) -> dict[str, Any]:
    definitions: dict[str, Any] = json.loads((CONTRACTS / file).read_text())["$defs"]
    return definitions


def in_contract_order(value: Any, schema: Any, file: str) -> Any:
    """Return the value with its keys in the order of the contract."""
    while "$ref" in schema:
        other_file, _, path = schema["$ref"].partition("#/$defs/")
        file = other_file or file
        schema = _definitions(file)[path]
    options = schema.get("oneOf") or schema.get("anyOf")
    if options:
        if value is None:
            return None
        if len(options) == 2 and {"type": "null"} in options:
            option = next(o for o in options if o != {"type": "null"})
        else:
            option = next(o for o in options if _tag(o, file) == value["type"])
        return in_contract_order(value, option, file)
    if isinstance(value, dict):
        properties = schema["properties"]
        assert value.keys() <= properties.keys(), value.keys() - properties.keys()
        return {
            key: in_contract_order(value[key], properties[key], file)
            for key in properties
            if key in value
        }
    if isinstance(value, list):
        return [in_contract_order(item, schema["items"], file) for item in value]
    return value


def _tag(schema: Any, file: str) -> Any:
    """The ``type`` that tells one option from the others."""
    while "$ref" in schema:
        other_file, _, path = schema["$ref"].partition("#/$defs/")
        file = other_file or file
        schema = _definitions(file)[path]
    tag = schema["properties"]["type"]
    return tag.get("const") or tag["enum"][0]
