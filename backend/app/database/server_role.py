"""Run a command as a database user that can only read and write rows.

    python -m app.database.server_role python -m app.modules.play.supervisor --port 9095

The user of ``DB_URL`` owns the tables. In docker-compose.yml it is also a superuser: the
Postgres image makes it one, and Postgres does not let anybody take that away. The
migrations need it and the server does not. So this makes one more user,
``<user>_server``, and starts the command with a ``DB_URL`` for that user.

There is nothing to set, and a database that exists gets the user at its next start. If
the user of ``DB_URL`` is no superuser, as with most hosted databases, nothing changes.
"""

import hashlib
import hmac
import os
import sys
from urllib.parse import quote, unquote, urlsplit

import psycopg
from psycopg import sql

from app.core.config import settings


def server_url(owner_url: str) -> str:
    """Return the address of the database for the server, after making its user."""
    parts = urlsplit(owner_url)
    if not parts.username or not parts.password:
        return owner_url
    name = f"{unquote(parts.username)}_server"
    # Always the same one, so that two containers can start at once. It does not tell
    # the password that it comes from.
    password = hmac.new(
        unquote(parts.password).encode(), name.encode(), hashlib.sha256
    ).hexdigest()
    with psycopg.connect(owner_url) as connection:
        if connection.info.parameter_status("is_superuser") != "on":
            return owner_url
        _make_user(connection, name, password)
    address = parts.netloc.rpartition("@")[2]
    return parts._replace(
        netloc=f"{quote(name, safe='')}:{password}@{address}"
    ).geturl()


def _make_user(connection: psycopg.Connection, name: str, password: str) -> None:
    connection.execute("SELECT pg_advisory_xact_lock(hashtext('server_role'))")
    exists = connection.execute(
        "SELECT 1 FROM pg_roles WHERE rolname = %s", (name,)
    ).fetchone()
    # Postgres gets only the hash, as from psql's \password: a statement can be logged.
    secret = connection.pgconn.encrypt_password(
        password.encode(), name.encode(), b"scram-sha-256"
    ).decode()
    connection.execute(
        sql.SQL(
            "{} ROLE {} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD {}"
        ).format(
            sql.SQL("ALTER" if exists else "CREATE"),
            sql.Identifier(name),
            sql.Literal(secret),
        )
    )
    # Not the role pg_read_all_data: it reads the password hashes of Postgres too. The
    # second one is for tables that a later migration or a restored backup makes.
    rows = "GRANT SELECT, INSERT, UPDATE, DELETE ON"
    for grant in (
        "GRANT USAGE ON SCHEMA public TO {}",  # a restored backup has a new schema
        f"{rows} ALL TABLES IN SCHEMA public TO {{}}",
        f"ALTER DEFAULT PRIVILEGES {rows} TABLES TO {{}}",
    ):
        connection.execute(sql.SQL(grant).format(sql.Identifier(name)))


if __name__ == "__main__":
    os.environ["DB_URL"] = server_url(settings.DB_URL)
    os.execvp(sys.argv[1], sys.argv[1:])
