"""Module with the User service to serve"""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from app.core import metrics
from app.core.config import settings
from app.services.base_crud_service import BaseService
from app.user.auth.exceptions import (
    AlreadyRegisteredError,
    AuthenticationError,
    InvalidSessionError,
)
from app.user.auth.repository import (
    EmailVerificationTokenRepository,
    PasswordResetTokenRepository,
)
from app.user.models import User
from app.user.passwords import hash_password, verify_password
from app.user.repository import UserRepository
from app.user.schemas import (
    UserRegister,
    VerifiedEmail,
    normalize_email,
)


class UserService(BaseService[User]):
    """Service to interact with user collection.

    Args:
        repo (UserRepository): The repository to interact with the user collection
        email_verification_repo: Email verification tokens, ended on email change
        password_reset_repo: Password reset tokens, ended on email change
    """

    repo: UserRepository
    email_verification_repo: EmailVerificationTokenRepository
    password_reset_repo: PasswordResetTokenRepository

    def __init__(
        self,
        repo: UserRepository,
        email_verification_repo: EmailVerificationTokenRepository,
        password_reset_repo: PasswordResetTokenRepository,
    ) -> None:
        self.repo = repo
        self.email_verification_repo = email_verification_repo
        self.password_reset_repo = password_reset_repo

    async def register(self, user: UserRegister) -> User:
        """Create an account. A taken email is a 400 duplicate_item, on purpose.

        That tells anyone that the email has an account. Hiding it would mean that
        nobody plays before they open an email, and a server may send none. Login and
        password reset do not tell.
        """
        return await self.create(
            user, password=await self.hash_password(user.raw_password)
        )

    async def register_guest(
        self, user_id: uuid.UUID, account: UserRegister | VerifiedEmail
    ) -> User:
        """Turn a guest into a full account with the same id, so its games stay.

        The guest's name and avatar stay too, unless new ones are sent.
        """
        values = account.model_dump(exclude_unset=True)
        if isinstance(account, UserRegister):
            values["password"] = await self.hash_password(account.raw_password)
        user = await self.repo.register_guest(user_id, values)
        if user is None:
            if await self.repo.get(user_id, raise_error=False) is None:
                # Deleted while this request was on its way.
                raise InvalidSessionError()
            raise AlreadyRegisteredError()
        self._log_entity(user_id)
        return user

    async def delete_abandoned_guests(self) -> int:
        """Delete old guests that never played; return how many."""
        return await self.repo.delete_abandoned_guests(
            datetime.now(UTC) - timedelta(days=settings.GUEST_RETENTION_DAYS)
        )

    async def authenticate(self, email: str, password: str) -> User:
        """Return the active user with this email and password.

        Every failure is the same error after the same work, so the answer does
        not tell whether the email has an account.
        """
        user = await self.repo.get_by_field(
            "email", normalize_email(email), raise_error=False
        )
        can_log_in = user is not None and user.is_active
        await self.repo.release()
        if not await verify_password(password, user.password if can_log_in else None):
            metrics.login_failed()
            raise AuthenticationError(detail="Wrong email or password")
        return user

    async def keep_password(self, user: User) -> None:
        """Hold the user, with the password that was just checked, until the commit.

        It may have changed during the check, and that ended all sessions. Without
        this, a login with the old password could begin one after that.
        """
        if not await self.repo.lock(user.id, password=user.password):
            raise AuthenticationError(detail="Wrong email or password")

    async def lock(self, user_id: uuid.UUID) -> None:
        """Hold the user until the commit, before a change of tokens and sessions."""
        await self.repo.lock(user_id)

    async def store_password(self, user_id: uuid.UUID, hashed_password: str) -> None:
        """Change the password, and end the links that could change it again.

        The caller commits, and ends the sessions with it.
        """
        await self.password_reset_repo.invalidate_user_tokens(user_id)
        await self.repo.set_password(user_id, hashed_password)

    async def hash_password(self, password: str) -> str:
        await self.repo.release()
        return await hash_password(password)

    async def change_email(self, user_id: uuid.UUID, email: str) -> User:
        """Change the email, and commit. A new one is not verified until it is confirmed.

        Open verification and reset tokens end too: they were sent to the old address,
        so they must not prove the new one.
        """
        current = await self.repo.get(user_id)
        values: dict[str, Any] = {"email": email}
        if current.email != email:
            values["email_verified_at"] = None
            await self.email_verification_repo.invalidate_user_tokens(user_id)
            await self.password_reset_repo.invalidate_user_tokens(user_id)
        result = await self.repo.update(user_id, values)
        self._log_entity(user_id)
        return result

    async def mark_email_verified(self, user_id: uuid.UUID) -> None:
        """Mark a user's email as verified."""
        await self.repo.update(user_id, {"email_verified_at": datetime.now(tz=UTC)})
