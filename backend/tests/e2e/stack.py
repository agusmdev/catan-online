"""The real stack the e2e suite drives: Postgres in Docker, Alembic migrations, uvicorn.

Nothing in this module is a fake:

- the database is the Postgres image from ``../docker-compose.yml`` (testcontainers);
- the schema comes from ``alembic upgrade head`` (the production migrations);
- the API is the production entry point, ``uvicorn --factory app.main:create_app``,
  in a child process configured only through environment variables
  (``run_server.py`` adds a watchdog: the server stops when the test run ends,
  also when it is killed).

A run has one Postgres container (``SharedPostgres``), migrated once. Every
pytest-xdist worker gets its own copy of the migrated database and its own server.

Tests do not use this module directly. They use the fixtures in ``conftest.py``.
"""

from __future__ import annotations

import json
import os
import re
import signal
import socket
import subprocess
import sys
import threading
import time
from bisect import bisect_left
from email import message_from_bytes
from email.policy import default
from operator import itemgetter
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

import httpx
import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo
from testcontainers.postgres import PostgresContainer

if TYPE_CHECKING:
    from collections.abc import Callable
    from email.message import EmailMessage

BACKEND_DIR = Path(__file__).resolve().parents[2]
COMPOSE_FILE = BACKEND_DIR.parent / "docker-compose.yml"
FALLBACK_POSTGRES_IMAGE = "postgres:18.7-alpine"
E2E_DB_PASSWORD = "e2e-p@ss:w/rd#50%"
# Migrated once per run, then copied for each worker. No test connects to it.
TEMPLATE_DATABASE = "app"

# The frontend origin the server is configured with. It is only a string the
# backend puts in redirects and CORS headers; no frontend runs in this suite.
# ".localhost" is this machine: any other name is a server online, which needs https.
FRONTEND_URL = "http://frontend.e2e.localhost"

# Where the OpenID server sends the browser back to. As with FRONTEND_URL, nothing
# listens there: the tests are the browser, and open the same path on the live server.
OAUTH_CALLBACK_URL = "https://backend.e2e.test/auth/oauth/google/callback"
OAUTH_CLIENT = {"id": "e2e-client-id", "secret": "e2e-client-secret"}

# Requests sent while waiting for the server to boot carry this request id, so
# they do not count as test coverage of GET /health.
READINESS_PROBE_ID = "e2e-readiness-probe"

# On a full machine a server needs half a minute. One that ends is noticed at once.
STARTUP_TIMEOUT_S = 90.0
# How long to wait for what must come. A full machine takes its time.
PATIENCE_S = 60.0
# The size of the server's two pools (DB_POOL_SIZE and DB_PLAY_POOL_SIZE).
SERVER_DB_POOL_SIZE = 5

# One wide event (canonical log line) is emitted per request with this message.
WIDE_EVENT_MESSAGE = "request_completed"


def postgres_image() -> str:
    """Return the Postgres image of the ``db`` service in docker-compose.yml."""
    if COMPOSE_FILE.is_file():
        match = re.search(
            r"^\s*image:\s*[\"']?(postgres:[^\s\"']+)",
            COMPOSE_FILE.read_text(),
            re.MULTILINE,
        )
        if match:
            return match.group(1)
    return FALLBACK_POSTGRES_IMAGE


def start_postgres() -> PostgresContainer:
    """Start a throwaway Postgres container (testcontainers removes it at exit).

    The data is in memory and never synced to disk: it is thrown away anyway.
    The label tells which checkout owns the container (CI removes leftovers by it).
    """
    image = postgres_image()
    labels = {"e2e.checkout": str(BACKEND_DIR)}
    reason = ""
    for _ in range(5):
        # The password has characters that DB_URL must URL-encode ("@:/#%"), so
        # every run proves the app and Alembic read an encoded password.
        container: PostgresContainer | None = None
        try:
            container = PostgresContainer(
                image,
                username="app",
                password=E2E_DB_PASSWORD,
                dbname=TEMPLATE_DATABASE,
                driver=None,
                # The workers of a run share this Postgres, and each has servers of
                # its own that may take the 80 connections of a real one.
                command="-c fsync=off -c synchronous_commit=off "
                "-c full_page_writes=off -c max_connections=500",
                tmpfs={"/var/lib/postgresql": ""},
                labels=labels,
            )
            container.start()
            return container
        except Exception as exc:
            reason = str(exc)
            # It started but never became ready. A container that did not start
            # is removed by testcontainers' reaper at the end of the run.
            if container is not None and container.get_wrapped_container():
                container.stop()
            # Docker picks the host port. Rootless Docker cannot see that a
            # process outside its network has it, so ask for another one.
            if not re.search(r"address already in use|port is already", reason):
                break
    raise RuntimeError(
        f"Could not start the e2e Postgres container ({image}). "
        "The backend tests need a running Docker daemon: check `docker ps`.\n"
        f"Docker says: {reason}"
    )


