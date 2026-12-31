"""Makes every game go on: time-outs, graces that end, empty games, and bots.

Each process looks several times a second for running games whose stored ``deadline`` has
passed (an index holds only those with one). So a restart loses nothing. What is due is
decided again while the game is locked, and doing it moves the deadline: of several
processes that find the same game, the first acts and the others see that nothing is due.
"""

import asyncio
import time
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from loguru import logger

from app.core.config import settings
from app.engine import Refused, draw_entropy
from app.modules.games import (
    BotReason,
    ByBot,
    ByTimer,
    GameBusyError,
    GameSeat,
    GameStatus,
    LockedGame,
    MoveAppended,
    NewMove,
)
from app.modules.play import presence
from app.modules.play.announcer import Announcer, Tell
from app.modules.play.bots import Question, Thought, default_move, look, think
from app.modules.play.clocks import bot_plays
from app.modules.play.dependencies import game_service, play_service
from app.modules.play.game_messages import (
    EngineBrokenError,
    game_over,
    status_news,
    who_plays,
)
from app.modules.play.moves import play
from app.modules.play.news import for_everyone
from app.modules.play.schedule import (
    bot_time,
    clock_ends,
    empty_ends,
    reschedule,
    wait_for_people,
)
from app.repositories.exceptions import NotFoundError

