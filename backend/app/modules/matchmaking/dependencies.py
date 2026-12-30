"""Dependency factory functions for the matchmaking module."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import Depends, Request

from app.dependencies import get_db_session, get_repository
from app.modules.games import GameService
from app.modules.matchmaking.matchmaker import Matchmaker
from app.modules.matchmaking.repository import QueueRepository
from app.modules.matchmaking.service import MatchmakingService
from app.modules.rooms.service import RoomService

_db_session = asynccontextmanager(get_db_session)


def get_matchmaking_service(
    repo: QueueRepository = Depends(get_repository(QueueRepository)),
) -> MatchmakingService:
    games = GameService(repo=repo)
    return MatchmakingService(repo, games, RoomService(repo=repo, games=games))


@asynccontextmanager
async def matchmaking_service() -> AsyncGenerator[MatchmakingService]:
    """For the rounds of the ``Matchmaker``: one database session each."""
    async with _db_session() as session:
        yield get_matchmaking_service(repo=QueueRepository(session))


def get_matchmaker(request: Request) -> Matchmaker:
    return request.app.state.matchmaker