def spectator_delay() -> float:
    """Seconds between a move and its spectators, here and in the servers of a run."""
    return float(os.environ.get("SPECTATOR_DELAY_SECONDS", "1"))


def server_environment(
    db_url: str, openid_url: str = "", mail_port: str = ""
) -> dict[str, str]:
    """Return the environment for the app process: real settings, no test hooks.

    With ``openid_url``, the sign-in with Google is set up and uses that server (see
    OpenIdServer). Without it there are no credentials, as on a new installation.
    With ``mail_port``, emails go to that server (see MailServer). Without it there are
    none, as on a new installation.
    The settings the suite depends on are set explicitly. Environment
    variables win over ``.env``, so a developer's ``.env`` cannot change them.
    """
    return {
        **os.environ,
        "PYTHONUNBUFFERED": "1",
        "DB_URL": db_url,
        "DB_POOL_SIZE": str(SERVER_DB_POOL_SIZE),
        "DB_PLAY_POOL_SIZE": str(SERVER_DB_POOL_SIZE),
        "DB_POOL_PRE_PING": "false",
        "APP_NAME": "backend-e2e",
        # "test" makes create_app() leave Sentry off, and allows cheap password
        # hashes: with the standard cost they were most of the suite's CPU time.
        "ENVIRONMENT": "test",
        "PASSWORD_HASH_COST": "minimal",
        "DEBUG_MODE": "false",
        # DEBUG so the "no secrets in the logs" tests also see debug lines.
        "LOG_LEVEL": "DEBUG",
        # JSON lines on stdout: the suite parses them (see ServerLog).
        "LOG_FORMAT": "json",
        # Empty: the engine built from this checkout.
        "ENGINE_LIBRARY_DIR": "",
        # So that each part of an expansion is tested before all of it is there.
        "UNFINISHED_EXPANSIONS": "true",
        "FRONTEND_URL": FRONTEND_URL,
        "SENTRY_DSN": "",
        # As in the Dockerfile. uvicorn reads them.
        "UVICORN_WS": "app.modules.play.protocol:GameSocketProtocol",
        "UVICORN_WS_PING_INTERVAL": "10",
        "UVICORN_WS_PING_TIMEOUT": "10",
        "UVICORN_WS_MAX_SIZE": "65536",
        "SPECTATOR_DELAY_SECONDS": str(spectator_delay()),
        "WS_MESSAGES_PER_SECOND": "5",
        "WS_MESSAGE_BURST": "20",
        # How the tests make accounts. Off by default: test_sign_up_off.py.
        "EMAIL_SIGN_UP": "true",
        "GOOGLE_CLIENT_ID": OAUTH_CLIENT["id"] if openid_url else "",
        "GOOGLE_CLIENT_SECRET": OAUTH_CLIENT["secret"] if openid_url else "",
        "GOOGLE_REDIRECT_URI": OAUTH_CALLBACK_URL,
        "GOOGLE_TEST_SERVER": openid_url,
        "SMTP_HOST": "127.0.0.1" if mail_port else "",
        "SMTP_PORT": mail_port or "0",
        "SMTP_TLS": "none",
        "SMTP_USER": "",
        "SMTP_PASSWORD": "",
        "MAIL_FROM": "game@example.com" if mail_port else "",
        "MAIL_FROM_NAME": "",
        # Every test comes from one address.
        "EMAIL_LIMIT_PER_HOUR": "1000",
        "EMAIL_SEARCH_SECONDS": "0.1",
        # A server that was silent for this long closes its sockets. On a full machine one
        # can get no CPU for many seconds, so only the tests about it have a short time.
        "PROCESS_ENDED_SECONDS": "60",
        # A full machine makes a server late, and then it refuses what is new. Only the
        # tests about it have the real limit.
        "BUSY_LAG_MS": "1000000",
        # Never during a test: some look at sessions that expired.
        "LOGIN_SWEEP_SECONDS": "86400",
    }


