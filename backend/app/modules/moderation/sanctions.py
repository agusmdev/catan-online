"""What an operator can do to the account that a report is about.

It runs in the command, not in a server process. So it tells the servers what they
cannot find out by themselves: that a bot plays a seat now. They notice on their own,
within seconds, that a session ended and that somebody left a room.
"""

import json
import uuid
from collections.abc import Iterable
from datetime import UTC, datetime

from app.modules.games import BotReason, Game, GameStatus
from app.modules.play import presence
from app.modules.play.dependencies import game_service, play_service, room_service
from app.modules.play.game_messages import status_news
from app.modules.play.line import write
from app.modules.play.moves import seat_of
from app.modules.play.quick_games import Announcement, announcing
from app.modules.rooms.exceptions import AlreadyPlayingError
from app.user.auth.exceptions import InvalidSessionError


async def withdraw(user_id: uuid.UUID) -> int:
    """Take a deactivated person out of the queue, their room and their running games,
    where a bot plays on. Return how many games. Doing it again changes nothing.
    """
    try:
        async with room_service() as rooms, rooms.out_of_every_room(user_id):
            pass
    except AlreadyPlayingError:
        pass  # Who plays is in no room and in no queue.
    except InvalidSessionError:
        return 0  # They deleted the account meanwhile, and a bot plays already.
    async with play_service() as play:
        games = [
            game.id
            for game in await play.repo.open_games(user_id)
            if game.status == GameStatus.RUNNING
        ]
    return sum([await _leave_game(game_id, user_id) for game_id in games])


async def _leave_game(game_id: uuid.UUID, user_id: uuid.UUID) -> bool:
    """As ``Tables.leave_game``, whose announcer belongs to a server process."""
    leaver: int | None = None

    def note(games: Iterable[Game]) -> Announcement | None:
        if leaver is None:
            return None
        game = next(iter(games))
        (message,) = status_news(game).to_spectators
        news = [{"type": "say", "message": message, "leaver": leaver}]
        text = write(
            {
                "kind": "game",
                "from": "moderation",
                "number": 0,
                "game": str(game_id),
                "news": news,
            }
        )
        trail = (game_id, None, json.dumps(news, separators=(",", ":")))
        return Announcement(text, trail if game.spectators_allowed else None)

    before = announcing.set(note)
    try:
        async with game_service() as games, games.locked(game_id) as locked:
            number = seat_of(locked.game, user_id)
            if (
                number is not None
                and locked.game.status == GameStatus.RUNNING
                and locked.seat(number).bot_reason != BotReason.LEFT
            ):
                presence.take_over(locked, number, BotReason.LEFT, datetime.now(UTC))
                leaver = number
    finally:
        announcing.reset(before)
    return leaver is not None
