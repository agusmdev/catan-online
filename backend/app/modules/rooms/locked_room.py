"""The changes to a room. ``GameService.locked_all`` is the only way to get here.

The rules are here, and who may ask for a change is in ``RoomService``.
"""

import uuid

from app.engine.contract import Colour, Config
from app.modules.games import (
    BotLevel,
    Game,
    GameKind,
    GameSeat,
    GameStatus,
    LockedGame,
    Position,
    RoomSettings,
    allowed_colours,
)
from app.modules.rooms.engine import first_state
from app.modules.rooms.exceptions import (
    BotsNotAllowedError,
    CannotRemoveYourselfError,
    ColourNotAllowedError,
    ColourTakenError,
    PlayerNotInRoomError,
    PlayersNotReadyError,
    RemovedFromRoomError,
    RoomFullError,
    SeatNotAvailableError,
    SeatsEmptyError,
    SpectatorsTooLateError,
    TooManyPlayersError,
)
from app.modules.rooms.live import GoneReason


class LockedRoom(LockedGame):
    """A room while it is locked. Read ``game``; change it with the methods."""

    @property
    def _room(self) -> Game:
        """The row, for a change."""
        self._check_open()
        return self._game

    # --- People -------------------------------------------------------------

    async def settle(self) -> None:
        """Empty the seats of deleted accounts and make sure that there is a host.

        The host is the person who has been in the room longest. A room without
        people closes. In a game that started, the seats stay as they are.
        """
        room = self._room
        if room.status == GameStatus.LOBBY:
            for seat in list(room.seats):
                if seat.user_id is None and seat.bot_level is None:
                    await self._empty(seat)
        if _has_host(room):
            return
        room.host_id = None
        for seat in sorted(_people(room), key=lambda s: (s.created_at, s.seat)):
            if seat.user_id and await self._repo.keep_user(seat.user_id):
                room.host_id = seat.user_id
                return
        if room.status == GameStatus.LOBBY:
            await self.close_room()

    async def sit_down(self, user_id: uuid.UUID, like: GameSeat | None = None) -> None:
        """Take the first empty seat, or else the place of the first bot.
        Not for somebody whom the host took out.

        ``like`` is their seat in the game before: they get its number and colour
        again if nobody has them. A guest whose avatar somebody here has gets a free
        one: guests get theirs by chance, and equal ones cannot be told apart.
        """
        if await self._repo.was_removed(self._room.id, user_id):
            raise RemovedFromRoomError()
        empty = _empty_seats(self._room)
        if not empty:
            bots = _bots(self._room)
            if not bots:
                raise RoomFullError()
            empty = [bots[0].seat]
            await self._empty(bots[0])
        number = like.seat if like and like.seat in empty else empty[0]
        colour = like.colour if like and like.colour in self._free_colours() else None
        taken = {seat.player.avatar for seat in self._room.seats if seat.player}
        await self._repo.free_guest_avatar(user_id, taken)
        self._room.seats.append(GameSeat(seat=number, user_id=user_id, colour=colour))

    async def take_out(self, user_id: uuid.UUID) -> None:
        await self._empty(self._seat_of(user_id))
        await self.settle()

    async def remove_player(self, player_id: uuid.UUID) -> None:
        """The host takes out somebody else, who cannot come back by themselves."""
        if player_id == self._room.host_id:
            raise CannotRemoveYourselfError()
        await self.take_out(player_id)
        self._repo.add_removal(self._room.id, player_id)

    async def hand_over_host(self, user_id: uuid.UUID) -> None:
        self._seat_of(user_id)
        # The present host is asking, so that account exists.
        if user_id != self._room.host_id:
            if not await self._repo.keep_user(user_id):
                raise PlayerNotInRoomError()
            self._room.host_id = user_id

    # --- Seats ----------------------------------------------------------------

    async def move_seat(self, user_id: uuid.UUID, number: int) -> None:
        seat = self._seat_of(user_id)
        if number != seat.seat:
            if number not in _empty_seats(self._room):
                raise SeatNotAvailableError()
            seat.seat = number

    async def choose_colour(self, user_id: uuid.UUID, colour: Colour) -> None:
        room, seat = self._room, self._seat_of(user_id)
        if colour not in allowed_colours(room.board, room.players):
            raise ColourNotAllowedError()
        if any(other.colour == colour for other in room.seats if other is not seat):
            raise ColourTakenError()
        seat.colour = colour

    async def set_ready(self, user_id: uuid.UUID, ready: bool) -> None:
        self._seat_of(user_id).ready = ready

    async def put_bot(self, number: int, level: BotLevel | None) -> None:
        """Fill an empty seat, or change the level of the bot in it."""
        room = self._room
        if room.bots is None:
            raise BotsNotAllowedError()
        level = level or room.bots
        if number in _empty_seats(room):
            room.seats.append(GameSeat(seat=number, bot_level=level))
            return
        bot = next((bot for bot in _bots(room) if bot.seat == number), None)
        if bot is None:
            raise SeatNotAvailableError()
        bot.bot_level = level

    async def remove_bot(self, number: int) -> None:
        for bot in _bots(self._room):
            if bot.seat == number:
                await self._empty(bot)

    # --- The room ---------------------------------------------------------------

    async def change_settings(self, settings: RoomSettings) -> None:
        room = self._room
        old = RoomSettings.model_validate(room, from_attributes=True)
        for bot in _bots(room):
            if settings.bots is None:
                await self._empty(bot)
            elif settings.bots != old.bots:
                bot.bot_level = settings.bots
        await self._fit_into(settings.players)
        for name, value in settings.model_dump().items():
            setattr(room, name, value)
        allowed = allowed_colours(room.board, room.players)
        for seat in room.seats:
            if seat.colour not in allowed:
                seat.colour = None
            if settings != old:
                # They were ready for another game.
                seat.ready = False

    async def allow_spectators(self, allowed: bool) -> None:
        """Turn them off at any time, but on only before the start: nobody finds out in
        the middle of a game that it is watched.
        """
        room = self._room
        if room.spectators_allowed == allowed:
            return
        if room.status == GameStatus.LOBBY:
            for seat in room.seats:
                seat.ready = False  # As after any other setting.
        elif allowed:
            raise SpectatorsTooLateError()
        room.spectators_allowed = allowed

    async def make_public(self, public: bool) -> None:
        """Show the room in the public list, or take it out. A public room lets people
        watch, until the host says no: the list is for them too.
        """
        room = self._room
        if room.is_public == public:
            return
        room.is_public = public
        for seat in room.seats:
            seat.ready = False  # As after any other setting.
        if public:
            await self.allow_spectators(True)

    async def start_game(self) -> None:
        """Start when no seat is empty and all but the host are ready (WS-ROOM-1)."""
        room = self._room
        if _empty_seats(room):
            raise SeatsEmptyError()
        if any(
            not seat.ready for seat in _people(room) if seat.user_id != room.host_id
        ):
            raise PlayersNotReadyError()
        # `start` wants the seats in order.
        room.seats.sort(key=lambda seat: seat.seat)
        first = first_state(
            Config(mode=room.board, colours=_final_colours(room)), room.expansion
        )
        await self.start(
            rules_version=first.game.rules_version,
            config=first.game.config,
            entropy=first.game.entropy,
            position=Position(first.game.state, first.awaited_seats),
        )
        # Nobody enters any more, and a guest is kept while a row refers to them. But
        # who was taken out must not watch either.
        if not room.spectators_allowed:
            await self._repo.delete_removals(room.id)

    async def seat_bots_of(self, old: Game) -> None:
        """Seat the bots of the game before in a new room that has only its host."""
        for bot in _bots(old):
            self._room.seats.append(
                GameSeat(
                    game_id=self._room.id,
                    seat=bot.seat,
                    bot_level=bot.bot_level,
                    colour=bot.colour,
                )
            )

    def set_rematch(self, room_id: uuid.UUID) -> None:
        """Point this ended game at the room where its people play again."""
        self._room.rematch_room_id = room_id

    async def close_room(self) -> dict[uuid.UUID, GoneReason]:
        """End the room and forget who was in it. Return the people it had."""
        gone: dict[uuid.UUID, GoneReason] = {
            seat.user_id: "closed" for seat in _people(self._room) if seat.user_id
        }
        for seat in list(self._room.seats):
            await self._empty(seat)
        self._room.host_id = None
        await self._repo.delete_removals(self._room.id)
        self.abort()
        return gone

    async def forget(self) -> None:
        """Delete a room that closed and never became a game."""
        await self._repo.delete_chat(self._room.id)
        await self._repo.delete_game(self._room)

    # --- Helpers ----------------------------------------------------------------

    def _seat_of(self, user_id: uuid.UUID) -> GameSeat:
        seat = seat_of(self._room, user_id)
        if seat is None:
            raise PlayerNotInRoomError()
        return seat

    def _free_colours(self) -> list[Colour]:
        room = self._room
        taken = {seat.colour for seat in room.seats}
        return [c for c in allowed_colours(room.board, room.players) if c not in taken]

    async def _empty(self, seat: GameSeat) -> None:
        self._room.seats.remove(seat)
        await self._repo.remove_seat(seat)

    async def _fit_into(self, players: int) -> None:
        """Make the room fit fewer seats: a bot goes, and the others move down."""
        room = self._room
        while len(room.seats) > players:
            bots = _bots(room)
            if not bots:
                raise TooManyPlayersError()
            await self._empty(bots[-1])
        for seat in room.seats:
            if seat.seat >= players:
                taken = {other.seat for other in room.seats}
                seat.seat = next(n for n in range(players) if n not in taken)


