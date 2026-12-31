"""Play a finished game again, exactly: every state from its stored start and moves.

**Exact or not at all.** The last state must have the same bytes as the stored one.
If it does not, or this server has no engine for the rules version of the game, there is
no replay (``ReplayNotAvailableError``) instead of a wrong one.

**Running games come first.** A game has hundreds of moves, and all of them would hold the
event loop for half a second. So ``Replay`` works in a thread, one at a time in each
process. The engine lets go of the interpreter at every call, so a move of a running game
never waits for more than a part of one step. What it does cost is a processor, and a full
machine makes every move slow. So it takes small breaks, and no game is counted by several
processes at once (``shared.py``). The numbers: ``backend/AGENTS.md``, "History".

A finished game never changes, so the last few replays are kept in memory.
"""

import asyncio
import json
import time
import uuid
from collections import OrderedDict
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from loguru import logger
from pydantic import Secret

from app.core.config import settings
from app.engine import (
    Applied,
    EngineFault,
    apply_move,
    first_state,
    knows_rules,
    view,
)
from app.engine.contract import Config, ExpansionChoice, Move, PublicEvent, State, View
from app.modules.games.models import MoveOrigin
from app.modules.history.exceptions import ReplayNotAvailableError
from app.modules.history.shared import SharedStatistics
from app.modules.history.statistics import Statistics, count

if TYPE_CHECKING:
    from app.modules.history.shared import Entry

# About 2 MB each.
_KEPT_REPLAYS = 8
# Playing a game again: so many moves, and then a break for everything else.
_MOVES_AT_ONCE = 4
_BREAK_S = 0.001


@dataclass(frozen=True)
class StoredMove:
    seat: int
    origin: MoveOrigin
    move: Move
    entropy: Secret[bytes]


@dataclass(frozen=True)
class StoredGame:
    """What the database has of a finished game."""

    rules_version: int
    config: Config
    expansion: ExpansionChoice | None
    entropy: Secret[bytes]
    final_state: Secret[State]
    moves: Sequence[StoredMove]


@dataclass(frozen=True)
class _Step:
    origin: MoveOrigin | None  # None: the start.
    state: bytes = field(repr=False)
    # By viewer: a seat, or None for everybody else.
    events: dict[int | None, bytes] = field(repr=False)


def _to_bytes(value: Any) -> bytes:
    """As the engine writes it: compact, with the keys in the order they came."""
    return json.dumps(value, separators=(",", ":")).encode()


class Replay:
    """Every state of a finished game. Only ``steps`` shows them, to one viewer.

    ``of`` and ``steps`` take long: call them in a thread, with ``Replays.turn``.
    """

    def __init__(
        self,
        rules_version: int,
        steps: list[_Step],
        public_events: Sequence[Iterable[PublicEvent]],
        *,
        has_expansion: bool,
    ) -> None:
        self.rules_version = rules_version
        self._steps = steps
        self.statistics: Statistics = count(
            self._view(0, None)["public"],
            public_events,
            self._view(self.last_seq, None)["public"],
            self._points_after() if has_expansion else None,
        )

    @property
    def last_seq(self) -> int:
        return len(self._steps) - 1

    @classmethod
    def of(cls, game: StoredGame) -> "Replay | None":
        """Play the game again. None: it does not end as the stored one did."""
        start = first_state(
            game.rules_version, game.config, game.expansion, game.entropy
        )
        if isinstance(start, EngineFault):
            raise ReplayNotAvailableError()  # The engine has raised the alert.
        state = start.state
        steps = [_Step(None, _to_bytes(state.get_secret_value()), {})]
        public_events: list[Any] = []
        for number, stored in enumerate(game.moves, 1):
            if number % _MOVES_AT_ONCE == 0:
                time.sleep(_BREAK_S)
            applied = apply_move(
                game.rules_version, state, stored.seat, stored.move, stored.entropy
            )
            if isinstance(applied, EngineFault):
                raise ReplayNotAvailableError()
            if not isinstance(applied, Applied):
                return None
            state = applied.state
            events = {
                delivery["seat"] if delivery["type"] == "seat" else None: delivery[
                    "events"
                ]
                for delivery in applied.deliveries
            }
            public_events.append(events[None])
            steps.append(
                _Step(
                    stored.origin,
                    _to_bytes(state.get_secret_value()),
                    {viewer: _to_bytes(seen) for viewer, seen in events.items()},
                )
            )
        if steps[-1].state != _to_bytes(game.final_state.get_secret_value()):
            return None
        return cls(
            game.rules_version,
            steps,
            public_events,
            has_expansion=game.expansion is not None,
        )

    def _points_after(self) -> list[list[int]]:
        """The points that everybody saw after each move. It asks the engine as often as
        the replay did, so it takes the same breaks."""
        points: list[list[int]] = []
        for seq in range(1, len(self._steps)):
            if seq % _MOVES_AT_ONCE == 0:
                time.sleep(_BREAK_S)
            players = self._view(seq, None)["public"]["players"]
            points.append([player["public_points"] for player in players])
        return points

    def steps(self, first: int, limit: int, seat: int | None) -> Iterator[bytes]:
        """What this viewer saw, or would have seen: their own view and events only.
        Each is a ``ReplayStep`` in JSON."""
        for seq in range(first, min(first + limit, len(self._steps))):
            step = self._steps[seq]
            origin = _to_bytes(step.origin)
            events = step.events[seat] if step.events else b"[]"
            yield b'{"seq":%d,"origin":%b,"events":%b,"view":%b}' % (
                seq,
                origin,
                events,
                _to_bytes(self._view(seq, seat)),
            )

    def _view(self, seq: int, seat: int | None) -> View:
        seen = view(
            self.rules_version,
            Secret(json.loads(self._steps[seq].state)),
            {"type": "spectator"} if seat is None else {"type": "seat", "seat": seat},
        )
        if isinstance(seen, EngineFault):
            raise ReplayNotAvailableError()
        return seen


