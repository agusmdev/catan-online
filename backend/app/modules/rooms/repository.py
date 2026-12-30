"""Room repository - database access layer.

Locks are always taken in this order, so that no two requests wait for each other:
the user who enters a room, then the rooms by id.
"""

import uuid
from collections.abc import Sequence
from collections.abc import Set as AbstractSet
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import Select, and_, delete, exists, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import joinedload

from app.modules.chat.models import ChatMessage
from app.modules.games import (
    BotReason,
    Game,
    GameKind,
    GameRepository,
    GameSeat,
    GameSpectator,
    GameStatus,
    RoomAttempt,
    RoomAttemptKind,
    RoomRemoval,
    TrailEntry,
)
from app.modules.games.repository import with_seats
from app.modules.games.spectating import still_shown
from app.modules.matchmaking.models import QueueEntry
from app.modules.moderation.models import Block
from app.user.models import User

_IS_LOBBY = (Game.kind == GameKind.PRIVATE) & (Game.status == GameStatus.LOBBY)


class RoomRepository(GameRepository):
    async def read(self, room_id: uuid.UUID) -> Game | None:
        """Load a room as it is now, also inside a transaction that changed it.

        One statement, so that ``version`` and the seats belong together.
        """
        rows = await self._session.scalars(
            select(Game)
            .where(Game.id == room_id)
            .options(joinedload(Game.seats).joinedload(GameSeat.player))
            .execution_options(populate_existing=True)
        )
        return rows.unique().one_or_none()

    async def flush(self) -> None:
        await self._session.flush()

    async def commit(self) -> None:
        """Store attempts. Changes to a room commit at the end of their block."""
        await self._session.commit()

    async def lobby_ids(self, user_id: uuid.UUID) -> set[uuid.UUID]:
        """Return the rooms where the user waits for a game to start."""
        ids = await self._session.scalars(
            select(Game.id)
            .join(GameSeat, GameSeat.game_id == Game.id)
            .where(GameSeat.user_id == user_id, _IS_LOBBY)
        )
        return set(ids)

    async def is_playing(self, user_id: uuid.UUID) -> bool:
        """Tell whether the user is in a running game that they did not leave."""
        game_id = await self._session.scalar(
            select(Game.id)
            .join(GameSeat, GameSeat.game_id == Game.id)
            .where(
                GameSeat.user_id == user_id,
                Game.status == GameStatus.RUNNING,
                GameSeat.bot_reason.is_distinct_from(BotReason.LEFT),
            )
            .limit(1)
        )
        return game_id is not None

    async def leave_queue(self, user_id: uuid.UUID) -> None:
        """Take the user out of the queue for a ranked game, if they are in it."""
        await self._session.execute(
            delete(QueueEntry).where(QueueEntry.user_id == user_id)
        )

    async def was_closed(self, code: str) -> bool:
        closed = await self._session.scalar(
            select(Game.id).where(Game.closed_code == code).limit(1)
        )
        return closed is not None

    async def ended_lately(self, code: str, since: datetime) -> Game | None:
        """The game with spectators that had this code and ended after ``since``."""
        rows = await self._session.scalars(
            select(Game)
            .where(
                Game.closed_code == code,
                Game.spectators_allowed,
                Game.started_at.is_not(None),
                Game.finished_at > since,
            )
            .order_by(Game.finished_at.desc())
            .options(joinedload(Game.seats).joinedload(GameSeat.player))
        )
        return rows.unique().first()

    # --- Public rooms -------------------------------------------------------

    def public_rooms(self, reader_id: uuid.UUID, *, started: bool) -> Select[Any]:
        """The public rooms that this person can join, or whose game they can watch,
        newest first.

        Without the ones where they sit, those that a host took them out of, and those
        with somebody they blocked or who blocked them.
        """
        here = GameSeat.game_id == Game.id
        people = (
            select(func.count())
            .select_from(GameSeat)
            .where(here, GameSeat.user_id.is_not(None))
            .correlate(Game)
            .scalar_subquery()
        )
        sits_here = exists().where(
            here,
            GameSeat.user_id == reader_id,
            GameSeat.bot_reason.is_distinct_from(BotReason.LEFT),
        )
        was_removed = exists().where(
            RoomRemoval.room_id == Game.id, RoomRemoval.user_id == reader_id
        )
        is_blocked = exists().where(
            here,
            or_(
                and_(
                    Block.blocker_id == reader_id, Block.blocked_id == GameSeat.user_id
                ),
                and_(
                    Block.blocked_id == reader_id, Block.blocker_id == GameSeat.user_id
                ),
            ),
        )
        if started:
            # Its end is news: until the spectators see it, the game goes on here too.
            goes_on = or_(Game.status == GameStatus.RUNNING, still_shown())
            is_open = and_(Game.spectators_allowed, goes_on)
            newest = Game.started_at.desc()
        else:
            # Whoever sits down takes the place of a bot.
            is_open = and_(_IS_LOBBY, people < Game.players)
            newest = Game.created_at.desc()
        return with_seats(
            select(Game)
            .where(
                Game.is_public,
                is_open,
                people > 0,
                ~sits_here,
                ~was_removed,
                ~is_blocked,
            )
            .order_by(newest, Game.id)
        )

    # --- Spectators ---------------------------------------------------------

    async def add_spectator(self, room_id: uuid.UUID, user_id: uuid.UUID) -> None:
        await self._session.execute(
            insert(GameSpectator)
            .values(game_id=room_id, user_id=user_id)
            .on_conflict_do_nothing()
        )

    async def is_spectator(self, room_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        return await self._session.get(GameSpectator, (room_id, user_id)) is not None

    async def people(self, user_ids: AbstractSet[uuid.UUID]) -> Sequence[User]:
        people = await self._session.scalars(
            select(User).where(User.id.in_(user_ids)).order_by(User.display_name)
        )
        return people.all()

    async def forget_spectators(self, ended_before: datetime) -> None:
        """Delete what only spectators needed, of games that ended long ago and of
        rooms that are gone."""
        for model, game_id in (
            (GameSpectator, GameSpectator.game_id),
            (TrailEntry, TrailEntry.game_id),
        ):
            is_needed = exists().where(
                Game.id == game_id,
                or_(Game.finished_at.is_(None), Game.finished_at >= ended_before),
            )
            await self._session.execute(delete(model).where(~is_needed))
        await self._session.execute(
            delete(RoomRemoval).where(
                exists().where(
                    Game.id == RoomRemoval.room_id, Game.finished_at < ended_before
                )
            )
        )
        await self._session.commit()

    # --- Limits -------------------------------------------------------------

    async def count_attempts(
        self,
        kind: RoomAttemptKind,
        user_id: uuid.UUID,
        client_address: str,
        window: timedelta,
    ) -> tuple[int, int]:
        """Count what a user did lately, and what came from the address. Their other
        requests wait until the commit, so a burst cannot pass the count together.
        """
        # Always the user first, so that no two requests wait for each other.
        for who in (user_id, client_address):
            await self._session.execute(
                select(
                    func.pg_advisory_xact_lock(
                        func.hashtextextended(f"{kind.value} {who}", 0)
                    )
                )
            )
        oldest = datetime.now(UTC) - window
        await self._session.execute(
            # SKIP LOCKED: another address may be deleting the same old rows.
            delete(RoomAttempt).where(
                RoomAttempt.id.in_(
                    select(RoomAttempt.id)
                    .where(RoomAttempt.created_at <= oldest)
                    .with_for_update(skip_locked=True)
                )
            )
        )
        by_user = RoomAttempt.user_id == user_id
        by_address = RoomAttempt.client_address == client_address
        counts = await self._session.execute(
            select(func.count().filter(by_user), func.count().filter(by_address)).where(
                RoomAttempt.kind == kind,
                or_(by_user, by_address),
                RoomAttempt.created_at > oldest,
            )
        )
        of_user, of_address = counts.one()
        return of_user, of_address

    def add_attempt(
        self, kind: RoomAttemptKind, user_id: uuid.UUID, client_address: str
    ) -> None:
        self._session.add(
            RoomAttempt(kind=kind, user_id=user_id, client_address=client_address)
        )

    # --- People whom the host took out --------------------------------------

    def add_removal(self, room_id: uuid.UUID, user_id: uuid.UUID) -> None:
        self._session.add(RoomRemoval(room_id=room_id, user_id=user_id))

    async def was_removed(self, room_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        return await self._session.get(RoomRemoval, (room_id, user_id)) is not None

    async def removed_people(self, room_id: uuid.UUID) -> Sequence[User]:
        people = await self._session.scalars(
            select(User)
            .join(RoomRemoval, RoomRemoval.user_id == User.id)
            .where(RoomRemoval.room_id == room_id)
            .order_by(RoomRemoval.created_at)
        )
        return people.all()

    async def delete_removals(self, room_id: uuid.UUID) -> None:
        await self._session.execute(
            delete(RoomRemoval).where(RoomRemoval.room_id == room_id)
        )

    async def delete_chat(self, room_id: uuid.UUID) -> None:
        await self._session.execute(
            delete(ChatMessage).where(ChatMessage.game_id == room_id)
        )

    async def delete_removal(self, room_id: uuid.UUID, user_id: uuid.UUID) -> None:
        await self._session.execute(
            delete(RoomRemoval).where(
                RoomRemoval.room_id == room_id, RoomRemoval.user_id == user_id
            )
        )

    # --- Clean-up -----------------------------------------------------------

    async def lobbies_to_clean(self, unchanged_since: datetime) -> set[uuid.UUID]:
        """Return rooms that nobody changed for long, or that lost an account.

        Commits after each query. So this never holds one table while it waits for
        another, and cannot deadlock with a migration or a TRUNCATE.
        """
        lost_account = await self._session.scalars(
            select(GameSeat.game_id).where(
                GameSeat.user_id.is_(None), GameSeat.bot_level.is_(None)
            )
        )
        await self._session.commit()
        lobbies = await self._session.scalars(
            select(Game.id).where(
                _IS_LOBBY,
                or_(
                    Game.updated_at < unchanged_since,
                    Game.host_id.is_(None),
                    Game.id.in_(set(lost_account)),
                ),
            )
        )
        await self._session.commit()
        return set(lobbies)

    async def closed_rooms(self, closed_before: datetime) -> Sequence[uuid.UUID]:
        """Return rooms that closed long ago and never became a game."""
        ids = await self._session.scalars(
            select(Game.id).where(
                Game.kind == GameKind.PRIVATE,
                Game.status == GameStatus.ABORTED,
                Game.started_at.is_(None),
                Game.finished_at < closed_before,
            )
        )
        return ids.all()
