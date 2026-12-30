"""Dependency factory functions for the friends module."""

from fastapi import Depends, Request

from app.dependencies import get_repository
from app.modules.friends.repository import FriendRepository, InvitationRepository
from app.modules.friends.service import FriendService, InvitationService, WhoIsOnline
from app.modules.games import GameService, get_game_service
from app.modules.rooms import RoomService, get_room_service


def get_friend_service(
    repo: FriendRepository = Depends(get_repository(FriendRepository)),
    games: GameService = Depends(get_game_service),
) -> FriendService:
    return FriendService(repo=repo, games=games)


def get_invitation_service(
    repo: InvitationRepository = Depends(get_repository(InvitationRepository)),
    friends: FriendRepository = Depends(get_repository(FriendRepository)),
    rooms: RoomService = Depends(get_room_service),
) -> InvitationService:
    return InvitationService(repo=repo, friends=friends, rooms=rooms)


def get_who_is_online(request: Request) -> WhoIsOnline:
    """Sockets count in whichever server process they are."""
    return request.app.state.live.roll.online
