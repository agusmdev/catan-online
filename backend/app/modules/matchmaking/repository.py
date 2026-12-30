"""Queue repository - database access layer.

Locks are taken in the order of ``app.modules.rooms.repository``: users, then rooms and
games. Whoever changes entries of several people without their users locked skips the
locked ones, so it never waits.
"""

import uuid
from collections.abc import Collection, Sequence
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import ColumnElement, delete, func, select, update
from sqlalchemy.dialects.postgresql import insert

from app.modules.games import BotReason, Game, GameKind, GameSeat, GameStatus, Rating
from app.modules.games.locking import held_games
from app.modules.matchmaking.groups import Candidate
from app.modules.matchmaking.models import QueueEntry
from app.modules.moderation.models import Block
from app.modules.ratings.elo import INITIAL_RATING
from app.modules.rooms.repository import RoomRepository


class QueueRepository(RoomRepository):
    async def rollback(self) -> None:
        await self._session.rollback()

    async def joined_at(self, user_id: uuid.UUID) -> datetime | None:
        return await self._session.scalar(
            select(QueueEntry.joined_at).where(QueueEntry.user_id == user_id)
        )

    async def everybody(self) -> dict[uuid.UUID, datetime]:
        """Return who waits, and since when."""
        rows = await self._session.execute(
            select(QueueEntry.user_id, QueueEntry.joined_at)
        )
        return dict(rows.tuples().all())

    async def add(self, user_id: uuid.UUID) -> datetime:
        joined_at = datetime.now(UTC)
        await self._session.execute(
            insert(QueueEntry).values(
                user_id=user_id, joined_at=joined_at, seen_at=joined_at
            )
        )
        return joined_at

    async def note_presence(
        self, user_ids: Collection[uuid.UUID], now: datetime, *, connected: bool
    ) -> None:
        if user_ids:
            await self._session.execute(
                update(QueueEntry)
                .where(
                    QueueEntry.user_id.in_(
                        select(QueueEntry.user_id)
                        .where(QueueEntry.user_id.in_(user_ids))
                        .with_for_update(skip_locked=True)
                    )
                )
                .values(connected=connected, seen_at=now)
                .execution_options(synchronize_session=False)
            )

    async def remove_absent(self, seen_before: datetime) -> None:
        await self._session.execute(
            delete(QueueEntry)
            .where(
                QueueEntry.user_id.in_(
                    select(QueueEntry.user_id)
                    .where(QueueEntry.seen_at < seen_before)
                    .with_for_update(skip_locked=True)
                )
            )
            .execution_options(synchronize_session=False)
        )

    async def candidates(self, now: datetime, seen_since: datetime) -> list[Candidate]:
        """Return the people who are here."""
        rows = await self._session.execute(
            select(
                QueueEntry.user_id,
                func.coalesce(Rating.rating, INITIAL_RATING),
                QueueEntry.joined_at,
            )
            .outerjoin(Rating, Rating.user_id == QueueEntry.user_id)
            .where(QueueEntry.connected, QueueEntry.seen_at >= seen_since)
        )
        return [
            Candidate(user_id, rating, (now - joined_at).total_seconds())
            for user_id, rating, joined_at in rows
        ]

    async def blocked_pairs(
        self, user_ids: Collection[uuid.UUID]
    ) -> set[frozenset[uuid.UUID]]:
        """Return the pairs of these people where one of them blocked the other."""
        rows = await self._session.execute(
            select(Block.blocker_id, Block.blocked_id).where(
                Block.blocker_id.in_(user_ids), Block.blocked_id.in_(user_ids)
            )
        )
        return {frozenset(row) for row in rows.tuples()}

    async def abandoned_since(
        self, user_id: uuid.UUID, since: datetime
    ) -> tuple[int, datetime | None]:
        """Count the ranked games that a person abandoned, and when the last one was."""
        rows = await self._session.execute(
            select(func.count(), func.max(GameSeat.abandoned_at))
            .select_from(GameSeat)
            .join(Game, Game.id == GameSeat.game_id)
            .where(
                GameSeat.user_id == user_id,
                GameSeat.abandoned_at > since,
                Game.kind == GameKind.RANKED,
            )
        )
        times, last = rows.one()
        return times, last

    async def take_present(
        self, user_ids: Collection[uuid.UUID], seen_since: datetime
    ) -> set[uuid.UUID]:
        """Take these people out of the queue, but not who left it or is not here."""
        taken = await self._session.scalars(
            delete(QueueEntry)
            .where(
                QueueEntry.user_id.in_(user_ids),
                QueueEntry.connected,
                QueueEntry.seen_at >= seen_since,
            )
            .returning(QueueEntry.user_id)
            .execution_options(synchronize_session=False)
        )
        return set(taken)

    async def create_ranked_game(
        self, user_ids: Sequence[uuid.UUID], values: dict[str, Any]
    ) -> Game:
        """Insert a game that has not started, with these people from seat 0 on."""
        game = Game(
            kind=GameKind.RANKED,
            status=GameStatus.LOBBY,
            players=len(user_ids),
            seats=[
                GameSeat(seat=number, user_id=user_id, ready=True)
                for number, user_id in enumerate(user_ids)
            ],
            **values,
        )
        self._session.add(game)
        await self._session.flush()
        held_games(self._session.sync_session)[game.id] = game  # Nobody else sees it.
        return game

    async def ranked_games(
        self, user_ids: Collection[uuid.UUID]
    ) -> dict[uuid.UUID, uuid.UUID]:
        """Return the running ranked game of each of these people who has one."""
        return await self._ranked_games(GameSeat.user_id.in_(user_ids))

    async def new_ranked_games(self, since: datetime) -> dict[uuid.UUID, uuid.UUID]:
        """Return who plays a ranked game that started after this moment, and which."""
        return await self._ranked_games(Game.started_at > since)

    async def _ranked_games(
        self, condition: ColumnElement[bool]
    ) -> dict[uuid.UUID, uuid.UUID]:
        rows = await self._session.execute(
            select(GameSeat.user_id, Game.id)
            .join(Game, Game.id == GameSeat.game_id)
            .where(
                condition,
                Game.kind == GameKind.RANKED,
                Game.status == GameStatus.RUNNING,
                GameSeat.bot_reason.is_distinct_from(BotReason.LEFT),
            )
        )
        return {user_id: game_id for user_id, game_id in rows if user_id is not None}
