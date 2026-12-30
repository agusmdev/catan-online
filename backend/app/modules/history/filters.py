"""History filters."""

from typing import Any

from pydantic import field_validator

from app.core.filters import ModelFilter
from app.modules.games.models import Game, GameKind

_SORT_FIELDS = {"started_at", "finished_at"}


class MatchFilter(ModelFilter):
    """?kind=ranked, ?order_by=finished_at"""

    order_by: list[str] = ["-finished_at"]
    kind: GameKind | None = None

    class Constants(ModelFilter.Constants):
        model = Game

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
