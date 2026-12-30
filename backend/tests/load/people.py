"""People at the tables: players and spectators, each with a socket of their own that
behaves as the browser's does (contracts/socket.md): it waits before it connects again,
watches the same game, and sends a move without an answer again, with the same id.

A player decides with ``choose`` (mostly the engine's bot, now and then an offer, a bluff
or another choice of their own), thinks for a while, and sends the move. The clock of
every measurement is ``time.monotonic``, which all processes of a machine share.
"""

from __future__ import annotations

import asyncio
import json
import random
import time
import uuid
from contextlib import suppress
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed, InvalidHandshake, InvalidMessage

from tests.e2e import engine
from tests.e2e.player import choose
from tests.e2e.table import COLOURS, let_play, start_game, watch_game
from tests.e2e.transcript import PROTOCOL
from tests.load.server import ORIGIN

if TYPE_CHECKING:
    import httpx
    from websockets.asyncio.client import ClientConnection

    from tests.load.maker import Maker

# How long people think before each move, in seconds: the median. With these a game makes
# a move every 3 to 4 s and one of about 400 moves (75 to 85 turns) lasts about 25 minutes.
# Colonist.io says that its games last 14 to 17 minutes on average, with those of two
# people among them, and other sources say 30 to 60 for four. So this is on the fast side.
_THINK_S = {
    "roll_first": 2.0,
    "roll_dice": 1.5,
    "place_settlement": 7.0,
    "place_road": 2.5,
    "discard": 6.0,
    "move_robber": 4.0,
    "steal": 2.0,
    "offer_trade": 5.0,
    "accept_trade": 2.5,
    "decline_trade": 2.5,
    "propose_trade": 5.0,
    "confirm_trade": 2.0,
    "cancel_offer": 6.0,  # They wait for answers first.
    "end_turn": 2.5,
}
_OTHER_S = 3.5  # Build, buy, play a card, trade with the supply.
# The time of a person varies this much (sigma of a log-normal), up to a limit that keeps
# it below the clocks: a time-out would be a move of the server.
_SPREAD = 0.6
_LONGEST_S = 20.0
_TURN_S = 90
# Each player has trouble with the line this often: a phone that wakes up, a tunnel.
_TROUBLE_EVERY_S = 300.0
# At most one every 3 s counts (WS-LIMIT-1), by the clock of the server.
_REACT_EVERY_S, _BETWEEN_REACTIONS_S = 60.0, 4.0
_BACK_IN_THE_SEAT_S = 3.0
# After a game they look at the result, and then play again.
_BETWEEN_GAMES_S = (8.0, 25.0)

# WS-CONN-1, WS-CONN-2, WS-MOVE-8.
_FIRST_WAIT_S, _LONGEST_WAIT_S = 0.5, 10.0
_ANSWER_S = 10.0
_SILENCE_S, _PONG_S = 15.0, 5.0
_TRY_AGAIN_S = (1.0, 2.0, 4.0)
# Games start somewhere in the middle, so that all stages are there at any moment.
_MOST_MOVES_BEFORE = 250

_REACTIONS = [
    *({"type": "phrase", "key": key} for key in ("hello", "nice_move", "your_turn")),
    *({"type": "emote", "key": key} for key in ("laugh", "surprised", "applause")),
]
_LOST = (OSError, ConnectionClosed, InvalidHandshake, InvalidMessage, TimeoutError)


def seats_of(number: int) -> tuple[int, int]:
    """People and bots of a game: of ten games, seven have 4 people, two have 3 people and
    a bot, and one has 2 people and 2 bots. Any first few have about the same mix."""
    return {3: (3, 1), 6: (2, 2), 8: (3, 1)}.get(number % 10, (4, 0))


def spectators_of(number: int) -> int:
    """One game in five has two spectators."""
    return 2 if number % 5 == 0 else 0


def _think_seconds(move: Any, rng: random.Random, hurry: float) -> float:
    median = _THINK_S.get(move["type"], _OTHER_S)
    return min(_LONGEST_S, median * rng.lognormvariate(0, _SPREAD)) / hurry


