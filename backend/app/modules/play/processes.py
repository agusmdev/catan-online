"""Which server processes are alive, and what happens to the seats of one that ended.

WS-CLOCK-4: each process stores every 5 s that it is alive. After 15 s without, it ended
at the last of these. A time while none is alive is an ``Outage``: who starts or wakes
stores it before it changes any game, and ``outages.py`` gives it back to each of them.
"""

import asyncio
import uuid
from collections import deque
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from loguru import logger

from app.core.config import settings
from app.modules.games import GameBusyError, GameStatus
from app.modules.play import presence
from app.modules.play.announcer import Announcer
from app.modules.play.audiences import Audiences
from app.modules.play.dependencies import game_service, play_service
from app.modules.play.game_messages import status_news
from app.repositories.exceptions import NotFoundError

# How often to look again at something that takes a moment, and how long to wait for it.
_LOOK_EVERY_S = 0.05
_SETTLE_S = 8.0  # The browser gives up after 10 s (WS-CONN-2).


class Processes:
    """This process, as the others see it, and the others."""

    def __init__(
        self,
        process_id: uuid.UUID,
        audiences: Audiences,
        announcer: Announcer,
        close_sockets: Callable[[], None],
        hears: Callable[[uuid.UUID], bool],
    ) -> None:
        self._id = process_id
        self._audiences = audiences
        self._announcer = announcer
        self._close_sockets = close_sockets
        self._hears = hears
        # When it last stored that it is alive. By the clock of the deadlines, which also
        # goes on while a machine sleeps.
        self._alive_at = datetime.now(UTC)
        # Whether ``join`` is done: it knows whether there was an outage.
        self._has_joined = False
        # When the outages began that this process found, for ``settle_games``.
        self._outages: asyncio.Queue[datetime] = asyncio.Queue()

    def is_overdue(self, now: datetime) -> bool:
        """Whether this process counts as ended: it hung, or could not store anything.
        Until ``run`` has settled that, no game changes through it."""
        limit = timedelta(seconds=settings.PROCESS_ENDED_SECONDS)
        return now - self._alive_at > limit

    async def until_settled(self) -> None:
        """Wait until this process may change games: it knows whether there was an outage.
        Raises ``GameBusyError`` if that takes too long."""
        for _ in range(int(_SETTLE_S / _LOOK_EVERY_S)):
            if self._has_joined and not self.is_overdue(datetime.now(UTC)):
                return
            await asyncio.sleep(_LOOK_EVERY_S)
        raise GameBusyError()

    async def join(self) -> None:
        """Find out whether another process is alive. If not, store the outage."""
        async with play_service() as play:
            await play.repo.store_start(self._id, datetime.now(UTC))
        first = await self._last_signs()
        while not await self._settle(first, None):
            await asyncio.sleep(settings.PROCESS_ALIVE_SECONDS / 10)
        self._has_joined = True

    async def run(self) -> None:
        """Stay alive, and look after the seats of processes that did not."""
        while True:
            await asyncio.sleep(settings.PROCESS_ALIVE_SECONDS)
            try:
                if self.is_overdue(now := datetime.now(UTC)):
                    silent = (now - self._alive_at).total_seconds()
                    logger.warning("process_was_silent", seconds=round(silent, 1))
                    await self._come_back()
                else:
                    await self._store_alive()
                await self._end_silent_processes()
                await self._free_lost_seats()
            except Exception:
                # Usually an outage. The next round does it all.
                logger.exception("process_check_failed")

    async def _come_back(self) -> None:
        """This process was silent for so long that it counts as ended. Others gave its
        seats away, or, if nobody was alive, every game stood still."""
        first = await self._last_signs()
        while not await self._settle(first, self._alive_at):
            await asyncio.sleep(settings.PROCESS_ALIVE_SECONDS / 10)
        # Only now: a socket that closes tells its game that the person is gone.
        self._close_sockets()

    async def leave(self) -> None:
        """This process ends now. One that did not settle an outage yet says nothing: the
        next would take that for a sign that the games went on."""
        now = datetime.now(UTC)
        if self._has_joined and not self.is_overdue(now):
            async with play_service() as play:
                await play.repo.store_alive(self._id, now, has_left=True)

    async def _store_alive(self) -> None:
        # The time before the write: a process that hangs during it, or later in the
        # same round, must notice that it was silent.
        began = datetime.now(UTC)
        async with play_service() as play:
            await play.repo.store_alive(self._id, began)
        self._alive_at = began

    async def _is_still_alive(self) -> bool:
        """To ask during long work, which must not look like silence. False: it was silent
        for too long meanwhile, and ``run`` has to settle that first."""
        now = datetime.now(UTC)
        if self.is_overdue(now):
            return False
        if now - self._alive_at > timedelta(seconds=settings.PROCESS_ALIVE_SECONDS):
            await self._store_alive()
        return True

    async def _last_signs(self) -> dict[uuid.UUID, datetime]:
        """When each other process that ran games last said that it is alive."""
        async with play_service() as play:
            others = await play.repo.other_processes(self._id)
        return {id_: s.last_alive_at for id_, s in others.items() if s.ran_games}

    # --- After an outage ----------------------------------------------------

    async def _settle(
        self, first: dict[uuid.UUID, datetime], mine: datetime | None
    ) -> bool:
        """Say that this process is alive, and store the outage if nobody was. False: not
        sure yet, ask again soon.

        ``first`` is what the others said when this began, ``mine`` the last sign of this
        process if it ran games before. Of those that start or wake together one stores
        the outage, and the others then see that it is alive.
        """
        began_at = None
        async with play_service() as play:
            if not await play.repo.lock_outage():
                return False
            others = {
                id_: signs
                for id_, signs in (await play.repo.other_processes(self._id)).items()
                if signs.ran_games
            }
            now = datetime.now(UTC)
            lease = now - timedelta(seconds=settings.PROCESS_ENDED_SECONDS)
            # Who starts now can only have heard those that are there now. But one that hung
            # answers too when it wakes, and by then nobody was alive.
            is_somebody_alive = any(
                signs.last_alive_at != first.get(id_)
                or (
                    mine is None
                    and signs.last_alive_at > lease
                    and not signs.has_left
                    and self._hears(id_)
                )
                for id_, signs in others.items()
            )
            if not is_somebody_alive:
                # A living one would have said so by now. Who starts is in a hurry: players
                # wait for it. Who wakes is not, and gives the others their full time.
                sure = timedelta(
                    seconds=settings.PROCESS_ENDED_SECONDS
                    if mine
                    else 1.5 * settings.PROCESS_ALIVE_SECONDS
                )
                if any(
                    not signs.has_left and now - signs.last_alive_at <= sure
                    for signs in others.values()
                ):
                    return False
                last = [signs.last_alive_at for signs in others.values()]
                began_at = max([*last, *([mine] if mine else [])], default=None)
                if began_at is not None:
                    await play.repo.add_outage(began_at, now)
            await play.repo.store_alive(self._id, now)
        self._alive_at = now
        if began_at is not None:
            self._outages.put_nowait(began_at)
        return True

    async def settle_games(self) -> None:
        """After each outage lock every game once, which settles it. A game that somebody
        needs earlier does not wait for this, and nobody waits for one that is busy."""
        while True:
            began_at = await self._outages.get()
            try:
                async with play_service() as play:
                    running = await play.repo.running_games()
                waiting = deque(running)
                while waiting:
                    game_id = waiting.popleft()
                    try:
                        async with game_service() as games, games.locked(game_id):
                            pass
                    except GameBusyError:
                        waiting.append(game_id)
                        await asyncio.sleep(_LOOK_EVERY_S)
                    except NotFoundError:
                        pass
                    except Exception:
                        # The others need their time all the same.
                        logger.bind(game_id=str(game_id)).exception("game_not_settled")
                away = (datetime.now(UTC) - began_at).total_seconds()
                logger.info("games_continued", games=len(running), away_s=away)
            except Exception:
                logger.exception("games_not_found")  # Each is, when it is due.

    async def _end_silent_processes(self) -> None:
        limit = datetime.now(UTC) - timedelta(seconds=settings.PROCESS_ENDED_SECONDS)
        async with play_service() as play:
            others = await play.repo.other_processes(self._id)
        for process_id, signs in others.items():
            if (ended := signs.last) >= limit:
                continue
            async with play_service() as play:
                seats = await play.repo.held_seats(process_id)
            for game_id, seat, watch_number in seats:
                if not await self._is_still_alive():
                    return
                try:
                    await self.release(
                        game_id, seat, process_id, watch_number, ended=ended
                    )
                except GameBusyError:
                    pass  # It may have hung with the game locked, until Postgres ends that.
            async with play_service() as play:
                await play.repo.forget_process(process_id, signs)

    async def _free_lost_seats(self) -> None:
        """A socket closed while the database was away, and nobody could store it."""
        async with play_service() as play:
            seats = await play.repo.held_seats(self._id)
        for game_id, seat, watch_number in seats:
            if not await self._is_still_alive():
                return
            if not self._audiences.has_seat(game_id, seat):
                await self.release(game_id, seat, self._id, watch_number)

    async def release(
        self,
        game_id: uuid.UUID,
        number: int,
        process_id: uuid.UUID,
        watch_number: int,
        *,
        ended: datetime | None = None,
    ) -> None:
        """The socket of a seat is gone, or, with ``ended``, its whole process.

        Nothing happens if a newer socket, here or in another process, has the seat.
        """
        try:
            async with (
                game_service() as games,
                self._announcer.changing(game_id) as tell,
                games.locked(game_id) as locked,
            ):
                seat, game = locked.seat(number), locked.game
                if (seat.process_id, seat.watch_number) != (process_id, watch_number):
                    return
                if game.status != GameStatus.RUNNING:
                    locked.free_seat(number)
                    return
                if ended is None:
                    presence.go_away(locked, number, datetime.now(UTC))
                else:
                    presence.lose_process(locked, number, ended)
                tell(status_news(game))
        except NotFoundError:
            pass
