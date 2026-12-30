"""One connection to the mail server, for one email. It blocks: call it in a thread.

It has two steps, so that the caller can store in between that the mail server gets the
email now: `open` does everything that may go wrong without harm, and `hand_over` gives
the text.
"""

import base64
import smtplib
import ssl
from typing import Self

from app.core.config import settings

# For each answer of the mail server.
_TIMEOUT_S = 15
_LONGEST_REASON = 300


class MailError(Exception):
    """The mail server did not take the email.

    Its text can go to a log. Its cause cannot: it has what the mail server said.
    """

    def __init__(self, reason: str, *, is_final: bool = False) -> None:
        super().__init__(reason)
        # It is about this email, and another try would end in the same way.
        self.is_final = is_final


class AnswerLostError(Exception):
    """The connection broke after the mail server got the email: maybe it was sent."""


def _reason(error: Exception) -> str:
    """Say what happened, without the password: a mail server may repeat what it got."""
    if isinstance(error, smtplib.SMTPResponseException):
        said = error.smtp_error
        text = said.decode(errors="replace") if isinstance(said, bytes) else str(said)
        text = f"{error.smtp_code} {text}"
    elif isinstance(error, UnicodeError):
        text = "SMTP_USER and SMTP_PASSWORD can only have ASCII characters"
    else:
        text = f"{type(error).__name__}: {error}"
    if password := settings.SMTP_PASSWORD.get_secret_value():
        plain = f"\0{settings.SMTP_USER}\0{password}"
        for secret in (password, *(_base64(text) for text in (password, plain))):
            text = text.replace(secret, "[REDACTED]")
    return " ".join(text.split())[:_LONGEST_REASON]


def _base64(text: str) -> str:
    return base64.b64encode(text.encode()).decode()


def _for_the_wire(address: str) -> str:
    """Return the address with its domain in ASCII, as every mail server reads it."""
    name, _, domain = address.rpartition("@")
    try:
        return f"{name}@{domain.encode('idna').decode()}"
    except UnicodeError as error:
        raise MailError("the domain is not valid", is_final=True) from error


class Connection:
    def __init__(self) -> None:
        self._smtp: smtplib.SMTP | None = None

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def sign_in(self) -> None:
        """Connect and sign in."""
        tls = ssl.create_default_context()
        where = {
            "host": settings.SMTP_HOST,
            "port": settings.SMTP_PORT,
            "timeout": _TIMEOUT_S,
            # Some refuse the name of a container.
            "local_hostname": _for_the_wire(settings.MAIL_FROM).rpartition("@")[2],
        }
        try:
            if settings.SMTP_TLS == "tls":
                self._smtp = smtplib.SMTP_SSL(**where, context=tls)
            else:
                self._smtp = smtplib.SMTP(**where)
            if settings.SMTP_TLS == "starttls":
                # It raises if the server cannot: never go on in the clear.
                self._smtp.starttls(context=tls)
            if settings.SMTP_USER:
                self._smtp.login(
                    settings.SMTP_USER, settings.SMTP_PASSWORD.get_secret_value()
                )
        except (OSError, smtplib.SMTPException, UnicodeError) as error:
            raise MailError(_reason(error)) from error

    def open(self, recipient: str) -> None:
        """Do everything but give the text: the mail server takes this recipient."""
        self.sign_in()
        assert self._smtp is not None
        recipient = _for_the_wire(recipient)
        options = []
        try:
            self._smtp.ehlo_or_helo_if_needed()
            if not recipient.isascii():
                if not self._smtp.has_extn("smtputf8"):
                    raise MailError(
                        "the mail server knows only ASCII addresses", is_final=True
                    )
                options = ["SMTPUTF8", "BODY=8BITMIME"]
            code, said = self._smtp.mail(_for_the_wire(settings.MAIL_FROM), options)
            if code != 250:
                # Also for good: it is about our address, which the operator can change.
                raise MailError(_reason(smtplib.SMTPResponseException(code, said)))
            code, said = self._smtp.rcpt(recipient)
            if code not in (250, 251):
                raise MailError(
                    _reason(smtplib.SMTPResponseException(code, said)),
                    is_final=code >= 500,
                )
        except (OSError, smtplib.SMTPException) as error:
            raise MailError(_reason(error)) from error

    def hand_over(self, content: bytes) -> None:
        """Give the text. AnswerLostError: nobody knows whether it was sent."""
        assert self._smtp is not None
        try:
            code, said = self._smtp.data(content)
        except smtplib.SMTPDataError as error:
            raise MailError(_reason(error), is_final=error.smtp_code >= 500) from error
        except (OSError, smtplib.SMTPException) as error:
            raise AnswerLostError(_reason(error)) from error
        if code != 250:
            raise MailError(
                _reason(smtplib.SMTPResponseException(code, said)),
                is_final=code >= 500,
            )

    def close(self) -> None:
        if self._smtp is None:
            return
        try:
            self._smtp.quit()
        except (OSError, smtplib.SMTPException):
            self._smtp.close()
        self._smtp = None
