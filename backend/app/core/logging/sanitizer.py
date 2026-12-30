"""Sensitive data sanitization for logging."""

import re
from typing import Any
from urllib.parse import unquote_plus

# Keys that should be redacted (case-insensitive partial match)
SENSITIVE_KEYS = frozenset(
    {
        "password",
        "passwd",
        "token",
        "secret",
        "api_key",
        "apikey",
        "authorization",
        "auth",
        "credential",
        "credit_card",
        "creditcard",
        "card_number",
        "cvv",
        "ssn",
        "social_security",
        "private_key",
        "privatekey",
        "access_token",
        "refresh_token",
        "bearer",
        "cookie",
        "session_id",
        "sessionid",
    }
)

# Query parameter names that are credentials only as a whole word: the OAuth
# authorization ``code`` and the ``session`` id. Partial matching would also
# redact harmless keys such as ``error_code`` or ``zipcode``.
SENSITIVE_QUERY_PARAMS = frozenset({"code", "session"})

REDACTED = "[REDACTED]"

# A request can carry 64 KB in its address or a header, and each has a log line.
MAX_LOGGED_CHARACTERS = 2_000
# What tools make: a UUID, a ULID, a W3C or a B3 trace id.
_TRACE_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")


def cut(text: str) -> str:
    """Shorten a text of any length to one that a log line can carry."""
    if len(text) <= MAX_LOGGED_CHARACTERS:
        return text
    return f"{text[:MAX_LOGGED_CHARACTERS]}... ({len(text)} characters)"


def clean_trace_id(value: str | None) -> str | None:
    """Return the id that a client or proxy gave this request, if it is one."""
    return value if value and _TRACE_ID.fullmatch(value) else None


def _is_sensitive_key(key: str) -> bool:
    """Check if a key should be redacted."""
    key_lower = key.lower()
    return any(sensitive in key_lower for sensitive in SENSITIVE_KEYS)


def sanitize_value(value: Any) -> Any:
    """Recursively sanitize a value, redacting sensitive data."""
    if isinstance(value, dict):
        return sanitize_dict(value)
    if isinstance(value, list):
        return [sanitize_value(item) for item in value]
    if isinstance(value, str):
        return cut(value)
    return value


def sanitize_dict(data: dict[str, Any]) -> dict[str, Any]:
    """Recursively sanitize a dictionary, redacting sensitive fields."""
    result: dict[str, Any] = {}
    for key, value in data.items():
        if _is_sensitive_key(key):
            result[key] = REDACTED
        else:
            result[key] = sanitize_value(value)
    return result


def sanitize_query_string(query: str) -> str:
    """Redact the values of sensitive query parameters; keep everything else raw.

    ``state=abc&access_token=xyz`` becomes ``state=abc&access_token=[REDACTED]``.
    """
    parts = []
    for part in query.split("&"):
        key, separator, _value = part.partition("=")
        name = unquote_plus(key)
        if separator and (
            _is_sensitive_key(name) or name.lower() in SENSITIVE_QUERY_PARAMS
        ):
            parts.append(f"{key}={REDACTED}")
        else:
            parts.append(part)
    return "&".join(parts)