class Replays:
    """The last replays that somebody asked this process for."""

    def __init__(self) -> None:
        # None: this game cannot be played again. Trying it once is enough.
        self._kept: OrderedDict[uuid.UUID, Replay | None] = OrderedDict()
        self._shared = SharedStatistics(settings.SHARED_FOLDER)
        # Held while a replay works, by whoever makes it or reads it.
        self.turn = asyncio.Lock()

    def find(self, game_id: uuid.UUID) -> Replay | None:
        """Return a kept replay. None: make it with ``make``."""
        if game_id not in self._kept:
            return None
        self._kept.move_to_end(game_id)
        replay = self._kept[game_id]
        if replay is None:
            raise ReplayNotAvailableError()
        return replay

    async def find_statistics(self, game_id: uuid.UUID) -> Statistics | None:
        """The numbers of a game that this process or another one has counted. None: count
        it with ``count``."""
        if (replay := self.find(game_id)) is not None:
            return replay.statistics
        return await asyncio.to_thread(self._shared.find, game_id)

    async def count(self, game_id: uuid.UUID, game: StoredGame) -> Statistics:
        """Count a game, or wait for another process that is at it."""

        def work(entry: "Entry") -> Statistics | Replay | None:
            return entry.read() or _play(entry, game_id, game)

        found = await self._work(game_id, game, work)
        if isinstance(found, Statistics):
            return found
        return self._keep(game_id, game, found).statistics

    async def make(self, game_id: uuid.UUID, game: StoredGame) -> Replay:
        def work(entry: "Entry") -> Replay | None:
            return _play(entry, game_id, game)

        return self._keep(game_id, game, await self._work(game_id, game, work))

    async def _work[T](
        self, game_id: uuid.UUID, game: StoredGame, work: Callable[["Entry"], T]
    ) -> T:
        if not knows_rules(game.rules_version):
            raise ReplayNotAvailableError()

        def in_turn() -> T:
            # All of it in one function: whoever asked may be gone before it ends, and the
            # others must get their turn.
            with self._shared.turn(game_id) as entry:
                return work(entry)

        return await asyncio.to_thread(in_turn)

    def _keep(
        self, game_id: uuid.UUID, game: StoredGame, replay: Replay | None
    ) -> Replay:
        self._kept[game_id] = replay
        if len(self._kept) > _KEPT_REPLAYS:
            self._kept.popitem(last=False)
        if replay is None:
            logger.bind(
                alert="replay_differs",
                game_id=str(game_id),
                rules_version=game.rules_version,
            ).error("The stored moves of a game no longer give its final state")
            raise ReplayNotAvailableError()
        return replay


def _play(entry: "Entry", game_id: uuid.UUID, game: StoredGame) -> Replay | None:
    replay = Replay.of(game)
    logger.info("game_played_again", game_id=str(game_id), moves=len(game.moves))
    if replay is not None:
        entry.write(replay.statistics)
    return replay


replays = Replays()
