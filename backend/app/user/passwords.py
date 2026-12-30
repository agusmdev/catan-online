"""Password hashes: the one place that makes and checks them.

A hash takes a processor and 64 MB for a while, on purpose. So it runs in a thread, and
the event loop goes on with everybody else's requests. Only a few run at once in each
process, and when too many wait the next one is refused at once.

Give the database connection back before you call this: the pool has few of them.
"""

import asyncio
import secrets
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError

from app.core.config import settings
from app.exceptions import HTTPExceptionMixin

_AT_ONCE = 2
# With those that run. The last one waits for about ten others: some seconds at worst.
_MOST = 20

# A stored hash carries its own cost, so a change here keeps old hashes working.
_hasher = (
    PasswordHasher()
    if settings.PASSWORD_HASH_COST == "standard"
    else PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)
)

# Checked when there is no password to check, so that case takes as long.
_DECOY_HASH = _hasher.hash(secrets.token_urlsafe())

_threads = ThreadPoolExecutor(_AT_ONCE, thread_name_prefix="password")
_unfinished = 0


class PasswordsBusyError(HTTPExceptionMixin):
    """It says nothing of the account: nobody has looked at the password yet."""

    detail = "Too many people are signing in. Try again in a few seconds."
    error_code = "too_many_sign_ins"
    status_code = 503


def refuse_if_busy() -> None:
    """Raise PasswordsBusyError if a hash would be refused now.

    Call it before anything that a refused request must not do, such as counting it.
    """
    if _unfinished >= _MOST:
        raise PasswordsBusyError()


async def _in_thread[R](work: Callable[..., R], *args: str) -> R:
    global _unfinished
    refuse_if_busy()
    _unfinished += 1
    try:
        return await asyncio.get_running_loop().run_in_executor(_threads, work, *args)
    finally:
        _unfinished -= 1


async def hash_password(password: str) -> str:
    return await _in_thread(_hasher.hash, password)


async def verify_password(password: str, stored_hash: str | None) -> bool:
    """Check a password. The work is the same when there is no stored hash."""
    matches = await _in_thread(_matches, password, stored_hash or _DECOY_HASH)
    return matches and stored_hash is not None


def _matches(password: str, stored_hash: str) -> bool:
    try:
        return _hasher.verify(stored_hash, password)
    except (Argon2Error, InvalidHashError):
        # InvalidHashError subclasses ValueError, not Argon2Error: a stored
        # value that is not a valid argon2 encoding must read as a failed
        # login, not a 500.
        return False
