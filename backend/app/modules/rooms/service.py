"""Room service - business logic layer: who may change a room, and what follows.

The changes themselves are in ``LockedRoom``.

- A person waits in one place at a time: a room, or the queue for a ranked game
  (``modules/matchmaking``). Entering a room takes them out of the other place, so
  nobody holds a seat in a room they are not looking at.
- Who plays a game cannot enter a room until it ends or they leave it, so a person
  is in at most one running game. A room that starts at the same moment counts:
  entering locks the user's rooms, and then looks at what they became.
- Of two requests for one seat, colour or last place, the second one waits for the
  lock, sees the result of the first and gets a typed error.
- Whom the host removes cannot come back, by any way in, until the host lets them.
- Deleting an account empties its seat and host field in the database, without this
  module. ``LockedRoom.settle`` repairs that before each change, on the next read,
  and in ``sweep``.
- Who only watches (``watch``) has no seat, and sees the game late. Until they do, nothing
  here may tell somebody with the code that the game ended (``is_still_shown``).
- A public room is in a list with its code, so everybody may join or watch. The list keeps
  the same secret about the end. A rematch starts private, with places for the same people.
- A rematch is a new room that the ended game points to. Whoever asks first makes it,
  under the lock of that game, and whoever asks later enters it.
"""

import math
import uuid
from collections.abc import AsyncGenerator, Awaitable, Callable, Mapping, Sequence
from collections.abc import Set as AbstractSet
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta

from fastapi_pagination import Page, Params
from loguru import logger

from app.core.client_address import network_of
from app.engine.contract import Colour
from app.modules.games import (
    BotLevel,
    BotReason,
    Game,
    GameBusyError,
    GameKind,
    GameSeat,
    GameService,
    GameStatus,
    RoomAttemptKind,
    RoomSettings,
)
from app.modules.games.invite_code import normalize_invite_code
from app.modules.games.spectating import (
    MAX_SPECTATORS,
    WATCHED_AFTER_END,
    delay_ms,
    hides_its_end_from,
    is_still_shown,
    lag,
)
from app.modules.play.messages import Room
from app.modules.rooms.exceptions import (
    AlreadyPlayingError,
    GameNotEndedError,
    NoRematchInRankedError,
    NotRoomHostError,
    OnlyHostCanInviteError,
    PlayerNotInRoomError,
    RemovedFromRoomError,
    RoomClosedError,
    RoomLimitReachedError,
    RoomNotFoundError,
    RoomStartedError,
    SpectatorsNotAllowedError,
    TooManySpectatorsError,
    TooManyWrongCodesError,
)
from app.modules.rooms.expansions import check_available
from app.modules.rooms.live import (
    GoneReason,
    RoomChange,
    connected_users,
    room_changed,
)
from app.modules.rooms.locked_room import (
    LockedRoom,
    is_open,
    is_open_to,
    is_settled,
    seat_of,
)
from app.modules.rooms.repository import RoomRepository
from app.modules.rooms.schemas import (
    RoomPreview,
    SpectatorsResponse,
    WatchResponse,
    to_preview,
    to_room,
)
from app.repositories.base_repository import QueryOptions
from app.repositories.exceptions import NotFoundError
from app.services.base_crud_service import BaseService
from app.user.auth.exceptions import InvalidSessionError
from app.user.models import User
from app.user.schemas import PublicProfileResponse

# The limit of a user comes first, so that nobody can lock out the people who share
# their network. The one of the address only stops somebody who makes many guests.
# 300 guesses an hour at 38 thousand million codes find nothing.
ATTEMPT_WINDOW = timedelta(hours=1)
ROOMS_PER_USER = 10
ROOMS_PER_ADDRESS = 100
WRONG_CODES_PER_USER = 30
WRONG_CODES_PER_ADDRESS = 300

# A room where nothing changed for this long is closed. A link sent in the morning
# still works at night.
ABANDONED_AFTER = timedelta(hours=24)
# How long the link of a room that closed before its game says so.
FORGET_CLOSED_AFTER = timedelta(days=30)

