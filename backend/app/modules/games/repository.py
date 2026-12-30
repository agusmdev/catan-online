"""Game repository - database access layer.

A method that says "commits" ends the transaction, and with it the lock on the game.
"""

import uuid
from collections.abc import AsyncGenerator, Iterable, Sequence
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, NamedTuple

from sqlalchemy import Select, exists, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import selectinload, undefer

from app.engine.contract import Colour
from app.modules.games.exceptions import GameBusyError, GameNotLockedError
from app.modules.games.invite_code import new_invite_code
from app.modules.games.locking import held_games
from app.modules.games.models import (
    Game,
    GameMove,
    GameSeat,
    Rating,
    RatingChange,
    ServerProcess,
)
from app.repositories.sql_repository import SQLAlchemyRepository
from app.user.models import User
from app.user.profile import Avatar, random_avatar

# Postgres: lock_not_available (lock_timeout) and deadlock_detected.
_BUSY = {"55P03", "40P01"}


def _is_busy(error: BaseException) -> bool:
    """Another one held the lock for too long, or this one lost its connection."""
    return isinstance(error, DBAPIError) and (
        error.connection_invalidated or getattr(error.orig, "sqlstate", None) in _BUSY
    )


class CurrentRating(NamedTuple):
    rating: int
    games_played: int


def with_seats(query: Select[Any]) -> Select[Any]:
    return query.options(selectinload(Game.seats).joinedload(GameSeat.player))


