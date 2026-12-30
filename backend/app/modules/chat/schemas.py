"""Chat schemas. The answer is ``ChatMessage`` of the socket's contract."""

import unicodedata
from typing import Annotated

from pydantic import AfterValidator, BaseModel
from pydantic_core import PydanticCustomError

from app.modules.chat.models import CHAT_TEXT_MAX_LENGTH

# Control characters, and what breaks a line.
_REFUSED = {"Cc", "Zl", "Zp"}
# They turn the direction of the text, also that of what stands after it.
_TURNS_TEXT = frozenset("\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")
# Emoji need some of these between their parts, but alone they show nothing.
_INVISIBLE = {"Cf", "Zs"}


def _chat_text(text: str) -> str:
    """Return the text as it is stored, or raise a validation error."""
    text = unicodedata.normalize("NFC", text).strip()
    kinds = {unicodedata.category(character) for character in text}
    if kinds & _REFUSED or _TURNS_TEXT.intersection(text):
        raise PydanticCustomError(
            "chat_text_characters", "The message cannot have control characters"
        )
    if kinds <= _INVISIBLE or len(text) > CHAT_TEXT_MAX_LENGTH:
        raise PydanticCustomError(
            "chat_text_length",
            "The message must have 1 to {max_length} characters",
            {"max_length": CHAT_TEXT_MAX_LENGTH},
        )
    return text


class ChatMessageCreate(BaseModel):
    text: Annotated[str, AfterValidator(_chat_text)]
