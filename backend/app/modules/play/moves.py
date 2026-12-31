"""Play the move of a person: section "Moves" of contracts/socket.md.

``LockedGame.refusal`` has the checks of WS-MOVE-9 and their order. This module asks
the engine, stores the result and writes the news. The timer and the bots (`timers.py`)
play with ``play`` too, with ``ByTimer`` and ``ByBot``.
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from app.engine import Applied, EngineFault, Refused, apply_move, draw_entropy
from app.engine.contract import EngineError, Move
from app.modules.games import (
    BotPlaying,
    ByBot,
    ByPlayer,
    Game,
    GameNotRunning,
    GameStatus,
    LockedGame,
    MoveAppended,
    MoveDropped,
    MoveIdReused,
    MoveRejected,
    MoveRepeated,
    NewMove,
    NotAPlayer,
    OutOfDate,
    Refusal,
    SeatResult,
    phase_of,
)
from app.modules.play.announcer import Announcer, Tell
from app.modules.play.dependencies import game_service, glance
from app.modules.play.game_messages import EngineBrokenError, move_news, views_for
from app.modules.play.messages import Rejection, ServerRejection
from app.modules.play.schedule import position_after
from app.repositories.exceptions import NotFoundError

_GAME_FINISHED = EngineError(code="game_finished", rule="O-MOVE-1")


def seat_of(game: Game, user_id: uuid.UUID) -> int | None:
    """The seat of this user, also after they left it."""
    return next((seat.seat for seat in game.seats if seat.user_id == user_id), None)


async def play_for_user(
    announcer: Announcer,
    game_id: uuid.UUID,
    user_id: uuid.UUID,
    move: Move,
    by: ByPlayer,
    *,
    is_seated: bool = False,
) -> int | Rejection:
    """Play a person's move. Return its ``seq``, or why it did not count.

    ``is_seated``: they watch the game from a seat, so nobody has to look whether they
    have one before the game is locked.

    An exception means that nothing was stored: the browser may send it again.
    """
    if not is_seated and not (await glance(game_id, user_id)).has_seat:
        return _by_server("not_a_player")
    try:
        async with (
            game_service() as games,
            announcer.changing(game_id) as tell,
            games.locked(game_id) as locked,
        ):
            seat = seat_of(locked.game, user_id)
            if seat is None:
                return _by_server("not_a_player")
            new_move = NewMove(
                seat, move, draw_entropy("move", locked.game.expansion), by
            )
            result = await play(locked, new_move, tell)
            if isinstance(result, MoveAppended | MoveRepeated):
                return result.seq
            return await _reject(locked, seat, move, by, result)
    except NotFoundError:
        return _by_server("not_a_player")


async def play(
    locked: LockedGame, new_move: NewMove, tell: Tell
) -> MoveAppended | Refusal | Refused:
    """Give a move to the engine and store what comes out, for any origin."""
    refusal = await locked.refusal(new_move)
    if refusal is not None:
        return refusal
    game = locked.game
    applied = apply_move(
        game.rules_version or 0,
        locked.state,
        new_move.seat,
        new_move.move,
        new_move.entropy,
    )
    if isinstance(applied, EngineFault):
        raise EngineBrokenError(applied.kind)
    if isinstance(applied, Refused):
        return applied
    return await _store(locked, new_move, applied, tell)


async def _store(
    locked: LockedGame, new_move: NewMove, applied: Applied, tell: Tell
) -> MoveAppended | Refusal:
    # Before the move is stored: if the engine cannot show the new state, the move
    # must not count. Every view has the same public part.
    views = views_for(locked.game, applied.state, tell.viewers() or {None})
    public = next(iter(views.values()))["public"]
    position = position_after(
        locked.game,
        phase_of(locked.state),
        applied.state,
        public["must_act"],
        datetime.now(UTC),
        by_bot=isinstance(new_move.by, ByBot),
    )
    stored = await locked.append_move(new_move, position, _results(public["phase"]))
    if isinstance(stored, MoveAppended):
        tell(move_news(locked.game, new_move.by.origin, applied, views))
    return stored


def _results(phase: Any) -> list[SeatResult] | None:
    """The final table: the winner first, then by points. Equal points share a place."""
    if phase["type"] != "finished":
        return None
    winner = phase["winner"]
    others = [r["points"] for r in phase["results"] if r["seat"] != winner]
    return [
        SeatResult(
            points=result["points"],
            place=1
            if result["seat"] == winner
            else 2 + sum(points > result["points"] for points in others),
        )
        for result in phase["results"]
    ]


async def _reject(
    locked: LockedGame,
    seat: int,
    move: Move,
    by: ByPlayer,
    refusal: Refusal | Refused,
) -> Rejection:
    """Write the final answer, and store it if a retry must get it again (WS-MOVE-4)."""
    rejection: Rejection
    match refusal:
        case MoveRejected(earlier):
            stored: Any = earlier.get_secret_value()
            return stored
        case MoveIdReused():
            return _by_server("id_reused")  # The first answer to this id stays stored.
        case NotAPlayer() | GameNotRunning(GameStatus.LOBBY):
            return _by_server("not_a_player")
        case Refused(error):
            rejection = {"type": "rules", "error": error}
        case GameNotRunning():
            rejection = {"type": "rules", "error": _GAME_FINISHED}
        case BotPlaying():
            rejection = _by_server("bot_playing")
        case OutOfDate():
            rejection = _by_server("out_of_date")
        case MoveRepeated() | MoveDropped():
            raise AssertionError(refusal)
    await locked.reject_move(seat, by.client_move_id, move, {**rejection})
    return rejection


def _by_server(reason: ServerRejection) -> Rejection:
    return {"type": "server", "reason": reason}
