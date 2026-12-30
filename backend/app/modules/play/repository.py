"""What the socket reads from the database beyond a single game."""

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from sqlalchemy import (
    JSON,
    case,
    delete,
    exists,
    func,
    literal,
    select,
    tuple_,
    update,
)
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.games import (
    BotReason,
    Game,
    GameKind,
    GameSeat,
    GameSpectator,
    GameStatus,
    Outage,
    ServerProcess,
    TrailEntry,
)
from app.modules.games.spectating import WATCHED_AFTER_END, lag, still_shown
from app.modules.matchmaking.models import QueueEntry
from app.modules.play.gallery_repository import may_spectate
from app.modules.play.messages import ServerReaction
from app.user.auth.models import Session
from app.user.models import User

Role = Literal["player", "spectator"]

# In `server_processes.last_alive_at`: it starts, and has not run any game yet.
NEVER = datetime(1970, 1, 1, tzinfo=UTC)
# The key of an advisory lock. Any number, but always the same.
_OUTAGE = 4_170_829


@dataclass(frozen=True)
class ProcessSigns:
    started_at: datetime
    last_alive_at: datetime
    has_left: bool

    @property
    def last(self) -> datetime:
        return max(self.started_at, self.last_alive_at)

    @property
    def ran_games(self) -> bool:
        return self.last_alive_at != NEVER


class PlayRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def valid_sessions(self, session_ids: Collection[str]) -> set[str]:
        """Return the sessions that can still be used, with the rules of a request."""
        rows = await self._session.scalars(
            select(Session.id)
            .join(User, User.id == Session.user_id)
            .where(
                Session.id.in_(session_ids),
                Session.expires_at >= datetime.now(UTC),
                User.is_active,
            )
        )
        return set(rows)

    async def queue_joined_at(self, user_id: uuid.UUID) -> datetime | None:
        return await self._session.scalar(
            select(QueueEntry.joined_at).where(QueueEntry.user_id == user_id)
        )

    async def open_games(self, user_id: uuid.UUID) -> list[Game]:
        """Return the rooms and running games where the user has a seat, newest first."""
        rows = await self._session.scalars(
            select(Game)
            .join(GameSeat, GameSeat.game_id == Game.id)
            .where(
                GameSeat.user_id == user_id,
                GameSeat.bot_reason.is_distinct_from(BotReason.LEFT),
                Game.status.in_([GameStatus.LOBBY, GameStatus.RUNNING]),
            )
            .order_by(Game.created_at.desc())
        )
        return list(rows)

    async def role(self, game_id: uuid.UUID, user_id: uuid.UUID) -> Role | None:
        """How the user may follow a game. It takes no lock: a seat of a game that
        started never gets another person, and who left cannot come back.
        """
        seat = exists().where(
            GameSeat.game_id == game_id,
            GameSeat.user_id == user_id,
            GameSeat.bot_reason.is_distinct_from(BotReason.LEFT),
        )
        spectator = (
            exists()
            .where(
                GameSpectator.game_id == game_id,
                GameSpectator.user_id == user_id,
                Game.id == GameSpectator.game_id,
                Game.kind == GameKind.PRIVATE,
                Game.started_at <= func.now() - lag(),
                func.coalesce(Game.finished_at, func.now())
                > func.now() - WATCHED_AFTER_END,
                may_spectate(),
            )
            .correlate(None)
        )
        plays, watches = (await self._session.execute(select(seat, spectator))).one()
        return "player" if plays else "spectator" if watches else None

    async def leave_in_trail(self, game_id: uuid.UUID, news: ServerReaction) -> None:
        """Keep news that no transaction of the game told, for its spectators."""
        told = literal([{"type": "say", "message": news, "leaver": None}], JSON)
        await self._session.execute(
            insert(TrailEntry).from_select(
                ["game_id", "news"],
                select(Game.id, told).where(
                    Game.id == game_id, Game.spectators_allowed
                ),
            )
        )

    async def store_told(self, entries: Collection[tuple[uuid.UUID, int]]) -> None:
        """The players know of these entries, by game and id, now. Spectators see them later by
        the delay, counted from here."""
        await self._session.execute(
            update(TrailEntry)
            .where(tuple_(TrailEntry.game_id, TrailEntry.id).in_(entries))
            .values(at=func.clock_timestamp()),
            execution_options={"synchronize_session": False},
        )

    async def waiting_members(self) -> list[tuple[uuid.UUID, uuid.UUID]]:
        rows = await self._session.execute(
            select(Game.id, GameSeat.user_id)
            .join(GameSeat, GameSeat.game_id == Game.id)
            .where(Game.status == GameStatus.LOBBY, GameSeat.user_id.is_not(None))
        )
        return [(room_id, user_id) for room_id, user_id in rows if user_id is not None]

    async def room_versions(
        self, room_ids: Collection[uuid.UUID]
    ) -> dict[uuid.UUID, tuple[int, int]]:
        """The version of each room, and the one that who left its game may know: the end
        raises it, and is news to them later (``hides_its_end_from``)."""
        rows = await self._session.execute(
            select(
                Game.id,
                Game.version,
                Game.version - case((still_shown(), 1), else_=0),
            ).where(Game.id.in_(room_ids))
        )
        return {room_id: (version, shown) for room_id, version, shown in rows}

    async def due_games(
        self, now: datetime, skip: Collection[uuid.UUID], limit: int
    ) -> list[uuid.UUID]:
        """Return the games whose deadline has passed, the longest due first."""
        query = select(Game.id).where(Game.deadline <= now)
        if skip:
            query = query.where(Game.id.not_in(skip))
        return list(
            await self._session.scalars(query.order_by(Game.deadline).limit(limit))
        )

    async def running_games(self) -> list[uuid.UUID]:
        rows = await self._session.scalars(
            select(Game.id).where(Game.status == GameStatus.RUNNING)
        )
        return list(rows)

    # --- Server processes ---------------------------------------------------

    async def store_start(self, process_id: uuid.UUID, now: datetime) -> None:
        """This process is here, but no game has gone on because of it yet."""
        await self._session.execute(
            insert(ServerProcess)
            .values(id=process_id, started_at=now, last_alive_at=NEVER)
            .on_conflict_do_nothing()
        )

    async def store_alive(
        self, process_id: uuid.UUID, now: datetime, *, has_left: bool = False
    ) -> None:
        """``has_left``: for the last time."""
        said = {"last_alive_at": now, "has_left": has_left}
        await self._session.execute(
            insert(ServerProcess)
            .values(id=process_id, started_at=now, **said)
            .on_conflict_do_update(index_elements=[ServerProcess.id], set_=said)
        )

    async def lock_outage(self) -> bool:
        """Be the only process that looks for an outage, until the transaction ends.
        False: another one is doing it."""
        return bool(
            await self._session.scalar(select(func.pg_try_advisory_xact_lock(_OUTAGE)))
        )

    async def other_processes(
        self, process_id: uuid.UUID
    ) -> dict[uuid.UUID, ProcessSigns]:
        rows = await self._session.execute(
            select(
                ServerProcess.id,
                ServerProcess.started_at,
                ServerProcess.last_alive_at,
                ServerProcess.has_left,
            ).where(ServerProcess.id != process_id)
        )
        return {id_: ProcessSigns(*signs) for id_, *signs in rows}

    async def add_outage(self, began_at: datetime, ended_at: datetime) -> None:
        await self._session.execute(
            insert(Outage).values(began_at=began_at, ended_at=ended_at)
        )

    async def forget_process(self, process_id: uuid.UUID, signs: ProcessSigns) -> None:
        """Delete a process that ended, unless it said something since or still holds a
        seat in a running game: nobody would notice any more that its person is gone."""
        holds_a_seat = exists().where(
            GameSeat.process_id == process_id,
            Game.id == GameSeat.game_id,
            Game.status == GameStatus.RUNNING,
        )
        await self._session.execute(
            delete(ServerProcess)
            .where(
                ServerProcess.id == process_id,
                ServerProcess.last_alive_at == signs.last_alive_at,
                ~holds_a_seat,
            )
            .execution_options(synchronize_session=False)
        )

    async def held_seats(
        self, process_id: uuid.UUID
    ) -> list[tuple[uuid.UUID, int, int]]:
        """Return game, seat and watch number of the seats that a process holds in
        running games."""
        rows = await self._session.execute(
            select(GameSeat.game_id, GameSeat.seat, GameSeat.watch_number)
            .join(Game, Game.id == GameSeat.game_id)
            .where(GameSeat.process_id == process_id, Game.status == GameStatus.RUNNING)
        )
        return list(rows.tuples().all())
