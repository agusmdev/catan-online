"""The spectators of this process: each sees a game as it was a while ago (WS-HIDE-3).

They have nothing to do with ``Audiences``, where the players hear of a move at once.
Everything here comes from the ``game_trail`` and the stored moves, and the queries only
return what is older than ``spectating.lag``. So nothing newer is in reach of a mistake,
and a restart neither loses nor repeats anything.

Nor can spectators slow a move. Nothing here takes the lock of a game or a connection of
the players' pool. The first spectator of a game makes this process play it again, in
another thread and in small pieces; then each move is played once for all of them.
"""

import asyncio
import time
import uuid
from collections import deque
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from loguru import logger
from pydantic import Secret

from app.engine import Applied, EngineFault, apply_move, first_state
from app.engine.contract import State
from app.modules.games.spectating import MAX_SPECTATORS, delay_ms
from app.modules.play.clients import Client
from app.modules.play.connection import encode
from app.modules.play.dependencies import gallery_repository
from app.modules.play.gallery_repository import PastGame, PastMove, TrailItem
from app.modules.play.game_messages import (
    EngineBrokenError,
    events_of,
    players_of,
    view_of,
    write_move,
)
from app.modules.play.messages import GamePlayer, RequestError
from app.modules.play.news import MoveTold, origin_seen

if TYPE_CHECKING:
    from app.engine.contract import Config
    from app.modules.play.messages import Clocks, GameOutcome

_LOOK_EVERY_S = 0.25
_FAILED_S = 1.0
# Sockets, over all games of this process.
_MOST_WATCHERS = 200
# A game that nobody watches any more stays ready for this long: a reload is cheap.
_KEEP_S = 30.0
_RECENT_MOVES = 30  # As in ``Audiences``.
# Playing a game again: so many moves, and then a pause for everything else.
_MOVES_AT_ONCE = 10
_PAUSE_S = 0.005


class Stage:
    """One game as its spectators see it now."""

    def __init__(
        self, past: PastGame, state: Secret[State], recent: deque[dict[str, Any]]
    ) -> None:
        self._id = past.game.id
        self._rules_version = past.game.rules_version or 0
        self._state = state
        self._recent = recent
        self._seq = len(past.moves)
        self._view = view_of(self._rules_version, state, None)
        self._clocks: Clocks = {"server_time": 0, "seats": []}
        self._players = _players_at_start(past)
        self._outcome: GameOutcome | None = None
        self.last_entry = 0
        for entry in past.trail:
            for item in entry.news:
                self._note(item)
            self.last_entry = entry.id
        self.watchers: set[Client] = set()
        self.empty_since = time.monotonic()

    def snapshot(self) -> str:
        now = int(time.time() * 1000) - delay_ms()
        message: Any = {
            "type": "spectator_snapshot",
            "game_id": str(self._id),
            "seq": self._seq,
            "ranked": False,
            "view": self._view,
            "clocks": {
                "server_time": max(now, self._clocks["server_time"]),
                "seats": [] if self._outcome else self._clocks["seats"],
            },
            "players": self._players,
            "recent": list(self._recent),
            "outcome": self._outcome,
            "delay_ms": delay_ms(),
        }
        return encode(message)

    def go_on(self, entry: TrailItem) -> None:
        """Show everybody here what one change of the game told."""
        messages: list[Any] = []
        for item in entry.news:
            if item["type"] == "move":
                messages += self._play(item, entry.move)
            else:
                messages.append(item["message"])
            self._note(item)
        self.last_entry = entry.id
        texts = [encode(message) for message in messages]
        for client in self.watchers:
            for text in texts:
                client.connection.send_text(text)

    def _play(self, item: dict[str, Any], move: PastMove | None) -> list[Any]:
        seq = item["seq"]
        if move is None or seq != self._seq + 1:
            raise EngineBrokenError("a gap in the trail of a game")
        applied = _apply(self._rules_version, self._state, move)
        self._state, self._seq = applied.state, seq
        self._view = view_of(self._rules_version, applied.state, None)
        told = MoveTold(
            item["origin"], events_of(applied), item["clocks"], item["over"]
        )
        self._recent.append(_recent_move(seq, item["origin"], applied))
        return list(write_move(self._id, seq, told, {None: self._view}).to_spectators)

    def _note(self, item: dict[str, Any]) -> None:
        """Keep what a snapshot shows besides the view."""
        message = item["message"] if item["type"] == "say" else item
        if "clocks" in message:
            self._clocks = message["clocks"]
        if "players" in message:
            self._players = message["players"]
        over = message if message["type"] == "game_over" else message.get("over")
        if over:
            self._outcome = over["outcome"]


