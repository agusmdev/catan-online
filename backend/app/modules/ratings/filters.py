"""Rating filters."""

import uuid

from app.core.filters import ModelFilter
from app.modules.games.models import RatingChange


class RatingChangeFilter(ModelFilter):
    """?game_id=<id>, ?order_by=created_at"""

    order_by: list[str] = ["-created_at"]
    game_id: uuid.UUID | None = None

    class Constants(ModelFilter.Constants):
        model = RatingChange
