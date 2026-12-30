"""Sign-in with a provider: start it, and finish it in the same browser.

Which account a person gets (``_find_or_create_user``):

1. The account that this provider account opened before, whatever its email is now.
2. Else the account with the same email, only if that email was verified. Anyone can
   register an address that is not theirs, so an account with an unverified email is
   never opened, linked or changed: the person signs in with its password.
3. Else a new account. For a guest it is their own, so their games stay.
"""

import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from app.repositories.exceptions import DuplicateError, NotFoundError
from app.user.auth.exceptions import (
    AuthenticationError,
    EmailHasAccountError,
    InactiveUserError,
    ProviderEmailUnverifiedError,
    ProviderHasAccountError,
    SignInExpiredError,
    UnsupportedOAuthProviderError,
)
from app.user.auth.models import OAuthAttempt
from app.user.auth.openid import PROVIDERS, OpenIdProvider, ProviderIdentity
from app.user.auth.repository import OAuthAttemptRepository, OAuthIdentityRepository
from app.user.auth.schemas import (
    OAuthAttemptCreate,
    OAuthIdentityCreate,
    OAuthStart,
)
from app.user.auth.service import AuthService
from app.user.auth.tokens import fingerprint
from app.user.models import User
from app.user.profile import display_name_from_provider
from app.user.schemas import VerifiedEmail, VerifiedUserCreate
from app.user.service import UserService

# Time to choose an account at the provider, and to type a password there.
SIGN_IN_LIFETIME = timedelta(minutes=10)


@dataclass(frozen=True)
class StartedSignIn:
    url: str
    state: str
    # For a cookie: whoever finishes this sign-in must have it.
    browser_secret: str


@dataclass(frozen=True)
class FinishedSignIn:
    session_id: str
    redirect: str | None
    ticket: str | None


class OAuthService:
    def __init__(
        self,
        auth_service: AuthService,
        user_service: UserService,
        attempt_repo: OAuthAttemptRepository,
        identity_repo: OAuthIdentityRepository,
    ) -> None:
        self.auth_service = auth_service
        self.user_service = user_service
        self.attempt_repo = attempt_repo
        self.identity_repo = identity_repo

    @staticmethod
    def _provider(name: str) -> OpenIdProvider:
        provider = PROVIDERS.get(name)
        if provider is None:
            raise UnsupportedOAuthProviderError()
        return provider

    async def start(self, provider_name: str, request: OAuthStart) -> StartedSignIn:
        provider = self._provider(provider_name)
        state, browser_secret, nonce, code_verifier = (
            secrets.token_urlsafe(32) for _ in range(4)
        )
        await self.attempt_repo.delete_expired()
        await self.attempt_repo.create(
            OAuthAttemptCreate(
                id=fingerprint(state),
                browser=fingerprint(browser_secret),
                provider=provider_name,
                nonce=nonce,
                code_verifier=code_verifier,
                guest_id=await self._guest_of(request.session),
                keep_guest=request.keep_guest,
                redirect=request.redirect,
                ticket=request.ticket,
                expires_at=datetime.now(UTC) + SIGN_IN_LIFETIME,
            )
        )
        url = provider.sign_in_url(
            state=state, nonce=nonce, code_verifier=code_verifier
        )
        return StartedSignIn(url, state, browser_secret)

    async def _guest_of(self, session_id: str | None) -> uuid.UUID | None:
        if not session_id:
            return None
        try:
            user = await self.auth_service.validate_session(session_id)
        except (AuthenticationError, NotFoundError):
            # That session ended. The person signs in, which is what they want.
            return None
        return user.id if user.is_guest else None

    async def finish(
        self,
        provider_name: str,
        *,
        code: str,
        state: str | None,
        browser_secret: str | None,
    ) -> FinishedSignIn:
        provider = self._provider(provider_name)
        attempt = None
        if state and browser_secret:
            attempt = await self.attempt_repo.take(
                fingerprint(state), fingerprint(browser_secret), provider_name
            )
        if attempt is None:
            raise SignInExpiredError()

        person = await provider.identify(
            code=code, code_verifier=attempt.code_verifier, nonce=attempt.nonce
        )
        if not person.email_verified:
            raise ProviderEmailUnverifiedError()
        user = await self._find_or_create_user(attempt, person)
        if not user.is_active:
            raise InactiveUserError()
        if user.id == attempt.guest_id:
            # As in AuthService.register_guest: a new session replaces the guest's.
            await self.auth_service.logout_all(user.id)
        session = await self.auth_service.create_session(user.id)
        return FinishedSignIn(session.id, attempt.redirect, attempt.ticket)

    async def _find_or_create_user(
        self, attempt: OAuthAttempt, person: ProviderIdentity
    ) -> User:
        known = await self.identity_repo.find_user(attempt.provider, person.sub)
        user = known or await self.user_service.get_by_field(
            "email", person.email, raise_error=False
        )
        if user is not None and attempt.keep_guest and attempt.guest_id:
            # They asked to keep the guest, and two accounts cannot become one.
            raise ProviderHasAccountError()
        if known is not None:
            return known
        if user is None:
            user = await self._create_user(attempt.guest_id, person)
        elif not user.is_email_verified:
            raise EmailHasAccountError()
        try:
            await self.identity_repo.create(
                OAuthIdentityCreate(
                    provider=attempt.provider, subject=person.sub, user_id=user.id
                )
            )
        except DuplicateError as err:
            # The account belongs to another person at the provider, who had this
            # address before. Companies give addresses to somebody else.
            raise EmailHasAccountError() from err
        return user

    async def _create_user(
        self, guest_id: uuid.UUID | None, person: ProviderIdentity
    ) -> User:
        now = datetime.now(UTC)
        if guest_id is not None:
            return await self.user_service.register_guest(
                guest_id, VerifiedEmail(email=person.email, email_verified_at=now)
            )
        return await self.user_service.create(
            VerifiedUserCreate(
                email=person.email,
                email_verified_at=now,
                display_name=display_name_from_provider(person.name),
            )
        )
