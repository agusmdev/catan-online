"""Migrations that change existing rows, run up and down on a database with data."""

from __future__ import annotations

import json
import subprocess
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING

import httpx
import psycopg
import pytest

from tests.e2e.helpers import (
    add_move,
    add_seat,
    create_game,
    create_passwordless_user,
    fingerprint,
)
from tests.e2e.stack import BACKEND_DIR, Database, LiveServer, server_environment

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

BEFORE_GUESTS = "c4f1d7a92b38"
GUESTS = "e5a08c3f6d21"
BEFORE_PROCESSES = "e2503da244ca"
PROCESSES = "b7d2f0c6a913"
BEFORE_FINGERPRINTS = "3f0c9b7e51d8"
FINGERPRINTS = "91d4e6a2c07b"
BEFORE_OUTAGES = "5cdad265c208"
OUTAGES = "8c3e5b7f1d42"
BEFORE_SIX = "8e2b6d14f7a3"
SIX = "c81e5a0f7b32"


# An error ends it, with the traceback.
_ALEMBIC = """
import gc, json, sys
gc.disable()
from alembic.config import main
for line in sys.stdin:
    main(json.loads(line))
    print("e2e: done", flush=True)
"""


@pytest.fixture
def old_db(db: Database) -> Iterator[Database]:
    """A second, empty database next to the suite's own."""
    name = f"migration_{uuid.uuid4().hex[:8]}"
    db.execute(f"CREATE DATABASE {name}")
    handle = Database(f"{db.url.rsplit('/', 1)[0]}/{name}")
    try:
        yield handle
    finally:
        handle.close()
        db.execute(f"DROP DATABASE {name} WITH (FORCE)")


