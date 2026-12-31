"""History repository - database access layer. It only reads finished games."""

import uuid
from typing import Any

from sqlalchemy import ColumnElement, Select, and_, exists, or_, select

from app.modules.games.models import (
    BotReason,
    Game,
    GameKind,
    GameMove,
    GameSeat,
    GameStatus,
    RatingChange,
)
from app.modules.games.repository import with_seats
from app.modules.games.spectating import end_is_public
from app.modules.history.replay import StoredGame, StoredMove
from app.repositories.sql_repository import SQLAlchemyRepository
from app.user.models import User


def visible_to(reader_id: uuid.UUID) -> ColumnElement[bool]:
    """Which finished games a person may look back at.

    Ranked games are public: they made the public ratings, and whoever sees a rating may
    ask where it came from. A private game is for the people who had a seat in it: who
    left it before the end hears of the end as late as its spectators (WS-HIDE-5). This
    is the only place that decides it.
    """
    stayed = GameSeat.bot_reason.is_distinct_from(BotReason.LEFT)
    return and_(
        Game.status == GameStatus.FINISHED,
        or_(
            Game.kind == GameKind.RANKED,
            exists()
            .where(
                GameSeat.game_id == Game.id,
                GameSeat.user_id == reader_id,
                or_(stayed, end_is_public()),
            )
            .correlate(Game),
        ),
    )


class HistoryRepository(SQLAlchemyRepository[Game]):
    model = Game

    async def user_exists(self, user_id: uuid.UUID) -> bool:
        found = await self._session.scalar(select(User.id).where(User.id == user_id))
        return found is not None

    @staticmethod
    def matches_of(user_id: uuid.UUID, reader_id: uuid.UUID) -> Select[Any]:
        """Rows of a game of ``user_id`` and what it did to their rating, or None."""
        return with_seats(
            select(Game, RatingChange)
            .join(
                GameSeat,
                and_(GameSeat.game_id == Game.id, GameSeat.user_id == user_id),
            )
            .outerjoin(
                RatingChange,
                and_(RatingChange.game_id == Game.id, RatingChange.user_id == user_id),
            )
            .where(visible_to(reader_id))
        )

    async def get_visible(
        self, game_id: uuid.UUID, reader_id: uuid.UUID
    ) -> Game | None:
        """Return a finished game with its seats, without the state."""
        return await self._session.scalar(
            with_seats(select(Game).where(Game.id == game_id, visible_to(reader_id)))
        )

    async def has_seat(self, game_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        found = await self._session.scalar(
            select(GameSeat.seat).where(
                GameSeat.game_id == game_id, GameSeat.user_id == user_id
            )
        )
        return found is not None

    async def get_stored(self, game_id: uuid.UUID) -> StoredGame:
        """Read a finished game with its secrets. Ask ``get_visible`` first."""
        game = await self._session.execute(
            select(
                Game.rules_version,
                Game.config,
                Game.expansion,
                Game.initial_entropy,
                Game.state,
            ).where(Game.id == game_id, Game.status == GameStatus.FINISHED)
        )
        # Columns, not objects: they take a third of the time.
        moves = await self._session.execute(
            select(GameMove.seat, GameMove.origin, GameMove.move, GameMove.entropy)
            .where(GameMove.game_id == game_id)
            .order_by(GameMove.seq)
        )
        return StoredGame(*game.one(), [StoredMove(*move) for move in moves])

    async def end_transaction(self) -> None:
        """Give the connection back. What follows takes time, and others need it."""
        await self._session.commit()
