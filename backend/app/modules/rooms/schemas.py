"""Requests to change a room, and the ``Room`` of the socket contract as the answer."""

import uuid
from collections.abc import Set as AbstractSet
from typing import Literal, cast

from pydantic import BaseModel, Field

from app.database.mixins import OrmBaseModel
from app.engine.contract import BoardMode, Colour, ExpansionChoice
from app.modules.games import BotLevel, Game, GameSeat, GameStatus
from app.modules.play.messages import Occupant, Room
from app.user.profile import Avatar
from app.user.schemas import PublicProfileResponse


class RoomJoin(BaseModel):
    """The code as a person types it: any case, with spaces or hyphens."""

    code: str = Field(max_length=40)


class InvitingPlayer(OrmBaseModel):
    """All that somebody with the code may know of a person before they enter."""

    display_name: str
    avatar: Avatar


class RoomPreview(BaseModel):
    """Who invites, and who else is inside."""

    host: InvitingPlayer
    others: list[InvitingPlayer]
    # The game goes on, so whoever has no seat can only watch it.
    started: bool
    can_watch: bool
    # The user has a seat, and the way in leads back to it.
    is_player: bool


class PublicRoomResponse(BaseModel):
    """A room in the public list. The code is the way in, as in an invitation."""

    code: str
    host: InvitingPlayer
    others: list[InvitingPlayer]
    bots: int
    board: BoardMode
    expansion: ExpansionChoice | None
    players: int
    turn_seconds: int | None


class SpectatorsChoice(BaseModel):
    allowed: bool


class PublicChoice(BaseModel):
    public: bool


class SpectatorsResponse(BaseModel):
    """What the people of a room may know about who finds it and watches their game."""

    # The room is in the list of public rooms.
    public: bool
    allowed: bool
    delay_ms: int
    limit: int
    # How many people watch now.
    watching: int
    # Who they are. Only the host may know, to take them out.
    people: list[PublicProfileResponse] | None


class WatchResponse(BaseModel):
    """What the link of a room gives to somebody who only wants to watch."""

    # Follow it over the socket. A room and its game have the same id.
    game_id: uuid.UUID
    delay_ms: int
    # When the game can be watched. Null: it did not start yet.
    opens_in_ms: int | None
    # The user has a seat, and needs no other way in.
    is_player: bool


class SeatChoice(BaseModel):
    seat: int = Field(ge=0, le=5)


class ColourChoice(BaseModel):
    colour: Colour


class ReadyChoice(BaseModel):
    ready: bool


class BotChoice(BaseModel):
    """Without a level, the bot gets the one in the room's settings."""

    level: BotLevel | None = None


class HostChoice(BaseModel):
    user_id: uuid.UUID


def _occupant(seat: GameSeat | None, connected: AbstractSet[uuid.UUID]) -> Occupant:
    if seat is not None and seat.player is not None:
        return {
            "type": "person",
            "player": {
                "user_id": str(seat.player.id),
                "display_name": seat.player.display_name,
                "avatar": seat.player.avatar.value,
                "is_guest": seat.player.is_guest,
            },
            "ready": seat.ready,
            "connected": seat.player.id in connected,
        }
    if seat is not None and seat.bot_level is not None:
        return {"type": "bot", "level": seat.bot_level.value}
    # Also the seat of a deleted account.
    return {"type": "empty"}


def to_preview(game: Game, *, is_player: bool) -> RoomPreview:
    """There must be a person in the room."""
    host, others = _host_and_others(game)
    return RoomPreview(
        host=host,
        others=others,
        started=game.status != GameStatus.LOBBY,
        can_watch=game.spectators_allowed,
        is_player=is_player,
    )


def to_public_room(game: Game) -> PublicRoomResponse:
    """There must be a person in the room. One whose end is still news looks open."""
    host, others = _host_and_others(game)
    return PublicRoomResponse(
        code=game.invite_code or game.closed_code or "",
        host=host,
        others=others,
        bots=sum(seat.bot_level is not None for seat in game.seats),
        board=game.board,
        expansion=game.expansion,
        players=game.players,
        turn_seconds=game.turn_seconds,
    )


def _host_and_others(game: Game) -> tuple[InvitingPlayer, list[InvitingPlayer]]:
    people = {seat.player.id: seat.player for seat in game.seats if seat.player}
    # A game with no host any more shows whoever is first.
    host_id = game.host_id if game.host_id in people else next(iter(people))
    host = people.pop(host_id)
    others = [InvitingPlayer.model_validate(person) for person in people.values()]
    return InvitingPlayer.model_validate(host), others


def to_room(game: Game, connected: AbstractSet[uuid.UUID]) -> Room:
    """Build the contract's ``Room`` from an open game with its seats and players.

    One that ended looks as before its end (``spectating.hides_its_end_from``): that took
    its code away and raised its version.
    """
    has_ended = game.status in (GameStatus.FINISHED, GameStatus.ABORTED)
    code = game.invite_code or (game.closed_code if has_ended else None)
    host_id = game.host_id
    if has_ended and host_id is None:  # Nobody repairs an ended game (``settle``).
        host_id = next((seat.user_id for seat in game.seats if seat.user_id), None)
    if code is None or host_id is None:
        raise ValueError("Only an open room with a host can be shown")
    seats = {seat.seat: seat for seat in game.seats}
    return {
        "room_id": str(game.id),
        "version": game.version - has_ended,
        "code": code,
        "host": str(host_id),
        "settings": {
            "board": game.board,
            "expansion": game.expansion,
            "players": cast("Literal[2, 3, 4, 5, 6]", game.players),
            "turn_seconds": game.turn_seconds,
            "bots": game.bots.value if game.bots else None,
        },
        "seats": [
            {
                "seat": number,
                "colour": seats[number].colour if number in seats else None,
                "occupant": _occupant(seats.get(number), connected),
            }
            for number in range(game.players)
        ],
        "game_id": None if game.status == GameStatus.LOBBY else str(game.id),
    }
