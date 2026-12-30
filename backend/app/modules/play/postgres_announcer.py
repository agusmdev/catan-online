"""News of a game for the viewers of every server process, with LISTEN and NOTIFY.

The transaction of a change sends a note, so whoever hears it can read the change, and
all processes hear the notes of a game in the order of its commits. That is also when the
process that made the change tells its own viewers: there is one order, everywhere.

A note names the move, but never shows it: it has the ``seq`` and what everyone may know.
A process with viewers of the game reads the stored move, once for all of them, and plays
it again on the state it knows. The engine gives the same result every time.
"""

import asyncio
import itertools
import json
import uuid
import weakref
from collections.abc import AsyncGenerator, Awaitable, Callable, Iterable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from functools import partial
from typing import Any

import asyncpg
from loguru import logger
from pydantic import Secret

from app.core import metrics
from app.engine import Applied, apply_move
from app.engine.contract import State
from app.modules.games import Game
from app.modules.play.announcer import Tell
from app.modules.play.audiences import Audiences, Follower
from app.modules.play.dependencies import game_service, play_service
from app.modules.play.game_messages import (
    EngineBrokenError,
    events_of,
    view_of,
    write_move,
)
from app.modules.play.line import MAX_NOTE_BYTES, Line, Note, write
from app.modules.play.news import MOST_PLAYERS, MoveTold, News, for_everyone, seat_taken
from app.modules.play.quick_games import Announcement, announcing, ends_now

# A note comes back in a millisecond. Do not wait for ever on a line that hangs.
_HEARD_S = 5.0
_CATCH_UP_AT_ONCE = 4
_TRY_AGAIN_S = 1.0
# Above this, look for games that nobody watches any more. A state takes about 50 KB.
_MOST_KNOWN = 200

_MOVES = """
SELECT m.game_id, m.seq, m.seat, m.move, m.entropy
FROM game_moves m
JOIN unnest($1::uuid[], $2::int[], $3::int[]) AS w(game_id, after, until)
  ON m.game_id = w.game_id AND m.seq > w.after AND m.seq <= w.until
"""

# Gives every socket of this process that follows a game a new snapshot.
CatchUp = Callable[[uuid.UUID], Awaitable[None]]
Moves = dict[tuple[uuid.UUID, int], asyncpg.Record]


@dataclass(frozen=True)
class _Known:
    """A game as it is after everything heard so far."""

    seq: int
    rules_version: int
    state: Secret[State]


@dataclass(eq=False)
class _Change:
    """What this process does to a game, until it hears its own note."""

    number: int
    news: list[News] = field(default_factory=list)
    # The sockets whose snapshot shows the game after this change.
    readers: list[Follower] = field(default_factory=list)
    known: _Known | None = None
    # Whether a transaction took the note. Without one it is sent afterwards.
    is_noted: bool = False
    # Its entry in the trail for the spectators, and whether the game ended with it.
    entry: int | None = None
    has_ended: bool = False
    heard: asyncio.Future[None] | None = None

    def has_entry(self, entry: int) -> None:
        self.entry = entry


class _Tell:
    def __init__(self, change: _Change, audiences: Audiences, game_id: uuid.UUID):
        self._change = change
        self._audiences = audiences
        self._game_id = game_id

    def __call__(self, news: News) -> None:
        self._change.news.append(news)

    def viewers(self) -> set[int | None]:
        return self._audiences.viewers(self._game_id)


