"""Blocks and reports. Operators read reports with ``python -m app.modules.moderation``."""

import uuid

from fastapi import APIRouter, Body, Depends, status
from fastapi_pagination import Page, Params

from app.core.logging import log_action
from app.modules.moderation.dependencies import get_block_service, get_report_service
from app.modules.moderation.schemas import BlockResponse, ReportCreate, ReportResponse
from app.modules.moderation.service import BlockService, ReportService
from app.user.auth import require_current_user_id, require_registered_user

blocks_router = APIRouter(
    prefix="/blocks",
    tags=["moderation"],
    dependencies=[Depends(require_registered_user)],
)

reports_router = APIRouter(
    prefix="/reports",
    tags=["moderation"],
    dependencies=[Depends(require_current_user_id)],
)


@blocks_router.get("", status_code=status.HTTP_200_OK)
async def list_blocked(
    pagination: Params = Depends(),
    user_id: uuid.UUID = Depends(require_registered_user),
    block_service: BlockService = Depends(get_block_service),
) -> Page[BlockResponse]:
    """List the people whom the user blocked, newest first."""
    log_action("list")
    return await block_service.list_blocked(user_id, pagination)


@blocks_router.put("/{person_id}", status_code=status.HTTP_200_OK)
async def block_person(
    person_id: uuid.UUID,
    user_id: uuid.UUID = Depends(require_registered_user),
    block_service: BlockService = Depends(get_block_service),
) -> BlockResponse:
    """Block a person, also a guest. It ends a friendship. They are not told."""
    log_action("block")
    return await block_service.block(user_id, person_id)


@blocks_router.delete("/{person_id}", status_code=status.HTTP_204_NO_CONTENT)
async def unblock_person(
    person_id: uuid.UUID,
    user_id: uuid.UUID = Depends(require_registered_user),
    block_service: BlockService = Depends(get_block_service),
) -> None:
    log_action("unblock")
    await block_service.unblock(user_id, person_id)


@reports_router.post("", status_code=status.HTTP_201_CREATED)
async def report_player(
    report: ReportCreate = Body(...),
    user_id: uuid.UUID = Depends(require_current_user_id),
    report_service: ReportService = Depends(get_report_service),
) -> ReportResponse:
    """Report somebody from a game of the user that started, once for each game."""
    log_action("report")
    return ReportResponse.model_validate(await report_service.report(user_id, report))
