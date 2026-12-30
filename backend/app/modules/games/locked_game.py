"""The changes to a game. ``GameService.locked`` is the only way to get here.

Everything here runs while the ``games`` row is locked, on what the row holds now.
So nobody can judge a move on one state and store it over another.
"""

import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any, ClassVar, TypedDict

from pydantic import Secret

from app.engine.contract import Config, Move, State
from app.modules.games.exceptions import GameNotLockedError, GameNotReadyError
from app.modules.games.models import (
    BotReason,
    Game,
    GameKind,
    GameMove,
    GameSeat,
    GameStatus,
    MoveOrigin,
    RatingChange,
    SeatOutcome,
)
from app.modules.games.repository import GameRepository
from app.modules.ratings.elo import INITIAL_RATING, Standing, rating_changes


@dataclass(frozen=True)
class RunningClock:
    total_ms: int
    deadline: datetime
    raised: bool = False  # It had its one raise to 10 s (WS-AWAY-4).


@dataclass(frozen=True)
class PausedClock:
    total_ms: int
    left_ms: int
    raised: bool = False


@dataclass(frozen=True)
class StoppedClock:
    """What `Roll` or `Main` gets back after an interruption (WS-CLOCK-3)."""

    left_ms: int
    raised: bool = False


Clocks = Mapping[int, RunningClock | PausedClock]


@dataclass(frozen=True)
class Position:
    """What the engine returned, and whom the server now waits for."""

    state: Secret[State]
    awaited_seats: list[int]
    # When the server must act next, whatever the reason (see ``Game.deadline``).
    deadline: datetime | None = None
    # By seat. A seat that is not here has no clock.
    clocks: Clocks = field(default_factory=dict)
    stopped_clock: StoppedClock | None = None


@dataclass(frozen=True)
class Decision:
    """What a bot saw when it chose its move (WS-MOVE-10): ``LockedGame.decision``."""

    seq: int
    turn: int
    phase: str


@dataclass(frozen=True)
class ByPlayer:
    origin: ClassVar = MoveOrigin.PLAYER
    client_move_id: uuid.UUID
    expected_seq: int


@dataclass(frozen=True)
class ByTimer:
    origin: ClassVar = MoveOrigin.TIMER
    clock_deadline: datetime  # The ``GameSeat.clock_deadline`` that passed.


@dataclass(frozen=True)
class ByBot:
    origin: ClassVar = MoveOrigin.BOT
    decision: Decision


@dataclass(frozen=True)
class NewMove:
    seat: int
    move: Move
    entropy: Secret[bytes]
    by: ByPlayer | ByTimer | ByBot


@dataclass(frozen=True)
class SeatResult:
    points: int
    place: int  # Exactly one seat has place 1: the winner.


@dataclass(frozen=True)
class PersonPlays:
    """The person is here. After a bot, their time-outs start again from 0."""


@dataclass(frozen=True)
class PersonExpected:
    """Their server process ended, or the game just started (WS-CLOCK-4)."""

    grace_starts_at: datetime


@dataclass(frozen=True)
class PersonAway:
    grace_ends_at: datetime


@dataclass(frozen=True)
class BotPlays:
    reason: BotReason


Control = PersonPlays | PersonExpected | PersonAway | BotPlays


class StoredRejection(TypedDict):
    """What ``GameSeat.last_rejection`` holds. ``rejection`` is the contract's."""

    client_move_id: str
    move: Move
    rejection: dict[str, Any]


@dataclass(frozen=True)
class MoveAppended:
    seq: int


@dataclass(frozen=True)
class MoveRepeated:
    """A retry of a move that already counted, with this ``seq``. Announce nothing."""

    seq: int


@dataclass(frozen=True)
class MoveRejected:
    """The final answer to a move that did not count. Only its sender may see it."""

    rejection: Secret[dict[str, Any]]


@dataclass(frozen=True)
class MoveIdReused:
    """This seat used the ``client_move_id`` for another move."""


@dataclass(frozen=True)
class NotAPlayer:
    """The person left this seat for good."""


@dataclass(frozen=True)
class GameNotRunning:
    status: GameStatus


