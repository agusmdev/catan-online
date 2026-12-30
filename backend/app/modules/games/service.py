"""Game service - business logic layer.

How to change a game, for rooms, moves, timers and bots alike:

    async with games.locked(game_id) as locked:
        if (refusal := await locked.refusal(new_move)) is None:
            ...  # the engine call, on locked.state
            await locked.append_move(new_move, position)
    # Announce it here: the block has committed.

The block holds the lock on the ``games`` row from the first read to the commit. An
error undoes all of it. A new kind of change is a new method of ``LockedGame``, or of
``LockedRoom`` for a room. ``locked_all`` changes several games in one block. A
change without the lock raises ``GameNotLockedError`` (``locking.py``).

- Keep only the engine call and the database in the block: everybody else waits.
- Use a new database session for each operation, never one per socket.
- ``GameBusyError`` means that nothing was stored: try again.
- A user plays one running game at a time. Before you seat someone or start a game,
  call ``lock_users``, look for another game, and write in the same transaction.
- Events are not stored. Announce them after the block, or with NOTIFY inside it, which
  Postgres sends at the commit and in that order. A viewer who missed them gets a
  snapshot, and past ones come from replaying ``game_moves``.
"""

import uuid
from collections.abc import AsyncGenerator, Iterable
from contextlib import asynccontextmanager

from fastapi_pagination import Page, Params
from pydantic import Secret
from sqlalchemy import or_, select

from app.engine.contract import Config
from app.modules.games.filters import GameFilter
from app.modules.games.invite_code import normalize_invite_code
from app.modules.games.locked_game import LockedGame, Position
from app.modules.games.models import BotReason, Game, GameKind, GameSeat, GameStatus
from app.modules.games.repository import GameRepository, with_seats
from app.modules.games.schemas import RoomSettings
from app.modules.games.spectating import end_is_public, is_still_shown
from app.repositories.base_repository import QueryOptions
from app.repositories.exceptions import NotFoundError
from app.services.base_crud_service import BaseService


class GameService(BaseService[Game]):
    repo: GameRepository

    def __init__(self, repo: GameRepository) -> None:
        self.repo = repo

    # --- Read ---------------------------------------------------------------

    async def get_by_id(self, entity_id: uuid.UUID, *, user_id: uuid.UUID) -> Game:  # type: ignore[override]  # adds required user_id: only its players see a game
        game = await self.repo.get_with_seats(entity_id)
        if game is None or not _may_see(game, user_id):
            # A game of others gets the exact error of a missing one.
            raise self._not_found(entity_id)
        self._log_entity(entity_id)
        return game

    async def get_with_a_seat_of(self, game_id: uuid.UUID, user_id: uuid.UUID) -> Game:
        """Return a game where the user has a seat, also one that they left for good.

        For what they may still do about it. Never answer with how it goes on.
        """
        game = await self.repo.get_with_seats(game_id)
        if game is None or all(seat.user_id != user_id for seat in game.seats):
            raise self._not_found(game_id)
        self._log_entity(game_id)
        return game

    async def get_by_invite_code(self, code: str) -> Game:
        """Return the open room or running game with this code, for anyone who has it."""
        game = await self.repo.get_by_invite_code(normalize_invite_code(code))
        if game is None:
            raise NotFoundError(detail="No open game has this invite code")
        self._log_entity(game.id)
        return game

    async def get_all_paginated(  # type: ignore[override]  # adds required user_id to scope the list
        self,
        pagination_params: Params,
        entity_filter: GameFilter | None = None,
        *,
        user_id: uuid.UUID,
    ) -> Page[Game]:
        """Return the games where the user has a seat: active ones and history. Those
        they left are in it from the moment when a stranger may know that they ended.
        """
        stayed = GameSeat.bot_reason.is_distinct_from(BotReason.LEFT)
        base_query = with_seats(
            select(Game)
            .join(GameSeat, GameSeat.game_id == Game.id)
            .where(GameSeat.user_id == user_id, or_(stayed, end_is_public()))
        )
        if entity_filter is not None and entity_filter.left is not None:
            base_query = base_query.where(~stayed if entity_filter.left else stayed)
        return await self.repo.get_all_paginated(
            pagination_params, entity_filter, QueryOptions(base_query=base_query)
        )

    # --- Write --------------------------------------------------------------

    @asynccontextmanager
    async def locked(self, game_id: uuid.UUID) -> AsyncGenerator[LockedGame]:
        """Lock a game, change it, and commit at the end of the block.

        Raises ``NotFoundError``, or ``GameBusyError`` if the lock takes too long.
        """
        async with self.locked_all([game_id], LockedGame) as games:
            if game_id not in games:
                raise self._not_found(game_id)
            self._log_entity(game_id)
            yield games[game_id]

    @asynccontextmanager
    async def locked_all[L: LockedGame](
        self, game_ids: Iterable[uuid.UUID], kind: type[L]
    ) -> AsyncGenerator[dict[uuid.UUID, L]]:
        """Like ``locked``, for changes to several games that must go together.

        A game that does not exist is not in the result. ``kind`` is the class with
        the changes you need, such as ``LockedRoom``.
        """
        async with self.repo.locked(game_ids) as games:
            locked = {id_: kind(self.repo, game) for id_, game in games.items()}
            try:
                yield locked
            finally:
                for game in locked.values():
                    game.close()

    async def lock_users(self, user_ids: Iterable[uuid.UUID]) -> None:
        """Hold these users until the transaction ends, so that only one caller at a
        time decides which game they play. Call it before ``locked``, never inside.
        """
        await self.repo.lock_users(user_ids)

    async def create_room(
        self,
        host_id: uuid.UUID,
        settings: RoomSettings,
        like: GameSeat | None = None,
    ) -> uuid.UUID:
        """Open a private room with its host in seat 0, inside a ``locked_all`` block.
        In a rematch the host gets the number and colour of ``like``, their old seat.

        The block commits it, together with what else it does, such as taking the
        host out of another room. It may lock no game at all.
        """
        return await self.repo.create_room(
            host_id,
            {"kind": GameKind.PRIVATE, **settings.model_dump()},
            seat=like.seat if like else 0,
            colour=like.colour if like else None,
        )

    async def start_game(
        self,
        game_id: uuid.UUID,
        *,
        rules_version: int,
        config: Config,
        entropy: Secret[bytes],
        position: Position,
    ) -> Game:
        """``LockedGame.start`` in a block of its own."""
        async with self.locked(game_id) as locked:
            await locked.start(
                rules_version=rules_version,
                config=config,
                entropy=entropy,
                position=position,
            )
        return locked.game

    async def abort_game(self, game_id: uuid.UUID) -> Game:
        """``LockedGame.abort`` in a block of its own."""
        async with self.locked(game_id) as locked:
            locked.abort()
        return locked.game

    # --- Helpers ------------------------------------------------------------

    @staticmethod
    def _not_found(game_id: uuid.UUID) -> NotFoundError:
        return NotFoundError(detail=f"Game {game_id} not found")


def _may_see(game: Game, user_id: uuid.UUID) -> bool:
    """Who left for good is a stranger to the rest of the game (WS-WATCH-2, WS-HIDE-5)."""
    seat = next((seat for seat in game.seats if seat.user_id == user_id), None)
    if seat is None:
        return False
    return not seat.left or not (
        game.status == GameStatus.RUNNING or is_still_shown(game)
    )