class GameRepository(SQLAlchemyRepository[Game]):
    model = Game

    async def get_with_seats(self, game_id: uuid.UUID) -> Game | None:
        """Takes no lock, and does not load the state."""
        return await self._session.scalar(
            with_seats(select(Game).where(Game.id == game_id))
        )

    async def get_by_invite_code(self, code: str) -> Game | None:
        """Takes no lock, and does not load the state."""
        return await self._session.scalar(
            with_seats(select(Game).where(Game.invite_code == code))
        )

    @asynccontextmanager
    async def locked(
        self, game_ids: Iterable[uuid.UUID]
    ) -> AsyncGenerator[dict[uuid.UUID, Game]]:
        """Lock the games that exist for the block, always in the same order.

        Commits at its end, or undoes it all on an error.
        """
        if self._session.info.get("in_locked_block"):
            raise GameNotLockedError("A `locked` block inside another one")
        self._session.info["in_locked_block"] = True
        try:
            games = {id_: await self._lock(id_) for id_ in sorted(set(game_ids))}
            yield {id_: game for id_, game in games.items() if game is not None}
            await self._session.commit()
        except BaseException as error:
            await self._session.rollback()
            if _is_busy(error):
                raise GameBusyError() from error
            if isinstance(error, Exception):
                parsed = self._parse_integrity_error(error)
                if parsed is not error:
                    raise parsed from error
            raise
        finally:
            self._session.info["in_locked_block"] = False

    async def _lock(self, game_id: uuid.UUID) -> Game | None:
        """Lock the game until the transaction ends; load it with its seats and state.

        FOR UPDATE makes every other caller of this method wait, and also any
        insert of a seat or a move, because their foreign key needs the row.
        """
        game = await self._session.scalar(
            with_seats(select(Game).where(Game.id == game_id))
            .options(
                undefer(Game.state),
                selectinload(Game.seats).undefer(GameSeat.last_rejection),
            )
            .with_for_update()
            # Replace what this session read before it had the lock.
            .execution_options(populate_existing=True)
        )
        if game is not None:
            held_games(self._session.sync_session)[game_id] = game
        return game

    async def lock_users(self, user_ids: Iterable[uuid.UUID]) -> None:
        """Make other callers with one of these users wait until the transaction ends."""
        if held_games(self._session.sync_session):
            # Two transactions in opposite order would wait for each other.
            raise GameNotLockedError("Lock the users before the game")
        try:
            await self._session.execute(
                select(User.id)
                .where(User.id.in_(list(user_ids)))
                .order_by(User.id)
                # NO KEY: other tables can still insert rows that refer to the user.
                .with_for_update(key_share=True)
            )
        except DBAPIError as error:
            if _is_busy(error):
                raise GameBusyError() from error
            raise

    async def get_ratings(self, user_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, int]:
        rows = await self._session.execute(
            select(Rating.user_id, Rating.rating).where(Rating.user_id.in_(user_ids))
        )
        return dict(rows.tuples().all())

    async def lock_ratings(
        self, user_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, CurrentRating]:
        """Lock the ratings of those who have an account, and begin the missing ones.
        Guests and deleted accounts are not in the result.
        """
        raise NotImplementedError("Only a game in play ends: see QuickGameRepository")

    async def change_ratings(self, game: Game, changes: list[RatingChange]) -> None:
        """Store what a game did to the ratings that ``lock_ratings`` locked."""
        raise NotImplementedError("Only a game in play ends: see QuickGameRepository")

    async def keep_user(self, user_id: uuid.UUID) -> bool:
        """Stop the account from being deleted until the commit. False if it is gone."""
        found = await self._session.scalar(
            select(User.id)
            .where(User.id == user_id)
            .with_for_update(read=True, key_share=True)
        )
        return found is not None

    async def free_guest_avatar(self, user_id: uuid.UUID, taken: set[Avatar]) -> None:
        """Give a guest whose avatar is one of ``taken`` another one."""
        await self._session.execute(
            update(User)
            .where(User.id == user_id, User.email.is_(None), User.avatar.in_(taken))
            .values(avatar=random_avatar(taken))
        )

    async def remove_seat(self, seat: GameSeat) -> None:
        """Delete a seat now, so that the same number or colour is free again."""
        await self._session.delete(seat)
        await self._session.flush()

    async def delete_game(self, game: Game) -> None:
        await self._session.delete(game)

    def add_move(self, move: GameMove) -> None:
        self._session.add(move)

    async def find_move(
        self, game_id: uuid.UUID, seat: int, client_move_id: uuid.UUID
    ) -> GameMove | None:
        return await self._session.scalar(
            select(GameMove).where(
                GameMove.game_id == game_id,
                GameMove.seat == seat,
                GameMove.client_move_id == client_move_id,
            )
        )

    async def has_moved_since(self, game_id: uuid.UUID, seat: int, seq: int) -> bool:
        later_move = exists().where(
            GameMove.game_id == game_id, GameMove.seq > seq, GameMove.seat == seat
        )
        return bool(await self._session.scalar(select(later_move)))

    async def ensure_process(self, process_id: uuid.UUID) -> None:
        """The others may have forgotten this process while it was silent."""
        await self._session.execute(
            insert(ServerProcess).values(id=process_id).on_conflict_do_nothing()
        )

    async def last_move_at(self, game_id: uuid.UUID, seat: int) -> datetime | None:
        await self._session.flush()  # A move of this transaction counts.
        return await self._session.scalar(
            select(GameMove.created_at)
            .where(GameMove.game_id == game_id, GameMove.seat == seat)
            .order_by(GameMove.seq.desc())
            .limit(1)
        )

    async def create_room(
        self,
        host_id: uuid.UUID,
        values: dict[str, Any],
        *,
        seat: int = 0,
        colour: Colour | None = None,
    ) -> uuid.UUID:
        """Insert a room with a free invite code and its host seated, in a block."""
        game_id = None
        while game_id is None:
            game_id = await self._session.scalar(
                insert(Game)
                .values(host_id=host_id, invite_code=new_invite_code(), **values)
                .on_conflict_do_nothing(index_elements=[Game.invite_code])
                .returning(Game.id)
            )
        held_games(self._session.sync_session)[game_id] = None  # Nobody else sees it.
        self._session.add(
            GameSeat(game_id=game_id, seat=seat, user_id=host_id, colour=colour)
        )
        await self._session.flush()
        return game_id