Gone = Mapping[uuid.UUID, GoneReason]
# Who watches a game now without a seat: ``Gallery.people``.
Watchers = Callable[[uuid.UUID], AbstractSet[uuid.UUID]]


class RoomService(BaseService[Game]):
    repo: RoomRepository

    def __init__(self, repo: RoomRepository, games: GameService) -> None:
        self.repo = repo
        self.games = games

    # --- Read ---------------------------------------------------------------

    async def get(self, room_id: uuid.UUID, user_id: uuid.UUID) -> Room:
        """Return the room to a member. The socket sends the same."""
        room = await self.repo.read(room_id)
        if room is None or not (
            is_open_to(room, user_id) or _seems_open(room, user_id)
        ):
            raise _not_found(room_id)
        self._log_entity(room_id)
        if is_settled(room) or not is_open(room):
            return to_room(room, await connected_users(room_id))
        async with self._locked(room_id, user_id) as locked:
            answer = await self._answer(locked)
        await self._announce(locked)
        return answer

    async def public_rooms(
        self, user_id: uuid.UUID, pagination: Params, *, started: bool
    ) -> Page[Game]:
        """The public rooms that the user can join, or whose game they can watch."""
        options = QueryOptions(
            base_query=self.repo.public_rooms(user_id, started=started)
        )
        page = await self.repo.get_all_paginated(pagination, options=options)
        # The seats are read after the rooms: one that closed in between has none.
        page.items = [room for room in page.items if any(s.player for s in room.seats)]
        return page

    # --- Enter and leave ----------------------------------------------------

    async def create_room(
        self, user_id: uuid.UUID, settings: RoomSettings, client_address: str
    ) -> Room:
        check_available(settings.expansion)
        await self._count_new_room(user_id, client_address)
        await self.repo.commit()

        async with self._entering(user_id) as rooms:
            others = await self._leave_all(user_id, rooms)
            room_id = await self.games.create_room(user_id, settings)
        await self._announce(*others, gone={user_id: "left"})
        return await self.get(room_id, user_id)

    async def preview(
        self, user_id: uuid.UUID, code: str, client_address: str
    ) -> RoomPreview:
        """Tell who invites, before the user enters. Raise what ``join`` would, except
        that a full room can be looked at.
        """
        room_id = await self._find_by_code(user_id, code, client_address)
        room = await self.repo.read(room_id)
        if room is not None and is_open(room) and not is_settled(room):
            async with self.games.locked_all([room_id], LockedRoom) as rooms:
                if room_id in rooms:
                    await rooms[room_id].settle()
            await self._announce(*rooms.values())
            room = await self.repo.read(room_id)
        if room is None or not (is_open(room) or is_still_shown(room)):
            raise RoomClosedError()
        if seat_of(room, user_id) is None:
            has_people = any(seat.player for seat in room.seats)
            if room.status != GameStatus.LOBBY and not (
                room.spectators_allowed and has_people
            ):
                raise RoomStartedError()
            if await self.repo.was_removed(room_id, user_id):
                raise RemovedFromRoomError()
        return to_preview(room, is_player=_plays(room, user_id))

    async def join(self, user_id: uuid.UUID, code: str, client_address: str) -> Room:
        room_id = await self._find_by_code(user_id, code, client_address)
        return await self.enter(user_id, room_id)

    async def enter(
        self, user_id: uuid.UUID, room_id: uuid.UUID, like: GameSeat | None = None
    ) -> Room:
        """Join a room that the user may enter: they know its code, were invited, or
        played the game before. Then ``like`` is the seat they had.
        """
        others: list[LockedRoom] = []
        answer = None
        # Without the lock, or strangers with the code could hold up a running game.
        seen = await self.repo.read(room_id)
        if seen is not None and _seems_open(seen, user_id):
            return to_room(seen, await connected_users(room_id))
        _refuse_entry(seen, user_id)
        async with self._entering(user_id, room_id) as rooms:
            locked = rooms.pop(room_id, None)
            if locked is None:
                raise RoomClosedError()
            _refuse_entry(locked.game, user_id)
            is_member = seat_of(locked.game, user_id) is not None
            await locked.settle()
            # It closes if everybody in it had deleted their account.
            if is_open(locked.game):
                if not is_member:
                    others = await self._leave_all(user_id, rooms)
                    await locked.sit_down(user_id, like)
                answer = await self._answer(locked)
        await self._announce(locked)
        await self._announce(*others, gone={user_id: "left"})
        if answer is None:
            raise RoomClosedError()
        return answer

    async def leave(self, room_id: uuid.UUID, user_id: uuid.UUID) -> None:
        async with self._lobby(room_id, user_id) as locked:
            await locked.take_out(user_id)
        await self._announce(locked, gone={user_id: "left"})

    async def close(self, room_id: uuid.UUID, user_id: uuid.UUID) -> None:
        async with self._lobby(room_id, user_id, host_only=True) as locked:
            gone = await locked.close_room()
        await self._announce(locked, gone=gone)

    # --- Spectators ---------------------------------------------------------

    async def watch(
        self, user_id: uuid.UUID, code: str, client_address: str, watchers: Watchers
    ) -> WatchResponse:
        """Let somebody with the link watch the game of the room, without a seat. They
        may ask before it starts. It takes no lock, so it cannot hold up a move.
        """
        room_id = await self._find_by_code(user_id, code, client_address)
        room = await self.repo.read(room_id)
        if room is None or not (is_open(room) or is_still_shown(room)):
            raise RoomClosedError()
        opens_in_ms = None
        if room.started_at is not None:
            left = room.started_at + lag() - datetime.now(UTC)
            opens_in_ms = max(0, math.ceil(left.total_seconds() * 1000))
        is_player = _plays(room, user_id)
        if not is_player:
            if not room.spectators_allowed:
                raise SpectatorsNotAllowedError()
            if await self.repo.was_removed(room_id, user_id):
                raise RemovedFromRoomError()
            if len(watchers(room_id) | {user_id}) > MAX_SPECTATORS:
                raise TooManySpectatorsError()
            await self.repo.add_spectator(room_id, user_id)
            await self.repo.commit()
        return WatchResponse(
            game_id=room_id,
            delay_ms=delay_ms(),
            opens_in_ms=opens_in_ms,
            is_player=is_player,
        )

    async def spectators(
        self, room_id: uuid.UUID, user_id: uuid.UUID, watchers: Watchers
    ) -> SpectatorsResponse:
        """Tell the people of a room how many watch, and its host also who."""
        room = await self.repo.read(room_id)
        seat = seat_of(room, user_id) if room else None
        if room is None or not is_open(room) or seat is None:
            raise _not_found(room_id)
        if seat.bot_reason == BotReason.LEFT:
            raise _not_found(room_id)  # They may be one of the spectators.
        self._log_entity(room_id)
        user_ids = watchers(room_id)
        people = None
        if room.host_id == user_id:
            people = [
                PublicProfileResponse.model_validate(person)
                for person in await self.repo.people(user_ids)
            ]
        return SpectatorsResponse(
            public=room.is_public,
            allowed=room.spectators_allowed,
            delay_ms=delay_ms(),
            limit=MAX_SPECTATORS,
            watching=len(user_ids),
            people=people,
        )

    async def allow_spectators(
        self, room_id: uuid.UUID, user_id: uuid.UUID, allowed: bool, watchers: Watchers
    ) -> SpectatorsResponse:
        """Whoever watches stops within a moment when this turns it off
        (``Gallery``)."""
        async with self._locked(room_id, user_id) as locked:
            _check_host(locked.game, user_id)
            await locked.allow_spectators(allowed)
        await self._announce(locked)
        return await self.spectators(room_id, user_id, watchers)

    async def make_public(
        self, room_id: uuid.UUID, user_id: uuid.UUID, public: bool, watchers: Watchers
    ) -> SpectatorsResponse:
        """Only before the start: nobody finds out in a game that strangers find it."""
        async with self._lobby(room_id, user_id, host_only=True) as locked:
            await locked.make_public(public)
        await self._announce(locked)
        return await self.spectators(room_id, user_id, watchers)

    async def remove_spectator(
        self, room_id: uuid.UUID, user_id: uuid.UUID, spectator_id: uuid.UUID
    ) -> None:
        """Take out somebody who watches. The link does not let them back in."""
        seen = await self.repo.read(room_id)
        if seen is not None and _seems_open(seen, user_id):
            # A host who left, and does not know yet that the game ended.
            _check_host(seen, user_id)
            await self._stop_spectator(seen, spectator_id)
            await self.repo.commit()
            return
        async with self._locked(room_id, user_id) as locked:
            _check_host(locked.game, user_id)
            await self._stop_spectator(locked.game, spectator_id)

    async def _stop_spectator(self, room: Game, spectator_id: uuid.UUID) -> None:
        if _plays(room, spectator_id) or not await self.repo.is_spectator(
            room.id, spectator_id
        ):
            raise PlayerNotInRoomError()
        if not await self.repo.was_removed(room.id, spectator_id):
            self.repo.add_removal(room.id, spectator_id)

    # --- Play again ---------------------------------------------------------

    async def rematch(
        self,
        game_id: uuid.UUID,
        user_id: uuid.UUID,
        client_address: str,
        rematch_appeared: Callable[[uuid.UUID], Awaitable[None]],
    ) -> Room:
        """Enter the room of the rematch, and make it if this is the first to ask.

        ``rematch_appeared`` tells the viewers of the ended game.
        """
        while True:
            old = await self.repo.read(game_id)
            seat = seat_of(old, user_id) if old else None
            if old is None or seat is None:
                raise _not_found(game_id)
            self._log_entity(game_id)
            if old.kind == GameKind.RANKED:
                raise NoRematchInRankedError()
            if old.status in (GameStatus.LOBBY, GameStatus.RUNNING):
                raise GameNotEndedError()
            if seat.left and is_still_shown(old):
                raise GameNotEndedError()  # The end is news for them too.
            known = old.rematch_room_id
            room = await self.repo.read(known) if known else None
            # One that closed before its start is replaced: nobody can use it.
            if room and (is_open(room) or room.started_at is not None):
                return await self.enter(user_id, room.id, seat)
            room_id = await self._create_rematch(
                game_id, known, user_id, client_address
            )
            if room_id is not None:
                break
            # Somebody else was first. Look again.
        try:
            await rematch_appeared(game_id)
        except Exception:
            # The room is there, and a snapshot of the game shows it too.
            logger.exception("The rematch was not announced")
        return await self.get(room_id, user_id)

    async def _create_rematch(
        self,
        game_id: uuid.UUID,
        known: uuid.UUID | None,
        user_id: uuid.UUID,
        client_address: str,
    ) -> uuid.UUID | None:
        """Make the room, or return None if the game no longer points to ``known``."""
        async with self._entering(user_id, game_id) as rooms:
            old = rooms.pop(game_id, None)
            seat = seat_of(old.game, user_id) if old else None
            if old is None or seat is None:
                raise _not_found(game_id)
            if old.game.rematch_room_id != known:
                return None
            others = await self._leave_all(user_id, rooms)
            await self._count_new_room(user_id, client_address)
            settings = RoomSettings.model_validate(old.game, from_attributes=True)
            room_id = await self.games.create_room(user_id, settings, seat)
            new = await self.repo.read(room_id)
            if new is None:
                raise _not_found(room_id)
            new.spectators_allowed = old.game.spectators_allowed
            await LockedRoom(self.repo, new).seat_bots_of(old.game)
            old.set_rematch(room_id)
        await self._announce(*others, gone={user_id: "left"})
        return room_id

    # --- What each person chooses -------------------------------------------

    async def move_seat(
        self, room_id: uuid.UUID, user_id: uuid.UUID, number: int
    ) -> Room:
        return await self._change(
            room_id, user_id, lambda room: room.move_seat(user_id, number)
        )

    async def choose_colour(
        self, room_id: uuid.UUID, user_id: uuid.UUID, colour: Colour
    ) -> Room:
        return await self._change(
            room_id, user_id, lambda room: room.choose_colour(user_id, colour)
        )

    async def set_ready(
        self, room_id: uuid.UUID, user_id: uuid.UUID, ready: bool
    ) -> Room:
        return await self._change(
            room_id, user_id, lambda room: room.set_ready(user_id, ready)
        )

    # --- What the host decides ----------------------------------------------

    async def change_settings(
        self, room_id: uuid.UUID, user_id: uuid.UUID, settings: RoomSettings
    ) -> Room:
        check_available(settings.expansion)
        return await self._change(
            room_id,
            user_id,
            lambda room: room.change_settings(settings),
            host_only=True,
        )

    async def put_bot(
        self,
        room_id: uuid.UUID,
        user_id: uuid.UUID,
        number: int,
        level: BotLevel | None,
    ) -> Room:
        return await self._change(
            room_id, user_id, lambda room: room.put_bot(number, level), host_only=True
        )

    async def remove_bot(
        self, room_id: uuid.UUID, user_id: uuid.UUID, number: int
    ) -> Room:
        return await self._change(
            room_id, user_id, lambda room: room.remove_bot(number), host_only=True
        )

    async def remove_player(
        self, room_id: uuid.UUID, user_id: uuid.UUID, player_id: uuid.UUID
    ) -> Room:
        return await self._change(
            room_id,
            user_id,
            lambda room: room.remove_player(player_id),
            host_only=True,
            gone={player_id: "removed"},
        )

    async def removed_people(
        self, room_id: uuid.UUID, user_id: uuid.UUID
    ) -> Sequence[User]:
        """Return the people who can come back only if the host lets them."""
        room = await self.repo.read(room_id)
        if room is None or not (
            is_open_to(room, user_id) or _seems_open(room, user_id)
        ):
            raise _not_found(room_id)
        if room.host_id != user_id:
            raise NotRoomHostError()
        self._log_entity(room_id)
        return await self.repo.removed_people(room_id)

    async def let_back(
        self, room_id: uuid.UUID, user_id: uuid.UUID, player_id: uuid.UUID
    ) -> None:
        """Let a removed person enter again, with the code or an invitation."""
        async with self._lobby(room_id, user_id, host_only=True) as locked:
            await self.repo.delete_removal(room_id, player_id)
        await self._announce(locked)

    async def hand_over_host(
        self, room_id: uuid.UUID, user_id: uuid.UUID, new_host_id: uuid.UUID
    ) -> Room:
        return await self._change(
            room_id,
            user_id,
            lambda room: room.hand_over_host(new_host_id),
            host_only=True,
        )

    async def start(self, room_id: uuid.UUID, user_id: uuid.UUID) -> Room:
        return await self._change(
            room_id, user_id, lambda room: room.start_game(), host_only=True
        )

    # --- For the queue ------------------------------------------------------

    @asynccontextmanager
    async def out_of_every_room(self, user_id: uuid.UUID) -> AsyncGenerator[None]:
        """Take a user who does not play out of the room and the queue where they wait,
        and hold them for a change that must go together with that.
        """
        async with self._entering(user_id) as rooms:
            others = await self._leave_all(user_id, rooms)
            yield
        await self._announce(*others, gone={user_id: "left"})

    # --- For invitations ----------------------------------------------------

    @asynccontextmanager
    async def waiting_room(
        self, room_id: uuid.UUID, user_id: uuid.UUID
    ) -> AsyncGenerator[Game]:
        """Hold a room that has not started, for a member who stores something about it."""
        async with self._lobby(room_id, user_id) as locked:
            yield locked.game
        # It may have lost a deleted account on the way.
        await self._announce(locked)

    async def admit(
        self, room: Game, inviter_id: uuid.UUID, invited_id: uuid.UUID
    ) -> None:
        """In a ``waiting_room`` block: let a removed person back because the host
        invites them, as ``let_back`` does. An invitation of anybody else is refused.
        """
        if await self.repo.was_removed(room.id, invited_id):
            if room.host_id != inviter_id:
                raise OnlyHostCanInviteError()
            await self.repo.delete_removal(room.id, invited_id)

    # --- Clean-up -----------------------------------------------------------

    async def sweep(self) -> None:
        """Close abandoned rooms, repair those that lost an account, and forget old ones."""
        now = datetime.now(UTC)
        abandoned = now - ABANDONED_AFTER
        lobbies = await self.repo.lobbies_to_clean(abandoned)
        closed = await self.repo.closed_rooms(now - FORGET_CLOSED_AFTER)
        await self.repo.commit()
        for room_id in lobbies:
            try:
                await self._clean(room_id, abandoned)
            except GameBusyError:
                logger.bind(room_id=str(room_id)).info("Room busy: next sweep")
        for room_id in closed:
            async with self.games.locked_all([room_id], LockedRoom) as rooms:
                if room_id in rooms:
                    await rooms[room_id].forget()
        # Twice the time, so that nothing goes that somebody may still ask for.
        await self.repo.forget_spectators(now - 2 * WATCHED_AFTER_END)

    async def _clean(self, room_id: uuid.UUID, abandoned: datetime) -> None:
        gone: Gone = {}
        async with self.games.locked_all([room_id], LockedRoom) as rooms:
            locked = rooms.get(room_id)
            # Look again: it may have changed before we had the lock.
            if locked is None or locked.game.status != GameStatus.LOBBY:
                return
            if locked.game.updated_at < abandoned:
                gone = await locked.close_room()
                logger.bind(room_id=str(room_id)).info("Closed an abandoned room")
            else:
                await locked.settle()
        await self._announce(locked, gone=gone)

    # --- Find and lock ------------------------------------------------------

    async def _count_new_room(self, user_id: uuid.UUID, client_address: str) -> None:
        """Count a new room, or refuse it. The caller commits."""
        address = network_of(client_address)
        kind = RoomAttemptKind.CREATE
        by_user, by_address = await self.repo.count_attempts(
            kind, user_id, address, ATTEMPT_WINDOW
        )
        if by_user >= ROOMS_PER_USER or by_address >= ROOMS_PER_ADDRESS:
            raise RoomLimitReachedError()
        self.repo.add_attempt(kind, user_id, address)

    async def _find_by_code(
        self, user_id: uuid.UUID, code: str, client_address: str
    ) -> uuid.UUID:
        """Return the open room with this code. Only codes that never existed count
        as wrong, and at the limit the right ones stop working too: otherwise the
        guesses could go on.
        """
        code = normalize_invite_code(code)
        address = network_of(client_address)
        kind = RoomAttemptKind.WRONG_CODE
        by_user, by_address = await self.repo.count_attempts(
            kind, user_id, address, ATTEMPT_WINDOW
        )
        at_limit = (
            by_user >= WRONG_CODES_PER_USER or by_address >= WRONG_CODES_PER_ADDRESS
        )
        room = await self.repo.get_by_invite_code(code)
        if room is None:
            ended = await self.repo.ended_lately(code, datetime.now(UTC) - lag())
            if ended is not None and hides_its_end_from(ended, user_id):
                room = ended
        is_member = room is not None and seat_of(room, user_id) is not None
        if at_limit and not is_member:
            raise TooManyWrongCodesError()
        if room is None:
            if await self.repo.was_closed(code):
                raise RoomClosedError()
            self.repo.add_attempt(kind, user_id, address)
            await self.repo.commit()
            raise RoomNotFoundError()
        await self.repo.commit()
        self._log_entity(room.id)
        return room.id

    @asynccontextmanager
    async def _entering(
        self, user_id: uuid.UUID, room_id: uuid.UUID | None = None
    ) -> AsyncGenerator[dict[uuid.UUID, LockedRoom]]:
        """Lock the user, the rooms where they wait, and the one they want to enter."""
        await self.games.lock_users([user_id])
        if not await self.repo.keep_user(user_id):
            raise InvalidSessionError()
        room_ids = await self.repo.lobby_ids(user_id)
        if room_id is not None:
            room_ids.add(room_id)
        async with self.games.locked_all(room_ids, LockedRoom) as rooms:
            yield rooms

    async def _leave_all(
        self, user_id: uuid.UUID, rooms: Mapping[uuid.UUID, LockedRoom]
    ) -> list[LockedRoom]:
        """Take the user out of these rooms, unless one of them is a game by now, and
        out of the queue.
        """
        # Somebody may have taken them out before we had the lock.
        others = [room for room in rooms.values() if seat_of(room.game, user_id)]
        if any(
            room.game.status == GameStatus.RUNNING for room in others
        ) or await self.repo.is_playing(user_id):
            raise AlreadyPlayingError()
        for other in others:
            await other.take_out(user_id)
        await self.repo.leave_queue(user_id)
        return others

    @asynccontextmanager
    async def _locked(
        self, room_id: uuid.UUID, user_id: uuid.UUID, *, in_lobby: bool = False
    ) -> AsyncGenerator[LockedRoom]:
        """Lock a room for one of its members.

        Others are refused before the lock, so that they cannot hold up a running game.
        So is everybody with ``in_lobby``: a game that began is never a lobby again.
        """
        seen = await self.repo.read(room_id)
        if seen is not None and _seems_open(seen, user_id):
            # What a running game would say. The rest is refused to who left it anyway.
            if in_lobby:
                raise RoomStartedError()
            _check_host(seen, user_id)
        if seen is None or not is_open_to(seen, user_id):
            raise _not_found(room_id)
        if in_lobby and seen.status != GameStatus.LOBBY:
            raise RoomStartedError()
        async with self.games.locked_all([room_id], LockedRoom) as rooms:
            locked = rooms.get(room_id)
            if locked is None or not is_open_to(locked.game, user_id):
                raise _not_found(room_id)
            self._log_entity(room_id)
            await locked.settle()
            if not is_open(locked.game):
                raise _not_found(room_id)
            yield locked

    @asynccontextmanager
    async def _lobby(
        self, room_id: uuid.UUID, user_id: uuid.UUID, *, host_only: bool = False
    ) -> AsyncGenerator[LockedRoom]:
        """Lock a room that has not started."""
        async with self._locked(room_id, user_id, in_lobby=True) as locked:
            if locked.game.status != GameStatus.LOBBY:
                raise RoomStartedError()
            if host_only:
                _check_host(locked.game, user_id)
            yield locked

    async def _change(
        self,
        room_id: uuid.UUID,
        user_id: uuid.UUID,
        change: Callable[[LockedRoom], Awaitable[None]],
        *,
        host_only: bool = False,
        gone: Gone | None = None,
    ) -> Room:
        async with self._lobby(room_id, user_id, host_only=host_only) as locked:
            await change(locked)
            answer = await self._answer(locked)
        await self._announce(locked, gone=gone)
        return answer

    # --- Answer and tell ----------------------------------------------------

    async def _answer(self, locked: LockedRoom) -> Room:
        """Return the changed room. In the block: later it may be another version."""
        room_id = locked.game.id
        await self.repo.flush()
        stored = await self.repo.read(room_id)
        if stored is None:
            raise _not_found(room_id)
        return to_room(stored, await connected_users(room_id))

    @staticmethod
    async def _announce(*rooms: LockedRoom, gone: Gone | None = None) -> None:
        """Tell the others. After the block: it has committed."""
        for locked in rooms:
            room = locked.game
            await room_changed(RoomChange(room.id, room.version, gone or {}))


def _refuse_entry(room: Game | None, user_id: uuid.UUID) -> None:
    """Raise if the room is closed, or its game began without this person."""
    if room is None or not is_open(room):
        if room and is_still_shown(room) and seat_of(room, user_id) is None:
            raise RoomStartedError()  # The end is news for its spectators.
        raise RoomClosedError()
    if room.status != GameStatus.LOBBY and seat_of(room, user_id) is None:
        raise RoomStartedError()


def _seems_open(room: Game, user_id: uuid.UUID) -> bool:
    """The game ended, and this person, who left it, must not notice yet."""
    return seat_of(room, user_id) is not None and hides_its_end_from(room, user_id)


def _plays(room: Game, user_id: uuid.UUID) -> bool:
    """Whether the user has a seat, and did not leave it for good."""
    seat = seat_of(room, user_id)
    return seat is not None and seat.bot_reason != BotReason.LEFT


def _check_host(room: Game, user_id: uuid.UUID) -> None:
    if room.host_id != user_id:
        raise NotRoomHostError()


def _not_found(room_id: uuid.UUID) -> NotFoundError:
    # A room of others gets the exact error of a missing one.
    return NotFoundError(detail=f"Room {room_id} not found")