@dataclass(frozen=True)
class BotPlaying:
    """A bot plays this seat, so the person's move does not count."""


@dataclass(frozen=True)
class OutOfDate:
    """The seat has moved since the state the player saw (WS-MOVE-2)."""


@dataclass(frozen=True)
class MoveDropped:
    """The reason for a timer's or bot's move is gone (WS-MOVE-10). Look again at who
    must act.
    """


EarlierAnswer = MoveRepeated | MoveRejected | MoveIdReused
Refusal = (
    EarlierAnswer | NotAPlayer | GameNotRunning | BotPlaying | OutOfDate | MoveDropped
)

_OUTCOMES = {
    None: SeatOutcome.FINISHED,
    BotReason.DISCONNECTED: SeatOutcome.REPLACED_BY_BOT,
    BotReason.IDLE: SeatOutcome.REPLACED_BY_BOT,
    BotReason.LEFT: SeatOutcome.ABANDONED,
}


def phase_of(state: Secret[State]) -> Any:
    """The phase. What everyone may see of it is the same in a view."""
    return state.get_secret_value()["phase"]


def turn_of(state: Secret[State]) -> int:
    """The number of the turn. All before turn 1 counts as one, 0 (WS-AWAY-5)."""
    phase = phase_of(state)
    return phase["turn"]["number"] if "turn" in phase else 0


