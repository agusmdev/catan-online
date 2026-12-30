"""Block and report schemas."""

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field

from app.database.mixins import OrmBaseModel
from app.modules.moderation.models import REPORT_TEXT_MAX_LENGTH, ReportReason
from app.user.schemas import PublicProfileResponse


class BlockResponse(BaseModel):
    player: PublicProfileResponse
    blocked_at: datetime


class ReportCreate(BaseModel):
    game_id: uuid.UUID
    user_id: uuid.UUID
    reason: ReportReason
    text: Annotated[
        str | None,
        Field(max_length=REPORT_TEXT_MAX_LENGTH),
        AfterValidator(lambda text: (text or "").strip() or None),
    ] = None


class ReportResponse(OrmBaseModel):
    """What the person who reports gets back. The decision is for operators only."""

    id: uuid.UUID
    game_id: uuid.UUID
    reason: ReportReason
    text: str | None
    created_at: datetime