def unlimited_environment(db_url: str) -> dict[str, str]:
    """The same server, but a socket may send as fast as it can: for whole games."""
    return {
        **server_environment(db_url),
        "WS_MESSAGES_PER_SECOND": "1000000",
        "WS_MESSAGE_BURST": "1000000",
        # No pings: who reads slowly answers none, and must be cut for being slow. The main
        # server has the times of a real one, and a test of them.
        "UVICORN_WS_PING_INTERVAL": "86400",
        # A test that cuts the database off cuts this server off too, and only
        # repairs the connections of the main one.
        "DB_POOL_PRE_PING": "true",
    }


def quick_environment(db_url: str) -> dict[str, str]:
    """Bots that hardly pause, and processes that say often that they are alive.

    The clocks of people keep their real length: a test moves the stored deadlines
    with ``table.pass_time``, so a slow machine cannot make it fail.
    """
    return {
        **unlimited_environment(db_url),
        "BOT_PAUSE_SECONDS": "0.01",
        "BOT_BUILD_PAUSE_SECONDS": "0.01",
        "BOT_ALONE_PAUSE_SECONDS": "0",
        "BOT_OFFER_SECONDS": "0.3",
        "DEADLINE_SEARCH_SECONDS": "0.05",
        "LOGIN_SWEEP_SECONDS": "0.5",
        "PROCESS_ALIVE_SECONDS": "0.4",
    }


def alert_environment(db_url: str) -> dict[str, str]:
    """The same, and they notice within seconds that another one is silent."""
    return {
        **quick_environment(db_url),
        "PROCESS_ENDED_SECONDS": "5",
        # A frozen server may hold a lock: Postgres must take it back soon.
        "DB_IDLE_IN_TRANSACTION_TIMEOUT_MS": "2000",
    }


def start_engine_build() -> subprocess.Popen[str]:
    """Start building libengine.so from ../engine, if these sources have no build yet.

    The server would do it at its start. Here it overlaps with the start of
    Postgres, and a failure stops the run with the compiler's message.
    """
    return subprocess.Popen(
        [sys.executable, "-m", "app.engine"],
        cwd=BACKEND_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )


_MIGRATED = "e2e: migrated"
# Two commands in one process: each `alembic` loads all of the app first, which takes
# longer than its work.
_MIGRATE_AND_CHECK = f"""
import gc
gc.disable()
from alembic.config import main
main(["upgrade", "head"])
print("{_MIGRATED}", flush=True)
main(["check"])
"""


