import uuid
from datetime import UTC, datetime
from typing import Annotated

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    Field,
    computed_field,
)

from app.database.mixins import OrmBaseModel
from app.user.schemas import NewPassword, NormalizedEmail, UserResponse


class TokenBase(OrmBaseModel):
    """Shared shape of sessions, password reset and email verification tokens."""

    id: str
    # Timezone-aware (UTC), like every other timestamp of the API.
    expires_at: AwareDatetime


class TokenCreate(TokenBase):
    user_id: uuid.UUID


class SessionResponse(TokenBase):
    @computed_field
    def expires_in(self) -> int:
        return int((self.expires_at - datetime.now(UTC)).total_seconds())


class SessionUser(UserResponse):
    """User fields loaded with a session; ``is_active`` stays out of UserResponse."""

    is_active: bool


class UserSessionResponse(SessionResponse):
    user: SessionUser


class OAuthProvidersResponse(BaseModel):
    """The providers that people can sign in with on this server."""

    providers: list[str]


def _own_path(path: str | None) -> str | None:
    """Return a path of our own pages, or None for anything else.

    Browsers read a backslash as a slash and drop tabs and line breaks, so
    "/\\\\host" and "/<tab>/host" are other sites, like "//host".
    """
    if path is None or not path.startswith("/") or path.startswith("//"):
        return None
    return path if path.isprintable() and "\\" not in path else None


class OAuthStart(BaseModel):
    """The form behind the button of a provider."""

    # The session of a guest, who keeps their games.
    session: str | None = None
    # Refuse a provider account that has its own user, instead of leaving the guest.
    keep_guest: bool = False
    # Made up by the page that starts, which gets it back with the session. So it knows
    # its own sign-in from a link that somebody else sent.
    ticket: str | None = Field(default=None, max_length=100)
    # Where to go afterwards. Anything but a path of ours is the home page.
    redirect: Annotated[str | None, AfterValidator(_own_path)] = Field(
        default=None, max_length=500
    )


class OAuthCallback(BaseModel):
    # Absent when the provider reports an error (e.g. ?error=access_denied).
    code: str | None = None
    state: str | None = None
    error: str | None = None


class OAuthAttemptCreate(BaseModel):
    id: str
    browser: str
    provider: str
    nonce: str
    code_verifier: str
    guest_id: uuid.UUID | None
    keep_guest: bool
    redirect: str | None
    ticket: str | None
    expires_at: AwareDatetime


class OAuthIdentityCreate(BaseModel):
    provider: str
    subject: str
    user_id: uuid.UUID


class LogoutResponse(BaseModel):
    status: str = "logged_out"
    message: str = "Cerraste sesión"


# Password Reset Schemas
class PasswordResetRequest(BaseModel):
    email: NormalizedEmail


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: NewPassword


class PasswordResetResponse(BaseModel):
    status: str = "success"
    message: str = (
        "Si hay una cuenta con ese correo, te enviamos un enlace "
        "para cambiar tu contraseña"
    )


class PasswordResetConfirmResponse(BaseModel):
    status: str = "success"
    message: str = "Tu contraseña se cambió"


class EmailsResponse(BaseModel):
    """Whether this server sends emails: links to confirm an address, for example."""

    are_on: bool


# Email Verification Schemas
class EmailVerificationConfirm(BaseModel):
    token: str


class EmailVerificationResponse(BaseModel):
    status: str = "success"
    message: str = "Te enviamos un correo para verificar tu dirección"


class EmailVerificationConfirmResponse(BaseModel):
    status: str = "success"
    message: str = "Tu correo quedó verificado"
