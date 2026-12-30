"""Try the mail server. For operators.

Outside Docker, in backend/:  uv run python -m app.modules.mail test you@example.com
With Docker Compose:          docker compose exec backend python -m app.modules.mail test you@example.com

It sends one email to that address, at once, and says what the mail server answered.
"""

import argparse
import sys
import uuid

from app.core.config import settings
from app.modules.mail.message import write
from app.modules.mail.smtp import AnswerLostError, Connection, MailError
from app.modules.mail.texts import test_text


def _say(line: str) -> None:
    sys.stdout.write(f"{line}\n")


def _send(recipient: str) -> int:
    if not settings.sends_emails:
        _say("This server sends no emails: set SMTP_HOST and MAIL_FROM in .env")
        return 1
    _say(
        f"From {settings.MAIL_FROM} through {settings.SMTP_HOST}:{settings.SMTP_PORT}, "
        f"SMTP_TLS={settings.SMTP_TLS}, "
        + (f"as {settings.SMTP_USER}" if settings.SMTP_USER else "without a user")
    )
    try:
        with Connection() as connection:
            connection.open(recipient)
            connection.hand_over(write(test_text(), recipient, uuid.uuid4()))
    except (MailError, AnswerLostError) as error:
        _say(f"It did not work: {error}")
        return 1
    _say("The mail server took it. Look in the inbox, and in the spam folder")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m app.modules.mail")
    commands = parser.add_subparsers(dest="command", required=True)
    test = commands.add_parser("test", help="send one email to try the mail server")
    test.add_argument("address")
    address = parser.parse_args().address
    if address.count("@") != 1 or not address.isprintable() or " " in address:
        parser.error("the address must look like you@example.com")
    return _send(address)


if __name__ == "__main__":
    sys.exit(main())