def _position(players: int, mode: str, rng: random.Random) -> Any:
    """A state from the middle of a game, played by the engine alone."""
    config = {"mode": mode, "colours": list(COLOURS[:players])}
    state = engine.new_game(config, rng.randbytes(192))
    for _ in range(rng.randrange(_MOST_MOVES_BEFORE)):
        seat = engine.view(state, None)["public"]["must_act"][0]
        move = engine.bot(engine.view(state, seat), rng.randbytes(8))
        after = engine.apply(state, seat, move, rng.randbytes(8))["state"]
        if after["phase"]["type"] == "finished":
            break
        state = after
    return state


@dataclass
class Guest:
    token: str
    user_id: str
    # Each person has an address of their own, as nginx would tell it.
    address: str
    # The server was busy, and asked to try again then.
    wait_until: float = 0.0

    @property
    def headers(self) -> dict[str, str]:
        return {
            "authorization": f"Bearer {self.token}",
            "x-forwarded-for": self.address,
        }


@dataclass
class _Pending:
    """A move without a final answer."""

    id: str
    text: str
    kind: str
    at: float = 0.0
    # The line broke meanwhile, so its time says nothing about the server.
    was_cut: bool = False
    answer: Any = None
    answered: asyncio.Event = field(default_factory=asyncio.Event)


