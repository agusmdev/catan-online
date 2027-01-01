"""A game with a socket in every seat, and maybe spectators, played to the end."""

from __future__ import annotations

import gc
import json
import random
import secrets
import threading
import time
import uuid
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

from tests.e2e import engine, transcript
from tests.e2e.helpers import create_game
from tests.e2e.player import cards, choose, kinds_of
from tests.e2e.stack import spectator_delay

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Sequence

    from tests.e2e.sockets import SocketClient
    from tests.e2e.stack import Database

COLOURS = ("blue", "red", "orange", "white", "green", "brown")
MAX_MOVES = 5000

# A seat, or None for the spectator.
Viewer = int | None


def start_game(
    db: Database,
    user_ids: Sequence[str | None],
    mode: str = "variable",
    state: Any = None,
    spectators: Sequence[str] = (),
    expansion: Any = None,
    **columns: Any,
) -> str:
    """Store a new running game, made by the engine, and return its id.

    ``state`` starts it in another position. Such a game cannot be replayed, and so not
    be watched. ``spectators`` are people who opened its link to watch.
    """
    if spectators:
        # Long enough ago to be watched at once.
        started_at = datetime.now(UTC) - timedelta(minutes=1)
        columns = {"spectators_allowed": True, "started_at": started_at, **columns}
    config = {"mode": mode, "colours": list(COLOURS[: len(user_ids)])}
    entropy = secrets.token_bytes(
        1024 if expansion else 416 if len(user_ids) > 4 else 192
    )
    state = state or engine.new_game(config, entropy, expansion)
    if expansion:
        columns = {"expansion": json.dumps(expansion), **columns}
    game_id = create_game(
        db,
        *user_ids,
        players=len(user_ids),
        board=mode,
        config=json.dumps(config),
        initial_entropy=entropy,
        state=json.dumps(state),
        awaited_seats=engine.view(state, None)["public"]["must_act"],
        **columns,
    )
    for seat, colour in enumerate(config["colours"]):
        db.execute(
            "UPDATE game_seats SET colour = %s WHERE game_id = %s AND seat = %s",
            (colour, game_id, seat),
        )
    for user_id in spectators:
        db.execute(
            "INSERT INTO game_spectators (game_id, user_id) VALUES (%s, %s)",
            (game_id, user_id),
        )
    return game_id


def wait_for_spectators() -> None:
    """Until whoever watches now sees everything that happened before."""
    # The server looks four times a second. The rest is for a busy machine.
    time.sleep(spectator_delay() + 1.5)


NO_CARDS = {
    "type": "rules",
    "error": {"code": "not_enough_cards", "rule": "O-TRADE-6"},
}
REPLACED = {
    "type": "closing",
    "reason": "replaced",
    "action": "stop",
    "retry_after_ms": 0,
}


def let_play(db: Database, game_id: str) -> None:
    """Tell the server that the game started, as the start of a room does."""
    db.execute("UPDATE games SET deadline = now() WHERE id = %s", (game_id,))


def pass_time(db: Database, game_id: str, seconds: float) -> None:
    """Make every stored deadline of the game come this much earlier."""
    db.execute(
        """
        WITH game AS (
            UPDATE games SET deadline = deadline - %(by)s, empty_since = empty_since - %(by)s
            WHERE id = %(id)s RETURNING id
        )
        UPDATE game_seats SET clock_deadline = clock_deadline - %(by)s,
            grace_starts_at = grace_starts_at - %(by)s,
            grace_ends_at = grace_ends_at - %(by)s
        FROM game WHERE game_id = game.id
        """,
        {"by": timedelta(seconds=seconds), "id": game_id},  # type: ignore[arg-type]
    )


_garbage = threading.Lock()
# How many tables of this process need it off now: ``whole_games.py`` plays several at once.
_need_it_off = 0


