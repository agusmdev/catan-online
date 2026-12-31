"""Who a socket belongs to, and what they are in the middle of."""

import uuid
from collections.abc import Collection

from pydantic import SecretStr

from app.exceptions import HTTPExceptionMixin
from app.modules.games import GameKind, GameStatus
from app.modules.matchmaking.waiting import waiting_since
from app.modules.play.messages import ServerWelcome
from app.modules.play.repository import PlayRepository
from app.user.auth.service import AuthService


class PlayService:
    def __init__(self, repo: PlayRepository, auth: AuthService) -> None:
        self.repo = repo
        self.auth = auth

    async def sign_in(self, token: SecretStr) -> uuid.UUID | None:
        """Return the user of a bearer token, or None if it does not sign anyone in."""
        value = token.get_secret_value()
        if not (value.isascii() and value.isprintable()):
            return None  # Not one of ours, and half a character has no fingerprint.
        try:
            user = await self.auth.validate_session(value)
        except HTTPExceptionMixin:
            return None
        return user.id

    async def ended_sessions(self, session_ids: Collection[str]) -> set[str]:
        """Of these fingerprints, return those of sessions that ended."""
        return set(session_ids) - await self.repo.valid_sessions(session_ids)

    async def waiting_members(self) -> list[tuple[uuid.UUID, uuid.UUID]]:
        """Return (room, user) for every person in a room that has not started."""
        return await self.repo.waiting_members()

    async def room_versions(
        self, room_ids: Collection[uuid.UUID]
    ) -> dict[uuid.UUID, tuple[int, int]]:
        return await self.repo.room_versions(room_ids)

    async def welcome(self, user_id: uuid.UUID) -> ServerWelcome:
        # The queue first: who gets a game between the two reads is told `matched`.
        joined_at = await self.repo.queue_joined_at(user_id)
        games = await self.repo.open_games(user_id)
        running = [game for game in games if game.status == GameStatus.RUNNING]
        lobbies = [game for game in games if game.status == GameStatus.LOBBY]
        # A room and its game are one row, so they share their id.
        rooms = lobbies + [game for game in running if game.kind == GameKind.PRIVATE]
        return ServerWelcome(
            type="welcome",
            protocol=5,
            user_id=str(user_id),
            room_id=str(rooms[0].id) if rooms else None,
            game_id=str(running[0].id) if running else None,
            queue=waiting_since(joined_at) if joined_at else {"type": "idle"},
        )