class Viewer:
    """A person who follows the game of a table, with one socket at a time."""

    def __init__(self, table: Table, guest: Guest) -> None:
        self.table = table
        self.maker = table.maker
        self.rng = table.rng
        self.guest = guest
        self.game_id: str | None = None
        self.seq = -1
        self.changed = asyncio.Event()
        # The snapshot is there. Not while the page loads.
        self.is_open = asyncio.Event()
        self.over = asyncio.Event()
        self._socket: ClientConnection | None = None
        self._was_told_why = False
        self._wait_s = _FIRST_WAIT_S
        self._retry_after_s = 0.0
        # Set to cut the line on purpose: how, and how long they are away.
        self._cut: tuple[str, float] | None = None
        self._cutting = asyncio.Event()
        self._down_since: float | None = None
        self._sees_a_game = False

    # --- The socket ---------------------------------------------------------

    async def follow(self, game_id: str) -> None:
        """Watch this game in place of the last."""
        self.game_id, self.seq, self._sees_a_game = game_id, -1, False
        self.is_open.clear()
        self.over.clear()
        await self._write(watch_game(game_id))

    async def _write(self, message: Any) -> None:
        if self._socket is not None:
            with suppress(ConnectionClosed):  # `stay_connected` notices.
                text = message if isinstance(message, str) else json.dumps(message)
                await self._socket.send(text)

    async def stay_connected(self) -> None:
        while True:
            try:
                await self._open()
                reading = asyncio.create_task(self._read_on())
                cutting = asyncio.create_task(self._cutting.wait())
                try:
                    done, _ = await asyncio.wait(
                        [reading, cutting], return_when=asyncio.FIRST_COMPLETED
                    )
                finally:
                    reading.cancel()
                    cutting.cancel()
                    await asyncio.gather(reading, cutting, return_exceptions=True)
                if reading in done:
                    reading.result()
            except _LOST as lost:
                if not self._was_told_why:
                    self.maker.trouble(f"connection: {_name(lost)}")
            await self._line_is_down()

    async def _open(self) -> None:
        self._was_told_why = False
        self._retry_after_s = 0.0
        self._cutting.clear()
        self._cut = None
        async with self.maker.connecting:
            self._socket = await connect(
                self.maker.options.base_url.replace("http", "ws", 1) + "/ws",
                origin=ORIGIN,  # type: ignore[arg-type]
                additional_headers={"x-forwarded-for": self.guest.address},
                proxy=None,
                ping_interval=None,  # A browser only answers.
                open_timeout=_ANSWER_S,
            )
            hello = {
                "type": "hello",
                "protocol": PROTOCOL,
                "token": self.guest.token,
            }
            await self._socket.send(json.dumps(hello))
        if self.game_id is not None:
            self.seq = -1
            await self._write(watch_game(self.game_id))
        self.maker.count("sockets")

    async def _read_on(self) -> None:
        assert self._socket is not None
        while True:
            try:
                text = await asyncio.wait_for(self._socket.recv(), _SILENCE_S)
            except TimeoutError:
                await self._write({"type": "ping"})
                text = await asyncio.wait_for(self._socket.recv(), _PONG_S)
            self._hear(json.loads(text), time.monotonic())

    async def _line_is_down(self) -> None:
        self.is_open.clear()
        self.line_was_cut()
        socket, self._socket = self._socket, None
        now = time.monotonic()
        if self._cut is not None:
            how, away_s = self._cut
            if socket is not None:
                if how == "lost":
                    socket.transport.abort()
                elif how == "moved":
                    # The server still believes in the old one, and must replace it.
                    self.maker.leave_behind(socket)
                else:
                    self.maker.in_background(socket.close())
            await asyncio.sleep(away_s)
            return
        # For the time without a game: only what they did not cause themselves, and only
        # if they saw one. A spectator may still wait for theirs to open.
        if self._sees_a_game:
            self._down_since = self._down_since or now
        if socket is not None:
            self.maker.in_background(socket.close())
        wait_s = max(self._retry_after_s, self._wait_s * self.rng.uniform(0.75, 1.25))
        self._wait_s = min(_LONGEST_WAIT_S, self._wait_s * 2)
        await asyncio.sleep(wait_s)

    def cut(self, how: str, away_s: float) -> None:
        if self.is_open.is_set():
            self._cut = (how, away_s)
            self._cutting.set()

    def line_was_cut(self) -> None:
        pass

    def _hear(self, message: Any, now: float) -> None:
        kind = message["type"]
        if kind == "closing":
            self._was_told_why = True
            self._retry_after_s = message["retry_after_ms"] / 1000
            self.maker.trouble(f"closing: {message['reason']}")
            return
        if kind == "error":
            self.maker.trouble(f"error: {message['code']} about {message['about']}")
            if message["about"] == "watch":
                self.not_shown(message["code"])
            return
        if message.get("game_id") != self.game_id:
            return
        if kind in ("seat_snapshot", "spectator_snapshot"):
            if self.seq >= 0:
                self.maker.trouble("a snapshot that nobody asked for")
            self._wait_s = _FIRST_WAIT_S
            if self._down_since is not None:
                self.maker.write("back", self._down_since, now)
                self._down_since = None
            self.seq = message["seq"]
            self.show(message, now)
            self._sees_a_game = True
            self.is_open.set()
            if message["outcome"] is not None:
                self.over.set()
        elif kind in ("seat_update", "spectator_update"):
            if self.seq < 0 or message["seq"] <= self.seq:
                return
            if message["seq"] != self.seq + 1:
                self.maker.trouble("a gap in the updates")
                self.seq = -1
                self.maker.in_background(self._write(watch_game(self.game_id or "")))
                return
            self.seq = message["seq"]
            self.show(message, now)
        elif kind == "game_over":
            self.over.set()
        else:
            self.hear_more(message, now)
        self.changed.set()

    def show(self, message: Any, now: float) -> None:
        raise NotImplementedError

    def hear_more(self, message: Any, now: float) -> None:
        pass

    def not_shown(self, code: str) -> None:
        if code != "not_found":  # WS-WATCH-5: ask again, 1 s later.
            self.maker.in_background(self._ask_again())

    async def _ask_again(self) -> None:
        await asyncio.sleep(1)
        if not self.is_open.is_set() and self.game_id is not None:
            await self._write(watch_game(self.game_id))


