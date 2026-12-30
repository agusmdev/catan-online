"""Rating repository - database access layer. Ratings change only in ``LockedGame``."""

import uuid
from typing import Any, NamedTuple

from fastapi_pagination import Page, Params
from fastapi_pagination.ext.sqlalchemy import paginate
from sqlalchemy import Select, func, select

from app.modules.games.models import (
    Game,
    GameKind,
    GameSeat,
    Rating,
    RatingChange,
    SeatOutcome,
)
from app.repositories.sql_repository import SQLAlchemyRepository
from app.user.models import User


class RankedPlayer(NamedTuple):
    """A line of the leaderboard."""

    place: int
    rating: int
    games_played: int
    wins: int
    player: User


def _leaderboard(min_games: int) -> Select[Any]:
    """Everybody with enough games, best first, as the columns of ``RankedPlayer``.

    Equal ratings share a place, and the user id keeps them in a fixed order. A deleted
    account has no row in ``ratings``, and one that was switched off is left out.
    """
    ranked = (
        select(
            Rating.user_id,
            Rating.rating,
            Rating.games_played,
            func.rank().over(order_by=Rating.rating.desc()).label("place"),
        )
        .join(User, User.id == Rating.user_id)
        .where(Rating.games_played >= min_games, User.is_active)
        .subquery()
    )
    # A seat that a bot held at the end lost, also in first place (WS-AWAY-7).
    wins = (
        select(func.count())
        .select_from(GameSeat)
        .join(Game, Game.id == GameSeat.game_id)
        .where(
            GameSeat.user_id == ranked.c.user_id,
            GameSeat.place == 1,
            GameSeat.outcome == SeatOutcome.FINISHED,
            Game.kind == GameKind.RANKED,
        )
        .scalar_subquery()
    )
    return (
        select(
            ranked.c.place,
            ranked.c.rating,
            ranked.c.games_played,
            wins.label("wins"),
            User,
        )
        .join(User, User.id == ranked.c.user_id)
        .order_by(ranked.c.place, ranked.c.user_id)
    )


class RatingRepository(SQLAlchemyRepository[RatingChange]):
    model = RatingChange

    async def user_exists(self, user_id: uuid.UUID) -> bool:
        found = await self._session.scalar(select(User.id).where(User.id == user_id))
        return found is not None

    async def get_rating(self, user_id: uuid.UUID) -> Rating | None:
        return await self._session.get(Rating, user_id)

    async def get_leaderboard(
        self, pagination_params: Params, min_games: int
    ) -> Page[RankedPlayer]:
        return await paginate(  # type: ignore[no-any-return, call-overload]  # as in SQLAlchemyRepository
            self._session,
            _leaderboard(min_games),
            params=pagination_params,
            transformer=lambda rows: [RankedPlayer(*row) for row in rows],
        )

    async def get_ranked_player(
        self, user_id: uuid.UUID, min_games: int
    ) -> RankedPlayer | None:
        rows = await self._session.execute(
            _leaderboard(min_games).where(User.id == user_id)
        )
        row = rows.one_or_none()
        return RankedPlayer(*row) if row else None
