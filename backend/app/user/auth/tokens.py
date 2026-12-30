"""What the server stores of a secret that it gave away."""

import hashlib
import secrets
from datetime import timedelta

# How long the link in an email works, from the moment it is sent.
PASSWORD_RESET_LIFETIME = timedelta(hours=1)
EMAIL_VERIFICATION_LIFETIME = timedelta(hours=24)


def new_token(prefix: str) -> str:
    """Make a token for a link in an email."""
    return f"{prefix}_{secrets.token_urlsafe(32)}"


def fingerprint(secret: str) -> str:
    """What the database stores of a secret, so that a leak of it opens nothing."""
    return hashlib.sha256(secret.encode()).hexdigest()
