"""Small helpers for e2e tests: assertions and data set-up through the real API."""

from __future__ import annotations

import hashlib
import ipaddress
import json
import random
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from threading import Barrier
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    import httpx

    from tests.e2e.stack import Database
from tests.e2e.stack import PATIENCE_S, SERVER_DB_POOL_SIZE

DEFAULT_PASSWORD = "correct-horse-battery-staple"
EXPIRED = "2000-01-01 00:00:00+00"
# JSON allows "\u0000" in strings; Postgres text cannot store it.
NUL = "\u0000"
# Half of a surrogate pair: JSON can spell it, but it is not valid Unicode.
LONE_SURROGATE = "\ud800"


@dataclass
class RegisteredUser:
    """A user created through POST /auth/register, logged in through POST /auth/login."""

    id: str
    email: str
    password: str
    display_name: str
    session_id: str
    client: httpx.Client


@dataclass
class Guest:
    """A user created through POST /auth/guest."""

    id: str
    session_id: str
    client: httpx.Client


def unique_email(prefix: str = "user") -> str:
    """Return an email address no other test uses."""
    return f"{prefix}-{uuid.uuid4().hex[:12]}@example.com"


def assert_error(
    response: httpx.Response,
    status: int,
    error_code: str,
    detail: Any = None,
) -> dict[str, Any]:
    """Assert the API error contract: the status and a JSON ``{detail, error_code}``."""
    assert response.status_code == status, (
        f"expected {status}, got {response.status_code}: {response.text}"
    )
    body = response.json()
    assert set(body) == {"detail", "error_code"}, body
    assert body["error_code"] == error_code, body
    if detail is not None:
        assert body["detail"] == detail, body
    return body


def login(api: httpx.Client, email: str, password: str) -> httpx.Response:
    """Call POST /auth/login and return the raw response."""
    return api.post("/auth/login", json={"email": email, "password": password})


def delete_account(user: RegisteredUser | Guest) -> httpx.Response:
    """Call DELETE /users/me as the person would: an account sends its password."""
    password = getattr(user, "password", None)
    body = {"password": password} if password else None
    return user.client.request("DELETE", "/users/me", json=body)


def change_email(user: RegisteredUser, email: str) -> httpx.Response:
    """Call PUT /users/me/email with the password of the user."""
    body = {"email": email, "password": user.password}
    return user.client.put("/users/me/email", json=body)


