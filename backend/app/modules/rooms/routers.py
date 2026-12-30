"""Rooms router. Every change answers with the whole room, as the socket sends it.

Leaving and closing answer with nothing: only members may see a room.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Query, Request, status
from fastapi_pagination import Page, Params

from app.core.client_address import get_client_address
from app.core.logging import log_action
from app.modules.games import RoomSettings
from app.modules.play.messages import Room
from app.modules.rooms.dependencies import get_room_service
from app.modules.rooms.schemas import (
    BotChoice,
    ColourChoice,
    HostChoice,
    PublicChoice,
    PublicRoomResponse,
    ReadyChoice,
    RoomJoin,
    RoomPreview,
    SeatChoice,
    SpectatorsChoice,
    SpectatorsResponse,
    WatchResponse,
    to_public_room,
)
from app.modules.rooms.service import RoomService, Watchers
from app.modules.rooms.sweeper import sweeper_lifespan
from app.user.auth import require_current_user_id
from app.user.schemas import PublicProfileResponse

rooms_router = APIRouter(
    prefix="/rooms",
    tags=["rooms"],
    dependencies=[Depends(require_current_user_id)],
    lifespan=sweeper_lifespan,
)

SeatNumber = Annotated[int, Path(ge=0, le=5)]


def _watchers(request: Request) -> Watchers:
    return request.app.state.live.gallery.people


@rooms_router.post("", status_code=status.HTTP_201_CREATED)
async def create_room(
    request: Request,
    settings: RoomSettings = Body(...),
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> Room:
    """Open a room with the user as host. They leave the room where they waited before."""
    log_action("create")
    return await room_service.create_room(
        user_id, settings, get_client_address(request)
    )


@rooms_router.get("/public", status_code=status.HTTP_200_OK)
async def list_public_rooms(
    started: bool = Query(...),
    pagination: Params = Depends(),
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> Page[PublicRoomResponse]:
    """List the public rooms of others, newest first: with ``started=false`` those with
    a place to play, and with ``started=true`` the games that can be watched.
    """
    log_action("list_public")
    result = await room_service.public_rooms(user_id, pagination, started=started)
    return Page[PublicRoomResponse](
        items=[to_public_room(room) for room in result.items],
        total=result.total,
        page=result.page,
        size=result.size,
        pages=result.pages,
    )


@rooms_router.post("/join", status_code=status.HTTP_200_OK)
async def join_room(
    request: Request,
    join: RoomJoin = Body(...),
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> Room:
    """Take a seat with an invite code. A member gets the room again, also once started.

    The user leaves the room where they waited before. The code is in the body,
    because URLs end up in logs.
    """
    log_action("join")
    return await room_service.join(user_id, join.code, get_client_address(request))


@rooms_router.post("/preview", status_code=status.HTTP_200_OK)
async def preview_room(
    request: Request,
    join: RoomJoin = Body(...),
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> RoomPreview:
    """Tell who invites with this code and who is inside: names and avatars only.

    A wrong code counts as one for ``/rooms/join``.
    """
    log_action("preview")
    return await room_service.preview(user_id, join.code, get_client_address(request))


@rooms_router.post("/watch", status_code=status.HTTP_200_OK)
async def watch_room(
    request: Request,
    join: RoomJoin = Body(...),
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> WatchResponse:
    """Watch the game of a room without a seat, if its host allows it. Ask again while
    it has not started. A wrong code counts as one for ``/rooms/join``.
    """
    log_action("watch")
    return await room_service.watch(
        user_id, join.code, get_client_address(request), _watchers(request)
    )


@rooms_router.get("/{room_id}", status_code=status.HTTP_200_OK)
async def get_room(
    room_id: uuid.UUID,
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> Room:
    log_action("get")
    return await room_service.get(room_id, user_id)


@rooms_router.delete("/{room_id}", status_code=status.HTTP_204_NO_CONTENT)
async def close_room(
    room_id: uuid.UUID,
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> None:
    """Close the room for everybody. Host only."""
    log_action("close")
    await room_service.close(room_id, user_id)


@rooms_router.put("/{room_id}/settings", status_code=status.HTTP_200_OK)
async def change_settings(
    room_id: uuid.UUID,
    settings: RoomSettings = Body(...),
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> Room:
    """Replace the settings. Host only. Nobody is ready any more if they differ."""
    log_action("change_settings")
    return await room_service.change_settings(room_id, user_id, settings)


@rooms_router.post("/{room_id}/leave", status_code=status.HTTP_204_NO_CONTENT)
async def leave_room(
    room_id: uuid.UUID,
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> None:
    """Leave the room. The person who has been in it longest becomes the host."""
    log_action("leave")
    await room_service.leave(room_id, user_id)


@rooms_router.put("/{room_id}/seat", status_code=status.HTTP_200_OK)
async def move_seat(
    room_id: uuid.UUID,
    choice: SeatChoice = Body(...),
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> Room:
    """Move to an empty seat."""
    log_action("move_seat")
    return await room_service.move_seat(room_id, user_id, choice.seat)


@rooms_router.put("/{room_id}/colour", status_code=status.HTTP_200_OK)
async def choose_colour(
    room_id: uuid.UUID,
    choice: ColourChoice = Body(...),
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> Room:
    """Choose a colour that no other player has (O-SEAT-1)."""
    log_action("choose_colour")
    return await room_service.choose_colour(room_id, user_id, choice.colour)


@rooms_router.put("/{room_id}/ready", status_code=status.HTTP_200_OK)
async def set_ready(
    room_id: uuid.UUID,
    choice: ReadyChoice = Body(...),
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> Room:
    """Say whether the user is ready. It has no effect for the host."""
    log_action("set_ready")
    return await room_service.set_ready(room_id, user_id, choice.ready)


@rooms_router.put("/{room_id}/seats/{seat}/bot", status_code=status.HTTP_200_OK)
async def put_bot(
    room_id: uuid.UUID,
    seat: SeatNumber,
    choice: BotChoice = Body(...),
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> Room:
    """Put a bot in an empty seat, or change the level of the one there. Host only."""
    log_action("put_bot")
    return await room_service.put_bot(room_id, user_id, seat, choice.level)


@rooms_router.delete("/{room_id}/seats/{seat}/bot", status_code=status.HTTP_200_OK)
async def remove_bot(
    room_id: uuid.UUID,
    seat: SeatNumber,
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> Room:
    """Take the bot out of a seat, if one is there. Host only."""
    log_action("remove_bot")
    return await room_service.remove_bot(room_id, user_id, seat)


@rooms_router.delete("/{room_id}/players/{player_id}", status_code=status.HTTP_200_OK)
async def remove_player(
    room_id: uuid.UUID,
    player_id: uuid.UUID,
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> Room:
    """Take another person out of the room. Host only. They cannot come back until
    the host lets them.
    """
    log_action("remove_player")
    return await room_service.remove_player(room_id, user_id, player_id)


@rooms_router.get("/{room_id}/removed", status_code=status.HTTP_200_OK)
async def list_removed(
    room_id: uuid.UUID,
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> list[PublicProfileResponse]:
    """List the people whom a host took out. Host only."""
    log_action("list_removed")
    people = await room_service.removed_people(room_id, user_id)
    return [PublicProfileResponse.model_validate(person) for person in people]


@rooms_router.delete(
    "/{room_id}/removed/{player_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def let_back(
    room_id: uuid.UUID,
    player_id: uuid.UUID,
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> None:
    """Let a removed person come back with the code. Host only."""
    log_action("let_back")
    await room_service.let_back(room_id, user_id, player_id)


@rooms_router.get("/{room_id}/spectators", status_code=status.HTTP_200_OK)
async def get_spectators(
    request: Request,
    room_id: uuid.UUID,
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> SpectatorsResponse:
    """Tell the people of the room how many watch. The host also gets their names."""
    log_action("get_spectators")
    return await room_service.spectators(room_id, user_id, _watchers(request))


@rooms_router.put("/{room_id}/public", status_code=status.HTTP_200_OK)
async def make_public(
    request: Request,
    room_id: uuid.UUID,
    choice: PublicChoice = Body(...),
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> SpectatorsResponse:
    """Put the room in the public list, which also allows spectators, or take it out.
    Host only, before the start.
    """
    log_action("make_public")
    return await room_service.make_public(
        room_id, user_id, choice.public, _watchers(request)
    )


@rooms_router.put("/{room_id}/spectators", status_code=status.HTTP_200_OK)
async def allow_spectators(
    request: Request,
    room_id: uuid.UUID,
    choice: SpectatorsChoice = Body(...),
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> SpectatorsResponse:
    """Allow spectators, before the start, or stop them at any time. Host only."""
    log_action("allow_spectators")
    return await room_service.allow_spectators(
        room_id, user_id, choice.allowed, _watchers(request)
    )


@rooms_router.delete(
    "/{room_id}/spectators/{spectator_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def remove_spectator(
    room_id: uuid.UUID,
    spectator_id: uuid.UUID,
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> None:
    """Take out somebody who watches. Host only."""
    log_action("remove_spectator")
    await room_service.remove_spectator(room_id, user_id, spectator_id)


@rooms_router.put("/{room_id}/host", status_code=status.HTTP_200_OK)
async def hand_over_host(
    room_id: uuid.UUID,
    choice: HostChoice = Body(...),
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> Room:
    """Make another person in the room its host. Host only."""
    log_action("hand_over_host")
    return await room_service.hand_over_host(room_id, user_id, choice.user_id)


@rooms_router.post("/{room_id}/start", status_code=status.HTTP_200_OK)
async def start_game(
    room_id: uuid.UUID,
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> Room:
    """Start the game (WS-ROOM-1). Host only. The room then has a ``game_id``."""
    log_action("start")
    return await room_service.start(room_id, user_id)


@rooms_router.post("/{room_id}/rematch", status_code=status.HTTP_200_OK)
async def rematch(
    request: Request,
    room_id: uuid.UUID,
    user_id: uuid.UUID = Depends(require_current_user_id),
    room_service: RoomService = Depends(get_room_service),
) -> Room:
    """Play again with the people of an ended private game, whose id is ``room_id``.

    The first to ask gets a new room with the same settings and bots. The others get
    into that room, in their old seats if those are free. No code is needed.
    """
    log_action("rematch")
    return await room_service.rematch(
        room_id,
        user_id,
        get_client_address(request),
        request.app.state.live.tables.rematch_appeared,
    )
