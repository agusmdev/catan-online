"""Module with the routers related to the auth service"""

import uuid
from typing import Annotated, Any
from urllib.parse import urlencode, urlsplit

from fastapi import APIRouter, Body, Depends, Form, Query, Request, status
from fastapi.responses import RedirectResponse

from app.core.client_address import get_client_address
from app.core.config import settings
from app.core.logging import log_custom
from app.exceptions import HTTPExceptionMixin
from app.user.auth.dependencies import get_auth_service, get_oauth_service
from app.user.auth.oauth_service import SIGN_IN_LIFETIME, OAuthService
from app.user.auth.openid import PROVIDERS
from app.user.auth.permissions import AuthenticatedUser, require_registered_user
from app.user.auth.schemas import (
    EmailsResponse,
    EmailVerificationConfirm,
    EmailVerificationConfirmResponse,
    EmailVerificationResponse,
    LogoutResponse,
    OAuthCallback,
    OAuthProvidersResponse,
    OAuthStart,
    PasswordResetConfirm,
    PasswordResetConfirmResponse,
    PasswordResetRequest,
    PasswordResetResponse,
    SessionResponse,
)
from app.user.auth.service import AuthService
from app.user.auth.sweeper import login_sweeper_lifespan
from app.user.auth.tokens import fingerprint
from app.user.schemas import PASSWORD_MAX_LENGTH, GuestCreate, UserRegister

auth_router = APIRouter(lifespan=login_sweeper_lifespan)

_NO_STORE = {"Cache-Control": "no-store"}


def _frontend_redirect(path: str, **params: str) -> RedirectResponse:
    """Redirect the browser to a frontend page with URL-encoded query params."""
    return RedirectResponse(
        url=f"{settings.FRONTEND_URL}{path}?{urlencode(params)}",
        status_code=status.HTTP_302_FOUND,
    )


@auth_router.post(
    "/login",
    response_description="Login a user using username and password",
    status_code=status.HTTP_200_OK,
)
async def login_user(
    request: Request,
    email: str = Body(...),
    password: str = Body(..., max_length=PASSWORD_MAX_LENGTH),
    auth_service: AuthService = Depends(get_auth_service),
) -> SessionResponse:
    """
    Limited per client address, and per address and email (429 login_limit_reached).
    """
    return await auth_service.authenticate(
        email=email, password=password, client_address=get_client_address(request)
    )


@auth_router.post(
    "/register",
    response_description="Register a new user",
    status_code=status.HTTP_201_CREATED,
)
async def register_user(
    request: Request,
    user: UserRegister = Body(...),
    auth_service: AuthService = Depends(get_auth_service),
) -> SessionResponse:
    """
    403 email_sign_up_off unless EMAIL_SIGN_UP is on. Limited per client address
    (429 registration_limit_reached).
    """
    return await auth_service.register(
        new_user=user, client_address=get_client_address(request)
    )


@auth_router.post(
    "/guest",
    response_description="Create a guest and log it in",
    status_code=status.HTTP_201_CREATED,
)
async def create_guest(
    request: Request,
    guest: GuestCreate = Body(...),
    auth_service: AuthService = Depends(get_auth_service),
) -> SessionResponse:
    """
    Play without an account: a user with a name and avatar, and no email.

    Limited per client address (429 guest_limit_reached).
    """
    return await auth_service.create_guest(guest, get_client_address(request))


@auth_router.post(
    "/guest/register",
    response_description="Turn the current guest into a full account",
    status_code=status.HTTP_200_OK,
)
async def register_guest(
    request: Request,
    account: UserRegister = Body(...),
    user_id: uuid.UUID = Depends(AuthenticatedUser.current_user_id),
    auth_service: AuthService = Depends(get_auth_service),
) -> SessionResponse:
    """
    Give the guest an email and password. The user id stays the same.
    403 email_sign_up_off unless EMAIL_SIGN_UP is on.

    Returns a new session. The guest's old sessions stop working.
    """
    return await auth_service.register_guest(
        user_id, account, get_client_address(request)
    )


