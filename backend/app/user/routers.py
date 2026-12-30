"""Module with the routers related to the user service"""

import uuid

from fastapi import APIRouter, Body, Depends, Request, status

from app.core.client_address import get_client_address
from app.core.logging import log_action
from app.user.auth import AuthenticatedUser, get_auth_service
from app.user.auth.service import AuthService
from app.user.dependencies import get_user_service
from app.user.models import User
from app.user.schemas import (
    AccountDeletion,
    EmailChange,
    PasswordChange,
    PublicProfileResponse,
    UserResponse,
    UserUpdate,
)
from app.user.service import UserService

user_router = APIRouter(dependencies=[Depends(AuthenticatedUser.current_user_id)])


@user_router.get(
    "/me",
    response_description="Get the logged user profile",
    status_code=status.HTTP_200_OK,
)
async def get_authenticated_user(
    user: User = Depends(AuthenticatedUser.get_current_user),
) -> UserResponse:
    log_action("get")
    return UserResponse.model_validate(user)


@user_router.get(
    "/{user_id}",
    response_description="Get the public profile of any user",
    status_code=status.HTTP_200_OK,
)
async def get_public_profile(
    user_id: uuid.UUID,
    user_service: UserService = Depends(get_user_service),
) -> PublicProfileResponse:
    log_action("get")
    user = await user_service.get_by_id(user_id)
    return PublicProfileResponse.model_validate(user)


@user_router.patch(
    "/me",
    response_description="Update user",
    status_code=status.HTTP_200_OK,
)
async def update_logged_user(
    user_id: uuid.UUID = Depends(AuthenticatedUser.current_user_id),
    user: UserUpdate = Body(...),
    user_service: UserService = Depends(get_user_service),
) -> UserResponse:
    log_action("update")
    updated_user = await user_service.update(user_id, user)
    return UserResponse.model_validate(updated_user)


@user_router.put(
    "/me/email",
    response_description="Change the email",
    status_code=status.HTTP_200_OK,
)
async def change_email(
    request: Request,
    user_id: uuid.UUID = Depends(AuthenticatedUser.current_user_id),
    session_id: str = Depends(AuthenticatedUser.current_session_id),
    change: EmailChange = Body(...),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserResponse:
    """
    Needs the password, or a sign-in with the provider in the last minutes for an
    account without one (403 confirmation_required). Ends the other sessions.
    """
    log_action("change_email")
    user = await auth_service.change_email(
        user_id, session_id, change, get_client_address(request)
    )
    return UserResponse.model_validate(user)


@user_router.put(
    "/me/password",
    response_description="Change the password",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def change_password(
    user_id: uuid.UUID = Depends(AuthenticatedUser.current_user_id),
    session_id: str = Depends(AuthenticatedUser.current_session_id),
    change: PasswordChange = Body(...),
    auth_service: AuthService = Depends(get_auth_service),
) -> None:
    """Needs the old password. Ends the other sessions."""
    log_action("change_password")
    await auth_service.change_password(user_id, session_id, change)


@user_router.delete(
    "/me",
    status_code=status.HTTP_204_NO_CONTENT,
    response_description="Delete user",
)
async def delete_user(
    user_id: uuid.UUID = Depends(AuthenticatedUser.current_user_id),
    session_id: str = Depends(AuthenticatedUser.current_session_id),
    deletion: AccountDeletion | None = Body(default=None),
    auth_service: AuthService = Depends(get_auth_service),
) -> None:
    """Needs what a change of the email needs. A guest has only the session."""
    log_action("delete")
    password = deletion.password if deletion else None
    await auth_service.delete_account(user_id, session_id, password)
