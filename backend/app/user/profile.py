"""What other players see of a user: the display name and the avatar.

Display names are not unique. Two friends called Ana must both be able to join
a room with one click, and a taken name would block guests and Google sign-ups.
Other players identify a user by id, and tell equal names apart by the avatar,
the guest flag and, in a game, the seat's colour and crest. Code that lists
several people must therefore never use the name as a key.
"""

import enum
import re
import secrets
import unicodedata
from collections.abc import Collection
from typing import Annotated

from pydantic import AfterValidator
from pydantic_core import PydanticCustomError

from app.modules.moderation.name_filter import refusal_of

DISPLAY_NAME_MIN_LENGTH = 3
DISPLAY_NAME_MAX_LENGTH = 20

# An allowlist, so control, invisible, text-direction and look-alike characters
# (a Cyrillic "а") are all out without naming them.
_ALLOWED_CHARACTERS = "A-Za-z0-9ÁÉÍÓÚÜÑáéíóúüñ _-"
_ALLOWED = re.compile(f"[{_ALLOWED_CHARACTERS}]*")


class Avatar(enum.StrEnum):
    """The heraldic avatars a player can choose. The frontend has one image per key."""

    LION = "lion"
    EAGLE = "eagle"
    TOWER = "tower"
    WOLF = "wolf"
    STAG = "stag"
    BOAR = "boar"
    BEAR = "bear"
    GRIFFIN = "griffin"
    DRAGON = "dragon"
    HORSE = "horse"
    SHIP = "ship"
    OAK = "oak"
    FOX = "fox"
    OWL = "owl"
    HARE = "hare"
    CAT = "cat"
    BADGER = "badger"
    FROG = "frog"
    GOOSE = "goose"
    RAM = "ram"


def _collapse_spaces(name: str) -> str:
    return re.sub(" +", " ", name).strip(" ")


def normalize_display_name(name: str) -> str:
    """Return the stored form of a display name, or raise a validation error.

    NFC first: some keyboards send "ñ" as "n" plus a combining tilde.
    """
    name = _collapse_spaces(unicodedata.normalize("NFC", name))
    if not _ALLOWED.fullmatch(name):
        raise PydanticCustomError(
            "display_name_characters",
            "Display name can only have letters, digits, spaces, hyphens and underscores",
        )
    if not DISPLAY_NAME_MIN_LENGTH <= len(name) <= DISPLAY_NAME_MAX_LENGTH:
        raise PydanticCustomError(
            "display_name_length",
            "Display name must have {min_length} to {max_length} characters",
            {
                "min_length": DISPLAY_NAME_MIN_LENGTH,
                "max_length": DISPLAY_NAME_MAX_LENGTH,
            },
        )
    refusal = refusal_of(name)
    if refusal == "offensive":
        raise PydanticCustomError(
            "display_name_not_allowed", "This display name is not allowed"
        )
    if refusal == "reserved":
        raise PydanticCustomError(
            "display_name_reserved", "This display name looks like the staff or a bot"
        )
    return name


DisplayName = Annotated[str, AfterValidator(normalize_display_name)]


def _numbered(word: str) -> str:
    return f"{word} {1000 + secrets.randbelow(9000)}"


def default_player_name() -> str:
    """Return a name for an account without one. Never derived from the email."""
    return _numbered("Jugador")


def default_guest_name() -> str:
    return _numbered("Invitado")


def random_avatar(taken: Collection[Avatar] = ()) -> Avatar:
    return secrets.choice([avatar for avatar in Avatar if avatar not in taken])


def display_name_from_provider(name: str | None) -> str:
    """Turn the name of a Google account into a valid display name.

    Nobody is there to correct it, so it is adapted instead of rejected:
    "François O'Neill" becomes "Francois ONeill".
    """
    kept = ""
    for char in unicodedata.normalize("NFC", name or ""):
        if char.isspace():
            kept += " "
        elif _ALLOWED.fullmatch(char):
            kept += char
        else:
            base = unicodedata.normalize("NFKD", char)[0]
            kept += base if _ALLOWED.fullmatch(base) else ""
    kept = _collapse_spaces(kept)[:DISPLAY_NAME_MAX_LENGTH].strip(" ")
    if len(kept) < DISPLAY_NAME_MIN_LENGTH or refusal_of(kept):
        return default_player_name()
    return kept
