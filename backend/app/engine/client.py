"""The five calls of the rules engine, typed. Import them from ``app.engine``.

A call never raises for something the engine did. It returns its result or:

- ``Refused``: the rules forbid the move. Tell the player who sent it.
- ``EngineFault``: we or the engine are broken. The player did nothing wrong, the
  state you hold is still the good one, and the fault is already logged as an alert.
  Store nothing and answer ``server_error``.

Call these functions directly from async code, without a thread: a call takes about
0.3 ms with its JSON, and a thread costs more than the engine itself
(backend/AGENTS.md, "Rules engine"). They also work from any thread.

``State`` is opaque. Store it and give it back; to know anything about a game, ask
for a ``view``.
"""

import json
import secrets
import threading
import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Literal, cast

from loguru import logger
from pydantic import Secret, TypeAdapter, ValidationError

from app.core import metrics
from app.engine import library
from app.engine.build import CURRENT_RULES_VERSION
from app.engine.contract import (
    ApplyOutput,
    BotLevel,
    BotOutput,
    Config,
    Delivery,
    EngineError,
    ExpansionChoice,
    LegalMoves,
    LegalOutput,
    Move,
    NewOutput,
    SeatView,
    State,
    View,
    Viewer,
    ViewOutput,
)

if TYPE_CHECKING:
    from app.engine.contract import (
        NewInput,
    )

FaultKind = Literal[
    "trap",  # the engine stopped halfway
    "bad_output",  # an answer that is not in the contract
    "invalid_input",  # it refused what only the server writes: state, seat, config
    "unknown_version",  # no library for the game's rules version
    "broken_library",  # the file is there but damaged, or cannot be loaded
]

metrics.expect_engine_faults(FaultKind)

# Entropy each call needs: O-RAND-3 and O-RAND-5.
_ENTROPY_BYTES = {"new_game": 192, "new_large_game": 416, "move": 8}
# With an expansion: more than any of them needs, because extra bytes are ignored
# (O-RAND-6). The engine says how many it needs (O-EXP-4).
_EXPANSION_ENTROPY_BYTES = {"new_game": 1024, "move": 256}
# A refusal with one of these is about data that no player sends.
_OUR_MISTAKES = {"invalid_input", "not_enough_entropy", "unsupported_rules_version"}
# No call can work until someone repairs the file.
_LIBRARY_FAULTS = {"unknown_version", "broken_library"}
# Blood warns that a trap may leak memory. prove.py measures none with Blood 0.0.23,
# so this is a safety net: even at 100 KB each, it would be 100 MB.
REPLACE_AFTER_TRAPS = 1000
# An engine that stays broken is asked again every few seconds, by /health and by
# every move. It alerts when it breaks and then once in this many seconds.
REPEAT_ALERT_AFTER = 3600

# Of rules version 1. A version with other shapes needs its own.
_OUTPUTS: dict[str, TypeAdapter[Any]] = {
    "engine_new": TypeAdapter(NewOutput),
    "engine_apply": TypeAdapter(ApplyOutput),
    "engine_view": TypeAdapter(ViewOutput),
    "engine_legal": TypeAdapter(LegalOutput),
    "engine_bot": TypeAdapter(BotOutput),
}


@dataclass(frozen=True)
class EngineFault:
    kind: FaultKind
    detail: str


@dataclass(frozen=True)
class Refused:
    error: EngineError


@dataclass(frozen=True)
class NewGame:
    """What to store when a game starts."""

    rules_version: int
    config: Config
    expansion: ExpansionChoice | None
    entropy: Secret[bytes]
    state: Secret[State]


@dataclass(frozen=True)
class Applied:
    state: Secret[State]
    # Send each only to the audience it names. They hold hidden cards, so they stay
    # out of the repr, and with it out of logs and tracebacks.
    deliveries: list[Delivery] = field(repr=False)


@dataclass(frozen=True)
class EngineHealth:
    # "degraded": it works, but it trapped so often that the process should be replaced
    # at the next quiet moment. "unavailable": no game can be played.
    status: Literal["ok", "degraded", "unavailable"]
    rules_version: int
    traps: int


def draw_entropy(
    use: Literal["new_game", "move"],
    expansion: ExpansionChoice | None = None,
    players: int = 4,
) -> Secret[bytes]:
    """Draw what one call needs from the operating system's secure source.

    Draw again for every call, also after a refused move. ``expansion`` is that of the
    game, and ``players`` matters for a new one only.
    """
    if expansion is not None:
        return Secret(secrets.token_bytes(_EXPANSION_ENTROPY_BYTES[use]))
    # 5 or 6 players have a larger board and deck to shuffle (O-BIG-3).
    is_large = use == "new_game" and players > 4
    return Secret(
        secrets.token_bytes(_ENTROPY_BYTES["new_large_game" if is_large else use])
    )