@pytest.fixture
def alembic(old_db: Database) -> Iterator[Callable[..., None]]:
    """Run commands of alembic on ``old_db``, all in one process: each new one would load
    the whole app first."""
    process = subprocess.Popen(
        [sys.executable, "-c", _ALEMBIC],
        cwd=BACKEND_DIR,
        env=server_environment(old_db.url),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    assert process.stdin is not None
    assert process.stdout is not None
    commands, output = process.stdin, process.stdout

    def _run(*args: str) -> None:
        commands.write(json.dumps(args) + "\n")
        commands.flush()
        said = []
        for line in output:
            if line == "e2e: done\n":
                return
            said.append(line)
        raise AssertionError(f"alembic {' '.join(args)}:\n{''.join(said)}")

    yield _run
    process.kill()
    process.communicate()


def test_guests_migration_keeps_existing_users(
    old_db: Database, alembic: Callable[..., None]
) -> None:
    names = {
        "Ada": "Ada",
        "  Ana   María ": "Ana María",
        "François O'Neill": "Francois ONeill",
        "María Fernanda González López": "María Fernanda Gonzá",
        "": None,
        "Al": None,
        "李小龙": None,
    }
    alembic("upgrade", BEFORE_GUESTS)
    for number, name in enumerate(names):
        old_db.execute(
            'INSERT INTO "user" '
            "(id, email, display_name, is_active, created_at, updated_at) "
            "VALUES (gen_random_uuid(), %s, %s, true, now(), now())",
            (f"{number}@example.com", name),
        )

    alembic("upgrade", GUESTS)

    rows = old_db.fetch_all(
        'SELECT display_name, avatar::text, email FROM "user" ORDER BY email'
    )
    for number, ((name, avatar, email), expected) in enumerate(
        zip(rows, names.values(), strict=True)
    ):
        assert email == f"{number}@example.com"
        assert avatar
        if expected is None:
            assert name.startswith("Jugador ")
            assert len(name) == len("Jugador 1234")
        else:
            assert name == expected

    # Down with a guest in the table, and up again: nobody is lost.
    guest_id = uuid.uuid4()
    old_db.execute(
        'INSERT INTO "user" '
        "(id, email, display_name, avatar, is_active, created_at, updated_at) "
        "VALUES (%s, NULL, 'Visita', 'oak', true, now(), now())",
        (guest_id,),
    )
    alembic("downgrade", BEFORE_GUESTS)
    assert old_db.fetch_one(
        'SELECT email, display_name FROM "user" WHERE id = %s', (guest_id,)
    ) == (f"guest-{guest_id}@guest.invalid", "Visita")
    with pytest.raises(psycopg.errors.UndefinedColumn):
        old_db.execute('SELECT avatar FROM "user"')

    alembic("upgrade", GUESTS)
    assert old_db.fetch_all('SELECT id FROM "user" WHERE email IS NULL') == [
        (guest_id,)
    ]
    assert old_db.fetch_one('SELECT count(*) FROM "user"') == (len(names) + 1,)


def test_processes_migration_keeps_running_games(
    old_db: Database, alembic: Callable[..., None]
) -> None:
    alembic("upgrade", BEFORE_PROCESSES)
    game_id = create_game(old_db, None, seq=1, main_clock_left_ms=41_000)
    add_seat(old_db, game_id, 1, None)
    add_move(old_db, game_id, 1)
    old_db.execute(
        "UPDATE game_seats SET grace_ends_at = now(), timeouts_in_row = 1 WHERE seat = 1"
    )
    old = "SELECT seat, grace_ends_at, timeouts_in_row FROM game_seats ORDER BY seat"
    seats = old_db.fetch_all(old)

    alembic("upgrade", PROCESSES)

    assert old_db.fetch_all(old) == seats
    assert old_db.fetch_one(
        "SELECT stopped_clock_left_ms, stopped_clock_raised, empty_since FROM games"
    ) == (41_000, False, None)
    assert (
        old_db.fetch_all(
            "SELECT clock_raised, process_id, watch_number, grace_starts_at, "
            "last_timeout_turn, starting_rating FROM game_seats"
        )
        == [(False, None, 0, None, None, None)] * 2
    )

    # Down with every new column in use, and up again.
    old_db.execute("UPDATE games SET stopped_clock_raised = true, empty_since = now()")
    old_db.execute(
        "WITH process AS (INSERT INTO server_processes "
        "VALUES (gen_random_uuid(), now(), now()) RETURNING id) "
        "UPDATE game_seats SET process_id = process.id, clock_total_ms = 30000, "
        "clock_left_ms = 10000, clock_raised = true, watch_number = 2, "
        "last_timeout_turn = 4, starting_rating = 1000 FROM process"
    )
    old_db.execute("UPDATE game_seats SET grace_starts_at = now() WHERE seat = 0")
    alembic("downgrade", BEFORE_PROCESSES)
    assert old_db.fetch_all(old) == seats
    assert old_db.fetch_one("SELECT main_clock_left_ms, seq FROM games") == (41_000, 1)
    with pytest.raises(psycopg.errors.UndefinedTable):
        old_db.execute("SELECT FROM server_processes")

    alembic("upgrade", PROCESSES)
    assert old_db.fetch_all(old) == seats
    assert old_db.fetch_one("SELECT count(*) FROM game_moves") == (1,)


def test_outages_migration_lets_somebody_sit_down(
    old_db: Database, alembic: Callable[..., None]
) -> None:
    """The old version plays on meanwhile: it locks a game, and then says which server
    process has the seat."""
    alembic("upgrade", BEFORE_OUTAGES)
    game_id = create_game(old_db, None, None, None)
    with ThreadPoolExecutor(1) as pool, psycopg.connect(old_db.url) as watch:
        watch.execute("SELECT 1 FROM games WHERE id = %s FOR UPDATE", (game_id,))
        migration = pool.submit(alembic, "upgrade", OUTAGES)
        deadline = time.monotonic() + 30
        while not old_db.fetch_all(
            "SELECT 1 FROM pg_locks WHERE NOT granted AND relation = 'games'::regclass"
        ):
            assert time.monotonic() < deadline, "the migration does not wait"
            time.sleep(0.01)
        time.sleep(1)  # It tries again and again.

        watch.execute(
            "INSERT INTO server_processes VALUES (%s, now(), now())", (game_id,)
        )
        watch.commit()
        migration.result(timeout=60)

    assert old_db.fetch_all("SELECT outage_id FROM games") == [(None,)]
    assert old_db.fetch_all("SELECT has_left FROM server_processes") == [(False,)]
    alembic("downgrade", BEFORE_OUTAGES)
    alembic("upgrade", OUTAGES)


def test_six_players_migration_keeps_games(
    old_db: Database, alembic: Callable[..., None]
) -> None:
    alembic("upgrade", BEFORE_SIX)
    small = create_game(old_db)
    add_seat(old_db, small, 0, None, colour="white")
    seats = "SELECT seat, colour::text FROM game_seats WHERE game_id = %s ORDER BY seat"
    with pytest.raises(psycopg.errors.CheckViolation):
        create_game(old_db, players=6)

    # The old version makes a move meanwhile: it holds the game, and then writes the rest.
    with ThreadPoolExecutor(1) as pool, psycopg.connect(old_db.url) as move:
        move.execute("SELECT 1 FROM games WHERE id = %s FOR UPDATE", (small,))
        migration = pool.submit(alembic, "upgrade", SIX)
        deadline = time.monotonic() + 30
        while not old_db.fetch_all(
            "SELECT 1 FROM pg_locks WHERE NOT granted AND relation = 'games'::regclass"
        ):
            assert time.monotonic() < deadline, "the migration does not wait"
            time.sleep(0.01)
        time.sleep(1)  # It tries again and again.
        move.execute("UPDATE game_seats SET ready = true WHERE game_id = %s", (small,))
        move.commit()
        migration.result(timeout=60)

    large = create_game(old_db, players=6)
    add_seat(old_db, large, 4, None, colour="green")
    add_seat(old_db, large, 5, None, colour="brown")
    add_move(old_db, large, 1, seat=5)
    with pytest.raises(psycopg.errors.CheckViolation):
        create_game(old_db, players=7)
    assert old_db.fetch_all(seats, (small,)) == [(0, "white")]

    # Down again once no game of six is left. The other one keeps its colour.
    for table, key in (
        ("game_moves", "game_id"),
        ("game_seats", "game_id"),
        ("games", "id"),
    ):
        old_db.execute(f"DELETE FROM {table} WHERE {key} = %s", (large,))
    alembic("downgrade", BEFORE_SIX)
    assert old_db.fetch_all(seats, (small,)) == [(0, "white")]
    with pytest.raises(psycopg.errors.InvalidTextRepresentation):
        add_seat(old_db, small, 1, None, colour="green")
    alembic("upgrade", SIX)
    assert old_db.fetch_all(seats, (small,)) == [(0, "white")]


def test_people_stay_signed_in_when_their_tokens_become_fingerprints(
    old_db: Database, alembic: Callable[..., None]
) -> None:
    tokens = {"session": "s_of-ada", "password_reset_token": "pr_of-ada"}
    alembic("upgrade", BEFORE_FINGERPRINTS)
    create_passwordless_user(old_db, "ada@example.com")
    for table, token in tokens.items():
        old_db.execute(
            f"INSERT INTO {table} (id, user_id, expires_at, created_at, updated_at) "
            "SELECT %s, id, now() + interval '1 day', now(), now() FROM \"user\"",
            (token,),
        )

    alembic("upgrade", FINGERPRINTS)

    for table, token in tokens.items():
        assert old_db.fetch_one(f"SELECT id FROM {table}") == (fingerprint(token),)
    # The next server finds the session of the token that the browser has.
    alembic("upgrade", "head")
    live = LiveServer(server_environment(old_db.url))
    live.start()
    try:
        ada = {"authorization": f"Bearer {tokens['session']}"}
        me = httpx.get(f"{live.base_url}/users/me", headers=ada)
        assert (me.status_code, me.json()["email"]) == (200, "ada@example.com")
    finally:
        live.stop()

    alembic("downgrade", BEFORE_FINGERPRINTS)
    assert old_db.fetch_one("SELECT count(*) FROM session") == (0,)
