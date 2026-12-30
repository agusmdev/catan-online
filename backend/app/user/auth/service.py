import asyncio
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from app.core.client_address import network_of
from app.core.config import settings
from app.modules.mail.models import EmailKind
from app.modules.mail.service import Outbox
from app.repositories.exceptions import ReferencedError
from app.user.auth.exceptions import (
    ConfirmationRequiredError,
    EmailAlreadyVerifiedError,
    EmailLimitReachedError,
    EmailSignUpOffError,
    EmailsOffError,
    GuestLimitReachedError,
    InactiveUserError,
    InvalidSessionError,
    InvalidTokenError,
    LoginLimitReachedError,
    PasswordLimitReachedError,
    RegistrationLimitReachedError,
    RegistrationRequiredError,
    SessionExpiredError,
    UserNotFoundError,
    WrongPasswordError,
)
from app.user.auth.repository import (
    CountedAttemptRepository,
    EmailVerificationTokenRepository,
    GuestCreationRepository,
    Limit,
    PasswordResetTokenRepository,
    SessionRepository,
)
from app.user.auth.schemas import (
    SessionResponse,
    TokenCreate,
    UserSessionResponse,
)
from app.user.auth.tokens import fingerprint
from app.user.models import User
from app.user.passwords import refuse_if_busy, verify_password
from app.user.schemas import (
    EmailChange,
    GuestCreate,
    PasswordChange,
    UserRegister,
    normalize_email,
)
from app.user.service import UserService

ACCOUNT_SESSION_LIFETIME = timedelta(days=365)

GUEST_LIMIT_WINDOW = timedelta(hours=1)
REGISTRATION_LIMIT_WINDOW = timedelta(hours=1)

# People who share a home or school network share an address, so it has room for a class.
# One person has few guesses. There is no limit for an email alone: with it, a stranger
# could keep the owner out.
LOGIN_LIMIT_WINDOW = timedelta(minutes=15)
LOGINS_PER_ADDRESS = 100
LOGINS_PER_ADDRESS_AND_EMAIL = 10
# Wrong passwords with which one user may try to confirm a change, from anywhere: who
# tries has a session, so this keeps nobody out.
CONFIRMATIONS_PER_USER = 10

# A sign-in with a provider confirms a change for this long.
CONFIRMING_SIGN_IN = timedelta(minutes=10)

# Emails with a link of one kind. An hour is not longer than a link to reset the password
# works: whoever is at the limit has one in the inbox that works, or can ask for another
# one. So nobody can keep the owner out by asking first.
EMAIL_LIMIT_WINDOW = timedelta(hours=1)
LINKS_PER_EMAIL = 5
# The same from one client address, and all that one user causes, also with new addresses.
EMAIL_LONG_WINDOW = timedelta(days=1)
LINKS_PER_ADDRESS_AND_EMAIL = 10
LINKS_PER_USER = 10

# Longer than any password reset request needs, see request_password_reset.
PASSWORD_RESET_REPLY_SECONDS = 0.1


