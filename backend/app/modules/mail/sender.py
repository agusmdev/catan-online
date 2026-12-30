"""Sends the emails of the outbox, while the server runs.

Every server process looks for them, and only one at a time sends (`OutboxRepository.take`).
An email goes through these steps:

1. Take it. If this process ends now, another one starts again after some minutes.
2. Let the mail server accept the sender and the recipient.
3. In one transaction, store that it is handed over, and the fingerprint of the token in
   its link.
4. Give the text. If the answer gets lost, the email is not sent again: a person can ask
   for another link, and must not get the same email all day.

What fails before step 4, or is refused in it for now, waits for the next try.
"""

import asyncio
import secrets
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager, suppress
from datetime import UTC, datetime, timedelta

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.dependencies import get_db_session
from app.modules.mail.message import write
from app.modules.mail.models import EmailKind, EmailOutcome, OutgoingEmail
from app.modules.mail.repository import OutboxRepository
from app.modules.mail.smtp import AnswerLostError, Connection, MailError
from app.modules.mail.texts import text_of
from app.user.auth.repository import (
    CountedAttemptRepository,
    EmailVerificationTokenRepository,
    Limit,
    PasswordResetTokenRepository,
)
from app.user.auth.schemas import TokenCreate
from app.user.auth.tokens import (
    EMAIL_VERIFICATION_LIFETIME,
    PASSWORD_RESET_LIFETIME,
    fingerprint,
    new_token,
)
from app.user.models import User
from app.user.repository import UserRepository

# When the server stops, for the email that is on its way.
_LAST_EMAIL_S = 8
# After an error of ours, such as a database that is away.
_REST_S = 10

_session = asynccontextmanager(get_db_session)


async def _send_next() -> bool:
    """Send the next email that is due. False: there is none."""
    async with _session() as session:
        repo = OutboxRepository(session)
        for old in await repo.give_up_old():
            _log(old).bind(alert="email_given_up").error(
                f"Email {old.id} could not be sent for a day. Nobody tries again"
            )
        email = await repo.take()
    if email is None:
        return False
    connection = Connection()
    try:
        await _send(email, connection)
    finally:
        await asyncio.to_thread(connection.close)
    return True


async def _send(email: OutgoingEmail, connection: Connection) -> None:
    async with _session() as session:
        person = await OutboxRepository(session).person(email)
    if person is None or not _is_needed(email, person):
        await _finish(email, EmailOutcome.NOT_NEEDED)
        return
    try:
        await asyncio.to_thread(connection.open, email.recipient)
        content = await _hand_over(email, person)
        if content is None:
            return
        await asyncio.to_thread(connection.hand_over, content)
    except AnswerLostError as error:
        _log(email, error).warning(
            f"The answer to email {email.id} got lost, maybe it was sent: {error}"
        )
    except MailError as error:
        if error.is_final:
            await _finish(email, EmailOutcome.REFUSED)
            _log(email, error).warning(
                f"The mail server refused email {email.id} for good: {error}"
            )
            return
        async with _session() as session:
            next_try_at = await OutboxRepository(session).try_later(email)
        _log(email, error).bind(next_try_at=next_try_at.isoformat()).warning(
            f"Email {email.id} could not be sent and waits for its next try: {error}"
        )
    else:
        await _finish(email, EmailOutcome.SENT)
        _log(email).info(f"Email {email.id} was sent")


def _is_needed(email: OutgoingEmail, person: User) -> bool:
    match email.kind:
        case EmailKind.CONFIRM_ADDRESS:
            return person.email == email.recipient and not person.is_email_verified
        case EmailKind.RESET_PASSWORD:
            return person.email == email.recipient and person.password is not None
    return True


async def _hand_over(email: OutgoingEmail, person: User) -> bytes | None:
    """Store that it goes out now, with the token of its link, and return its text.

    The older links of the person end here, and not when they ask for a new one: until
    then the old one is the only one they have.
    """
    kind = EmailKind(email.kind)
    async with _session() as session:
        # The user before the email, in the order of who deletes the account. The other
        # way round, each could hold what the other one needs.
        await UserRepository(session).lock(person.id)
        repo = OutboxRepository(session)
        if not await repo.hand_over(email):
            return None
        token = await _new_token(session, kind, person)
        await repo.commit()
    return write(text_of(kind, person.display_name, token), email.recipient, email.id)


async def _new_token(session: AsyncSession, kind: EmailKind, person: User) -> str:
    match kind:
        case EmailKind.CONFIRM_ADDRESS:
            tokens = EmailVerificationTokenRepository(session)
            token, lifetime = new_token("ev"), EMAIL_VERIFICATION_LIFETIME
        case EmailKind.RESET_PASSWORD:
            tokens = PasswordResetTokenRepository(session)
            token, lifetime = new_token("pr"), PASSWORD_RESET_LIFETIME
        case _:
            return ""
    await tokens.invalidate_user_tokens(person.id)
    # It commits.
    await tokens.create(
        TokenCreate(
            id=fingerprint(token),
            user_id=person.id,
            expires_at=datetime.now(UTC) + lifetime,
        )
    )
    return token


async def _finish(email: OutgoingEmail, outcome: EmailOutcome) -> None:
    async with _session() as session:
        await OutboxRepository(session).finish(email, outcome)


def _log(email: OutgoingEmail, error: Exception | None = None):  # noqa: ANN202
    # Not the address: `outgoing_email` has it, by this id.
    context = {"email_id": str(email.id), "kind": email.kind, "tries": email.attempts}
    if error is not None:
        context["reason"] = str(error)
    return logger.bind(**context)


async def _try_the_mail_server() -> None:
    """Say once at each start whether the settings work: one line, not one per process."""
    async with _session() as session:
        attempts = CountedAttemptRepository(session)
        once = Limit("mail server tried", 1, timedelta(seconds=30))
        if not await attempts.count(once):
            return
    where = f"{settings.SMTP_HOST}:{settings.SMTP_PORT} ({settings.SMTP_TLS})"
    with Connection() as connection:
        try:
            await asyncio.to_thread(connection.sign_in)
        except MailError as error:
            logger.bind(alert="mail_server_refuses").error(
                f"Emails do not work: {where} says {error}. Check SMTP_* in .env"
            )
        else:
            logger.info(f"Emails go out through {where}, from {settings.MAIL_FROM}")
        await asyncio.to_thread(connection.close)


async def _send_forever(stopping: asyncio.Event) -> None:
    is_tried = False
    while not stopping.is_set():
        pause = settings.EMAIL_SEARCH_SECONDS
        try:
            if not is_tried:
                await _try_the_mail_server()
                is_tried = True
            if await _send_next():
                continue
        except Exception:
            logger.exception("The search for emails to send failed")
            # Not all processes at the same moment.
            pause = max(pause, _REST_S + secrets.randbelow(5))
        with suppress(TimeoutError):
            await asyncio.wait_for(stopping.wait(), pause)


@asynccontextmanager
async def sending_emails() -> AsyncGenerator[None, None]:
    if not settings.sends_emails:
        logger.info("This server sends no emails: SMTP_HOST is not set")
        yield
        return
    stopping = asyncio.Event()
    task = asyncio.create_task(_send_forever(stopping))
    yield
    stopping.set()
    await asyncio.wait({task}, timeout=_LAST_EMAIL_S)
    task.cancel()
    with suppress(asyncio.CancelledError):
        await task