class LockedGame:
    """A game while it is locked. Read ``game``; change it with the methods."""

    def __init__(self, repo: GameRepository, game: Game) -> None:
        self._repo = repo
        self._game = game
        self._open = True
        # Moves that `find_answer` found to be new. The lock keeps them new.
        self._new_ids: set[tuple[int, uuid.UUID]] = set()

    def close(self) -> None:
        self._open = False

    # --- Read ---------------------------------------------------------------

    @property
    def game(self) -> Game:
        """The row, its seats and its state. Reading it after the block is fine."""
        return self._game

    @property
    def state(self) -> Secret[State]:
        state: Secret[Any] | None = self._game.state
        if state is None:
            raise ValueError("The game has not started")
        return state

    def decision(self) -> Decision:
        """What a bot that reads ``state`` now must hand in with its move."""
        phase = phase_of(self.state)["type"]
        return Decision(self._game.seq, turn_of(self.state), phase)

    def seat(self, number: int) -> GameSeat:
        return next(seat for seat in self._game.seats if seat.seat == number)

    async def find_answer(
        self, seat: int, client_move_id: uuid.UUID, move: Move
    ) -> EarlierAnswer | None:
        """Return the answer this move already got, or None if it is new (WS-MOVE-4)."""
        if (seat, client_move_id) in self._new_ids:
            return None
        accepted = await self._repo.find_move(self._game.id, seat, client_move_id)
        if accepted is not None:
            same = accepted.move == move
            return MoveRepeated(accepted.seq) if same else MoveIdReused()
        stored = self.seat(seat).last_rejection
        last = stored.get_secret_value() if stored else None
        if last is None or last["client_move_id"] != str(client_move_id):
            self._new_ids.add((seat, client_move_id))
            return None
        if last["move"] != move:
            return MoveIdReused()
        return MoveRejected(Secret(last["rejection"]))

    async def refusal(self, new_move: NewMove) -> Refusal | None:
        """Say why the engine must not get this move, or None if it may.

        Ask before the engine call. ``append_move`` asks again. The order of the
        checks is that of WS-MOVE-9.
        """
        seat, by = self.seat(new_move.seat), new_move.by
        if isinstance(by, ByPlayer):
            # The retry first: it is one even if the game went on or ended since.
            answer = await self.find_answer(seat.seat, by.client_move_id, new_move.move)
            if answer is not None:
                return answer
            if seat.user_id is None or seat.bot_reason == BotReason.LEFT:
                return NotAPlayer()
        if self._game.status != GameStatus.RUNNING:
            return GameNotRunning(self._game.status)
        bot_plays = seat.user_id is None or seat.bot_reason is not None
        match by:
            case ByPlayer(expected_seq=seq):
                if bot_plays:
                    return BotPlaying()
                if seq > self._game.seq or await self._has_moved_since(seat, seq):
                    return OutOfDate()
            case ByTimer(clock_deadline):
                # A bot's seat may keep the person's clock, but only paused.
                if bot_plays or seat.clock_deadline != clock_deadline:
                    return MoveDropped()
            case ByBot(old):
                now = self.decision()
                if (
                    not bot_plays
                    or (now.turn, now.phase) != (old.turn, old.phase)
                    or await self._has_moved_since(seat, old.seq)
                ):
                    return MoveDropped()
        return None

    async def last_move_at(self, seat: int) -> datetime | None:
        """When this seat last moved, whoever played for it. Later by the outages since:
        for whoever waits since then, that time did not pass."""
        return await self._repo.last_move_at(self._game.id, seat)

    async def _has_moved_since(self, seat: GameSeat, seq: int) -> bool:
        return seq < self._game.seq and await self._repo.has_moved_since(
            self._game.id, seat.seat, seq
        )

    # --- Change -------------------------------------------------------------

    async def start(
        self,
        *,
        rules_version: int,
        config: Config,
        entropy: Secret[bytes],
        position: Position,
    ) -> None:
        """Turn a full room into a running game at ``seq`` 0.

        ``config`` and ``entropy`` are what ``engine_new`` got. Each seat takes its
        colour from ``config``, which must agree with the board and colours chosen
        in the room. Otherwise it raises ``GameNotReadyError``.

        Without a deadline in ``position`` the game is due at once: the server then
        starts the clocks and the bots, and expects the people (WS-CLOCK-4).
        """
        self._check_open()
        game, colours = self._game, config["colours"]
        if (
            game.status != GameStatus.LOBBY
            or [seat.seat for seat in game.seats] != list(range(game.players))
            or len(colours) != game.players
            or config["mode"] != game.board
            or any(
                seat.colour not in (None, colour)
                for seat, colour in zip(game.seats, colours, strict=True)
            )
        ):
            raise GameNotReadyError()
        if game.kind == GameKind.RANKED:
            ratings = await self._repo.get_ratings(
                [seat.user_id for seat in game.seats if seat.user_id]
            )
            for seat in game.seats:
                if seat.user_id is not None:
                    seat.starting_rating = ratings.get(seat.user_id)
        for seat, colour in zip(game.seats, colours, strict=True):
            seat.colour = colour
        game.status = GameStatus.RUNNING
        game.started_at = datetime.now(UTC)
        game.rules_version = rules_version
        game.config = config
        game.initial_entropy = entropy
        self._set_position(position)
        game.deadline = game.deadline or game.started_at

    async def append_move(
        self,
        new_move: NewMove,
        position: Position,
        results: Sequence[SeatResult] | None = None,
    ) -> MoveAppended | Refusal:
        """Add a move and the state after it, or say why not.

        ``position`` is what the engine made of ``state``, read in this block.
        ``results``, one per seat in seat order, also finishes the game. A ranked one
        changes the ratings in the same transaction.
        """
        self._check_open()
        if (refusal := await self.refusal(new_move)) is not None:
            return refusal
        seat, by = self.seat(new_move.seat), new_move.by
        if isinstance(by, ByTimer):
            turn = turn_of(self.state)
            if seat.last_timeout_turn != turn:
                seat.timeouts_in_row += 1
                seat.last_timeout_turn = turn
        elif isinstance(by, ByPlayer):
            self._forget_timeouts(seat)
        self._game.seq += 1
        self._set_position(position)
        self._repo.add_move(
            GameMove(
                game_id=self._game.id,
                seq=self._game.seq,
                seat=new_move.seat,
                origin=by.origin,
                client_move_id=by.client_move_id if isinstance(by, ByPlayer) else None,
                move=new_move.move,
                entropy=new_move.entropy,
            )
        )
        if results is not None:
            self._finish(results)
            if self._game.kind == GameKind.RANKED:
                await self._rate(results)
        return MoveAppended(self._game.seq)

    async def reject_move(
        self,
        seat: int,
        client_move_id: uuid.UUID,
        move: Move,
        rejection: dict[str, Any],
    ) -> EarlierAnswer:
        """Store the final "no" to a player's move, for its retries (WS-MOVE-4).

        Decide it in this block. It replaces the seat's previous one and changes
        nothing else. ``id_reused``, ``rate_limited`` and ``server_error`` are not
        stored.
        """
        self._check_open()
        answer = await self.find_answer(seat, client_move_id, move)
        if answer is not None:
            return answer
        stored = StoredRejection(
            client_move_id=str(client_move_id), move=move, rejection=rejection
        )
        self.seat(seat).last_rejection = Secret({**stored})
        self._new_ids.discard((seat, client_move_id))
        return MoveRejected(Secret(rejection))

    def set_clocks(
        self,
        clocks: Clocks,
        *,
        deadline: datetime | None,
        stopped_clock: StoppedClock | None,
    ) -> None:
        """Replace every clock without a move: pause, continue, restart."""
        self._check_running()
        self._set_waiting(self._game.awaited_seats, deadline, clocks, stopped_clock)

    def set_control(
        self, number: int, control: Control, *, grace_used_ms: int | None = None
    ) -> None:
        """Say who plays a person's seat (WS-AWAY-1 to WS-AWAY-3).

        Set the clocks and ``Game.deadline`` in the same block, with ``set_clocks``.
        """
        self._check_running()
        seat = self.seat(number)
        if seat.bot_level is not None:
            raise ValueError("This seat was a bot from the start")
        if seat.bot_reason == BotReason.LEFT and control != BotPlays(BotReason.LEFT):
            raise ValueError("The person left for good")
        if seat.bot_reason is not None and isinstance(
            control, PersonExpected | PersonAway
        ):
            raise ValueError("A bot already plays this seat")
        if seat.bot_reason is not None and isinstance(control, PersonPlays):
            self._forget_timeouts(seat)
        seat.grace_starts_at = seat.grace_ends_at = seat.bot_reason = None
        match control:
            case PersonExpected(grace_starts_at):
                seat.grace_starts_at = grace_starts_at
            case PersonAway(grace_ends_at):
                seat.grace_ends_at = grace_ends_at
            case BotPlays(reason):
                seat.bot_reason = reason
                if reason == BotReason.LEFT:
                    seat.abandoned_at = seat.abandoned_at or datetime.now(UTC)
        if grace_used_ms is not None:
            seat.grace_used_ms = grace_used_ms

    async def hold_seat(self, number: int, process_id: uuid.UUID) -> int:
        """A socket of this process plays the seat now. Return its number: the socket
        with the seat's current number is the newest (WS-TAB-1).
        """
        self._check_open()
        await self._repo.ensure_process(process_id)
        seat = self.seat(number)
        seat.process_id = process_id
        seat.watch_number += 1
        self._note_who_is_here()
        return seat.watch_number

    def free_seat(self, number: int) -> None:
        """No socket plays the seat any more."""
        self._check_open()
        self.seat(number).process_id = None
        self._note_who_is_here()

    def postpone(self, by: timedelta, outage_id: int) -> None:
        """Move every deadline: no server was alive for this long (WS-CLOCK-4). With it
        the game got back all outages up to this one."""
        self._check_running()
        game = self._game
        game.outage_id = outage_id
        game.deadline = game.deadline and game.deadline + by
        game.empty_since = game.empty_since and game.empty_since + by
        for seat in game.seats:
            seat.clock_deadline = seat.clock_deadline and seat.clock_deadline + by
            seat.grace_starts_at = seat.grace_starts_at and seat.grace_starts_at + by
            seat.grace_ends_at = seat.grace_ends_at and seat.grace_ends_at + by

    def abort(self) -> None:
        """Stop a room or a game with no winner. One that already ended stays as it is."""
        self._check_open()
        if self._game.status in (GameStatus.LOBBY, GameStatus.RUNNING):
            self._end(GameStatus.ABORTED)

    # --- Helpers ------------------------------------------------------------

    def _check_open(self) -> None:
        if not self._open:
            raise GameNotLockedError("The `locked` block of this game has ended")

    def _check_running(self) -> None:
        self._check_open()
        if self._game.status != GameStatus.RUNNING:
            raise ValueError(f"The game is {self._game.status}: check it first")

    def _note_who_is_here(self) -> None:
        game = self._game
        if game.status != GameStatus.RUNNING:
            return
        if any(seat.process_id is not None for seat in game.seats):
            game.empty_since = None
        elif game.empty_since is None:
            game.empty_since = datetime.now(UTC)

    @staticmethod
    def _forget_timeouts(seat: GameSeat) -> None:
        seat.timeouts_in_row = 0
        seat.last_timeout_turn = None

    def _set_position(self, position: Position) -> None:
        state: Secret[Any] = position.state
        self._game.state = state
        self._set_waiting(
            position.awaited_seats,
            position.deadline,
            position.clocks,
            position.stopped_clock,
        )

    def _set_waiting(
        self,
        awaited_seats: list[int],
        deadline: datetime | None,
        clocks: Clocks,
        stopped_clock: StoppedClock | None,
    ) -> None:
        self._game.awaited_seats = awaited_seats
        self._game.deadline = deadline
        self._game.stopped_clock_left_ms = (
            stopped_clock.left_ms if stopped_clock else None
        )
        self._game.stopped_clock_raised = bool(stopped_clock and stopped_clock.raised)
        for seat in self._game.seats:
            clock = clocks.get(seat.seat)
            seat.clock_total_ms = clock.total_ms if clock else None
            seat.clock_raised = clock is not None and clock.raised
            seat.clock_deadline = (
                clock.deadline if isinstance(clock, RunningClock) else None
            )
            seat.clock_left_ms = (
                clock.left_ms if isinstance(clock, PausedClock) else None
            )

    def _finish(self, results: Sequence[SeatResult]) -> None:
        (self._game.winner_seat,) = (
            seat for seat, result in enumerate(results) if result.place == 1
        )
        for seat, result in zip(self._game.seats, results, strict=True):
            seat.points = result.points
            seat.place = result.place
            deleted_account = seat.user_id is None and seat.bot_level is None
            seat.outcome = (
                SeatOutcome.ABANDONED if deleted_account else _OUTCOMES[seat.bot_reason]
            )
            if seat.outcome != SeatOutcome.FINISHED:
                seat.abandoned_at = seat.abandoned_at or datetime.now(UTC)
        self._end(GameStatus.FINISHED)

    async def _rate(self, results: Sequence[SeatResult]) -> None:
        """Change the ratings of the people in a ranked game that just finished.

        The strength of everybody is that of the start. But the change is added to the
        rating of now: who left this game may have finished another one since.
        """
        game = self._game
        ratings = await self._repo.lock_ratings(
            [seat.user_id for seat in game.seats if seat.user_id]
        )
        standings = []
        for seat, result in zip(game.seats, results, strict=True):
            rating = ratings.get(seat.user_id) if seat.user_id else None
            start = seat.starting_rating
            standings.append(
                Standing(
                    rating=INITIAL_RATING if start is None else start,
                    games_played=rating.games_played if rating else 0,
                    place=result.place,
                    finished=seat.outcome == SeatOutcome.FINISHED,
                )
            )
        changes = []
        for seat, change in zip(game.seats, rating_changes(standings), strict=True):
            rating = ratings.get(seat.user_id) if seat.user_id else None
            if rating is None:
                continue
            changes.append(
                RatingChange(
                    game_id=game.id,
                    user_id=seat.user_id,
                    rating_before=rating.rating,
                    rating_after=max(0, rating.rating + change),
                )
            )
        await self._repo.change_ratings(game, changes)

    def end_was_told(self) -> None:
        """The players know now that it ended: from here on count what others may see."""
        if self._game.finished_at is not None:
            self._game.finished_at = datetime.now(UTC)

    def _end(self, status: GameStatus) -> None:
        self._game.status = status
        self._game.finished_at = datetime.now(UTC)
        self._game.closed_code = self._game.invite_code or self._game.closed_code
        self._game.invite_code = None
        self._set_waiting([], None, {}, None)
        self._game.empty_since = None
        for seat in self._game.seats:
            seat.grace_starts_at = seat.grace_ends_at = None