class Player(Viewer):
    def __init__(self, table: Table, guest: Guest, seat: int) -> None:
        super().__init__(table, guest)
        self.seat = seat
        self.view: Any = None
        self.has_bot = False
        self._pending: _Pending | None = None
        # When this screen showed the latest moves.
        self._saw: dict[int, float] = {}

    def show(self, message: Any, now: float) -> None:
        self.view = message["view"]
        seq = message["seq"]
        if message["type"] == "seat_snapshot":
            self._saw = {}
            self._read_players(message["players"])
            if self._pending and self._pending.at and not self._pending.answer:
                self.maker.count("moves sent again")
                self.maker.in_background(self._write(self._pending.text))
        else:
            self.table.was_shown(self.game_id or "", seq, now, message["origin"])
        self._saw[seq] = now
        self._saw.pop(seq - 50, None)
        self._finish_pending()

    def hear_more(self, message: Any, now: float) -> None:
        match message["type"]:
            case "game_status":
                self._read_players(message["players"])
            case "move_accepted" | "move_rejected":
                pending = self._pending
                if pending is not None and pending.id == message["client_move_id"]:
                    pending.answer = (message, now)
                    self._finish_pending()

    def _read_players(self, players: Any) -> None:
        control = players[self.seat]["control"]
        if control["type"] == "bot" and not self.has_bot:
            self.maker.trouble(f"a bot took a seat: {control['reason']}")
        self.has_bot = control["type"] == "bot"

    def line_was_cut(self) -> None:
        if self._pending is not None:
            self._pending.was_cut = True

    def _finish_pending(self) -> None:
        """A move ends with its answer and, if it counted, with its sight (WS-MOVE-3)."""
        pending = self._pending
        if pending is None or pending.answer is None or pending.answered.is_set():
            return
        message, answered_at = pending.answer
        if message["type"] == "move_accepted":
            seq = message["seq"]
            if self.seq < seq:
                return
            seen_at = min((at for s, at in self._saw.items() if s >= seq), default=0)
            self.maker.write(
                "move",
                *(self.game_id, seq, pending.at, answered_at, seen_at),
                *(pending.kind, pending.was_cut, pending.id),
            )
        pending.answered.set()

    # --- The person ---------------------------------------------------------

    def _may_have_something_to_do(self) -> bool:
        if self.view is None or self.has_bot or self.over.is_set():
            return False
        public = self.view["public"]
        if self.seat in public["must_act"]:
            return True
        phase = public["phase"]
        return phase["type"] == "main" and phase["trade"]["offer"] is not None

    def _decide(self) -> Any:
        if not self._may_have_something_to_do():
            return None
        return choose(self.view, self.rng)

    async def play(self) -> None:
        while True:
            self.changed.clear()
            if self.has_bot and not self.over.is_set():
                await asyncio.sleep(_BACK_IN_THE_SEAT_S)
                await self.is_open.wait()
                if self.has_bot:
                    await self._write({"type": "resume_play", "game_id": self.game_id})
                    await self.changed.wait()
                continue
            game_id, seq = self.game_id, self.seq
            move = self._decide()
            if move is None:
                await self.changed.wait()
                continue
            hurry = self.maker.options.hurry
            await asyncio.sleep(_think_seconds(move, self.rng, hurry))
            await self.is_open.wait()
            if (self.game_id, self.seq) != (game_id, seq):
                # Something happened meanwhile: they answer to what they see now.
                move = self._decide()
            if move is not None:
                await self._send(move)

    async def _send(self, move: Any) -> None:
        move_id = str(uuid.uuid4())
        message = {
            "type": "move",
            "game_id": self.game_id,
            "expected_seq": self.seq,
            "client_move_id": move_id,
            "move": move,
        }
        pending = _Pending(move_id, json.dumps(message), move["type"])
        self._pending = pending
        try:
            pending.at = time.monotonic()
            await self._write(pending.text)
            for wait_s in (*_TRY_AGAIN_S, None):
                await self._until_answered(pending)
                again = self._read_answer(pending)
                if not again:
                    return
                if wait_s is None:
                    break
                await asyncio.sleep(wait_s)
                pending.answer = None
                pending.answered.clear()
                await self._write(pending.text)
            self.maker.trouble("a move given up after four failures")
            await self.follow(self.game_id or "")
        finally:
            self._pending = None

    async def _until_answered(self, pending: _Pending) -> None:
        while True:
            try:
                await asyncio.wait_for(pending.answered.wait(), _ANSWER_S)
                return
            except TimeoutError:
                if self.is_open.is_set():
                    self.maker.trouble("no answer to a move in 10 s")
                    self.cut("silent", 0)

    def _read_answer(self, pending: _Pending) -> bool:
        """Tell whether the server asks for the same move again."""
        message, now = pending.answer
        if message["type"] == "move_accepted":
            return False
        why = message["rejection"]
        code = why["error"]["code"] if why["type"] == "rules" else why["reason"]
        self.maker.write("refused", now, code, pending.at, pending.id)
        return code in ("rate_limited", "server_error")

    async def react(self) -> None:
        while True:
            await asyncio.sleep(
                _BETWEEN_REACTIONS_S + self.rng.expovariate(1 / _REACT_EVERY_S)
            )
            if self.is_open.is_set() and not self.over.is_set():
                reaction = self.rng.choice(_REACTIONS)
                message = {"type": "react", "game_id": self.game_id}
                await self._write({**message, "reaction": reaction})
                self.maker.count("reactions")

    async def have_trouble(self) -> None:
        """Now and then the page loads again, the line drops for a while, or the phone
        changes to another network and the old connection stays."""
        while True:
            await asyncio.sleep(self.rng.expovariate(1 / _TROUBLE_EVERY_S))
            how = self.rng.choice(("reload", "lost", "moved"))
            away_s = min(40.0, self.rng.lognormvariate(1.4, 0.8))
            self.maker.count(f"lines {how}")
            self.cut(how, away_s if how == "lost" else 0.3)


