from collections.abc import Collection
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, insert, or_, select, update

from app.modules.mail.models import EmailOutcome, OutgoingEmail
from app.repositories.sql_repository import SQLAlchemyRepository
from app.user.models import User

_KEPT_FOR = timedelta(days=30)
_GIVEN_UP_AFTER = timedelta(days=1)
# Longer than a mail server can take until it has the email (`smtp.py`). Who needs more
# finds in `hand_over` that the email is not theirs any more.
_TAKEN_FOR = timedelta(minutes=3)
_PAUSES = tuple(timedelta(minutes=minutes) for minutes in (1, 5, 15, 60, 120, 240))


class OutboxRepository(SQLAlchemyRepository[OutgoingEmail]):
    model = OutgoingEmail

    async def commit(self) -> None:
        await self._session.commit()

    @SQLAlchemyRepository.translate_commit_errors
    async def add(self, kind: str, user: User, recipient: str) -> None:
        """The caller commits."""
        now = datetime.now(UTC)
        await self._session.execute(
            insert(OutgoingEmail).values(
                kind=kind,
                user_id=user.id,
                recipient=recipient,
                next_try_at=now,
                expires_at=now + _KEPT_FOR,
            )
        )

    async def is_waiting(self, kind: str, user: User, recipient: str) -> bool:
        """Whether such an email is still to be sent, and nobody is sending it."""
        found = await self._session.scalar(
            select(OutgoingEmail.id)
            .filter_by(kind=kind, user_id=user.id, recipient=recipient)
            .where(
                OutgoingEmail.next_try_at.is_not(None),
                or_(
                    OutgoingEmail.taken_until.is_(None),
                    OutgoingEmail.taken_until < datetime.now(UTC),
                ),
            )
            .limit(1)
        )
        return found is not None

    async def count_since(
        self, since: datetime, kinds: Collection[str], recipient: str
    ) -> int:
        count = await self._session.scalar(
            select(func.count())
            .select_from(OutgoingEmail)
            .where(
                OutgoingEmail.recipient == recipient,
                OutgoingEmail.kind.in_(kinds),
                OutgoingEmail.created_at > since,
            )
        )
        return count or 0

    async def give_up_old(self) -> list[OutgoingEmail]:
        """End the emails that nobody could send for a day, and return them."""
        now = datetime.now(UTC)
        result = await self._session.scalars(
            update(OutgoingEmail)
            .where(
                OutgoingEmail.next_try_at <= now,
                OutgoingEmail.created_at < now - _GIVEN_UP_AFTER,
                or_(
                    OutgoingEmail.taken_until.is_(None),
                    OutgoingEmail.taken_until < now,
                ),
            )
            .values(next_try_at=None, outcome=EmailOutcome.GIVEN_UP)
            .returning(OutgoingEmail),
            execution_options={"synchronize_session": False},
        )
        given_up = list(result)
        await self._session.commit()
        return given_up

    async def take(self) -> OutgoingEmail | None:
        """Take the next email that is due. None too while another process sends one.

        The time of the next try is stored now: if this process ends, another one goes
        on then.
        """
        now = datetime.now(UTC)
        email = None
        lock = func.pg_try_advisory_xact_lock(func.hashtextextended("outbox", 0))
        if await self._session.scalar(select(lock)):
            somebody_sends = (
                select(OutgoingEmail.id).where(OutgoingEmail.taken_until > now).limit(1)
            )
            if await self._session.scalar(somebody_sends) is None:
                email = await self._session.scalar(
                    select(OutgoingEmail)
                    .where(OutgoingEmail.next_try_at <= now)
                    .order_by(OutgoingEmail.next_try_at)
                    .limit(1)
                    .with_for_update(skip_locked=True)
                )
        if email is not None:
            email.attempts += 1
            email.taken_until = now + _TAKEN_FOR
            email.next_try_at = email.taken_until
        await self._session.commit()
        return email

    async def hand_over(self, email: OutgoingEmail) -> bool:
        """Store that the mail server gets the email now. The caller commits before that.

        From here on nobody sends it again, unless the mail server says that it did not
        take it. False: it took too long, and the email may be somebody else's.
        """
        found = await self._session.scalar(
            update(OutgoingEmail)
            .where(
                OutgoingEmail.id == email.id,
                OutgoingEmail.attempts == email.attempts,
                OutgoingEmail.taken_until > datetime.now(UTC),
            )
            .values(next_try_at=None, outcome=EmailOutcome.HANDED_OVER)
            .returning(OutgoingEmail.id),
            execution_options={"synchronize_session": False},
        )
        return found is not None

    async def finish(self, email: OutgoingEmail, outcome: EmailOutcome) -> None:
        await self._store(email, next_try_at=None, outcome=outcome)

    async def try_later(self, email: OutgoingEmail) -> datetime:
        """Let the email wait for its next try, and return when that is."""
        pause = _PAUSES[min(email.attempts, len(_PAUSES)) - 1]
        next_try_at = datetime.now(UTC) + pause
        await self._store(email, next_try_at=next_try_at, outcome=None)
        return next_try_at

    async def _store(self, email: OutgoingEmail, **values: object) -> None:
        await self._session.execute(
            update(OutgoingEmail)
            .where(
                OutgoingEmail.id == email.id,
                OutgoingEmail.attempts == email.attempts,
            )
            .values(taken_until=None, **values),
            execution_options={"synchronize_session": False},
        )
        await self._session.commit()

    async def person(self, email: OutgoingEmail) -> User | None:
        return await self._session.get(User, email.user_id)