@contextmanager
def _without_garbage_stops() -> Iterator[None]:
    """The audit compares when a player and a spectator got a move. To look for garbage
    stops this process for up to 0.6 s, and a message that a player got meanwhile would
    seem to come that much later."""
    global _need_it_off
    with _garbage:
        _need_it_off += 1
        gc.disable()
    try:
        yield
    finally:
        with _garbage:
            _need_it_off -= 1
            if not _need_it_off:
                gc.enable()


class Table:
    """Sockets that all follow one game. It knows only what they received.

    It also writes down what each of them should receive (``socket.script``), for
    ``audit.py``.
    """

    def __init__(
        self,
        game_id: str,
        players: list[SocketClient],
        spectator: SocketClient | None = None,
        seed: int = 0,
    ) -> None:
        self.game_id = game_id
        self.players = players
        # Those who watch without a seat. They hear of everything later, so nobody waits
        # for them: ``catch_up`` does, when the test wants to know what they got.
        self.late: list[SocketClient] = []
        # Who sits in each seat, if the caller wants to remember.
        self.users: list[Any] = []
        self.rng = random.Random(seed)
        self.seq = 0
        self.views: dict[int, Any] = {}
        # Every socket that ever followed the game, and as whom.
        self.sockets: list[tuple[Viewer, SocketClient]] = []
        self._following: dict[int, SocketClient] = {}
        # Opens another socket for a viewer. With it, they change tabs in mid-game.
        self.reopen: Callable[[int], SocketClient] | None = None
        # From sending a move until the last viewer got the update.
        self.seconds_per_move: list[float] = []
        # How long it took to cancel a bluff after its refusal, and after nothing: the
        # others must not be able to tell the two apart.
        self.cancel_after_refusal: list[float] = []
        self.cancel_after_nothing: list[float] = []
        # Players who left for good; a bot plays for them. Whoever comes back is one more
        # spectator, with a new socket.
        self.left: set[int] = set()
        # Leaves the game for a seat, over HTTP.
        self.leave_game: Callable[[int], None] | None = None
        # What HTTP shows a seat about the game. A refused bluff must not change it.
        self.look: Callable[[int], str] | None = None
        # Seconds to think before each move.
        self.pace = 0.0
        if spectator is not None:
            self.watch_late(spectator)
        for seat, socket in enumerate(players):
            self.watch(seat, socket)

    @property
    def viewers(self) -> dict[int, SocketClient]:
        """Everybody who sees the game as it is now."""
        return {
            seat: socket
            for seat, socket in enumerate(self.players)
            if seat not in self.left
        }

    @property
    def phase(self) -> Any:
        return self.views[0]["public"]["phase"]

    def _expect(self, expected: transcript.Expected) -> None:
        """All viewers will get this."""
        for socket in [*self._following.values(), *self.late]:
            socket.script.append(expected)

    def watch_late(self, socket: SocketClient) -> dict[str, Any]:
        """Watch without a seat. Nothing may have happened for as long as the delay, or
        the script does not know what the snapshot shows."""
        socket.stop_reading()
        since = time.time() - spectator_delay() - 1
        socket.send(watch_game(self.game_id))
        snapshot = socket.receive("spectator_snapshot")
        socket.script.append(
            transcript.snapshot(None, self.seq, self._following, since, self.left)
        )
        if socket not in self.late:
            self.sockets.append((None, socket))
            self.late.append(socket)
        socket.read_along()
        return snapshot

    def catch_up(self) -> None:
        """Wait until the spectators have everything, and nothing else follows."""
        for socket in self.late:
            deadline = time.monotonic() + spectator_delay() + 10
            while len(socket.received) < len(socket.script):
                if time.monotonic() > deadline:
                    break  # ``audit`` says what is missing.
                time.sleep(0.02)
            socket.stop_reading()
            socket.ping()

    def watch(self, viewer: int, socket: SocketClient) -> dict[str, Any]:
        """Follow the game from a seat, with a new socket or an old one."""
        since = time.time()
        old = self._following.get(viewer)
        if old is not None and old is not socket:
            old.script.append(transcript.fixed(REPLACED, since))
        self._following[viewer] = socket
        if old is not socket:
            self.sockets.append((viewer, socket))
        self.players[viewer] = socket

        socket.send(watch_game(self.game_id))
        snapshot = socket.receive("seat_snapshot")
        self.seq = snapshot["seq"]
        connected = list(self._following)
        socket.script.append(transcript.snapshot(viewer, self.seq, connected, since))
        self.views[viewer] = snapshot["view"]
        if old is None:
            self._expect(transcript.status(self.seq, connected, since))
        return snapshot

    def message(self, move: dict[str, Any], **changes: Any) -> dict[str, Any]:
        return {
            "type": "move",
            "game_id": self.game_id,
            "expected_seq": self.seq,
            "client_move_id": str(uuid.uuid4()),
            "move": move,
            **changes,
        }

    def play(self, seat: int, move: dict[str, Any]) -> dict[str, Any]:
        """Send a legal move, and wait until every viewer has its update."""
        message = self.message(move)
        since, started = time.time(), time.perf_counter()
        self.players[seat].send(message)
        self.collect(self.seq + 1, since, mover=seat)
        self.seconds_per_move.append(time.perf_counter() - started)
        accepted = {
            "type": "move_accepted",
            "game_id": self.game_id,
            "client_move_id": message["client_move_id"],
            "seq": self.seq,
        }
        self.players[seat].script.append(transcript.fixed(accepted, since))
        assert self.players[seat].receive("move_accepted") == accepted
        return message

    def collect(
        self, seq: int, since: float | None = None, mover: int | None = None
    ) -> dict[int, dict[str, Any]]:
        """Read the update ``seq`` of every seat. That of the ``mover`` first: with two
        servers theirs tells it first, and ``arrived`` is when a message is read."""
        since = since or time.time()
        updates = {}
        for viewer, socket in sorted(self.viewers.items(), key=lambda v: v[0] != mover):
            updates[viewer] = update = socket.receive("seat_update")
            assert update["seq"] == seq, f"viewer {viewer} got {update['seq']}"
            socket.script.append(transcript.update(viewer, seq, since))
            self.views[viewer] = update["view"]
        for socket in self.late:
            socket.script.append(transcript.update(None, seq, since))
        self.seq = seq
        if self.phase["type"] == "finished":
            self._expect(transcript.game_over(seq, since))
        return updates

    def refuse(self, seat: int, move: dict[str, Any]) -> dict[str, Any]:
        """Send a move that must not count, and return the rejection."""
        self.players[seat].send(self.message(move))
        return self.players[seat].receive("move_rejected")["rejection"]

    def step(self) -> None:
        """Let one player do something: an answer to an offer, or the next move."""
        if self.rng.random() < 0.06:
            self._watch_again()
        if self.rng.random() < 0.08 and self.bluff():
            return
        must_act = self.views[0]["public"]["must_act"]
        others = [seat for seat in self.views if seat not in must_act]
        for seat in [*self.rng.sample(others, len(others)), *must_act]:
            move = choose(self.views[seat], self.rng)
            if move is not None:
                self.play(seat, move)
                return
        raise AssertionError(f"nobody can move in {self.phase}")

    def _watch_again(self) -> None:
        """Somebody asks for the game again in mid-game, in this tab or in a new one."""
        viewer = self.rng.choice(list(self.viewers))
        old = self.viewers[viewer]
        if self.reopen is None or self.rng.random() < 0.5:
            self.watch(viewer, old)
            return
        self.watch(viewer, self.reopen(viewer))
        assert old.closing() == REPLACED
        old.close()

    def bluff(self, *, always_confirm: bool = False) -> bool:
        """Offer what the seat does not have. Half of the time, confirm it too: the
        server refuses, and nobody else may notice anything. False: not possible now."""
        phase = self.phase
        if phase["type"] != "main" or phase["trade"]["offer"] is not None:
            return False
        active = phase["turn"]["active"]
        # In the second part of a paired turn nobody trades with people (R-BIG-10).
        if len(self.players) > 4 and not engine.legal(self.views[active])["limit"]:
            return False
        hands = {seat: view["own"]["resources"] for seat, view in self.views.items()}
        deals = [
            (give, get, seat)
            for give in kinds_of(self.views[active])
            for get in kinds_of(self.views[active])
            for seat in hands
            if seat != active
            and give != get
            and not hands[active].get(give)
            and hands[seat].get(get)
        ]
        if not deals:
            return False
        give, get, partner = self.rng.choice(deals)
        terms = {"give": cards(**{give: 1}), "get": cards(**{get: 1})}
        self.play(active, {"type": "offer_trade", **terms})
        turn = phase["turn"]["number"]
        self.play(partner, {"type": "accept_trade", "turn": turn, **terms})
        times = self.cancel_after_nothing
        other = self.rng.choice([seat for seat in hands if seat != active])
        before = self.look(other) if self.look else ""
        if always_confirm or self.rng.random() < 0.5:
            times = self.cancel_after_refusal
            self._confirm_a_bluff(active, {"seat": partner, **terms})
        # Also after nothing, so that the time to cancel can be compared.
        if self.look and (after := self.look(other)) != before:
            raise AssertionError(f"HTTP shows the refusal: {before} became {after}")
        self.play(active, {"type": "cancel_offer"})
        times.append(self.seconds_per_move[-1])
        return True

    def _confirm_a_bluff(self, seat: int, terms: dict[str, Any]) -> None:
        since = time.time()
        message = self.message({"type": "confirm_trade", **terms})
        self.players[seat].send(message)
        refusal = {
            "type": "move_rejected",
            "game_id": self.game_id,
            "client_move_id": message["client_move_id"],
            "rejection": NO_CARDS,
        }
        self.players[seat].script.append(transcript.fixed(refusal, since))
        assert self.players[seat].receive("move_rejected") == refusal

    def leave(self, seat: int, come_back: Callable[[], SocketClient]) -> None:
        """A player leaves for good, and watches the rest of the game as a stranger."""
        assert self.leave_game is not None
        since = time.time()
        self.leave_game(seat)
        self.left.add(seat)
        connected = [s for s in self._following if s != seat]
        self._expect(transcript.status(self.seq, connected, since, self.left))
        # The status is the last that the old socket gets, but for an answer of its own.
        self._following.pop(seat).ping()
        del self.views[seat]

        returns = come_back()
        wait_for_spectators()
        assert self.watch_late(returns)["seq"] == self.seq

    @_without_garbage_stops()
    def play_beside_a_bot(self, bot_moves: int) -> None:
        """Play on until the bot of a player who left has moved, and is not due again.
        Nobody offers a trade: a bot would answer when it likes."""
        for _ in range(MAX_MOVES):
            must_act = self.views[0]["public"]["must_act"]
            if self.phase["type"] == "finished":
                return
            if self.left & set(must_act):
                since = time.time()
                self.collect(self.seq + 1, since)
                bot_moves -= 1
            elif bot_moves <= 0:
                return
            else:
                move = choose(self.views[must_act[0]], self.rng)
                if move is None or move["type"] == "offer_trade":
                    move = {"type": "end_turn"}
                self.play(must_act[0], move)
        raise AssertionError("the bot never moved")

    @_without_garbage_stops()
    def play_until(self, done: Callable[[Table], bool]) -> None:
        for _ in range(MAX_MOVES):
            if done(self):
                return
            if self.pace:
                time.sleep(self.rng.uniform(0, 2 * self.pace))
            self.step()
        raise AssertionError(f"not after {MAX_MOVES} moves")

    def play_to_the_end(self, seconds: float = float("inf")) -> bool:
        """Play until someone wins. False: the time was over first."""
        stop_at = time.monotonic() + seconds
        self.play_until(
            lambda table: (
                table.phase["type"] == "finished" or time.monotonic() > stop_at
            )
        )
        return bool(self.phase["type"] == "finished")


def watch_game(game_id: str) -> dict[str, Any]:
    return {"type": "watch", "target": {"type": "game", "game_id": game_id}}