@auth_router.post(
    "/logout",
    response_description="Logout current session",
    status_code=status.HTTP_200_OK,
)
async def logout_user(
    session_id: str = Depends(AuthenticatedUser.current_session_id),
    auth_service: AuthService = Depends(get_auth_service),
) -> LogoutResponse:
    """Logout the current user by invalidating their session."""
    await auth_service.logout(session_id)
    return LogoutResponse()


@auth_router.post(
    "/logout/all",
    response_description="Logout from all devices",
    status_code=status.HTTP_200_OK,
)
async def logout_all_devices(
    user_id: uuid.UUID = Depends(AuthenticatedUser.current_user_id),
    auth_service: AuthService = Depends(get_auth_service),
) -> LogoutResponse:
    """Logout from all devices by invalidating all sessions for the user."""
    await auth_service.logout_all(user_id)
    return LogoutResponse(message="Cerraste sesión en todos tus dispositivos")


@auth_router.post(
    "/logout/others",
    response_description="Logout from all other devices",
    status_code=status.HTTP_200_OK,
)
async def logout_other_devices(
    user_id: uuid.UUID = Depends(AuthenticatedUser.current_user_id),
    session_id: str = Depends(AuthenticatedUser.current_session_id),
    auth_service: AuthService = Depends(get_auth_service),
) -> LogoutResponse:
    """End every session of the user but the one that asks."""
    await auth_service.logout_others(user_id, session_id)
    return LogoutResponse(message="Cerraste sesión en tus otros dispositivos")


@auth_router.get(
    "/oauth/providers",
    response_description="The providers to sign in with",
)
async def oauth_providers() -> OAuthProvidersResponse:
    """The sign-in providers that this server has credentials for."""
    return OAuthProvidersResponse(providers=sorted(PROVIDERS))


def _sign_in_cookie(state: str) -> dict[str, Any]:
    """The cookie that ties a sign-in to the browser that started it.

    Each sign-in has its own, so two tabs do not disturb each other. Lax: the
    provider sends the browser back with a link, and Strict would hold the
    cookie back then.
    """
    callback = urlsplit(settings.GOOGLE_REDIRECT_URI)
    return {
        "key": f"sign_in_{fingerprint(state)[:16]}",
        "path": callback.path,
        "secure": callback.scheme == "https",
        "httponly": True,
        "samesite": "lax",
    }


@auth_router.post(
    "/oauth/{provider}/start",
    response_description="Go to the provider",
    status_code=status.HTTP_303_SEE_OTHER,
)
async def oauth_start(
    provider: str,
    request: Request,
    form: Annotated[OAuthStart, Form()],
    oauth_service: OAuthService = Depends(get_oauth_service),
) -> RedirectResponse:
    """
    Start a sign-in and send the browser to the provider.

    A form post from our own pages, not a link: another site must not be able to
    start a sign-in, and the session of a guest stays out of addresses and logs.
    """
    if provider not in PROVIDERS:
        return _frontend_redirect("/oauth/error", error="unsupported_provider")
    if request.headers.get("origin") != settings.FRONTEND_URL:
        return _frontend_redirect("/oauth/error", error="sign_in_expired")
    started = await oauth_service.start(provider, form)
    response = RedirectResponse(started.url, status.HTTP_303_SEE_OTHER, _NO_STORE)
    response.set_cookie(
        **_sign_in_cookie(started.state),
        value=started.browser_secret,
        max_age=int(SIGN_IN_LIFETIME.total_seconds()),
    )
    return response


