"""Friends router. Guests get 403 ``registration_required`` everywhere.

A request has no id of its own: it is named by the other person.
"""

import uuid

from fastapi import APIRouter, Body, Depends, status
from fastapi_filter import FilterDepends
from fastapi_pagination import Page, Params

from app.core.logging import log_action
from app.modules.friends.dependencies import (
    get_friend_service,
    get_invitation_service,
    get_who_is_online,
)
from app.modules.friends.filters import FriendFilter
from app.modules.friends.schemas import (
    Direction,
    FriendCodeLookup,
    FriendCodeResponse,
    FriendRequestCreate,
    FriendRequestResponse,
    FriendRequestResult,
    FriendResponse,
    InvitationCreate,
    InvitationResponse,
)
from app.modules.friends.service import FriendService, InvitationService, WhoIsOnline
from app.modules.play.messages import Room
from app.user.auth import require_registered_user
from app.user.schemas import PublicProfileResponse

friends_router = APIRouter(
    prefix="/friends",
    tags=["friends"],
    dependencies=[Depends(require_registered_user)],
)


@friends_router.get("", status_code=status.HTTP_200_OK)
async def list_friends(
    pagination: Params = Depends(),
    friend_filter: FriendFilter = FilterDepends(FriendFilter),
    user_id: uuid.UUID = Depends(require_registered_user),
    friend_service: FriendService = Depends(get_friend_service),
    who_is_online: WhoIsOnline = Depends(get_who_is_online),
) -> Page[FriendResponse]:
    """Return the user's friends by name, and where each one is now."""
    log_action("list")
    return await friend_service.list_friends(
        user_id, pagination, friend_filter, who_is_online
    )


# --- Codes --------------------------------------------------------------------


@friends_router.get("/code", status_code=status.HTTP_200_OK)
async def get_friend_code(
    user_id: uuid.UUID = Depends(require_registered_user),
    friend_service: FriendService = Depends(get_friend_service),
) -> FriendCodeResponse:
    """Return the code that the user gives to people who may ask them."""
    log_action("get_code")
    return await friend_service.get_code(user_id)


@friends_router.post("/code", status_code=status.HTTP_200_OK)
async def renew_friend_code(
    user_id: uuid.UUID = Depends(require_registered_user),
    friend_service: FriendService = Depends(get_friend_service),
) -> FriendCodeResponse:
    """Replace the code. The old one stops working."""
    log_action("renew_code")
    return await friend_service.renew_code(user_id)


@friends_router.post("/code/lookup", status_code=status.HTTP_200_OK)
async def find_by_friend_code(
    lookup: FriendCodeLookup = Body(...),
    friend_service: FriendService = Depends(get_friend_service),
) -> PublicProfileResponse:
    """Tell whose code this is. It is in the body, because URLs end up in logs."""
    log_action("find_by_code")
    return await friend_service.find_by_code(lookup.code)


# --- Requests -----------------------------------------------------------------


@friends_router.get("/requests", status_code=status.HTTP_200_OK)
async def list_friend_requests(
    direction: Direction = Direction.RECEIVED,
    pagination: Params = Depends(),
    user_id: uuid.UUID = Depends(require_registered_user),
    friend_service: FriendService = Depends(get_friend_service),
) -> Page[FriendRequestResponse]:
    """Return the open requests that the user received or sent, newest first."""
    log_action("list_requests")
    return await friend_service.list_requests(user_id, direction, pagination)


@friends_router.post("/requests", status_code=status.HTTP_200_OK)
async def ask_friend(
    request: FriendRequestCreate = Body(...),
    user_id: uuid.UUID = Depends(require_registered_user),
    friend_service: FriendService = Depends(get_friend_service),
) -> FriendRequestResult:
    """Ask by friend code, or by user id after sharing a room or a game."""
    log_action("ask")
    return await friend_service.ask(user_id, request)


@friends_router.post("/requests/{person_id}/accept", status_code=status.HTTP_200_OK)
async def accept_friend(
    person_id: uuid.UUID,
    user_id: uuid.UUID = Depends(require_registered_user),
    friend_service: FriendService = Depends(get_friend_service),
) -> FriendRequestResult:
    log_action("accept")
    return await friend_service.accept(user_id, person_id)


@friends_router.post(
    "/requests/{person_id}/decline", status_code=status.HTTP_204_NO_CONTENT
)
async def decline_friend(
    person_id: uuid.UUID,
    user_id: uuid.UUID = Depends(require_registered_user),
    friend_service: FriendService = Depends(get_friend_service),
) -> None:
    """Decline a request. That person cannot ask again for 30 days."""
    log_action("decline")
    await friend_service.decline(user_id, person_id)


@friends_router.delete("/requests/{person_id}", status_code=status.HTTP_204_NO_CONTENT)
async def withdraw_request(
    person_id: uuid.UUID,
    user_id: uuid.UUID = Depends(require_registered_user),
    friend_service: FriendService = Depends(get_friend_service),
) -> None:
    """Take back a request that the user sent."""
    log_action("withdraw")
    await friend_service.withdraw(user_id, person_id)


# --- Invitations --------------------------------------------------------------


@friends_router.get("/invitations", status_code=status.HTTP_200_OK)
async def list_invitations(
    direction: Direction = Direction.RECEIVED,
    pagination: Params = Depends(),
    user_id: uuid.UUID = Depends(require_registered_user),
    invitation_service: InvitationService = Depends(get_invitation_service),
) -> Page[InvitationResponse]:
    """Return the invitations to a room that work now, newest first."""
    log_action("list_invitations")
    return await invitation_service.list_open(user_id, direction, pagination)


@friends_router.post("/invitations", status_code=status.HTTP_200_OK)
async def invite_friend(
    invitation: InvitationCreate = Body(...),
    user_id: uuid.UUID = Depends(require_registered_user),
    invitation_service: InvitationService = Depends(get_invitation_service),
) -> InvitationResponse:
    """Invite a friend to the waiting room where the user is."""
    log_action("invite")
    return await invitation_service.invite(user_id, invitation)


@friends_router.post(
    "/invitations/{invitation_id}/accept", status_code=status.HTTP_200_OK
)
async def accept_invitation(
    invitation_id: uuid.UUID,
    user_id: uuid.UUID = Depends(require_registered_user),
    invitation_service: InvitationService = Depends(get_invitation_service),
) -> Room:
    """Enter the room. The user leaves the room where they waited before."""
    log_action("accept_invitation")
    return await invitation_service.accept(user_id, invitation_id)


@friends_router.post(
    "/invitations/{invitation_id}/decline", status_code=status.HTTP_204_NO_CONTENT
)
async def decline_invitation(
    invitation_id: uuid.UUID,
    user_id: uuid.UUID = Depends(require_registered_user),
    invitation_service: InvitationService = Depends(get_invitation_service),
) -> None:
    """Decline. Nobody can invite the user to this room again."""
    log_action("decline_invitation")
    await invitation_service.decline(user_id, invitation_id)


# Last: any other DELETE under /friends has a longer path.
@friends_router.delete("/{friend_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_friend(
    friend_id: uuid.UUID,
    user_id: uuid.UUID = Depends(require_registered_user),
    friend_service: FriendService = Depends(get_friend_service),
) -> None:
    log_action("remove")
    await friend_service.remove(user_id, friend_id)
