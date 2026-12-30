"""Dependency factory functions for the games module."""

from fastapi import Depends

from app.dependencies import get_repository
from app.modules.games.repository import GameRepository
from app.modules.games.service import GameService


def get_game_service(
    repo: GameRepository = Depends(get_repository(GameRepository)),
) -> GameService:
    return GameService(repo=repo)
