"""The outbox: what a request does to send an email.

It only stores that the email is to be sent, so no request waits for a mail server, and
nothing is lost when the server stops. `sender.py` sends it.
"""

from datetime import UTC, datetime, timedelta

from app.core.config import settings
from app.modules.mail.models import EmailKind
from app.modules.mail.repository import OutboxRepository
from app.repositories.exceptions import ReferencedError
from app.user.auth.exceptions import InvalidSessionError
from app.user.models import User

# News of a change of the account. They have a limit of their own, so that nobody can use
# up the one of the links first and then change the account without a word.
_NEWS = (EmailKind.ADDRESS_CHANGED, EmailKind.PASSWORD_CHANGED)
_NEWS_PER_DAY = 10


class Outbox:
    def __init__(self, repo: OutboxRepository) -> None:
        self.repo = repo

    async def send_link(self, kind: EmailKind, user: User) -> None:
        """Send a link to the address of the user, and commit.

        If one still waits, that one is enough: its link is made when it is sent.
        The limits are the caller's: `AuthService.count_link`.
        """
        if user.email and not await self.repo.is_waiting(kind, user, user.email):
            await self._add(kind, user, user.email)
        await self.repo.commit()

    async def tell(self, kind: EmailKind, user: User) -> None:
        """Tell the person, at the address they have now, of a change of the account.

        The caller commits it together with the change.
        """
        if not settings.sends_emails or not user.email:
            return
        since = datetime.now(UTC) - timedelta(days=1)
        if await self.repo.count_since(since, _NEWS, user.email) < _NEWS_PER_DAY:
            await self._add(kind, user, user.email)

    async def _add(self, kind: EmailKind, user: User, recipient: str) -> None:
        try:
            await self.repo.add(kind, user, recipient)
        except ReferencedError as err:
            # Another request deleted the user after this one read it.
            raise InvalidSessionError() from err