# Games found in one search, and those that this process changes at the same moment.
_FOUND_AT_ONCE = 200
_AT_WORK = max(1, min(8, settings.DB_POOL_SIZE // 2))
# How long to leave a game alone that is due but not ours, or that failed.
_NOT_OURS_S = 2.0
_FAILED_S = 5.0
# How long to stay with a game until its next deadline, instead of finding it again.
_STAY_S = 3.0
# More things than can be due at once in a game: four time-outs, four graces.
_MOST_ROUNDS = 20

# The next deadline, and what to ask the bots then. Nothing: not for this process.
Next = tuple[datetime | None, Question | None]
_NOTHING: Next = (None, None)


class Timers:
    def __init__(
        self,
        process_id: uuid.UUID,
        announcer: Announcer,
        is_overdue: Callable[[datetime], bool],
    ) -> None:
        self._process_id = process_id
        # ``Processes.is_overdue``: then nobody can lock a game.
        self._is_overdue = is_overdue
        self._announcer = announcer
        self._driven: dict[uuid.UUID, asyncio.Task[None]] = {}
        self._left_alone: dict[uuid.UUID, float] = {}
        self._at_work = asyncio.Semaphore(_AT_WORK)

    async def run(self) -> None:
        """Look for due games for ever."""
        while True:
            try:
                await self._search()
            except Exception:
                # Usually an outage. The deadlines are still there afterwards.
                logger.exception("deadline_search_failed")
                await asyncio.sleep(1)
            await asyncio.sleep(settings.DEADLINE_SEARCH_SECONDS)

    async def stop(self) -> None:
        tasks = list(self._driven.values())
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    async def _search(self) -> None:
        if self._is_overdue(datetime.now(UTC)):
            return
        now = time.monotonic()
        self._left_alone = {
            game_id: until for game_id, until in self._left_alone.items() if until > now
        }
        skip = [*self._driven, *self._left_alone]
        async with play_service() as service:
            found = await service.repo.due_games(
                datetime.now(UTC), skip, _FOUND_AT_ONCE
            )
        for game_id in found:
            self._driven[game_id] = asyncio.create_task(self._drive(game_id))

    async def _drive(self, game_id: uuid.UUID) -> None:
        """Do what is due, and go on while the next thing comes soon."""
        question: Question | None = None
        rounds = 0  # In a row, without a pause or a question.
        try:
            while True:
                async with self._at_work:
                    if question is None:
                        deadline, question = await self._act(game_id)
                    else:
                        deadline, question = await self._let_bots_move(question)
                if deadline is None:
                    return
                wait = (deadline - datetime.now(UTC)).total_seconds()
                rounds = rounds + 1 if wait <= 0 and question is None else 0
                if rounds > _MOST_ROUNDS:
                    raise RuntimeError("what is due does not get done")
                if wait > max(_STAY_S, settings.DEADLINE_SEARCH_SECONDS):
                    return
                await asyncio.sleep(max(0, wait))
        except GameBusyError:
            pass  # The next search finds it again.
        except Exception:
            self._left_alone[game_id] = time.monotonic() + _FAILED_S
            logger.bind(alert="game_stuck", game_id=str(game_id)).exception(
                "game_stuck"
            )
        finally:
            del self._driven[game_id]

    async def _act(self, game_id: uuid.UUID) -> Next:
        """Do one thing that is due."""
        try:
            async with (
                game_service() as games,
                self._announcer.changing(game_id) as tell,
                games.locked(game_id) as locked,
            ):
                now = datetime.now(UTC)
                game = locked.game
                if game.status != GameStatus.RUNNING or game.deadline is None:
                    return _NOTHING
                if game.deadline > now:
                    return await _next(locked)
                if (ends := empty_ends(game)) is not None and ends <= now:
                    locked.abort()
                    tell(for_everyone(game.id, game.players, game_over(game)))
                    return _NOTHING
                before = who_plays(game)
                if presence.pass_time(locked, now):
                    if who_plays(game) != before:
                        tell(status_news(game))
                elif (seat := _timed_out(locked, now)) is not None:
                    if seat.process_id != self._process_id:
                        # Theirs to play, or to be declared ended (WS-CLOCK-4).
                        self._left_alone[game_id] = time.monotonic() + _NOT_OURS_S
                        return _NOTHING
                    await _play_timeout(locked, seat, tell)
                elif bot_time(game) is None:
                    reschedule(locked, now, None)
                return await _next(locked)
        except NotFoundError:
            return _NOTHING

    async def _let_bots_move(self, question: Question) -> Next:
        thought = think(question, datetime.now(UTC))
        async with (
            game_service() as games,
            self._announcer.changing(question.game.id) as tell,
            games.locked(question.game.id) as locked,
        ):
            game = locked.game
            if (game.seq, game.deadline) != (question.decision.seq, question.deadline):
                return game.deadline, None  # Something happened: look again.
            if isinstance(thought, Thought):
                await _play_thought(locked, question, thought, tell)
            else:
                wait_for_people(locked, datetime.now(UTC), thought)
            return await _next(locked)


async def _next(locked: LockedGame) -> Next:
    """When something is due, and the question for the bots if that is a bot's move.

    So one bot after another costs one transaction for each move, not two.
    """
    game = locked.game
    if game.status != GameStatus.RUNNING:
        return _NOTHING
    asks_bots = bot_time(game) is not None
    return game.deadline, await look(locked) if asks_bots else None


def _timed_out(locked: LockedGame, now: datetime) -> GameSeat | None:
    due = [
        seat
        for seat in locked.game.seats
        if seat.clock_deadline is not None
        and not bot_plays(seat)
        and clock_ends(seat.clock_deadline) <= now
    ]
    return min(due, key=lambda seat: (seat.clock_deadline, seat.seat), default=None)


async def _play_timeout(locked: LockedGame, seat: GameSeat, tell: Tell) -> None:
    game, deadline = locked.game, seat.clock_deadline
    assert deadline is not None
    move = default_move(game, locked.state, seat.seat)
    by = ByTimer(deadline)
    result = await play(
        locked,
        NewMove(seat.seat, move, draw_entropy("move", locked.game.expansion), by),
        tell,
    )
    if not isinstance(result, MoveAppended):
        raise EngineBrokenError(f"the default move was not taken: {result}")
    if game.status == GameStatus.RUNNING and presence.is_idle(seat):
        presence.take_over(locked, seat.seat, BotReason.IDLE, datetime.now(UTC))
        tell(status_news(game))


async def _play_thought(
    locked: LockedGame, question: Question, thought: Thought, tell: Tell
) -> None:
    """Play a bot's move. If it does not count any more, the game is still due."""
    by = ByBot(question.decision)
    new_move = NewMove(
        thought.seat, thought.move, draw_entropy("move", locked.game.expansion), by
    )
    result = await play(locked, new_move, tell)
    game = locked.game
    if not isinstance(result, Refused) or game.seq != question.game.seq:
        return  # It counted, or somebody was faster: look again.
    logger.bind(
        alert="bot_refused",
        game_id=str(game.id),
        move_type=thought.move["type"],
        code=result.error["code"],
    ).error("bot_refused")
    if thought.seat not in game.awaited_seats:
        wait_for_people(
            locked, datetime.now(UTC), datetime.now(UTC) + timedelta(seconds=1)
        )
        return
    move = default_move(game, locked.state, thought.seat)
    await play(
        locked,
        NewMove(thought.seat, move, draw_entropy("move", locked.game.expansion), by),
        tell,
    )
