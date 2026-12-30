"""Emails: what arrives, what does not, and who may ask for how many."""

from __future__ import annotations

import re
import subprocess
import sys
import time
from typing import TYPE_CHECKING

from tests.e2e.helpers import (
    assert_error,
    change_email,
    delete_account,
    login,
    unique_email,
    wait_for_emails,
)
from tests.e2e.stack import BACKEND_DIR, FRONTEND_URL, PATIENCE_S, server_environment

if TYPE_CHECKING:
    from collections.abc import Callable
    from email.message import EmailMessage

    import httpx

    from tests.e2e.helpers import RegisteredUser
    from tests.e2e.stack import Database, LiveServer, MailServer, ServerLogView


def _text(email: EmailMessage, kind: str = "plain") -> str:
    body = email.get_body((kind,))
    assert body is not None
    return body.get_content()


def _token(email: EmailMessage, page: str) -> str:
    link = re.search(rf"{re.escape(FRONTEND_URL)}{page}#token=(\S+)", _text(email))
    assert link is not None, _text(email)
    return link[1]


def test_a_new_account_gets_the_link_that_confirms_its_address(
    api: httpx.Client,
    register_user: Callable[..., RegisteredUser],
    inbox: MailServer,
    db: Database,
    server_log: ServerLogView,
) -> None:
    user = register_user(display_name="Doña Íñiga")
    wait_for_emails(db)

    [email] = inbox.emails_to(user.email)
    token = _token(email, "/confirmar-correo")
    assert "Doña Íñiga" in _text(email)
    # Nothing from outside, which would tell somebody that it was opened.
    assert not re.search(r"(?:src|url)\W+https?:", _text(email, "html"))
    assert token in _text(email, "html")
    assert token not in server_log.text()
    confirmed = api.post("/auth/email/verify/confirm", json={"token": token})
    assert confirmed.status_code == 200
    assert user.client.get("/users/me").json()["is_email_verified"] is True


def test_a_lost_password_is_replaced_and_the_person_is_told(
    api: httpx.Client,
    register_user: Callable[..., RegisteredUser],
    inbox: MailServer,
    db: Database,
) -> None:
    user = register_user()
    assert api.post("/auth/password/reset", json={"email": user.email}).is_success
    wait_for_emails(db)

    body = {
        "token": _token(inbox.emails_to(user.email)[-1], "/cambiar-contrasena"),
        "new_password": "brand-new-pass",
    }
    assert api.post("/auth/password/confirm", json=body).is_success
    assert login(api, user.email, "brand-new-pass").status_code == 200
    wait_for_emails(db)

    assert "Cambió tu contraseña" in inbox.emails_to(user.email)[-1]["subject"]


def test_a_change_of_the_address_tells_the_old_one_and_asks_the_new_one(
    register_user: Callable[..., RegisteredUser], inbox: MailServer, db: Database
) -> None:
    user = register_user()
    wait_for_emails(db)
    new = unique_email("new")

    assert change_email(user, new).status_code == 200
    wait_for_emails(db)

    told = inbox.emails_to(user.email)[-1]
    assert "Cambió el correo" in told["subject"]
    # Whoever reads the old mailbox does not get the new address or a link.
    assert new not in _text(told)
    assert "#token=" not in _text(told)
    assert _token(inbox.emails_to(new)[-1], "/confirmar-correo")


def test_the_limit_of_an_address_does_not_tell_whether_it_has_an_account(
    api: httpx.Client, register_user: Callable[..., RegisteredUser]
) -> None:
    for email in (register_user().email, unique_email()):
        answers = [
            api.post("/auth/password/reset", json={"email": email}) for _ in range(6)
        ]

        assert [one.status_code for one in answers] == [200] * 5 + [429]
        assert_error(answers[-1], 429, "email_limit_reached")


def test_what_the_mail_server_refuses_ends_and_what_it_cannot_take_now_waits(
    register_user: Callable[..., RegisteredUser], inbox: MailServer, db: Database
) -> None:
    ends = {
        "refused": ("refused", False),
        "later": (None, True),
        # The email arrived without an answer: it must not go out twice.
        "lost": ("handed_over", False),
    }
    for name in ends:
        register_user(email=f"{name}@example.com")
    deadline = time.monotonic() + PATIENCE_S
    stored = {}
    while stored != ends and time.monotonic() < deadline:
        time.sleep(0.05)
        stored = {
            recipient.partition("@")[0]: (outcome, waits)
            for recipient, outcome, waits in db.fetch_all(
                "SELECT recipient, outcome, next_try_at IS NOT NULL "
                "FROM outgoing_email WHERE attempts = 1 AND taken_until IS NULL "
                "OR outcome = 'handed_over'"
            )
        }

    assert stored == ends
    # `handed_over` is stored just before the mail server gets the text.
    while not inbox.emails_to("lost@example.com"):
        assert time.monotonic() < deadline, "it never arrived"
        time.sleep(0.05)
    assert len(inbox.emails_to("lost@example.com")) == 1


