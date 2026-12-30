"""Follow games and talk at them: sections "Following" and "End, talk and privacy"."""

import uuid
from dataclasses import replace
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from pydantic import Secret

from app.engine.contract import State
from app.modules.games import (
    BotReason,
    Game,
    GameKind,
    GameNotRunningError,
    GameStatus,
    LockedGame,
)
from app.modules.games.spectating import hides_its_end_from
from app.modules.play import presence
from app.modules.play.announcer import Announcer
from app.modules.play.audiences import Audiences, Follower
from app.modules.play.clients import Client
from app.modules.play.dependencies import game_service, glance, play_service
from app.modules.play.game_messages import (
    game_over,
    game_status,
    snapshot,
    status_news,
    who_plays,
)
from app.modules.play.messages import (
    Reaction,
    ServerGameStatus,
    ServerSeatSnapshot,
    ServerSpectatorSnapshot,
)
from app.modules.play.moves import seat_of
from app.modules.play.news import MOST_PLAYERS, for_everyone, seat_taken
from app.modules.play.processes import Processes
from app.repositories.exceptions import NotFoundError

if TYPE_CHECKING:
    from app.modules.play.messages import (
        ServerReaction,
    )


class NotAllowedError(Exception):
    """The socket does not follow this game from a seat (WS-TALK-1)."""