# --- Questions about a room ---------------------------------------------------


def is_open(room: Game) -> bool:
    return room.kind == GameKind.PRIVATE and room.status in (
        GameStatus.LOBBY,
        GameStatus.RUNNING,
    )


def is_open_to(room: Game, user_id: uuid.UUID) -> bool:
    return is_open(room) and seat_of(room, user_id) is not None


def is_settled(room: Game) -> bool:
    """Tell whether ``settle`` has nothing to do."""
    lost_account = len(_people(room)) + len(_bots(room)) < len(room.seats)
    return _has_host(room) and not (room.status == GameStatus.LOBBY and lost_account)


def seat_of(room: Game, user_id: uuid.UUID) -> GameSeat | None:
    return next((seat for seat in room.seats if seat.user_id == user_id), None)


def _people(room: Game) -> list[GameSeat]:
    return [seat for seat in room.seats if seat.user_id is not None]


def _bots(room: Game) -> list[GameSeat]:
    bots = [seat for seat in room.seats if seat.bot_level is not None]
    return sorted(bots, key=lambda bot: bot.seat)


def _has_host(room: Game) -> bool:
    return any(seat.user_id == room.host_id for seat in _people(room))


def _empty_seats(room: Game) -> list[int]:
    taken = {seat.seat for seat in room.seats}
    return [number for number in range(room.players) if number not in taken]


def _final_colours(room: Game) -> list[Colour]:
    """Return the colour of each seat, with a free one for who has none (O-SEAT-1)."""
    chosen = {seat.colour for seat in room.seats if seat.colour}
    free = iter(
        colour
        for colour in allowed_colours(room.board, room.players)
        if colour not in chosen
    )
    return [seat.colour or next(free) for seat in room.seats]