def test_an_email_that_a_stopped_process_took_is_sent_by_the_next(
    register_user: Callable[..., RegisteredUser], inbox: MailServer, db: Database
) -> None:
    user = register_user()
    wait_for_emails(db)
    db.execute(
        "UPDATE outgoing_email SET outcome = NULL, attempts = 1, "
        "next_try_at = now(), taken_until = now() + interval '1 second'"
    )
    deadline = time.monotonic() + PATIENCE_S
    while len(inbox.emails_to(user.email)) < 2:
        assert time.monotonic() < deadline, "nobody sent it"
        time.sleep(0.05)

    assert db.fetch_one("SELECT attempts FROM outgoing_email") == (2,)


def test_an_email_that_nobody_could_send_for_a_day_is_given_up(
    register_user: Callable[..., RegisteredUser],
    db: Database,
    server_log: ServerLogView,
) -> None:
    register_user(email="later@example.com")
    deadline = time.monotonic() + PATIENCE_S
    # The server first gives up what is old and then takes what is due. If the email
    # becomes old between the two it is tried once more, and has to be due again.
    while db.fetch_one("SELECT outcome FROM outgoing_email") != ("given_up",):
        assert time.monotonic() < deadline
        db.execute(
            "UPDATE outgoing_email SET next_try_at = now(), "
            "created_at = now() - interval '25 hours' WHERE attempts >= 1 "
            "AND taken_until IS NULL AND outcome IS NULL"
        )
        time.sleep(0.05)

    server_log.wait_for(lambda event: event.get("alert") == "email_given_up")
    assert db.fetch_one("SELECT outcome, next_try_at FROM outgoing_email") == (
        "given_up",
        None,
    )


def test_an_account_can_be_deleted_while_its_email_goes_out(
    register_user: Callable[..., RegisteredUser], db: Database
) -> None:
    """The sender stops for a second between the email and the token of its link."""
    db.execute(
        "CREATE FUNCTION slow_token() RETURNS trigger LANGUAGE plpgsql AS "
        "$$ BEGIN PERFORM pg_sleep(1); RETURN NEW; END $$"
    )
    try:
        db.execute(
            "CREATE TRIGGER slow_token BEFORE INSERT ON email_verification_token "
            "FOR EACH ROW EXECUTE FUNCTION slow_token()"
        )
        user = register_user()
        deadline = time.monotonic() + PATIENCE_S
        while not db.fetch_all(
            "SELECT 1 FROM pg_stat_activity "
            "WHERE wait_event = 'PgSleep' AND datname = current_database()"
        ):
            assert time.monotonic() < deadline, "nobody sends the email"
            time.sleep(0.01)

        deleted = delete_account(user)

        assert deleted.status_code == 204, deleted.text
    finally:
        db.execute("DROP FUNCTION slow_token CASCADE")
    assert db.fetch_one("SELECT count(*) FROM outgoing_email") == (0,)


def test_a_server_without_a_mail_server_says_so(
    api: httpx.Client, fast_server: LiveServer, make_client: Callable[..., httpx.Client]
) -> None:
    assert api.get("/auth/emails").json() == {"are_on": True}
    off = make_client()
    off.base_url = fast_server.base_url

    assert off.get("/auth/emails").json() == {"are_on": False}
    answer = off.post("/auth/password/reset", json={"email": unique_email()})
    assert_error(answer, 503, "emails_off")


def test_half_a_mail_server_stops_the_start_with_one_line_for_each_setting(
    server: LiveServer,
) -> None:
    result = _run(
        {"SMTP_USER": "somebody", "SMTP_PASSWORD": "", "MAIL_FROM": "The game"},
        "-c",
        "import app.core.config",
        db_url=server.env["DB_URL"],
    )

    assert result.returncode == 1
    named = re.findall(r"^- (\w+):", result.stderr, re.MULTILINE)
    assert named == ["SMTP_HOST", "SMTP_PASSWORD", "MAIL_FROM"]


def test_an_operator_tries_the_mail_server_with_one_command(
    server: LiveServer, inbox: MailServer
) -> None:
    address = unique_email("operator")
    command = ("-m", "app.modules.mail", "test", address)
    works = {name: server.env[name] for name in ("SMTP_HOST", "SMTP_PORT", "MAIL_FROM")}

    sent = _run(works, *command, db_url=server.env["DB_URL"])
    # The catch-all has no sign-in, so this fails after the password was read.
    secret = {"SMTP_USER": "somebody", "SMTP_PASSWORD": "a-secret-password"}
    failed = _run({**works, **secret}, *command, db_url=server.env["DB_URL"])

    assert sent.returncode == 0, sent.stderr
    assert "prueba" in inbox.emails_to(address)[0]["subject"]
    assert failed.returncode == 1
    assert "It did not work" in failed.stdout
    assert "a-secret-password" not in failed.stdout + failed.stderr


def _run(
    settings: dict[str, str], *command: str, db_url: str
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *command],
        cwd=BACKEND_DIR,
        env={**server_environment(db_url), **settings},
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