class Tables:
    def __init__(
        self,
        process_id: uuid.UUID,
        audiences: Audiences,
        announcer: Announcer,
        processes: Processes,
    ) -> None:
        self._process_id = process_id
        self._audiences = audiences
        self._announcer = announcer
        self._processes = processes

    @staticmethod
    def is_seated(client: Client, game_id: uuid.UUID) -> bool:
        """Whether the socket follows this game from a seat, as far as is known here."""
        follower = client.following
        return (
            follower is not None
            and follower.game_id == game_id
            and follower.seat is not None
        )

    async def watch(self, client: Client, game_id: uuid.UUID) -> bool:
        """Follow a game and send its snapshot. False: there is none for this user."""
        if client.following is not None and client.following.game_id != game_id:
            await self.stop_watching(client)
        try:
            if not (await glance(game_id, client.user_id)).may_watch:
                raise NotFoundError()
            async with (
                game_service() as games,
                self._announcer.changing(game_id) as tell,
                games.locked(game_id) as locked,
            ):
                game = locked.game
                seat = _seat_at_table(game, client.user_id)
                if client.connection.is_closing:
                    # Replaced while it waited for the lock: it must not win back.
                    return True
                if not _may_watch(game, seat):
                    raise NotFoundError()
                before = who_plays(game)
                # While the game is locked: no move can fall between this and the
                # state, and the last socket to get here is the newest (WS-TAB-1).
                follower = self._audiences.follow(client, game_id, seat)
                if seat is not None:
                    follower.watch_number = await self._take_seat(locked, seat)
                    tell(seat_taken(game_id, seat, follower.watch_number))
                first = self._snapshot(game, locked.state, seat)
                if game.status == GameStatus.RUNNING and who_plays(game) != before:
                    tell(status_news(game))
        except NotFoundError:
            await self.stop_watching(client)
            return False
        except Exception:
            await self.stop_watching(client)  # WS-WATCH-5
            raise
        self._audiences.start(follower, first, first["seq"])
        return True

    async def _take_seat(self, locked: LockedGame, seat: int) -> int:
        if locked.game.status != GameStatus.RUNNING:
            return await locked.hold_seat(seat, self._process_id)
        return await presence.arrive(locked, seat, self._process_id, datetime.now(UTC))

    async def catch_up(self, game_id: uuid.UUID, seq: int | None = None) -> None:
        """Send a new snapshot to the sockets that missed move ``seq``, or to all of
        this process, because any of them may have missed something (WS-WATCH-4).
        """
        if seq is not None and not self._audiences.behind(game_id, seq):
            return
        held: list[Follower] = []
        try:
            async with (
                game_service() as games,
                self._announcer.changing(game_id),
                games.locked(game_id) as locked,
            ):
                game = locked.game
                held = self._audiences.hold(game_id, None if seq is None else game.seq)
                snapshots = [
                    (follower, self._snapshot(game, locked.state, follower.seat))
                    for follower in held
                    if not self._is_replaced(locked, follower)
                    and not self._has_left(game, follower)
                ]
        except BaseException:
            self._audiences.let_go(held)
            raise
        for follower, fresh in snapshots:
            self._audiences.start(follower, fresh, fresh["seq"])

    def _is_replaced(self, locked: LockedGame, follower: Follower) -> bool:
        """Close a socket whose seat a newer one took while this process heard nothing
        (WS-TAB-1)."""
        if follower.seat is None or (
            follower.watch_number >= locked.seat(follower.seat).watch_number
        ):
            return False
        self._audiences.replace(follower)
        return True

    def _has_left(self, game: Game, follower: Follower) -> bool:
        """Let go of a socket whose person left the game, or deleted their account,
        while this process heard nothing: it may not see the seat (WS-WATCH-2)."""
        user_id = follower.client.user_id
        if follower.seat is None or _seat_at_table(game, user_id) == follower.seat:
            return False
        self._audiences.dismiss(follower, game_status(game))
        return True

    def _snapshot(
        self, game: Game, state: Secret[State], seat: int | None
    ) -> ServerSeatSnapshot | ServerSpectatorSnapshot:
        return snapshot(
            game,
            state,
            seat,
            self._audiences.recent_moves(game.id, seat, game.seq),
        )

    async def stop_watching(self, client: Client) -> None:
        """Follow nothing. If nobody else holds the seat, tell the others."""
        follower = self._audiences.leave(client)
        if follower is None or follower.seat is None:
            return
        server_ends = client.connection.close_reason == "server_restart"
        await self._processes.release(
            follower.game_id,
            follower.seat,
            self._process_id,
            follower.watch_number,
            ended=datetime.now(UTC) if server_ends else None,
        )

    async def rematch_appeared(self, game_id: uuid.UUID) -> None:
        """Send ``game_over`` again, now with the room of the rematch (WS-END-1)."""
        async with (
            game_service() as games,
            self._announcer.changing(game_id) as tell,
            games.locked(game_id) as locked,
        ):
            game = locked.game
            tell(for_everyone(game_id, game.players, game_over(game)))

    async def react(
        self, client: Client, game_id: uuid.UUID, reaction: Reaction
    ) -> bool:
        """Say something to everyone at the table. False: not from this socket."""
        follower = client.following
        if follower is None or follower.game_id != game_id or follower.seat is None:
            return False
        said: ServerReaction = {
            "type": "reaction",
            "game_id": str(game_id),
            "seat": follower.seat,
            "reaction": reaction,
        }
        async with self._announcer.changing(game_id) as tell:
            tell(for_everyone(game_id, MOST_PLAYERS, said))
        async with play_service() as play:
            await play.repo.leave_in_trail(game_id, said)
        return True

    async def resume_play(
        self, client: Client, game_id: uuid.UUID
    ) -> ServerGameStatus | None:
        """Give the seat back to its person, and tell everyone (WS-AWAY-3).

        If they already play, return the status, for the sender alone (WS-AWAY-4).
        """
        follower = client.following
        if follower is None or follower.game_id != game_id or follower.seat is None:
            raise NotAllowedError()
        async with (
            game_service() as games,
            self._announcer.changing(game_id) as tell,
            games.locked(game_id) as locked,
        ):
            game = locked.game
            if (
                client.following is not follower
                or _seat_at_table(game, client.user_id) != follower.seat
            ):
                raise NotAllowedError()  # Replaced, or it left while this waited.
            if game.status == GameStatus.RUNNING and presence.resume(
                locked, follower.seat, datetime.now(UTC)
            ):
                tell(status_news(game))
                return None
            return game_status(game)

    async def leave_game(self, game_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        """The person leaves a running game for good, and a bot plays on (WS-AWAY-2).
        Doing it again changes nothing. Tell whether the game is ranked.
        """
        if not (await glance(game_id, user_id)).has_seat:
            raise NotFoundError(detail=f"Game {game_id} not found")
        async with (
            game_service() as games,
            self._announcer.changing(game_id) as tell,
            games.locked(game_id) as locked,
        ):
            game = locked.game
            number = seat_of(game, user_id)
            if number is None:
                raise NotFoundError(detail=f"Game {game_id} not found")
            if hides_its_end_from(game, user_id):
                return False  # Again. Only private games have spectators.
            if game.status != GameStatus.RUNNING:
                raise GameNotRunningError()
            if locked.seat(number).bot_reason != BotReason.LEFT:
                presence.take_over(locked, number, BotReason.LEFT, datetime.now(UTC))
                tell(replace(status_news(game), leaver=number))
            return game.kind == GameKind.RANKED


def _seat_at_table(game: Game, user_id: uuid.UUID) -> int | None:
    seat = seat_of(game, user_id)
    if seat is not None and game.seats[seat].bot_reason == BotReason.LEFT:
        return None  # Like anyone without a seat (WS-WATCH-2).
    return seat


def _may_watch(game: Game, seat: int | None) -> bool:
    """Only its players see a game as it is now. Spectators are in ``gallery.py``."""
    return game.started_at is not None and seat is not None
