"""Block and report repositories - database access layer. The services commit."""

import uuid
from collections.abc import Sequence
from datetime import datetime
from typing import Any

from sqlalchemy import Select, delete, func, select, update
from sqlalchemy.dialects.postgresql import insert

from app.modules.chat.models import ChatMessage
from app.modules.games import Game
from app.modules.games.repository import with_seats
from app.modules.moderation.models import Block, PlayerReport, ReportOutcome
from app.repositories.sql_repository import SQLAlchemyRepository
from app.user.auth.models import Session
from app.user.models import User


class BlockRepository(SQLAlchemyRepository[Block]):
    model = Block

    @SQLAlchemyRepository.translate_commit_errors
    async def commit(self) -> None:
        await self._session.commit()

    @staticmethod
    def blocked_by(user_id: uuid.UUID) -> Select[Any]:
        """The people this user blocked, newest first."""
        return (
            select(User, Block)
            .join(Block, Block.blocked_id == User.id)
            .where(Block.blocker_id == user_id)
            .order_by(Block.created_at.desc(), User.id)
        )

    async def get_person(self, user_id: uuid.UUID) -> User | None:
        return await self._session.scalar(select(User).where(User.id == user_id))

    async def find(self, blocker_id: uuid.UUID, blocked_id: uuid.UUID) -> Block | None:
        return await self._session.scalar(
            select(Block).where(
                Block.blocker_id == blocker_id, Block.blocked_id == blocked_id
            )
        )

    async def count(self, blocker_id: uuid.UUID) -> int:
        count = await self._session.scalar(
            select(func.count())
            .select_from(Block)
            .where(Block.blocker_id == blocker_id)
        )
        return count or 0

    @SQLAlchemyRepository.translate_commit_errors
    async def add(self, blocker_id: uuid.UUID, blocked_id: uuid.UUID) -> Block:
        block = await self._session.scalar(
            insert(Block)
            .values(blocker_id=blocker_id, blocked_id=blocked_id)
            .returning(Block)
        )
        return block  # type: ignore[return-value]  # RETURNING gives the new row

    async def remove(self, blocker_id: uuid.UUID, blocked_id: uuid.UUID) -> None:
        await self._session.execute(
            delete(Block).where(
                Block.blocker_id == blocker_id, Block.blocked_id == blocked_id
            )
        )


class ReportRepository(SQLAlchemyRepository[PlayerReport]):
    model = PlayerReport

    @SQLAlchemyRepository.translate_commit_errors
    async def commit(self) -> None:
        await self._session.commit()

    def add(self, report: PlayerReport) -> None:
        self._session.add(report)

    async def was_reported(
        self, game_id: uuid.UUID, reporter_id: uuid.UUID, reported_id: uuid.UUID
    ) -> bool:
        found = await self._session.scalar(
            select(PlayerReport.id).where(
                PlayerReport.game_id == game_id,
                PlayerReport.reporter_id == reporter_id,
                PlayerReport.reported_id == reported_id,
            )
        )
        return found is not None

    async def count_since(self, reporter_id: uuid.UUID, since: datetime) -> int:
        count = await self._session.scalar(
            select(func.count())
            .select_from(PlayerReport)
            .where(
                PlayerReport.reporter_id == reporter_id,
                PlayerReport.created_at > since,
            )
        )
        return count or 0

    # --- For operators ------------------------------------------------------

    async def oldest_open(self, limit: int) -> Sequence[PlayerReport]:
        reports = await self._session.scalars(
            select(PlayerReport)
            .where(PlayerReport.outcome.is_(None))
            .order_by(PlayerReport.created_at, PlayerReport.id)
            .limit(limit)
        )
        return reports.all()

    async def find(self, report_id: uuid.UUID) -> PlayerReport | None:
        return await self._session.get(PlayerReport, report_id)

    async def game_of(self, report: PlayerReport) -> Game | None:
        return await self._session.scalar(
            with_seats(select(Game).where(Game.id == report.game_id))
        )

    async def chat_of(self, report: PlayerReport) -> Sequence[ChatMessage]:
        """What the reported person wrote in that game, oldest first."""
        messages = await self._session.scalars(
            select(ChatMessage)
            .where(
                ChatMessage.game_id == report.game_id,
                ChatMessage.user_id == report.reported_id,
            )
            .order_by(ChatMessage.created_at, ChatMessage.id)
        )
        return messages.all()

    async def count_about(self, user_id: uuid.UUID) -> dict[ReportOutcome | None, int]:
        """Count the reports about a person, by what was decided."""
        rows = await self._session.execute(
            select(PlayerReport.outcome, func.count())
            .where(PlayerReport.reported_id == user_id)
            .group_by(PlayerReport.outcome)
        )
        return dict(rows.tuples().all())

    async def settle(
        self,
        report_id: uuid.UUID,
        outcome: ReportOutcome,
        note: str | None,
        now: datetime,
    ) -> bool:
        """Store the decision, unless there is one: two operators may be at work."""
        settled = await self._session.scalar(
            update(PlayerReport)
            .where(PlayerReport.id == report_id, PlayerReport.outcome.is_(None))
            .values(outcome=outcome, note=note, settled_at=now)
            .returning(PlayerReport.id)
        )
        return settled is not None

    async def hold(self, report_id: uuid.UUID) -> PlayerReport | None:
        """Lock a report, so that two operators do not decide at once."""
        return await self._session.get(PlayerReport, report_id, with_for_update=True)

    async def find_reported(self, report: PlayerReport) -> User | None:
        return await self._session.scalar(
            select(User).where(User.id == report.reported_id).with_for_update()
        )

    async def end_sessions(self, user_id: uuid.UUID) -> None:
        await self._session.execute(delete(Session).where(Session.user_id == user_id))