@auth_router.get(
    "/oauth/{provider}/callback",
    response_description="OAuth callback",
)
async def oauth_callback(
    provider: str,
    request: Request,
    oauth_service: OAuthService = Depends(get_oauth_service),
    callback: OAuthCallback = Query(...),
) -> RedirectResponse:
    """The provider sends the browser here. Every outcome is a page of the app."""
    if provider not in PROVIDERS:
        return _frontend_redirect("/oauth/error", error="unsupported_provider")
    if callback.error:
        # For example ?error=access_denied, when the person cancels.
        return _frontend_redirect("/oauth/error", error=callback.error)
    if not callback.code:
        return _frontend_redirect("/oauth/error", error="missing_code")

    cookie = _sign_in_cookie(callback.state or "")
    try:
        finished = await oauth_service.finish(
            provider,
            code=callback.code,
            state=callback.state,
            browser_secret=request.cookies.get(cookie["key"]),
        )
    except HTTPExceptionMixin as err:
        # The redirect hides the cause from the browser; the wide event keeps it.
        log_custom(
            sign_in_failure=err.error_code,
            provider_failure=type(err.__cause__).__name__ if err.__cause__ else None,
        )
        response = _frontend_redirect("/oauth/error", error=err.error_code)
    else:
        # After "#": browsers send that part to no server, so it is in no log.
        result = {
            "session": finished.session_id,
            "redirect": finished.redirect or "",
            "ticket": finished.ticket or "",
        }
        response = RedirectResponse(
            f"{settings.FRONTEND_URL}/oauth/callback#{urlencode(result)}",
            status.HTTP_302_FOUND,
            _NO_STORE,
        )
    response.delete_cookie(**cookie)
    return response


@auth_router.get("/emails", response_description="Whether emails work")
async def emails() -> EmailsResponse:
    """Whether this server has a mail server. Without one nobody can get a link."""
    return EmailsResponse(are_on=settings.sends_emails)


# Password Reset Endpoints


@auth_router.post(
    "/password/reset",
    response_description="Request password reset email",
    status_code=status.HTTP_200_OK,
)
async def request_password_reset(
    request: Request,
    wanted: PasswordResetRequest = Body(...),
    auth_service: AuthService = Depends(get_auth_service),
) -> PasswordResetResponse:
    """
    Request a password reset email.

    The answer is the same, after the same time, whether the email has an account or
    not. An account that only signs in with a provider gets no email. Limited per email
    and per client address (429 email_limit_reached). 503 emails_off without a mail
    server.
    """
    await auth_service.request_password_reset(wanted.email, get_client_address(request))
    return PasswordResetResponse()


@auth_router.post(
    "/password/confirm",
    response_description="Confirm password reset with token",
    status_code=status.HTTP_200_OK,
)
async def confirm_password_reset(
    request: PasswordResetConfirm = Body(...),
    auth_service: AuthService = Depends(get_auth_service),
) -> PasswordResetConfirmResponse:
    """
    Reset password using a valid token.

    The token is received from the password reset email.
    """
    await auth_service.reset_password(request.token, request.new_password)
    return PasswordResetConfirmResponse()


# Email Verification Endpoints


@auth_router.post(
    "/email/verify",
    response_description="Request email verification",
    status_code=status.HTTP_200_OK,
)
async def request_email_verification(
    request: Request,
    user_id: uuid.UUID = Depends(require_registered_user),
    auth_service: AuthService = Depends(get_auth_service),
) -> EmailVerificationResponse:
    """
    Request an email verification link.

    A new address gets one by itself. Limited per email, user and client address
    (429 email_limit_reached). 503 emails_off without a mail server.
    """
    await auth_service.request_email_verification(user_id, get_client_address(request))
    return EmailVerificationResponse()


@auth_router.post(
    "/email/verify/confirm",
    response_description="Confirm email verification",
    status_code=status.HTTP_200_OK,
)
async def confirm_email_verification(
    request: EmailVerificationConfirm = Body(...),
    auth_service: AuthService = Depends(get_auth_service),
) -> EmailVerificationConfirmResponse:
    """
    Verify email using a valid token.

    The token is received from the verification email.
    """
    await auth_service.verify_email(request.token)
    return EmailVerificationConfirmResponse()
