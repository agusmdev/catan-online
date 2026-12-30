"""Dependency factory functions for the chat module."""

from fastapi import Depends

from app.dependencies import get_repository
from app.modules.chat.repository import ChatRepository
from app.modules.chat.service import ChatService
from app.modules.games import GameService, get_game_service


def get_chat_service(
    repo: ChatRepository = Depends(get_repository(ChatRepository)),
    games: GameService = Depends(get_game_service),
) -> ChatService:
    return ChatService(repo=repo, games=games)