class Gallery:
    def __init__(
        self,
        changed: Callable[[], None],
        watchers_elsewhere: Callable[[uuid.UUID], set[uuid.UUID]],
    ) -> None:
        # Tells the other processes who watches.
        self._changed = changed
        self._watchers_elsewhere = watchers_elsewhere
        self._stages: dict[uuid.UUID, Stage] = {}
        # One game at a time is played again from its beginning.
        self._opening = asyncio.Lock()

    # --- Read ---------------------------------------------------------------

    def people(self, game_id: uuid.UUID) -> set[uuid.UUID]:
        """Who watches the game, through any server process."""
        stage = self._stages.get(game_id)
        here = {client.user_id for client in stage.watchers} if stage else set()
        return here | self._watchers_elsewhere(game_id)

    # --- Watch --------------------------------------------------------------

    async def watch(self, client: Client, game_id: uuid.UUID) -> bool:
        """Show the game to somebody who may see it (``PlayRepository.role``). False:
        too many do."""
        if not self._has_room(client, game_id):
            return False
        stage = self._stages.get(game_id) or await self._open(game_id)
        # Others may have come meanwhile. From here on nothing waits.
        if stage is None or not self._has_room(client, game_id):
            return False
        stage.watchers.add(client)
        client.watches = game_id
        client.connection.send_text(stage.snapshot())
        return True

    def leave(self, client: Client) -> None:
        game_id, client.watches = client.watches, None
        stage = self._stages.get(game_id) if game_id else None
        if stage is not None:
            stage.watchers.discard(client)
            stage.empty_since = time.monotonic()

    def _has_room(self, client: Client, game_id: uuid.UUID) -> bool:
        people = self.people(game_id) | {client.user_id}
        sockets = sum(len(stage.watchers) for stage in self._stages.values())
        return len(people) <= MAX_SPECTATORS and sockets < _MOST_WATCHERS

    async def _open(self, game_id: uuid.UUID) -> Stage | None:
        async with self._opening:
            if (stage := self._stages.get(game_id)) is not None:
                return stage
            async with gallery_repository() as repo:
                past = await repo.past(game_id)
            if past is None:
                return None
            state, recent = await asyncio.to_thread(_play_again, past)
            stage = self._stages[game_id] = Stage(past, state, recent)
            return stage

    def _dismiss(self, client: Client, code: RequestError) -> None:
        """The contract has no message for "you may not watch any more". An answer to
        `watch` that comes late is the closest: the socket follows nothing."""
        self.leave(client)
        client.connection.send({"type": "error", "code": code, "about": "watch"})
        self._changed()

    # --- Go on --------------------------------------------------------------

    async def run(self) -> None:
        """Show what has become old enough, for ever."""
        took = 0.0
        while True:
            # A slow database must not have to answer this without a pause.
            await asyncio.sleep(max(_LOOK_EVERY_S, took))
            began = time.monotonic()
            try:
                await self._go_on()
            except Exception:
                # Usually an outage. The trail is still there afterwards.
                logger.exception("gallery_failed")
                await asyncio.sleep(_FAILED_S)
            took = time.monotonic() - began

    async def _go_on(self) -> None:
        kept_from = time.monotonic() - _KEEP_S
        for game_id, stage in list(self._stages.items()):
            if not stage.watchers and stage.empty_since < kept_from:
                del self._stages[game_id]
        if not self._stages:
            return
        # Whoever comes during the queries was asked for at the door.
        before = {id_: set(stage.watchers) for id_, stage in self._stages.items()}
        after = {id_: stage.last_entry for id_, stage in self._stages.items()}
        async with gallery_repository() as repo:
            allowed = await repo.allowed(list(before))
            entries = await repo.trail(after)
        for game_id, clients in before.items():
            for client in clients:
                if client.watches == game_id and (
                    (game_id, client.user_id) not in allowed
                ):
                    self._dismiss(client, "not_found")
        for entry in entries:
            stage = self._stages.get(entry.game_id)
            if stage is None or entry.id <= stage.last_entry:
                continue
            try:
                stage.go_on(entry)
            except Exception:
                logger.exception("gallery_game_failed", game_id=str(entry.game_id))
                del self._stages[entry.game_id]
                for client in list(stage.watchers):
                    self._dismiss(client, "server_error")  # They ask again.
            await asyncio.sleep(0)


def _play_again(past: PastGame) -> tuple[Secret[State], deque[dict[str, Any]]]:
    """In a thread of its own: a long game takes a tenth of a second."""
    game: Any = past.game
    config: Config = game.config
    first = first_state(
        game.rules_version, config, game.expansion, game.initial_entropy
    )
    if isinstance(first, EngineFault):
        raise EngineBrokenError(first.kind)
    state = first.state
    recent: deque[dict[str, Any]] = deque(maxlen=_RECENT_MOVES)
    for seq, move in enumerate(past.moves, 1):
        if move.seq != seq:
            raise EngineBrokenError("a gap in the stored moves")
        applied = _apply(first.rules_version, state, move)
        state = applied.state
        recent.append(_recent_move(seq, move.origin, applied))
        if seq % _MOVES_AT_ONCE == 0:
            time.sleep(_PAUSE_S)
    return state, recent


def _apply(rules_version: int, state: Secret[State], move: PastMove) -> Applied:
    applied = apply_move(rules_version, state, move.seat, move.move, move.entropy)
    if not isinstance(applied, Applied):
        raise EngineBrokenError("a stored move cannot be played again")
    return applied


def _recent_move(seq: int, origin: str, applied: Applied) -> dict[str, Any]:
    events = events_of(applied)[None]
    return {"seq": seq, "origin": origin_seen(origin, events, None), "events": events}


def _players_at_start(past: PastGame) -> list[GamePlayer]:
    """Until the trail says who came: how they are by now is news."""
    players: list[Any] = players_of(past.game)
    return [
        {**player, "connected": False, "control": {"type": "player"}}
        if player["type"] == "person"
        else player
        for player in players
    ]