class AuthService:
    repo: SessionRepository
    user_service: UserService
    password_reset_repo: PasswordResetTokenRepository
    email_verification_repo: EmailVerificationTokenRepository
    guest_creation_repo: GuestCreationRepository
    attempt_repo: CountedAttemptRepository
    outbox: Outbox

    def __init__(
        self,
        user_service: UserService,
        repo: SessionRepository,
        password_reset_repo: PasswordResetTokenRepository,
        email_verification_repo: EmailVerificationTokenRepository,
        guest_creation_repo: GuestCreationRepository,
        attempt_repo: CountedAttemptRepository,
        outbox: Outbox,
    ) -> None:
        self.user_service = user_service
        self.repo = repo
        self.password_reset_repo = password_reset_repo
        self.email_verification_repo = email_verification_repo
        self.guest_creation_repo = guest_creation_repo
        self.attempt_repo = attempt_repo
        self.outbox = outbox

    @staticmethod
    def generate_session_id() -> str:
        return f"s_{secrets.token_urlsafe(64)}"

    async def create_session(
        self, user_id: uuid.UUID, lifetime: timedelta = ACCOUNT_SESSION_LIFETIME
    ) -> SessionResponse:
        """Create a new session. Its token is only in the answer: the database has a
        fingerprint of it."""
        token = self.generate_session_id()
        try:
            created_session = await self.repo.create(
                TokenCreate(
                    id=fingerprint(token),
                    user_id=user_id,
                    expires_at=datetime.now(UTC) + lifetime,
                )
            )
        except ReferencedError as err:
            # Another request deleted the user after this one read it.
            raise InvalidSessionError() from err
        return SessionResponse(
            id=token,
            expires_at=created_session.expires_at,
        )

    async def authenticate(
        self, email: str, password: str, client_address: str
    ) -> SessionResponse:
        refuse_if_busy()
        by_address = f"login {network_of(client_address)}"
        by_person = f"{by_address} {fingerprint(normalize_email(email))}"
        allowed = await self.attempt_repo.count(
            Limit(by_address, LOGINS_PER_ADDRESS, LOGIN_LIMIT_WINDOW),
            Limit(by_person, LOGINS_PER_ADDRESS_AND_EMAIL, LOGIN_LIMIT_WINDOW),
        )
        if not allowed:
            raise LoginLimitReachedError()
        user = await self.user_service.authenticate(email=email, password=password)
        await self.attempt_repo.forget(by_person)
        await self.user_service.keep_password(user)
        return await self.create_session(user.id)

    async def register(
        self, new_user: UserRegister, client_address: str
    ) -> SessionResponse:
        await self._count_registration(client_address)
        user = await self.user_service.register(user=new_user)
        await self._send_first_confirmation(user, client_address)
        return await self.create_session(user.id)

    async def _count_registration(self, client_address: str) -> None:
        """Count it, or refuse it. A taken email counts too: the answer tells of it."""
        if not settings.EMAIL_SIGN_UP:
            raise EmailSignUpOffError()
        refuse_if_busy()
        allowed = await self.attempt_repo.count(
            Limit(
                f"register {network_of(client_address)}",
                settings.REGISTRATION_LIMIT_PER_HOUR,
                REGISTRATION_LIMIT_WINDOW,
            )
        )
        if not allowed:
            raise RegistrationLimitReachedError()

    async def create_guest(
        self, guest: GuestCreate, client_address: str
    ) -> SessionResponse:
        """Create a user without email or password, and log it in."""
        allowed = await self.guest_creation_repo.record(
            network_of(client_address),
            limit=settings.GUEST_LIMIT_PER_HOUR,
            window=GUEST_LIMIT_WINDOW,
        )
        if not allowed:
            raise GuestLimitReachedError()
        user = await self.user_service.create(guest)
        return await self.create_session(
            user.id, timedelta(days=settings.GUEST_SESSION_DAYS)
        )

    async def register_guest(
        self, user_id: uuid.UUID, account: UserRegister, client_address: str
    ) -> SessionResponse:
        """Turn a guest into a full account; a new session replaces the guest's."""
        await self._count_registration(client_address)
        user = await self.user_service.register_guest(user_id, account)
        await self.logout_all(user_id)
        await self._send_first_confirmation(user, client_address)
        return await self.create_session(user_id)

    async def validate_session(self, session_id: str) -> User:
        session = await self.repo.get_by_field(
            "id",
            fingerprint(session_id),
            response_model=UserSessionResponse,
            raise_error=True,
        )
        if session.expires_at < datetime.now(UTC):
            raise SessionExpiredError()
        user = session.user
        if not user.is_active:
            raise InactiveUserError()
        return user

    async def logout(self, session_id: str) -> None:
        """Invalidate a session by deleting it."""
        await self.repo.delete_session(session_id)

    async def logout_all(self, user_id: uuid.UUID) -> None:
        """Invalidate all sessions for a user (logout from all devices)."""
        await self.repo.delete_all_for_user(user_id)
        await self.repo.commit()

    async def logout_others(self, user_id: uuid.UUID, session_id: str) -> None:
        """End all sessions of the user but this one."""
        await self.repo.delete_all_for_user(user_id, except_token=session_id)
        await self.repo.commit()

    # Changes that need more than a session

    async def change_email(
        self,
        user_id: uuid.UUID,
        session_id: str,
        change: EmailChange,
        client_address: str,
    ) -> User:
        user = await self._confirm(user_id, session_id, change.password)
        if user.is_guest:
            # An email without a password would lock the guest out.
            raise RegistrationRequiredError()
        await self.user_service.keep_password(user)
        await self.repo.delete_all_for_user(user_id, except_token=session_id)
        is_new = user.email != change.email
        if is_new:
            await self.outbox.tell(EmailKind.ADDRESS_CHANGED, user)
        # It commits all of this.
        user = await self.user_service.change_email(user_id, change.email)
        if is_new:
            await self._send_first_confirmation(user, client_address)
        return user

    async def change_password(
        self, user_id: uuid.UUID, session_id: str, change: PasswordChange
    ) -> None:
        user = await self._confirm(user_id, session_id, change.password)
        if user.password is None:
            raise WrongPasswordError()
        password = await self.user_service.hash_password(change.new_password)
        await self.user_service.keep_password(user)
        await self.user_service.store_password(user_id, password)
        await self.outbox.tell(EmailKind.PASSWORD_CHANGED, user)
        await self.repo.delete_all_for_user(user_id, except_token=session_id)
        await self.repo.commit()

    async def delete_account(
        self, user_id: uuid.UUID, session_id: str, password: str | None
    ) -> None:
        await self._confirm(user_id, session_id, password)
        await self.user_service.delete(user_id)

    async def _confirm(
        self, user_id: uuid.UUID, session_id: str, password: str | None
    ) -> User:
        """Make sure that this is the person, not somebody with a stolen session.

        An account proves it with its password. One without a password has just signed
        in with its provider: all its sessions begin there. A guest has only a session.
        """
        user = await self.user_service.get_by_id(user_id, raise_error=False)
        if user is None:
            raise InvalidSessionError()
        if user.is_guest:
            return user
        if user.password is None:
            session = await self.repo.get_by_field(
                "id", fingerprint(session_id), raise_error=False
            )
            oldest = datetime.now(UTC) - CONFIRMING_SIGN_IN
            if session is None or session.created_at < oldest:
                raise ConfirmationRequiredError()
            return user
        if password is None:
            raise ConfirmationRequiredError()
        refuse_if_busy()
        key = f"confirm {user_id}"
        allowed = await self.attempt_repo.count(
            Limit(key, CONFIRMATIONS_PER_USER, LOGIN_LIMIT_WINDOW)
        )
        if not allowed:
            raise PasswordLimitReachedError()
        # `count` gave the connection back.
        if not await verify_password(password, user.password):
            raise WrongPasswordError()
        await self.attempt_repo.forget(key)
        return user

    # Emails with a link

    async def _count_link(
        self,
        kind: EmailKind,
        email: str,
        client_address: str,
        user_id: uuid.UUID | None = None,
    ) -> bool:
        """Count an email with a link towards the limits. False: one is reached."""
        network = network_of(client_address)
        to_email = f"email {kind} {fingerprint(email)}"
        limits = [
            Limit(
                f"email {network}", settings.EMAIL_LIMIT_PER_HOUR, EMAIL_LIMIT_WINDOW
            ),
            Limit(to_email, LINKS_PER_EMAIL, EMAIL_LIMIT_WINDOW),
            Limit(
                f"{to_email} {network}", LINKS_PER_ADDRESS_AND_EMAIL, EMAIL_LONG_WINDOW
            ),
        ]
        if user_id is not None:
            limits.append(Limit(f"email {user_id}", LINKS_PER_USER, EMAIL_LONG_WINDOW))
        return await self.attempt_repo.count(*limits)

    async def request_password_reset(self, email: str, client_address: str) -> None:
        """Send a link if the email has an account with a password.

        Nothing tells whether it has one: the limits count before anybody looks, and
        every answer takes PASSWORD_RESET_REPLY_SECONDS.
        """
        if not settings.sends_emails:
            raise EmailsOffError()
        kind = EmailKind.RESET_PASSWORD
        if not await self._count_link(kind, email, client_address):
            raise EmailLimitReachedError()
        await asyncio.gather(
            self._send_password_reset(email),
            asyncio.sleep(PASSWORD_RESET_REPLY_SECONDS),
        )

    async def _send_password_reset(self, email: str) -> None:
        user = await self.user_service.get_by_field("email", email, raise_error=False)
        # Without a password, it only signs in with a provider.
        if user is not None and user.password is not None:
            await self.outbox.send_link(EmailKind.RESET_PASSWORD, user)

    async def reset_password(self, token: str, new_password: str) -> None:
        """
        Reset password using a valid token.

        Raises InvalidTokenError if token is invalid or expired.
        """
        user_id = await self.password_reset_repo.user_of(token)
        if user_id is None:
            raise InvalidTokenError()
        # The slow part first: from here to the commit, others wait for the user.
        password = await self.user_service.hash_password(new_password)
        await self.user_service.lock(user_id)
        if await self.password_reset_repo.use(token) is None:
            raise InvalidTokenError()
        await self.user_service.store_password(user_id, password)
        user = await self.user_service.get_by_id(user_id)
        await self.outbox.tell(EmailKind.PASSWORD_CHANGED, user)
        await self.repo.delete_all_for_user(user_id)
        await self.repo.commit()

    async def _send_first_confirmation(self, user: User, client_address: str) -> None:
        """Send the link to a new address. At a limit do nothing: the person has not
        asked for an email, and the profile offers one."""
        if (
            settings.sends_emails
            and user.email
            and await self._count_link(
                EmailKind.CONFIRM_ADDRESS, user.email, client_address, user.id
            )
        ):
            await self.outbox.send_link(EmailKind.CONFIRM_ADDRESS, user)

    async def request_email_verification(
        self, user_id: uuid.UUID, client_address: str
    ) -> None:
        """Send the link that confirms the address of the user."""
        user = await self.user_service.get_by_id(user_id, raise_error=False)
        if not user or not user.email:
            raise UserNotFoundError()
        if user.is_email_verified:
            raise EmailAlreadyVerifiedError()
        if not settings.sends_emails:
            raise EmailsOffError()
        kind = EmailKind.CONFIRM_ADDRESS
        if not await self._count_link(kind, user.email, client_address, user_id):
            raise EmailLimitReachedError()
        await self.outbox.send_link(kind, user)

    async def verify_email(self, token: str) -> None:
        """
        Verify email using a valid token.

        Raises InvalidTokenError if token is invalid or expired.
        """
        user_id = await self.email_verification_repo.user_of(token)
        if user_id is None:
            raise InvalidTokenError()
        await self.user_service.lock(user_id)
        if await self.email_verification_repo.use(token) is None:
            raise InvalidTokenError()
        # It commits both.
        await self.user_service.mark_email_verified(user_id)
