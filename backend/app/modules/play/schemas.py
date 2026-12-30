"""Play schemas - response models of HTTP. Those of the socket are in ``messages.py``."""

import uuid

from pydantic import BaseModel


class LeaveGameResponse(BaseModel):
    game_id: uuid.UUID
    ranked: bool
    # Whatever the bot does with the seat afterwards.
    counts_as_loss: bool
