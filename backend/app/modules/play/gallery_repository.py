"""What spectators may see from the database: only what is old enough.

Every query that shows something of a game compares its age with the clock of the
database, which also wrote the time. None takes a lock.
"""

import uuid
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from pydantic import Secret
from sqlalchemy import BigInteger, Uuid, column, exists, func, select, true, values
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import undefer

from app.engine.contract import Move
from app.modules.games import Game, GameMove, GameSpectator, RoomRemoval, TrailEntry
from app.modules.games.repository import with_seats
from app.modules.games.spectating import lag

# Rows of one look, for all games. The rest comes with the next.
_AT_ONCE = 500
_LARGEST_ID = 2**63 - 1


@dataclass(frozen=True)
class PastMove:
    seq: int
    seat: int
    origin: str
    move: Move
    entropy: Secret[bytes]


@dataclass(frozen=True)
class TrailItem:
    id: int
    game_id: uuid.UUID
    news: list[dict[str, Any]]
    move: PastMove | None = None


@dataclass(frozen=True)
class PastGame:
    """A game up to the moment that may be shown. ``game`` itself is as it is now: only
    what never changes after the start may be used of it."""

    game: Game
    trail: Sequence[TrailItem]
    moves: Sequence[PastMove]


def _entries(game_id: Any, after: Any) -> Any:
    """The entries of one game after ``after``, the oldest first, to be read by
    ``_marked``."""
    return select(
        TrailEntry.id,
        TrailEntry.game_id,
        TrailEntry.seq,
        TrailEntry.news,
        TrailEntry.at,
    ).where(
        TrailEntry.game_id == game_id,
        TrailEntry.id > after,
        # It is always true. With both ends Postgres expects few entries, and uses the
        # index instead of reading the whole table.
        TrailEntry.id < _LARGEST_ID,
    )


def _marked(entries: Any) -> Any:
    """Entries with ``is_due``: this one and every earlier one of its game are old
    enough. Two servers may tell their players in another order than the changes have,
    and then the later entry waits for the earlier one."""
    # The same moment for every row, or an earlier entry could be left out.
    is_old = entries.c.at <= func.statement_timestamp() - lag()
    return select(
        entries,
        func.bool_and(is_old)
        .over(partition_by=entries.c.game_id, order_by=entries.c.id)
        .label("is_due"),
    )


def may_spectate() -> Any:
    """A condition on ``GameSpectator`` and its ``Game``: the host allows it, and did
    not take the person out."""
    removed = exists().where(
        RoomRemoval.room_id == GameSpectator.game_id,
        RoomRemoval.user_id == GameSpectator.user_id,
    )
    return Game.spectators_allowed & ~removed


class GalleryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def allowed(
        self, game_ids: Collection[uuid.UUID]
    ) -> set[tuple[uuid.UUID, uuid.UUID]]:
        """The people who may watch each of these games."""
        rows = await self._session.execute(
            select(GameSpectator.game_id, GameSpectator.user_id)
            .join(Game, Game.id == GameSpectator.game_id)
            .where(GameSpectator.game_id.in_(game_ids), may_spectate())
        )
        return set(rows.tuples().all())

    async def past(self, game_id: uuid.UUID) -> PastGame | None:
        """The whole game up to the moment that may be shown. None: not even its start."""
        game = await self._session.scalar(
            with_seats(select(Game))
            .where(Game.id == game_id, Game.started_at <= func.now() - lag())
            .options(undefer(Game.initial_entropy))
        )
        if game is None:
            return None
        marked = _marked(_entries(game_id, 0).subquery()).subquery()
        rows = await self._session.execute(
            select(marked.c.id, marked.c.seq, marked.c.news)
            .where(marked.c.is_due)
            .order_by(marked.c.id)
        )
        trail, last_seq = [], 0
        for id_, seq, news in rows:
            trail.append(TrailItem(id_, game_id, news))
            last_seq = seq or last_seq
        moves = await self._session.execute(
            select(
                GameMove.seq,
                GameMove.seat,
                GameMove.origin,
                GameMove.move,
                GameMove.entropy,
            )
            .where(GameMove.game_id == game_id, GameMove.seq <= last_seq)
            .order_by(GameMove.seq)
        )
        return PastGame(game, trail, [_past_move(*row) for row in moves])

    async def trail(self, after: Mapping[uuid.UUID, int]) -> list[TrailItem]:
        """What has become old enough since the entry ``after`` of each game.

        This runs four times a second. So it may read what is new in these games, and
        nothing else: not their past, and not the entries of other games.
        """
        shown = values(
            column("game_id", Uuid), column("last", BigInteger), name="shown"
        ).data(list(after.items()))
        entries = (
            _entries(shown.c.game_id, shown.c.last)
            .order_by(TrailEntry.id)
            .limit(_AT_ONCE)
            .lateral()
        )
        marked = _marked(entries).select_from(shown.join(entries, true())).cte("marked")
        rows = await self._session.execute(
            select(
                marked.c.id,
                marked.c.game_id,
                marked.c.news,
                GameMove.seq,
                GameMove.seat,
                GameMove.origin,
                GameMove.move,
                GameMove.entropy,
            )
            .outerjoin(
                GameMove,
                (GameMove.game_id == marked.c.game_id) & (GameMove.seq == marked.c.seq),
            )
            .where(marked.c.is_due)
            .order_by(marked.c.id)
            .limit(_AT_ONCE)
        )
        return [
            TrailItem(id_, game_id, news, _past_move(*move) if move[0] else None)
            for id_, game_id, news, *move in rows
        ]


def _past_move(
    seq: int, seat: int, origin: Any, move: Any, entropy: Secret[bytes]
) -> PastMove:
    return PastMove(seq, seat, origin.value, move, entropy)
