"""What the bots of a game do next (engine/README.md, "Bots").

``look`` runs while the game is locked, ``think`` after it. Between the two the game may
change: then the question is old, and ``Decision`` tells whether a move still counts
(WS-MOVE-10).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, cast

from pydantic import Secret

from app.core.config import settings
from app.engine import EngineFault, bot_move, legal_moves
from app.engine.contract import Move, SeatView, State
from app.modules.games import (
    BotLevel,
    Decision,
    Game,
    GameSeat,
    LockedGame,
    phase_of,
)
from app.modules.play.clocks import bot_plays, is_here
from app.modules.play.game_messages import EngineBrokenError, view_for


@dataclass(frozen=True)
class Question:
    game: Game
    state: Secret[State]
    decision: Decision
    # When a bot moves. Any change of the game moves it, or raises `seq`.
    deadline: datetime | None
    # Bots that may answer an open offer, in order, and then those that must act.
    may_answer: list[GameSeat]
    must_act: list[GameSeat]
    # Until then the bot that made the open offer waits for people.
    patient_until: datetime | None


@dataclass(frozen=True)
class Thought:
    seat: int
    move: Move


async def look(locked: LockedGame) -> Question:
    game, phase = locked.game, phase_of(locked.state)
    bots = [seat for seat in game.seats if bot_plays(seat)]
    must_act = [seat for seat in bots if seat.seat in game.awaited_seats]
    offer = phase["trade"]["offer"] if phase["type"] == "main" else None
    patient_until = None
    if offer is not None and must_act and _people_think(game, phase, offer):
        # Its offer was its last move: any other one closes it, or has just withdrawn it.
        offered_at = await locked.last_move_at(must_act[0].seat)
        if offered_at is not None:
            patient_until = offered_at + timedelta(seconds=settings.BOT_OFFER_SECONDS)
    return Question(
        game,
        locked.state,
        locked.decision(),
        game.deadline,
        [seat for seat in bots if seat not in must_act] if offer is not None else [],
        must_act,
        patient_until,
    )


def _people_think(game: Game, phase: Any, offer: Any) -> bool:
    """Whether a person who is here has not answered the offer yet."""
    answers = [*offer.get("answers", []), *phase["trade"]["proposals"]]
    answered = {answer["seat"] for answer in answers}
    return any(is_here(seat) and seat.seat not in answered for seat in game.seats)


def think(question: Question, now: datetime) -> Thought | datetime | None:
    """The next move of a bot, or when to ask again. None: not before others move."""
    for seat in question.may_answer:
        move = _ask(question, seat)
        if move is not None:
            return Thought(seat.seat, move)
    if question.patient_until is not None and now < question.patient_until:
        return question.patient_until
    for seat in question.must_act:
        move = _ask(question, seat) or default_move(
            question.game, question.state, seat.seat
        )
        return Thought(seat.seat, move)
    return None


def _ask(question: Question, seat: GameSeat) -> Move | None:
    game = question.game
    level = seat.bot_level or game.bots or BotLevel.MEDIUM
    move = bot_move(
        game.rules_version or 0, _view(game, question.state, seat.seat), level.value
    )
    # A fault is already logged. The game goes on with the default move.
    return None if isinstance(move, EngineFault) else move


def default_move(game: Game, state: Secret[State], seat: int) -> Move:
    """The move of a seat whose time is over (O-TIME-2)."""
    legal = legal_moves(game.rules_version or 0, _view(game, state, seat))
    if isinstance(legal, EngineFault):
        raise EngineBrokenError(legal.kind)
    if legal["default"] is None:
        raise ValueError("This seat need not act")
    return legal["default"]


def _view(game: Game, state: Secret[State], seat: int) -> SeatView:
    return cast("SeatView", view_for(game, state, seat))