def knows_rules(rules_version: int) -> bool:
    """Tell whether this server can still play games of a rules version. Ask before
    you look at an old game: a call with an unknown version raises an alert. A damaged
    library counts as known, because it can be repaired.
    """
    try:
        library.load(rules_version)
    except library.UnknownVersionError:
        return False
    except (library.DamagedLibraryError, OSError, AttributeError):
        return True  # The next call says so, with its alert.
    return True


def new_game(
    config: Config, expansion: ExpansionChoice | None = None
) -> NewGame | EngineFault:
    """Make the first state of a game, on the current rules version.

    ``config`` has the board mode and the colour of each seat, seat 0 first; the
    number of colours is the number of players. ``expansion`` is the choice of the
    room, None for the base game.
    """
    entropy = draw_entropy("new_game", expansion, len(config["colours"]))
    return _new_game(CURRENT_RULES_VERSION, config, expansion, entropy)


def first_state(
    rules_version: int,
    config: Config,
    expansion: ExpansionChoice | None,
    entropy: Secret[bytes],
) -> NewGame | EngineFault:
    """Make the first state of a stored game again, to replay it."""
    return _new_game(rules_version, config, expansion, entropy)


def _new_game(
    version: int,
    config: Config,
    expansion: ExpansionChoice | None,
    entropy: Secret[bytes],
    *,
    probe: bool = False,
) -> NewGame | EngineFault:
    call: NewInput = {"config": config, "entropy": entropy.get_secret_value().hex()}
    if expansion is not None:  # The base game does not have the key (O-EXP-2).
        call["expansion"] = expansion
    answer = _call(version, "engine_new", dict(call), probe=probe)
    if isinstance(answer, EngineFault):
        return answer
    if isinstance(answer, Refused):
        return _unexpected(version, "engine_new", answer, probe=probe)
    return NewGame(version, config, expansion, entropy, Secret(answer["state"]))


def apply_move(
    rules_version: int,
    state: Secret[State],
    seat: int,
    move: Move,
    entropy: Secret[bytes],
) -> Applied | Refused | EngineFault:
    """Play a move. ``rules_version`` is the game's; ``seat`` is the session's.

    ``move`` must have passed ``TypeAdapter(Move)``. Store ``entropy`` with it.
    """
    answer = _call(
        rules_version,
        "engine_apply",
        {
            "state": state.get_secret_value(),
            "seat": seat,
            "move": move,
            "entropy": entropy.get_secret_value().hex(),
        },
    )
    if isinstance(answer, (EngineFault, Refused)):
        return answer
    return Applied(Secret(answer["state"]), answer["deliveries"])


def view(
    rules_version: int, state: Secret[State], viewer: Viewer
) -> View | EngineFault:
    """Return what this seat, or a spectator, may see. The only way out for a state."""
    answer = _call(
        rules_version,
        "engine_view",
        {"state": state.get_secret_value(), "viewer": viewer},
    )
    if isinstance(answer, EngineFault):
        return answer
    if isinstance(answer, Refused):
        return _unexpected(rules_version, "engine_view", answer)
    return cast("View", answer["view"])


def legal_moves(rules_version: int, seat_view: SeatView) -> LegalMoves | EngineFault:
    """Return what the seat of this view may do now."""
    answer = _call(rules_version, "engine_legal", {"view": seat_view})
    if isinstance(answer, EngineFault):
        return answer
    if isinstance(answer, Refused):
        return _unexpected(rules_version, "engine_legal", answer)
    return cast("LegalMoves", answer["legal"])


def bot_move(
    rules_version: int, seat_view: SeatView, level: BotLevel
) -> Move | None | EngineFault:
    """Return what a bot in the seat of this view does now. None: nothing.

    It is never None while the seat is in ``must_act``. The entropy is the bot's own:
    that of the move would tell it its dice.
    """
    answer = _call(
        rules_version,
        "engine_bot",
        {
            "view": seat_view,
            "level": level,
            "entropy": draw_entropy("move").get_secret_value().hex(),
        },
    )
    if isinstance(answer, EngineFault):
        return answer
    if isinstance(answer, Refused):
        return _unexpected(rules_version, "engine_bot", answer)
    return cast("Move | None", answer["move"])