def create_guest(
    api: httpx.Client, *, headers: dict[str, str] | None = None, **profile: str
) -> dict[str, Any]:
    """Create a guest through POST /auth/guest and return its session."""
    response = api.post("/auth/guest", json=profile, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def from_elsewhere() -> dict[str, str]:
    """Headers of a request from an address that nobody used: the server limits the
    guests and the accounts of an address."""
    address = ipaddress.IPv4Address(random.randrange(2**24, 2**31))
    return {"x-forwarded-for": str(address)}


def guest_session(api: httpx.Client, **profile: str) -> str:
    """Create a guest and return the session token."""
    return create_guest(api, headers=from_elsewhere(), **profile)["id"]


@dataclass
class Player:
    """A guest: the quickest person to seat in a room."""

    id: str
    client: httpx.Client


def new_player(
    api: httpx.Client, make_client: Callable[..., httpx.Client], name: str = "Visita"
) -> Player:
    """Create a guest and return them signed in."""
    client = make_client(guest_session(api, display_name=name))
    return Player(client.get("/users/me").json()["id"], client)


ROOM_SETTINGS = {
    "board": "variable",
    "expansion": None,
    "players": 4,
    "turn_seconds": 90,
    "bots": None,
}


def create_room(client: httpx.Client, **settings: Any) -> dict[str, Any]:
    """Create a room through POST /rooms, with ROOM_SETTINGS for what is not given."""
    response = client.post("/rooms", json={**ROOM_SETTINGS, **settings})
    assert response.status_code == 201, response.text
    return response.json()


def join_room(client: httpx.Client, room: dict[str, Any]) -> dict[str, Any]:
    """Join a room with its code through POST /rooms/join."""
    response = client.post("/rooms/join", json={"code": room["code"]})
    assert response.status_code == 200, response.text
    return response.json()


def start_room(host: httpx.Client, *friends: httpx.Client) -> dict[str, Any]:
    """Start a game for these people, with bots in the other seats."""
    room = create_room(host, players=3, bots="easy")
    path = f"/rooms/{room['room_id']}"
    for friend in friends:
        join_room(friend, room)
        assert friend.put(f"{path}/ready", json={"ready": True}).is_success
    for seat in range(1 + len(friends), 3):
        assert host.put(f"{path}/seats/{seat}/bot", json={}).is_success
    response = host.post(f"{path}/start")
    assert response.status_code == 200, response.text
    return response.json()


def befriend(one: httpx.Client, other: httpx.Client) -> None:
    """Make two accounts friends with a friend code and an answer."""
    code = other.get("/friends/code").json()["code"]
    asked = one.post("/friends/requests", json={"code": code})
    assert asked.status_code == 200, asked.text
    one_id = one.get("/users/me").json()["id"]
    accepted = other.post(f"/friends/requests/{one_id}/accept")
    assert accepted.status_code == 200, accepted.text


def at_once(*requests: Callable[[], httpx.Response]) -> list[httpx.Response]:
    """Send requests at the same moment, each from its own thread."""
    barrier = Barrier(len(requests))

    def send(request: Callable[[], httpx.Response]) -> httpx.Response:
        barrier.wait()
        return request()

    with ThreadPoolExecutor(len(requests)) as pool:
        return list(pool.map(send, requests))


def seated(room: dict[str, Any]) -> list[str | None]:
    """Return who has each seat: a user id, "bot <level>" or None."""
    return [
        {
            "person": lambda who: who["player"]["user_id"],
            "bot": lambda who: f"bot {who['level']}",
            "empty": lambda _who: None,
        }[seat["occupant"]["type"]](seat["occupant"])
        for seat in room["seats"]
    ]


def public_profile(api: httpx.Client, session_id: str) -> dict[str, Any]:
    """Return the user as other players see them: `Person` of the socket contract."""
    me = api.get("/users/me", headers={"authorization": f"Bearer {session_id}"}).json()
    return {
        "user_id": me["id"],
        "display_name": me["display_name"],
        "avatar": me["avatar"],
        "is_guest": me["is_guest"],
    }


# --- State the public API cannot create --------------------------------------
# The link of an email gets its token when it is sent. These replace it with a known one,
# so a test needs only the id of the user. test_emails.py reads the emails themselves.
# Expiry and deactivation have no endpoint either.


def wait_for_emails(db: Database) -> None:
    """Wait until every email that was asked for is out, and its token stored."""
    deadline = time.monotonic() + PATIENCE_S
    while db.fetch_all(
        "SELECT id FROM outgoing_email WHERE next_try_at IS NOT NULL AND attempts < 2 "
        "OR outcome = 'handed_over' AND taken_until IS NOT NULL"
    ):
        assert time.monotonic() < deadline, "an email was not sent"
        time.sleep(0.02)


def password_reset_token(db: Database, user_id: str) -> str:
    """Return a token that works in place of the user's newest one (the emailed one)."""
    return _emailed_token(db, "password_reset_token", user_id)


def email_verification_token(db: Database, user_id: str) -> str:
    """Return a token that works in place of the user's newest one (the emailed one)."""
    return _emailed_token(db, "email_verification_token", user_id)


def _emailed_token(db: Database, table: str, user_id: str) -> str:
    wait_for_emails(db)
    # The database has only fingerprints, so give the row one that we know.
    token = f"e2e_{uuid.uuid4().hex}"
    changed = db.execute(
        f"UPDATE {table} SET id = %s WHERE id = (SELECT id FROM {table} "
        "WHERE user_id = %s AND used_at IS NULL ORDER BY created_at DESC LIMIT 1)",
        (fingerprint(token), user_id),
    )
    assert changed == 1, "nobody asked for a token"
    return token


def fingerprint(token: str) -> str:
    """Return what the server stores of a token."""
    return hashlib.sha256(token.encode()).hexdigest()


def deactivate_user(db: Database, user_id: str) -> None:
    """Set ``is_active = false`` (an admin action the API does not offer)."""
    assert db.execute('UPDATE "user" SET is_active = false WHERE id = %s', (user_id,))


def create_passwordless_user(db: Database, email: str) -> None:
    """Insert a user without a password, as Google sign-up creates one.

    Inserted directly, for tests of other things. test_oauth.py has the whole sign-in.
    """
    db.execute(
        'INSERT INTO "user" '
        "(id, email, display_name, avatar, is_active, password, created_at, updated_at) "
        "VALUES (gen_random_uuid(), %s, 'OAuth User', 'lion', true, NULL, now(), now())",
        (email,),
    )


# Marks the secret columns, so that a test can search responses and logs for them.
SECRET_STATE = "deck-order-nobody-may-see"
SECRET_ENTROPY = b"entropy-nobody-may-see"
SECRET_REJECTION = "bluff-nobody-may-see"


def create_game(
    db: Database, *player_ids: str | None, status: str = "running", **columns: Any
) -> str:
    """Insert a game with one player per seat, from seat 0, and return its id.

    No endpoint creates games yet. ``None`` seats a bot. ``columns`` replaces the
    default value of any column of ``games``.
    """
    started = status in ("running", "finished")
    ended = status in ("finished", "aborted")
    now = datetime.now(UTC)
    game = {
        "id": str(uuid.uuid4()),
        "status": status,
        "kind": "private",
        "board": "variable",
        "players": 3,
        "version": 1,
        "seq": 0,
        "awaited_seats": [],
        "rules_version": 1 if started else None,
        "config": "{}" if started else None,
        "initial_entropy": SECRET_ENTROPY if started else None,
        "state": json.dumps({"deck": SECRET_STATE}) if started else None,
        "created_at": now,
        "updated_at": now,
        "started_at": now if started else None,
        "finished_at": now if ended else None,
        "winner_seat": 0 if status == "finished" else None,
        **columns,
    }
    db.execute(
        f"INSERT INTO games ({', '.join(game)}) "
        f"VALUES ({', '.join(['%s'] * len(game))})",
        tuple(game.values()),
    )
    for seat, player_id in enumerate(player_ids):
        add_seat(db, game["id"], seat, player_id)
    return game["id"]


def add_seat(
    db: Database,
    game_id: str,
    seat: int,
    player_id: str | None,
    colour: str | None = None,
) -> None:
    """Insert a seat for a user, or for a bot when ``player_id`` is None."""
    db.execute(
        "INSERT INTO game_seats "
        "(game_id, seat, user_id, bot_level, colour, ready, grace_used_ms, "
        "timeouts_in_row, created_at, updated_at) "
        "VALUES (%s, %s, %s, %s, %s, true, 0, 0, now(), now())",
        (game_id, seat, player_id, None if player_id else "easy", colour),
    )


def add_move(
    db: Database,
    game_id: str,
    seq: int,
    *,
    seat: int = 0,
    client_move_id: str | None = None,
) -> None:
    """Insert a move of a player."""
    db.execute(
        "INSERT INTO game_moves "
        "(game_id, seq, seat, origin, client_move_id, move, entropy, created_at) "
        "VALUES (%s, %s, %s, 'player', %s, '{\"type\": \"roll_dice\"}', %s, now())",
        (game_id, seq, seat, client_move_id or str(uuid.uuid4()), SECRET_ENTROPY),
    )


@contextmanager
def drop_server_connections(db: Database, client: httpx.Client) -> Iterator[None]:
    """Cut the live server off from Postgres (an outage) for the ``with`` block.

    Use it as ``with drop_server_connections(db, client): response = client.get(...)``.
    Every request in the block that uses the database fails, like after a
    database restart or a network cut. (The server runs with the production
    default DB_POOL_PRE_PING=false, so it does not test connections first.)
    Send one successful request before this, so the server has connections.

    Postgres refuses new connections to the database until the block ends,
    so the server cannot replace a dropped connection with a working one.
    The open connection of ``db`` stays, so ``db`` works in the block.
    When the block ends, ``client`` sends requests until the server's pool
    holds no dropped connection, so later requests and tests are not hit.
    """
    _wait_until_server_connections_are_idle(db)
    lines = {name for (name,) in db.fetch_all(f"SELECT application_name {_LINES}")}
    assert lines, "no server listens before the outage"
    db.allow_connections(False)
    try:
        rows = db.fetch_all(
            "SELECT pg_terminate_backend(pid, 5000) FROM pg_stat_activity "
            f"WHERE {_SERVER_BACKENDS}"
        )
        assert rows, "the server had no database connection to drop"
        # The server may close one itself first: it looks for due games all the time.
        # None can come back, so what counts is that none is left.
        left = db.fetch_all(
            f"SELECT pid FROM pg_stat_activity WHERE {_SERVER_BACKENDS}"
        )
        assert not left, left
        yield
    finally:
        db.allow_connections(True)
        _wait_until_server_pool_recovers(client)
        _wait_until_servers_are_alive(db, lines)


# Each server listens on a line with its name.
_LINES = (
    "FROM pg_stat_activity "
    "WHERE application_name LIKE 'live-%%' AND datname = current_database()"
)


def _wait_until_servers_are_alive(db: Database, lines: set[str]) -> None:
    """A server says every 5 s that it is alive. If it could not for 15 s, it closes its
    sockets. Two short outages, each in the moment when it says so, are enough for that,
    and it would happen in the next test.

    One that is not back yet is in no table, so ``lines`` names all that there were: a
    test that tells it something before that would wait in vain. A line that is idle
    after a query listens, because that is the first thing it does."""
    deadline = time.monotonic() + PATIENCE_S
    while True:
        alive = db.fetch_all(
            f"SELECT application_name FROM (SELECT * {_LINES}) AS line "
            "JOIN server_processes ON application_name = 'live-' || id "
            "WHERE last_alive_at > now() - interval '7 s' AND query <> '' AND state = 'idle'"
        )
        if lines <= {name for (name,) in alive}:
            return
        assert time.monotonic() < deadline, "a server does not say that it is alive"
        time.sleep(0.05)


# The server's connections: every client backend on this database except db's.
_SERVER_BACKENDS = (
    "datname = current_database() AND pid <> pg_backend_pid() "
    "AND backend_type = 'client backend'"
)


def _wait_until_server_pool_recovers(client: httpx.Client) -> None:
    # A dropped connection stays in the pool until a request uses it and
    # fails. The pool hands out idle connections in order (FIFO), so
    # pool-size + 1 database requests in a row without a 500 prove that every
    # pooled connection works again. A login with an unknown email reads the
    # database and needs no account.
    successes = attempts = 0
    while successes <= SERVER_DB_POOL_SIZE:
        attempts += 1
        assert attempts <= 10 * SERVER_DB_POOL_SIZE, "the server did not recover"
        response = client.post(
            "/auth/login",
            json={"email": unique_email(), "password": DEFAULT_PASSWORD},
        )
        successes = successes + 1 if response.status_code != 500 else 0


def _wait_until_server_connections_are_idle(db: Database) -> None:
    # The server ends a request's transaction (COMMIT, then the connection goes
    # back to the pool) after it sent the response. A connection dropped in
    # that step is discarded, not put back in the pool. Wait for that step to
    # end, so the pool keeps the dropped connections and the next request
    # gets one of them (a failed SQL statement, not a failed connect).
    deadline = time.monotonic() + PATIENCE_S
    while db.fetch_all(
        f"SELECT pid FROM pg_stat_activity WHERE {_SERVER_BACKENDS} "
        "AND state IS DISTINCT FROM 'idle'"
    ):
        assert time.monotonic() < deadline, "the server's connections stay busy"
        time.sleep(0.01)
