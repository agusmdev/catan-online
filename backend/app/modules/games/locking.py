"""Refuses a change to a game whose row this session has not locked.

Without the lock a change can overwrite another one, or be lost when the row is
read again. So it fails at the line that makes it, instead of in a player's game.
Importing this module turns the check on, for every session.
"""

import uuid
from typing import Any

from sqlalchemy import event, inspect
from sqlalchemy.orm import ORMExecuteState, Session, SessionTransaction, object_session

from app.modules.games.exceptions import GameNotLockedError
from app.modules.games.models import Game, GameMove, GameSeat, GameStatus

_HELD = "held_games"
_MODELS = (Game, GameSeat, GameMove)


def held_games(session: Session) -> dict[uuid.UUID, Game | None]:
    """The games this transaction has locked. None: inserted by it, not loaded."""
    return session.info.setdefault(_HELD, {})


def _game_id(row: Game | GameSeat | GameMove) -> uuid.UUID | None:
    return row.id if isinstance(row, Game) else row.game_id


def _refuse(row_or_model: object) -> None:
    raise GameNotLockedError(
        f"{row_or_model!r} changed without the lock: use GameService.locked()"
    )


@event.listens_for(Session, "after_transaction_end")
def _forget(session: Session, transaction: SessionTransaction) -> None:
    if transaction.parent is None:
        session.info.pop(_HELD, None)


def _check_set(row: Any, _value: object, _old: object, _initiator: object) -> None:
    session = object_session(row)
    if session is None or row in session.new:
        return
    if _game_id(row) not in held_games(session):
        _refuse(row)


for _model in _MODELS:
    for _name in _model.__table__.columns.keys():
        event.listen(getattr(_model, _name), "set", _check_set)


@event.listens_for(Session, "do_orm_execute")
def _check_statement(statement: ORMExecuteState) -> None:
    if not (statement.is_insert or statement.is_update or statement.is_delete):
        return
    model = statement.bind_mapper.class_ if statement.bind_mapper else None
    if model not in _MODELS or (model is Game and statement.is_insert):
        return
    if not held_games(statement.session):
        _refuse(model)


@event.listens_for(Session, "before_flush")
def _check_flush(session: Session, _context: object, _instances: object) -> None:
    changed = [
        row
        for row in (*session.new, *session.dirty, *session.deleted)
        if isinstance(row, _MODELS)
        and (row not in session.dirty or session.is_modified(row))
    ]
    if not changed:
        return
    held = held_games(session)
    new = [row for row in changed if isinstance(row, Game) and row in session.new]
    # A seat that was appended to `Game.seats` gets its game_id during the flush.
    seated = [
        seat
        for game in (*held.values(), *new)
        if game is not None and "seats" not in inspect(game).unloaded
        for seat in game.seats
    ]
    for row in changed:
        if row not in new and _game_id(row) not in held and row not in seated:
            _refuse(row)
    for game in held.values():
        if game is not None and any(
            _game_id(row) == game.id or row in game.seats for row in changed
        ):
            _raise_version(game)


def _raise_version(game: Game) -> None:
    """WS-ROOM-2: a change of a room, its start and its end each raise ``version``."""
    history = inspect(game).attrs
    old_status = history.status.history.deleted
    was_a_room = GameStatus.LOBBY in (old_status or [game.status])
    if (old_status or was_a_room) and not history.version.history.deleted:
        game.version += 1
