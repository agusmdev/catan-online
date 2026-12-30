"""Dependency factory functions for the rooms module."""

from fastapi import Depends

from app.dependencies import get_repository
from app.modules.games import GameService
from app.modules.rooms.repository import RoomRepository
from app.modules.rooms.service import RoomService


def get_room_service(
    repo: RoomRepository = Depends(get_repository(RoomRepository)),
) -> RoomService:
    return RoomService(repo=repo, games=GameService(repo=repo))
