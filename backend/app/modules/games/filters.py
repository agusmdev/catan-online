"""Game filters."""

from typing import Any

from pydantic import field_validator

from app.core.filters import ModelFilter
from app.modules.games.models import Game, GameKind, GameStatus

_SORT_FIELDS = {"created_at", "started_at", "finished_at"}


class GameFilter(ModelFilter):
    """?status__in=lobby,running, ?kind=ranked, ?order_by=-finished_at

    ?left=false: without the games that the user left for good. Only ``GameService``
    knows who asks, so it applies this one.
    """

    order_by: list[str] = ["-created_at"]
    status: GameStatus | None = None
    status__in: list[GameStatus] | None = None
    kind: GameKind | None = None
    left: bool | None = None

    class Constants(ModelFilter.Constants):
        model = Game

    @property
    def filtering_fields(self) -> Any:
        fields = super().filtering_fields
        return [(name, value) for name, value in fields if name != "left"]

    @field_validator("order_by")
    @classmethod
    def order_by_a_date(cls, value: list[str]) -> list[str]:
        """Not by any column: the order must say nothing about the secret ones."""
        for name in value:
            if name.lstrip("+-") not in _SORT_FIELDS:
                raise ValueError(f"{name} is not a valid ordering field.")
        return value

    def sort(self, query: Any) -> Any:
        # The id keeps games with equal dates from moving between pages.
        return super().sort(query).order_by(Game.id)
