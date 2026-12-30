"""Dependency factory functions for the moderation module."""

from fastapi import Depends

from app.dependencies import get_repository
from app.modules.friends.dependencies import get_friend_service
from app.modules.friends.service import FriendService
from app.modules.games import GameService, get_game_service
from app.modules.moderation.repository import BlockRepository, ReportRepository
from app.modules.moderation.service import BlockService, ReportService


def get_block_service(
    repo: BlockRepository = Depends(get_repository(BlockRepository)),
    friends: FriendService = Depends(get_friend_service),
    games: GameService = Depends(get_game_service),
) -> BlockService:
    return BlockService(repo=repo, friends=friends, games=games)


def get_report_service(
    repo: ReportRepository = Depends(get_repository(ReportRepository)),
    games: GameService = Depends(get_game_service),
) -> ReportService:
    return ReportService(repo=repo, games=games)
