"""Chat exceptions. Who has no seat in the game gets a plain ``NotFoundError``."""

from app.exceptions import HTTPExceptionMixin


class ChatLimitReachedError(HTTPExceptionMixin):
    detail = "Too many messages in a few seconds"
    error_code = "chat_limit_reached"
    status_code = 429