def check_health() -> EngineHealth:
    """Start a throwaway game, to know that this process can run the engine."""
    config = Config(mode="fixed", colours=["blue", "red", "orange", "white"])
    entropy = Secret(bytes(_ENTROPY_BYTES["new_game"]))
    game = _new_game(CURRENT_RULES_VERSION, config, None, entropy, probe=True)
    status: Literal["ok", "degraded", "unavailable"] = "ok"
    if isinstance(game, EngineFault):
        status = "unavailable"
    elif library.traps.count >= REPLACE_AFTER_TRAPS:
        status = "degraded"
    if status != "unavailable":
        _outages.end("probe", CURRENT_RULES_VERSION)
    return EngineHealth(status, CURRENT_RULES_VERSION, library.traps.count)


def _call(
    rules_version: int, export: str, call: dict[str, Any], *, probe: bool = False
) -> dict[str, Any] | Refused | EngineFault:
    """Return the "ok" answer, a refusal the player caused, or a logged fault."""

    def fault(kind: FaultKind, detail: str) -> EngineFault:
        return _alert(rules_version, export, EngineFault(kind, detail), probe=probe)

    try:
        engine = library.load(rules_version)
    except library.UnknownVersionError as exc:
        return fault("unknown_version", str(exc))
    except (library.DamagedLibraryError, OSError, AttributeError) as exc:
        return fault("broken_library", str(exc))
    _outages.end("library", rules_version)
    try:
        data = json.dumps(call, separators=(",", ":"), allow_nan=False).encode()
    except (TypeError, ValueError, RecursionError) as exc:
        return fault("invalid_input", f"not JSON: {type(exc).__name__}")
    answer = engine.call(export, data)
    if isinstance(answer, library.Trap):
        return fault("trap", f"code {answer.code}, {answer.message}")
    if isinstance(answer, library.WrongLength):
        return fault("bad_output", f"impossible length {answer.length}")
    try:
        output = _OUTPUTS[export].validate_json(answer)
    except ValidationError as exc:
        # Where and what, never the value: it may be a hidden card.
        first = exc.errors(include_input=False, include_url=False)[0]
        return fault("bad_output", f"{first['type']} at {first['loc']}")
    if output["type"] == "ok":
        return cast("dict[str, Any]", output)
    error: EngineError = output["error"]
    if error["code"] in _OUR_MISTAKES:
        return fault("invalid_input", f"{error['code']}, rule {error['rule']}")
    return Refused(error)


def _unexpected(
    rules_version: int, export: str, answer: Refused, *, probe: bool = False
) -> EngineFault:
    # Only a move can break a rule.
    detail = f"unexpected refusal {answer.error['code']}"
    fault = EngineFault("bad_output", detail)
    return _alert(rules_version, export, fault, probe=probe)


class _Outages:
    """What stays broken: a library that cannot be loaded, or a failing /health."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        # What and which rules version, to the kind of fault and its last alert.
        self._open: dict[tuple[str, int], tuple[FaultKind, float]] = {}

    def is_news(self, what: str, rules_version: int, kind: FaultKind) -> bool:
        """Tell whether to alert: it just broke, in a new way, or long ago."""
        now = time.monotonic()
        with self._lock:
            last = self._open.get((what, rules_version))
            if last and last[0] == kind and now - last[1] < REPEAT_ALERT_AFTER:
                return False
            self._open[what, rules_version] = (kind, now)
            return True

    def end(self, what: str, rules_version: int) -> None:
        if (what, rules_version) not in self._open:
            return
        with self._lock:
            ended = self._open.pop((what, rules_version), None)
        if ended:
            logger.bind(
                alert="engine_recovered", fault=ended[0], rules_version=rules_version
            ).info("The rules engine works again (rules version {})", rules_version)


_outages = _Outages()


def _alert(
    rules_version: int, export: str, fault: EngineFault, *, probe: bool
) -> EngineFault:
    """Log a fault. Alerts filter on ``alert``; Sentry gets every ERROR line.

    Every fault of a game is logged: each one is a player with a problem. What stays
    broken is logged when it breaks and then rarely.
    """
    metrics.engine_failed(fault.kind)
    lasting = "library" if fault.kind in _LIBRARY_FAULTS else "probe" if probe else None
    if lasting and not _outages.is_news(lasting, rules_version, fault.kind):
        return fault
    logger.bind(
        alert="engine_fault",
        fault=fault.kind,
        export=export,
        rules_version=rules_version,
        traps=library.traps.count,
        replace_process=library.traps.count >= REPLACE_AFTER_TRAPS,
    ).error(
        "engine_fault: {} in {} (rules version {}): {}",
        fault.kind,
        export,
        rules_version,
        fault.detail,
    )
    return fault
