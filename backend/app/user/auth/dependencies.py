"""Dependency factory functions for the auth package.

The auth package owns its full DI surface (service factory + auth-internal
repository wiring) so it is self-contained, honoring the public-boundary
contract documented in app/user/auth/__init__.py.
"""

from fastapi import Depends

from app.dependencies import get_repository
from app.modules.mail.dependencies import get_outbox
from app.modules.mail.service import Outbox
from app.user.auth.oauth_service import OAuthService
from app.user.auth.repository import (
    CountedAttemptRepository,
    EmailVerificationTokenRepository,
    GuestCreationRepository,
    OAuthAttemptRepository,
    OAuthIdentityRepository,
    PasswordResetTokenRepository,
    SessionRepository,
)
from app.user.auth.service import AuthService
from app.user.dependencies import get_user_service
from app.user.service import UserService


def get_auth_service(
    session_repo: SessionRepository = Depends(get_repository(SessionRepository)),
    password_reset_repo: PasswordResetTokenRepository = Depends(
        get_repository(PasswordResetTokenRepository)
    ),
    email_verification_repo: EmailVerificationTokenRepository = Depends(
        get_repository(EmailVerificationTokenRepository)
    ),
    guest_creation_repo: GuestCreationRepository = Depends(
        get_repository(GuestCreationRepository)
    ),
    attempt_repo: CountedAttemptRepository = Depends(
        get_repository(CountedAttemptRepository)
    ),
    user_service: UserService = Depends(get_user_service),
    outbox: Outbox = Depends(get_outbox),
) -> AuthService:
    return AuthService(
        user_service=user_service,
        repo=session_repo,
        password_reset_repo=password_reset_repo,
        email_verification_repo=email_verification_repo,
        guest_creation_repo=guest_creation_repo,
        attempt_repo=attempt_repo,
        outbox=outbox,
    )


def get_oauth_service(
    auth_service: AuthService = Depends(get_auth_service),
    user_service: UserService = Depends(get_user_service),
    attempt_repo: OAuthAttemptRepository = Depends(
        get_repository(OAuthAttemptRepository)
    ),
    identity_repo: OAuthIdentityRepository = Depends(
        get_repository(OAuthIdentityRepository)
    ),
) -> OAuthService:
    return OAuthService(
        auth_service=auth_service,
        user_service=user_service,
        attempt_repo=attempt_repo,
        identity_repo=identity_repo,
    )
