"""Module with schemas for transforming data from requests and responses"""

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, EmailStr, Field, computed_field

from app.core.optional_model import partial_model
from app.database.mixins import OrmBaseModel
from app.user.profile import (
    Avatar,
    DisplayName,
    default_guest_name,
    default_player_name,
    random_avatar,
)

# The frontend's new password forms ask for the same minimum.
PASSWORD_MIN_LENGTH = 8
# Room for any passphrase or password manager.
PASSWORD_MAX_LENGTH = 128

NewPassword = Annotated[
    str, Field(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH)
]
# The password that an account has, sent again.
ConfirmingPassword = Annotated[str, Field(max_length=PASSWORD_MAX_LENGTH)]


def normalize_email(email: str) -> str:
    """Return the stored form of an email address: lowercase.

    One account per address, whatever its case: "Ada@Example.com" registers,
    logs in and resets the password of the same account as "ada@example.com".
    """
    return email.lower()


# A valid email address, stored and compared lowercase (see normalize_email).
NormalizedEmail = Annotated[EmailStr, AfterValidator(normalize_email)]


class UserBase(BaseModel):
    email: NormalizedEmail
    display_name: DisplayName
    avatar: Avatar


class UserCreate(UserBase):
    avatar: Avatar = Field(default_factory=random_avatar)


class UserRegister(UserCreate):
    """A new account, or the email and password of a guest who registers."""

    display_name: DisplayName = Field(default_factory=default_player_name)
    # Not a column: UserService stores its hash.
    raw_password: NewPassword = Field(exclude=True)


class VerifiedEmail(BaseModel):
    """An email that a sign-in provider verified, for a guest who becomes an account."""

    email: NormalizedEmail
    email_verified_at: datetime


class VerifiedUserCreate(UserCreate, VerifiedEmail):
    """A new account without a password: only its sign-in provider opens it."""


class Profile(BaseModel):
    display_name: DisplayName
    avatar: Avatar


@partial_model
class UserUpdate(Profile):
    """What a session alone may change. The email needs more: see EmailChange."""


class EmailChange(BaseModel):
    email: NormalizedEmail
    # The account's own. Without one, the person signs in with their provider first.
    password: ConfirmingPassword | None = None


class PasswordChange(BaseModel):
    password: ConfirmingPassword
    new_password: NewPassword


class AccountDeletion(BaseModel):
    password: ConfirmingPassword | None = None


class GuestCreate(BaseModel):
    display_name: DisplayName = Field(default_factory=default_guest_name)
    avatar: Avatar = Field(default_factory=random_avatar)


class PublicProfileResponse(OrmBaseModel):
    """What any player may see of another one. Never add private data here."""

    id: uuid.UUID
    display_name: str
    avatar: Avatar
    is_guest: bool


class UserResponse(OrmBaseModel):
    """The private profile: only for the user it belongs to."""

    id: uuid.UUID
    email: str | None
    display_name: str
    avatar: Avatar
    has_password: bool
    email_verified_at: datetime | None = None

    @computed_field
    def is_guest(self) -> bool:
        return self.email is None

    @computed_field
    def is_email_verified(self) -> bool:
        return self.email_verified_at is not None