class Spectator(Viewer):
    """Watches one game of the table after the other, each a minute late."""

    def __init__(self, table: Table, guest: Guest) -> None:
        super().__init__(table, guest)
        self.codes: asyncio.Queue[str] = asyncio.Queue()

    def show(self, message: Any, now: float) -> None:
        if message["type"] == "spectator_update":
            shown = self.table.shown_at(self.game_id or "", message["seq"])
            if shown is not None:
                self.maker.write("late", now, now - shown)

    def not_shown(self, code: str) -> None:
        super().not_shown(code)
        if code == "not_found":
            self.over.set()

    async def play(self) -> None:
        while True:
            code = await self.codes.get()
            answer = await self.maker.ask(self.guest, "POST", "/rooms/watch", code=code)
            if answer is None:
                continue
            if answer["opens_in_ms"] is not None:
                await asyncio.sleep(answer["opens_in_ms"] / 1000 + 1)
            await self.follow(answer["game_id"])
            await self.over.wait()


class Table:
    """People who play one game after another."""

    def __init__(self, maker: Maker, number: int, guests: list[Guest]) -> None:
        self.maker = maker
        self.rng = random.Random(number)
        self.number = number
        people, self.bots = seats_of(number)
        self.players = [
            Player(self, guest, seat) for seat, guest in enumerate(guests[:people])
        ]
        self.spectators = [Spectator(self, guest) for guest in guests[people:]]
        self._mode = "fixed" if number % 2 else "variable"
        self._first_game: str | None = None
        self._position: Any = None
        self._shown: dict[tuple[str, int], float] = {}
        self._origins: dict[tuple[str, int], str] = {}
        self._new: set[tuple[str, int]] = set()

    def prepare(self) -> None:
        """Find a position from the middle of a game. A game with spectators begins at the
        beginning, in a room: they see the stored moves played again."""
        if not self.spectators and self.number < self.maker.options.rooms_from:
            size = len(self.players) + self.bots
            self._position = _position(size, self._mode, self.rng)

    def _store_first_game(self) -> str:
        """Only when they sit down: a server that lost a process, or starts again, looks
        after every running game, and its bots would play one that waits."""
        game_id = start_game(
            self.maker.db,
            [*(p.guest.user_id for p in self.players), *[None] * self.bots],
            self._mode,
            self._position,
            turn_seconds=_TURN_S,
        )
        self.maker.db.execute(
            "UPDATE game_seats SET bot_level = 'hard' "
            "WHERE game_id = %s AND bot_level IS NOT NULL",
            (game_id,),
        )
        return game_id

    # --- What the players saw -----------------------------------------------

    def was_shown(self, game_id: str, seq: int, now: float, origin: Any) -> None:
        key = (game_id, seq)
        self._shown[key] = now
        self._origins[key] = origin["type"] if isinstance(origin, dict) else origin
        self._new.add(key)

    def shown_at(self, game_id: str, seq: int) -> float | None:
        return self._shown.get((game_id, seq))

    def save_shown(self) -> None:
        """When the last of the players saw each move. Later lines win."""
        new, self._new = self._new, set()
        for key in new:
            self.maker.write("shown", *key, self._shown[key], self._origins[key])

    # --- Their evening ------------------------------------------------------

    async def play(self) -> None:
        await asyncio.sleep(self.rng.uniform(0, 8))  # Not all of them at once.
        everybody = [*self.players, *self.spectators]
        async with asyncio.TaskGroup() as tasks:
            for viewer in everybody:
                tasks.create_task(viewer.stay_connected())
                tasks.create_task(viewer.play())
            for player in self.players:
                tasks.create_task(player.react())
                tasks.create_task(player.have_trouble())
            game_id = None
            if self._position is not None:
                game_id = await asyncio.to_thread(self._store_first_game)
                self._first_game = game_id
                await self._watch_all(game_id)
                await asyncio.to_thread(let_play, self.maker.db, game_id)
            while True:
                if game_id is None:
                    game_id = await self._start_one()
                    await self._watch_all(game_id)
                self.maker.write("game", time.monotonic(), "begins", game_id)
                await self.players[0].over.wait()
                self.maker.write("game", time.monotonic(), "ends", game_id)
                if game_id != self._first_game:  # That one has no beginning.
                    self._look_at_the_result(game_id)
                await asyncio.sleep(self.rng.uniform(*_BETWEEN_GAMES_S))
                game_id = None

    def _look_at_the_result(self, game_id: str) -> None:
        """Everybody opens the summary, and one of them the replay."""
        for player in self.players:
            path = f"/games/{game_id}/statistics"
            self.maker.in_background(self.maker.ask(player.guest, "GET", path))
        path = f"/games/{game_id}/replay?from_seq=0&limit=100"
        self.maker.in_background(self.maker.ask(self.players[-1].guest, "GET", path))

    async def _watch_all(self, game_id: str) -> None:
        old = {id_ for id_, _ in self._shown} - {self.players[0].game_id, game_id}
        self._shown = {k: v for k, v in self._shown.items() if k[0] not in old}
        self._origins = {k: v for k, v in self._origins.items() if k in self._shown}
        for player in self.players:
            await player.follow(game_id)

    async def _start_one(self) -> str:
        """Make a room, let everybody in and start, over HTTP, until it works."""
        while True:
            game_id = await self._try_to_start()
            if game_id is not None:
                return game_id
            wait_s = self.players[0].guest.wait_until - time.monotonic()
            if wait_s > 0:  # They read that many people play, and wait.
                await asyncio.sleep(wait_s + self.rng.uniform(0, 5))
                continue
            self.maker.trouble("a game could not be started")
            await asyncio.sleep(3)

    async def _try_to_start(self) -> str | None:
        ask, host = self.maker.ask, self.players[0].guest
        others = [player.guest for player in self.players[1:]]
        # The answer to the last start may have been lost.
        running = await ask(host, "GET", "/games?status__in=running&left=false")
        if running and running["items"]:
            return str(running["items"][0]["id"])
        room = await ask(
            *(host, "POST", "/rooms"),
            board=self._mode,
            players=len(self.players) + self.bots,
            turn_seconds=_TURN_S,
            bots="hard" if self.bots else None,
        )
        if room is None:
            return None
        path = f"/rooms/{room['room_id']}"
        if self.spectators:
            await ask(host, "PUT", f"{path}/spectators", allowed=True)
        for guest in others:
            await ask(guest, "POST", "/rooms/join", code=room["code"])
            await ask(guest, "PUT", f"{path}/ready", ready=True)
        for seat in range(len(self.players), len(self.players) + self.bots):
            await ask(host, "PUT", f"{path}/seats/{seat}/bot", level="hard")
        if await ask(host, "POST", f"{path}/start") is None:
            return None
        for spectator in self.spectators:
            spectator.codes.put_nowait(room["code"])
        return str(room["room_id"])


def _name(error: BaseException) -> str:
    if isinstance(error, ConnectionClosed):
        return f"closed with code {error.rcvd.code if error.rcvd else 'none'}"
    return type(error).__name__


def new_guest(api: httpx.Client, rng: random.Random) -> Guest:
    address = f"{rng.randint(11, 126)}.{rng.randrange(256)}.{rng.randrange(256)}.7"
    headers = {"x-forwarded-for": address}
    answer = api.post("/auth/guest", json={}, headers=headers)
    answer.raise_for_status()
    guest = Guest(answer.json()["id"], "", address)
    me = api.get("/users/me", headers=guest.headers)
    me.raise_for_status()
    guest.user_id = me.json()["id"]
    return guest
