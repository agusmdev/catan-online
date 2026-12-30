"""Dependency factory functions for the history module."""

from fastapi import Depends

from app.dependencies import get_repository
from app.modules.history.repository import HistoryRepository
from app.modules.history.service import HistoryService


def get_history_service(
    repo: HistoryRepository = Depends(get_repository(HistoryRepository)),
) -> HistoryService:
    return HistoryService(repo=repo)