def run_migrations(env: dict[str, str]) -> None:
    """Apply the real migrations, then fail if the models need a new migration.

    ``alembic upgrade head`` builds the schema. ``alembic check`` then compares
    it with the SQLAlchemy models: a model change without a migration fails
    the whole suite here, with Alembic's list of the missing operations.
    """
    done = subprocess.run(
        [sys.executable, "-c", _MIGRATE_AND_CHECK],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    if done.returncode == 0:
        return
    if _MIGRATED not in done.stdout:
        raise RuntimeError(
            "`alembic upgrade head` failed against the e2e database:\n"
            f"{done.stdout}\n{done.stderr}"
        )
    raise RuntimeError(
        "The SQLAlchemy models and the migrations disagree (`alembic check`).\n"
        "Generate a migration: "
        'uv run alembic revision --autogenerate -m "describe the change"\n'
        f"{done.stdout}\n{done.stderr}"
    )


class SharedPostgres:
    """The run's Postgres container, with a migrated template database.

    The process that starts it stops it: the pytest-xdist controller, or the
    only pytest process of a run without workers.
    """

    def __init__(self) -> None:
        self._container: PostgresContainer | None = None

    def start(self) -> str:
        """Start Postgres, migrate the template and return the template's URL."""
        engine_build = start_engine_build()
        self._container = start_postgres()
        url = str(self._container.get_connection_url())
        run_migrations(server_environment(url))
        output, _ = engine_build.communicate()
        if engine_build.returncode != 0:
            raise RuntimeError(f"The rules engine could not be built:\n{output}")
        return url

    def stop(self) -> None:
        """Remove the container. Does nothing when it never started."""
        if self._container is not None:
            self._container.stop()
            self._container = None


def copy_database(template_url: str, name: str) -> str:
    """Create database ``name`` as a copy of the migrated template; return its URL."""
    conninfo = make_conninfo(template_url, dbname="postgres")
    with psycopg.connect(conninfo, autocommit=True) as conn:
        conn.execute(
            sql.SQL("CREATE DATABASE {} TEMPLATE {}").format(
                sql.Identifier(name), sql.Identifier(TEMPLATE_DATABASE)
            )
        )
    return urlsplit(template_url)._replace(path=f"/{name}").geturl()


class Database:
    """Direct SQL access to the e2e database (autocommit, one connection)."""

    def __init__(self, url: str) -> None:
        self.url = url
        self._conn = psycopg.connect(url, autocommit=True)
        # A request that is still finishing can hold a lock for a few
        # milliseconds. Never wait forever for it.
        self._conn.execute("SET lock_timeout = '10s'")
        self._tables: list[str] | None = None

    def application_tables(self) -> list[str]:
        """Return every table the migrations created, except ``alembic_version``."""
        if self._tables is None:
            rows = self.fetch_all(
                "SELECT tablename FROM pg_tables "
                "WHERE schemaname = 'public' AND tablename <> 'alembic_version' "
                "ORDER BY tablename"
            )
            self._tables = [row[0] for row in rows]
        return self._tables

    def empty_all(self) -> None:
        """Empty every application table; the schema and alembic_version stay."""
        tables = self.application_tables()
        if not tables:
            return
        # As TRUNCATE does: wait for everybody, keep them out, and ignore foreign keys.
        # But TRUNCATE makes new files for every table and index, also of empty ones, and
        # took 140 ms of CPU before each test. This takes 4.
        statement = sql.SQL("; ").join(
            [
                sql.SQL("LOCK TABLE {} IN ACCESS EXCLUSIVE MODE").format(
                    sql.SQL(", ").join(sql.Identifier(table) for table in tables)
                ),
                sql.SQL("SET LOCAL session_replication_role = replica"),
                *(
                    sql.SQL("DELETE FROM {}").format(sql.Identifier(table))
                    for table in tables
                ),
            ]
        )
        # The server may still be storing that the sockets of the last test left, or sweep
        # its old rooms. If the two wait for each other, Postgres ends one of them after
        # 1 s, and an error in the log of the server fails a test that did nothing. So
        # this one gives way long before that, and tries again.
        deadline = time.monotonic() + PATIENCE_S
        while True:
            try:
                with self._conn.transaction():
                    self._conn.execute("SET LOCAL lock_timeout = '200ms'")
                    # Bots still play the games of the last test. Each of their
                    # transactions begins with `games`: with this lock first, they
                    # wait and hold nothing that the next statement needs.
                    self._conn.execute("LOCK TABLE games IN ACCESS EXCLUSIVE MODE")
                    self._conn.execute(statement)
                return
            except (psycopg.errors.LockNotAvailable, psycopg.errors.DeadlockDetected):
                if time.monotonic() > deadline:
                    raise
                time.sleep(0.05)

    def execute(self, query: str, params: tuple[Any, ...] = ()) -> int:
        """Run one statement and return the number of affected rows. Without ``params`` it
        may be several with ``;`` between them, in one transaction."""
        cursor = self._conn.execute(query, params)  # type: ignore[arg-type]
        return cursor.rowcount

    def fetch_one(self, query: str, params: tuple[Any, ...] = ()) -> tuple[Any, ...]:
        """Run a query that must return exactly one row and return that row."""
        rows = self.fetch_all(query, params)
        assert len(rows) == 1, f"expected exactly one row, got {len(rows)}: {query}"
        return rows[0]

    def fetch_all(
        self, query: str, params: tuple[Any, ...] = ()
    ) -> list[tuple[Any, ...]]:
        """Run a query and return all rows."""
        return self._conn.execute(query, params).fetchall()  # type: ignore[arg-type]

    def allow_connections(self, allow: bool) -> None:
        """Let new connections to this database in, or turn them away.

        Open connections, such as this object's own, stay. Postgres does not
        change this for the current database, so it goes through ``postgres``.
        """
        name = self.fetch_one("SELECT current_database()")[0]
        conninfo = make_conninfo(self.url, dbname="postgres")
        with psycopg.connect(conninfo, autocommit=True) as conn:
            conn.execute(
                sql.SQL("ALTER DATABASE {} WITH ALLOW_CONNECTIONS {}").format(
                    sql.Identifier(name), sql.Literal(allow)
                )
            )

    def close(self) -> None:
        """Close the connection."""
        self._conn.close()


# Keys left out of ServerLog.render(): shown elsewhere or the same on every line.
_RENDER_SKIP = frozenset(
    {"level", "message", "service", "environment", "timestamp", "at"}
)


def _parse_event(line: str) -> dict[str, Any] | None:
    """Turn one loguru JSON line into a flat event dict, or None for other output."""
    if not line.startswith("{"):
        return None
    try:
        record = json.loads(line)["record"]
    except (ValueError, KeyError, TypeError):
        return None
    event: dict[str, Any] = dict(record.get("extra") or {})
    event["level"] = record["level"]["name"]
    event["message"] = record["message"]
    # By the clock of the server, for what must happen in time: when a message arrives
    # here also depends on how busy the machine is.
    event["at"] = record["time"]["timestamp"]
    if record.get("exception"):
        event["exception"] = record["exception"]
    return event


class ServerLog:
    """Everything the server process prints, captured line by line (thread-safe).

    The app logs JSON (LOG_FORMAT=json), so each loguru line is also parsed into
    an event dict: ``{"level", "message", **extra}``. The wide event of a
    request has ``message == "request_completed"``.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._lines: list[str] = []
        self._events: list[tuple[int, dict[str, Any]]] = []
        # (method, route path, status) of every request the server routed.
        self.route_hits: set[tuple[str, str, int]] = set()

    def feed(self, line: str) -> None:
        """Store one output line from the server process."""
        event = _parse_event(line)
        with self._lock:
            index = len(self._lines)
            self._lines.append(line)
            if event is None:
                return
            self._events.append((index, event))
            if (
                event["message"] == WIDE_EVENT_MESSAGE
                and event.get("trace_id") != READINESS_PROBE_ID
            ):
                route = event.get("path_template") or event.get("path", "")
                self.route_hits.add(
                    (event.get("method", ""), route, int(event.get("status_code", 0)))
                )

    def mark(self) -> int:
        """Return a position; pass it as ``since`` to read only newer output."""
        with self._lock:
            return len(self._lines)

    def lines(self, since: int = 0) -> list[str]:
        """Return the raw output lines printed after ``since``."""
        with self._lock:
            return self._lines[since:]

    def events(self, since: int = 0) -> list[dict[str, Any]]:
        """Return the parsed log events printed after ``since``."""
        with self._lock:
            first = bisect_left(self._events, since, key=itemgetter(0))
            return [event for _, event in self._events[first:]]

    def wait_for(
        self,
        predicate: Callable[[dict[str, Any]], bool],
        *,
        since: int = 0,
        timeout: float = PATIENCE_S,
    ) -> dict[str, Any]:
        """Wait until an event after ``since`` matches ``predicate`` and return it.

        Output arrives through a pipe, so it can lag the HTTP response by a
        few milliseconds.
        """
        deadline = time.monotonic() + timeout
        while True:
            for event in self.events(since):
                if predicate(event):
                    return event
            if time.monotonic() > deadline:
                raise AssertionError(
                    f"no server log event matched within {timeout}s; events seen:\n"
                    + "\n".join(json.dumps(e, default=str) for e in self.events(since))
                )
            time.sleep(0.02)

    def problems(self, since: int = 0) -> str:
        """Return the warnings and errors after ``since``, with their tracebacks."""
        found = []
        for line in self.lines(since):
            event = _parse_event(line)
            if event is not None and event["level"] not in ("DEBUG", "INFO"):
                record = json.loads(line)
                found.append(f"{record['record']['time']['repr']} {event['level']} ")
                found[-1] += record["text"].strip()[-6000:]
        return "\n".join(found)

    def render(self, since: int = 0) -> str:
        """Return the output after ``since`` in a compact, readable form."""
        rendered = []
        for line in self.lines(since):
            event = _parse_event(line)
            if event is None:
                rendered.append(line)
                continue
            extra = {k: v for k, v in event.items() if k not in _RENDER_SKIP}
            rendered.append(
                f"{event['level']} {event['message']} {json.dumps(extra, default=str)}"
            )
        return "\n".join(rendered)


class ServerLogView:
    """The part of the server output printed during one test."""

    def __init__(self, log: ServerLog, since: int) -> None:
        self._log = log
        self._since = since

    def lines(self) -> list[str]:
        """Return the raw output lines (JSON for loguru records)."""
        return self._log.lines(self._since)

    def text(self) -> str:
        """Return the raw output as one string."""
        return "\n".join(self.lines())

    def events(self) -> list[dict[str, Any]]:
        """Return the parsed log events: ``{"level", "message", **extra}``."""
        return self._log.events(self._since)

    def wait_for(
        self, predicate: Callable[[dict[str, Any]], bool], timeout: float = PATIENCE_S
    ) -> dict[str, Any]:
        """Wait for an event that matches ``predicate`` and return it."""
        return self._log.wait_for(predicate, since=self._since, timeout=timeout)

    def wide_event_for(self, response: httpx.Response) -> dict[str, Any]:
        """Return the wide event (one per request) the server logged for ``response``.

        Fixture clients send a unique ``x-request-id``; the server logs it as
        ``trace_id``.
        """
        request_id = response.request.headers["x-request-id"]
        return self.wait_for(
            lambda event: event["message"] == WIDE_EVENT_MESSAGE
            and event.get("trace_id") == request_id
        )


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class OpenIdServer:
    """The OpenID provider of the suite (openid_server.py), in a process of its own."""

    def __init__(self) -> None:
        self.url = ""
        self._process: subprocess.Popen[str] | None = None

    def start(self) -> None:
        self._process = subprocess.Popen(
            [
                *(sys.executable, "-m", "tests.e2e.openid_server", "--until-eof"),
                *("--client-id", OAUTH_CLIENT["id"]),
                *("--client-secret", OAUTH_CLIENT["secret"]),
                *("--redirect-uri", OAUTH_CALLBACK_URL),
            ],
            cwd=BACKEND_DIR,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
        assert self._process.stdout is not None
        # It prints its address once it listens, and nothing if it cannot.
        self.url = self._process.stdout.readline().strip()
        if not self.url:
            raise RuntimeError("The OpenID server of the tests did not start")

    def stop(self) -> None:
        if self._process is not None:
            self._process.terminate()
            self._process.communicate(timeout=10)
            self._process = None


class MailServer:
    """The catch-all mail server of the suite (mail_server.py), in its own process."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.port = ""
        self._process: subprocess.Popen[str] | None = None

    def start(self) -> None:
        self._process = subprocess.Popen(
            [
                *(sys.executable, "-m", "tests.e2e.mail_server", "--until-eof"),
                *("--folder", str(self.folder)),
            ],
            cwd=BACKEND_DIR,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
        assert self._process.stdout is not None
        self.port = self._process.stdout.readline().strip()
        if not self.port:
            raise RuntimeError("The mail server of the tests did not start")

    def stop(self) -> None:
        if self._process is not None:
            self._process.terminate()
            self._process.communicate(timeout=10)
            self._process = None

    def emails_to(self, address: str) -> list[EmailMessage]:
        """Return every email that arrived for this address, the oldest first."""
        return [
            message_from_bytes(file.read_bytes(), policy=default)
            for file in sorted(self.folder.glob("*.eml"))
            if file.name.partition("-")[2] == f"{address}.eml"
        ]


class LiveServer:
    """The real app, served by uvicorn in a child process on a free port."""

    def __init__(self, env: dict[str, str], through: tuple[str, ...] = ()) -> None:
        self.env = env
        # A command that starts the server, as in the Dockerfile.
        self._through = through
        self.log = ServerLog()
        self.port = 0
        self.base_url = ""
        self._process: subprocess.Popen[str] | None = None
        self._reader: threading.Thread | None = None

    def start(self, attempts: int = 3, ready_status: int = 200) -> None:
        """Start uvicorn and wait until GET /health answers ``ready_status``."""
        for _ in range(attempts):
            self.port = _free_port()
            self.base_url = f"http://127.0.0.1:{self.port}"
            self._spawn()
            if self._wait_until_ready(ready_status):
                return
            self.stop()  # also waits until all output is read
            # Another process can take the free port before uvicorn binds it.
            if "address already in use" not in "\n".join(self.log.lines()).lower():
                break
        raise RuntimeError(
            "The app did not start (uvicorn app.main:create_app). Server output:\n"
            + "\n".join(self.log.lines())
        )

    def _spawn(self) -> None:
        # The Dockerfile CMD (uvicorn --factory app.main:create_app), bound to
        # localhost, through run_server.py: it stops the server when stdin
        # closes, which happens when this process ends in any way.
        self._process = subprocess.Popen(
            [
                *self._through,
                sys.executable,
                "-m",
                "tests.e2e.run_server",
                "--factory",
                "app.main:create_app",
                "--host",
                "127.0.0.1",
                "--port",
                str(self.port),
            ],
            cwd=BACKEND_DIR,
            env=self.env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        process = self._process

        def _pump() -> None:
            assert process.stdout is not None
            for line in process.stdout:
                self.log.feed(line.rstrip("\n"))

        self._reader = threading.Thread(
            target=_pump, name="e2e-server-log", daemon=True
        )
        self._reader.start()

    def _wait_until_ready(self, ready_status: int) -> bool:
        assert self._process is not None
        deadline = time.monotonic() + STARTUP_TIMEOUT_S
        while time.monotonic() < deadline:
            if self._process.poll() is not None:
                return False
            try:
                response = httpx.get(
                    f"{self.base_url}/health",
                    headers={"x-request-id": READINESS_PROBE_ID},
                    timeout=1.0,
                )
                if response.status_code == ready_status:
                    return True
            except httpx.TransportError:
                pass
            time.sleep(0.1)
        return False

    def peak_memory_mb(self) -> int:
        """The most memory that the server process ever had at once."""
        assert self._process is not None
        status = Path(f"/proc/{self._process.pid}/status").read_text()
        return int(status.split("VmHWM:")[1].split()[0]) // 1024

    def environment(self) -> dict[str, str]:
        """Return the environment that the process runs with (Linux)."""
        assert self._process is not None
        content = Path(f"/proc/{self._process.pid}/environ").read_text()
        return dict(entry.split("=", 1) for entry in content.split("\0") if entry)

    def cpu_seconds(self) -> float:
        """Return the processor time the server has used so far (Linux)."""
        assert self._process is not None
        fields = Path(f"/proc/{self._process.pid}/stat").read_text().rsplit(")", 1)[1]
        user, system = fields.split()[11:13]
        return (int(user) + int(system)) / os.sysconf("SC_CLK_TCK")

    def freeze(self) -> None:
        """Stop the process where it is, as a machine that hangs does."""
        assert self._process is not None
        self._process.send_signal(signal.SIGSTOP)

    def unfreeze(self) -> None:
        assert self._process is not None
        self._process.send_signal(signal.SIGCONT)

    def kill(self) -> None:
        """End the server at once (SIGKILL): it cannot say or store anything."""
        assert self._process is not None
        self._process.kill()
        self.stop()

    def stop(self) -> None:
        """Stop uvicorn gracefully (SIGTERM), then wait for the output pump."""
        if self._process is None:
            return
        if self._process.poll() is None:
            self._process.terminate()
            try:
                self._process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self._process.kill()
                self._process.wait(timeout=5)
        if self._process.stdin is not None:
            self._process.stdin.close()
        if self._reader is not None:
            self._reader.join(timeout=5)
        self._process = None
        self._reader = None