class PostgresAnnouncer:
    def __init__(self, name: str, audiences: Audiences, line: Line) -> None:
        self._name = name
        self._audiences = audiences
        self._line = line
        # ``Tables.catch_up``. The tables need the announcer first.
        self.catch_up: CatchUp | None = None
        self._numbers = itertools.count(1)
        self._changes: dict[int, _Change] = {}
        self._known: dict[uuid.UUID, _Known] = {}
        self._notes: list[Note] = []
        self._arrived = asyncio.Event()
        # Changes that the players here know of, and the database not yet.
        self._told: list[tuple[uuid.UUID, _Change]] = []
        self._told_some = asyncio.Event()
        self._lost: dict[uuid.UUID, asyncio.Task[None]] = {}
        self._catching_up = asyncio.Semaphore(_CATCH_UP_AT_ONCE)
        # The changes of one game wait here for each other, not in the database, where
        # each would hold a connection.
        self._turns: weakref.WeakValueDictionary[uuid.UUID, asyncio.Lock] = (
            weakref.WeakValueDictionary()
        )

    # --- Tell ---------------------------------------------------------------

    @asynccontextmanager
    async def changing(self, game_id: uuid.UUID) -> AsyncGenerator[Tell]:
        turn = self._turns.get(game_id) or asyncio.Lock()
        self._turns[game_id] = turn
        change = _Change(next(self._numbers))
        try:
            async with turn:
                before = announcing.set(partial(self._note, game_id, change))
                try:
                    yield _Tell(change, self._audiences, game_id)
                finally:
                    announcing.reset(before)
            metrics.move_committed(change.news)
            if change.news and not change.is_noted:
                # There was no transaction, such as for a reaction.
                note = self._write(game_id, change)
                await self._line.send([json.loads(note)])
        except BaseException:
            # If it was stored after all, this process hears of it like the others.
            self._changes.pop(change.number, None)
            raise
        if change.heard is not None:
            try:
                await asyncio.wait_for(change.heard, _HEARD_S)
                metrics.move_delivered(change.news)
            except TimeoutError:
                logger.warning("own_note_not_heard", game_id=str(game_id))

    def _note(
        self, game_id: uuid.UUID, change: _Change, games: Iterable[Game]
    ) -> Announcement | None:
        """What the transaction announces when it commits."""
        change.is_noted = True
        change.readers = self._audiences.claim(game_id)
        if not change.news and not change.readers:
            return None
        trail = None
        for game in games:
            if game.id == game_id and game.state is not None:
                state: Secret[Any] = game.state
                change.known = _Known(game.seq, game.rules_version or 0, state)
                if game.spectators_allowed:
                    trail = _trail_of(game_id, change.news)
                    change.has_ended = ends_now(game)
        return Announcement(self._write(game_id, change), trail, change.has_entry)

    def _write(self, game_id: uuid.UUID, change: _Change) -> str:
        if self._line.is_up:
            self._changes[change.number] = change
            change.heard = asyncio.get_running_loop().create_future()
        note: Note = {
            "kind": "game",
            "from": self._name,
            "number": change.number,
            "game": str(game_id),
            "news": [_shorten(news) for news in change.news],
        }
        text = write(note)
        if len(text) > MAX_NOTE_BYTES:
            text = write({**note, "news": [{"type": "look"}]})
        return text

    # --- Hear ---------------------------------------------------------------

    def hear(self, note: Note) -> None:
        self._notes.append(note)
        self._arrived.set()

    def broken(self) -> None:
        """Nothing more comes. ``restored`` makes up for it."""
        self._notes.clear()
        self._known.clear()
        changes, self._changes = self._changes, {}
        for change in changes.values():
            _set_heard(change)

    def restored(self) -> None:
        """Anything may have happened: show everybody their game again (WS-WATCH-4)."""
        for game_id in self._audiences.games():
            self._look_again(game_id)

    async def run(self) -> None:
        """Pass on what the line brings, in its order, for ever."""
        while True:
            await self._arrived.wait()
            self._arrived.clear()
            notes, self._notes = self._notes, []
            moves = await self._read_moves(notes)
            if len(self._known) > _MOST_KNOWN:
                self._forget_unwatched()
            for note in notes:
                try:
                    self._pass_on(note, moves)
                except Exception:
                    logger.exception("game_note_failed")
                    self._look_again(uuid.UUID(note["game"]))

    async def store_told(self) -> None:
        """Store when the players were told what spectators see later, for ever. It is no
        part of a move, so nobody waits for it."""
        while True:
            await self._told_some.wait()
            self._told_some.clear()
            told, self._told = self._told, []
            try:
                for game_id, change in told:
                    if change.has_ended:  # What HTTP says about the end counts too.
                        async with (
                            game_service() as games,
                            games.locked(game_id) as locked,
                        ):
                            locked.end_was_told()
                async with play_service() as play:
                    await play.repo.store_told(
                        [(game_id, change.entry or 0) for game_id, change in told]
                    )
            except Exception:
                # They stay later than they were, which harms nobody.
                logger.exception("told_not_stored")

    def _forget_unwatched(self) -> None:
        watched = set(self._audiences.games())
        self._known = {id_: k for id_, k in self._known.items() if id_ in watched}

    def _pass_on(self, note: Note, moves: Moves) -> None:
        game_id = uuid.UUID(note["game"])
        mine = note["from"] == self._name
        change = self._changes.pop(note["number"], None) if mine else None
        if change is None:
            self._pass_on_from_others(game_id, note["news"], moves)
            return
        try:
            for reader in change.readers:
                if reader.waiting is not None:
                    reader.waiting.clear()  # Its snapshot shows all of that.
            if change.known is not None and self._audiences.viewers(game_id):
                self._known[game_id] = change.known
            for news in change.news:
                self._deliver(news)
            if change.entry is not None:
                self._told.append((game_id, change))
                self._told_some.set()
        finally:
            _set_heard(change)

    def _pass_on_from_others(
        self, game_id: uuid.UUID, items: list[Note], moves: Moves
    ) -> None:
        if not self._audiences.viewers(game_id):
            self._known.pop(game_id, None)
            return
        for item in items:
            match item["type"]:
                case "move":
                    self._play_again(game_id, item, moves)
                case "say":
                    message, leaver = item["message"], item["leaver"]
                    self._deliver(for_everyone(game_id, MOST_PLAYERS, message, leaver))
                case "taken":
                    self._deliver(seat_taken(game_id, item["seat"], item["number"]))
                case _:
                    self._look_again(game_id)

    def _play_again(self, game_id: uuid.UUID, item: Note, moves: Moves) -> None:
        known, seq = self._known.get(game_id), item["seq"]
        if known is not None and seq <= known.seq:
            return
        row = moves.get((game_id, seq))
        if known is None or row is None or seq != known.seq + 1:
            self._look_again(game_id)
            return
        applied = apply_move(
            known.rules_version,
            known.state,
            row["seat"],
            json.loads(row["move"]),
            Secret(row["entropy"]),
        )
        if not isinstance(applied, Applied):
            raise EngineBrokenError("a stored move cannot be played again")
        self._known[game_id] = _Known(seq, known.rules_version, applied.state)
        told = MoveTold(
            item["origin"], events_of(applied), item["clocks"], item["over"]
        )
        views = {
            viewer: view_of(known.rules_version, applied.state, viewer)
            for viewer in self._audiences.viewers(game_id)
        }
        self._deliver(write_move(game_id, seq, told, views))
        metrics.move_delivered_elsewhere(item.get("received"))

    def _deliver(self, news: News) -> None:
        if not self._audiences.deliver(news):
            self._look_again(news.game_id)

    async def _read_moves(self, notes: list[Note]) -> Moves:
        """Read the moves of other processes that somebody here must see."""
        until: dict[uuid.UUID, int] = {}
        for note in notes:
            if note["from"] == self._name and note["number"] in self._changes:
                continue
            for item in note["news"]:
                game_id = uuid.UUID(note["game"])
                if item["type"] == "move" and game_id in self._known:
                    until[game_id] = item["seq"]
        until = {id_: seq for id_, seq in until.items() if self._audiences.viewers(id_)}
        if not until:
            return {}
        after = [self._known[game_id].seq for game_id in until]
        try:
            rows = await self._line.fetch(
                _MOVES, list(until), after, list(until.values())
            )
        except (OSError, asyncpg.PostgresError, asyncpg.InterfaceError):
            logger.warning("moves_not_read", games=len(until))
            return {}  # Their viewers get a snapshot.
        return {(row["game_id"], row["seq"]): row for row in rows}

    # --- Look again ---------------------------------------------------------

    def _look_again(self, game_id: uuid.UUID) -> None:
        """Somebody here may have missed something: everybody gets a new snapshot."""
        self._known.pop(game_id, None)
        if game_id not in self._lost:
            self._lost[game_id] = asyncio.create_task(self._show_again(game_id))

    async def _show_again(self, game_id: uuid.UUID) -> None:
        try:
            while self.catch_up is not None and self._audiences.viewers(game_id):
                try:
                    async with self._catching_up:
                        await self.catch_up(game_id)
                    return
                except Exception:
                    logger.exception("catch_up_failed", game_id=str(game_id))
                    await asyncio.sleep(_TRY_AGAIN_S)
        finally:
            del self._lost[game_id]


def _trail_of(
    game_id: uuid.UUID, news: Iterable[News]
) -> tuple[uuid.UUID, int | None, str] | None:
    """What spectators will see of a change, if it says anything to them."""
    told = [item for item in news if item.taken is None]
    seqs = [item.seq for item in told if item.seq is not None]
    if len(seqs) > 1:
        raise ValueError("One transaction, one move")
    text = json.dumps([_shorten(item) for item in told], separators=(",", ":"))
    return (game_id, seqs[0] if seqs else None, text) if told else None


def _shorten(news: News) -> Note:
    """What another process needs to write these news itself."""
    if news.move is not None:
        return {
            "type": "move",
            "seq": news.seq,
            "origin": news.move.origin,
            "clocks": news.move.clocks,
            "over": news.move.over,
            "received": metrics.received_at(),
        }
    if news.taken is not None:
        taken = news.taken
        return {"type": "taken", "seat": taken.seat, "number": taken.watch_number}
    # The same for everyone, so a spectator's copy has no secret.
    (message,) = news.to_spectators
    return {"type": "say", "message": message, "leaver": news.leaver}


def _set_heard(change: _Change) -> None:
    if change.heard is not None and not change.heard.done():
        change.heard.set_result(None)
