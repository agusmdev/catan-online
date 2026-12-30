"""Friend filters."""

from typing import Any

from pydantic import field_validator

from app.core.filters import ModelFilter
from app.user.models import User


class FriendFilter(ModelFilter):
    """?search=ana, ?order_by=-display_name"""

    order_by: list[str] = ["display_name"]
    search: str | None = None

    class Constants(ModelFilter.Constants):
        model = User
        search_model_fields = ["display_name"]

    @field_validator("order_by")
    @classmethod
    def order_by_name(cls, value: list[str]) -> list[str]:
        """Not by any column: the order must say nothing about the private ones."""
        for name in value:
            if name.lstrip("+-") != "display_name":
                raise ValueError(f"{name} is not a valid ordering field.")
        return value

    def sort(self, query: Any) -> Any:
        # Names are not unique: the id keeps the pages stable.
        return super().sort(query).order_by(User.id)
