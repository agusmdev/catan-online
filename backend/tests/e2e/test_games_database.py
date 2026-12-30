"""What the database itself guarantees for games, whatever the code above it does.

No endpoint can reach these rules yet, so the tests write rows directly. The
schema comes from the real migrations.
"""

from __future__ import annotations

import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING, Any

import psycopg
import pytest

from tests.e2e.helpers import add_move, add_seat, create_game
from tests.e2e.stack import Database

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.e2e.helpers import RegisteredUser

UniqueViolation = psycopg.errors.UniqueViolation
CheckViolation = psycopg.errors.CheckViolation


def _winners_of_a_race(db: Database, write: Callable[[Database, int], None]) -> int:
    """Run ``write`` on 8 connections at once and count the ones that succeed."""

    def attempt(number: int) -> bool:
        connection = Database(db.url)
        try:
            write(connection, number)
        except UniqueViolation:
            return False
        finally:
            connection.close()
        return True

    with ThreadPoolExecutor(8) as pool:
        return sum(pool.map(attempt, range(8)))


# --- Moves -------------------------------------------------------------------


def test_only_one_of_many_moves_takes_a_seq(db: Database) -> None:
    game_id = create_game(db)

    winners = _winners_of_a_race(
        db, lambda connection, number: add_move(connection, game_id, 1, seat=number % 4)
    )

    assert winners == 1
    assert db.fetch_one("SELECT count(*) FROM game_moves") == (1,)


def test_a_retried_move_is_stored_once(db: Database) -> None:
    game_id, move_id = create_game(db), str(uuid.uuid4())

    winners = _winners_of_a_race(
        db,
        lambda connection, number: add_move(
            connection, game_id, number + 1, client_move_id=move_id
        ),
    )

    assert winners == 1


def test_a_client_move_id_belongs_to_its_seat_and_game(db: Database) -> None:
    game_id, move_id = create_game(db), str(uuid.uuid4())
    add_move(db, game_id, 1, seat=0, client_move_id=move_id)

    # Another player with the same id is not a retry, nor is another game.
    add_move(db, game_id, 2, seat=1, client_move_id=move_id)
    add_move(db, create_game(db), 1, seat=0, client_move_id=move_id)

    assert db.fetch_one("SELECT count(*) FROM game_moves") == (3,)


@pytest.mark.parametrize(
    ("origin", "client_move_id"),
    [("player", None), ("timer", uuid.uuid4()), ("bot", uuid.uuid4())],
)
def test_only_a_players_move_has_a_client_move_id(
    db: Database, origin: str, client_move_id: uuid.UUID | None
) -> None:
    game_id = create_game(db)

    with pytest.raises(CheckViolation):
        db.execute(
            "INSERT INTO game_moves "
            "(game_id, seq, seat, origin, client_move_id, move, entropy, created_at) "
            "VALUES (%s, 1, 0, %s, %s, '{}', '', now())",
            (game_id, origin, client_move_id),
        )


def test_a_game_with_moves_cannot_be_deleted(db: Database) -> None:
    game_id = create_game(db)
    add_move(db, game_id, 1)

    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        db.execute("DELETE FROM games")


# --- Seats -------------------------------------------------------------------


def test_a_seat_and_a_user_are_taken_once(
    register_user: Callable[..., RegisteredUser], db: Database
) -> None:
    ana, beto = register_user(), register_user()
    game_id = create_game(db, ana.id)

    with pytest.raises(UniqueViolation, match="game_seats_pkey"):
        add_seat(db, game_id, 0, beto.id)
    with pytest.raises(UniqueViolation, match="game_seats_user_id_game_id_key"):
        add_seat(db, game_id, 1, ana.id)
    # Several bots, and the same user in another game, are fine.
    add_seat(db, game_id, 1, None)
    add_seat(db, game_id, 2, None)
    create_game(db, ana.id)


def test_a_colour_is_taken_once(db: Database) -> None:
    game_id = create_game(db)
    add_seat(db, game_id, 0, None, "red")

    with pytest.raises(UniqueViolation, match="game_seats_game_id_colour_key"):
        add_seat(db, game_id, 1, None, "red")
    # Two players who have not chosen yet do not clash.
    add_seat(db, game_id, 1, None)
    add_seat(db, game_id, 2, None)


def test_a_seat_is_not_both_a_user_and_a_bot(
    register_user: Callable[..., RegisteredUser], db: Database
) -> None:
    create_game(db, register_user().id)

    with pytest.raises(CheckViolation):
        db.execute("UPDATE game_seats SET bot_level = 'easy'")


@pytest.mark.parametrize(
    ("change", "allowed"),
    [
        ("clock_total_ms = 30000, clock_deadline = now()", True),
        ("clock_total_ms = 30000, clock_left_ms = 1200", True),
        ("clock_total_ms = 30000", False),
        ("clock_deadline = now()", False),
        (
            "clock_total_ms = 30000, clock_deadline = now(), clock_left_ms = 1200",
            False,
        ),
        ("grace_ends_at = now(), grace_used_ms = 60000", True),
        ("bot_reason = 'idle', timeouts_in_row = 2", True),
        ("grace_ends_at = now(), bot_reason = 'disconnected'", False),
        ("grace_starts_at = now()", True),
        ("grace_starts_at = now(), grace_ends_at = now()", False),
        ("starting_rating = -1", False),
    ],
)
def test_a_seat_has_one_clock_and_one_player(
    db: Database, change: str, allowed: bool
) -> None:
    add_seat(db, create_game(db), 0, None)

    if allowed:
        assert db.execute(f"UPDATE game_seats SET {change}") == 1
    else:
        with pytest.raises(CheckViolation):
            db.execute(f"UPDATE game_seats SET {change}")


def test_a_seat_outlives_the_process_that_held_its_socket(db: Database) -> None:
    add_seat(db, create_game(db), 0, None)
    db.execute(
        "WITH process AS (INSERT INTO server_processes "
        "VALUES (gen_random_uuid(), now(), now()) RETURNING id) "
        "UPDATE game_seats SET process_id = process.id, watch_number = 3 FROM process"
    )

    db.execute("DELETE FROM server_processes")

    seat = db.fetch_one("SELECT process_id, watch_number FROM game_seats")
    assert seat == (None, 3)


# --- Games -------------------------------------------------------------------


def test_an_invite_code_is_unique_while_in_use(db: Database) -> None:
    first = create_game(db, status="lobby", invite_code="CDFGHJKM")
    with pytest.raises(UniqueViolation):
        create_game(db, status="running", invite_code="CDFGHJKM")
    # An ended game cannot keep its code, so another room can have it.
    end = "UPDATE games SET status = 'aborted', finished_at = now()"
    with pytest.raises(CheckViolation):
        db.execute(f"{end} WHERE id = %s", (first,))
    db.execute(f"{end}, invite_code = NULL WHERE id = %s", (first,))

    create_game(db, status="lobby", invite_code="CDFGHJKM")


@pytest.mark.parametrize(
    "columns",
    [
        {"players": 7},
        {"version": 0},
        {"turn_seconds": 0},
        {"status": "running", "state": None},
        {"status": "running", "initial_entropy": None},
        {"status": "running", "config": None},
        {"status": "finished", "winner_seat": None},
        {"status": "finished", "winner_seat": 3},  # of 3 players
        {"status": "finished", "finished_at": None},
        {"status": "aborted", "winner_seat": 0},
        {"status": "finished", "deadline": "2030-01-01 00:00+00"},
        {"status": "lobby", "awaited_seats": [0]},
        {"status": "lobby", "empty_since": "2030-01-01 00:00+00"},
    ],
)
def test_impossible_games_are_rejected(db: Database, columns: dict[str, Any]) -> None:
    with pytest.raises(CheckViolation):
        create_game(db, **columns)


# --- Ratings -----------------------------------------------------------------


def test_a_game_changes_a_rating_once(
    register_user: Callable[..., RegisteredUser], db: Database
) -> None:
    user_id = register_user().id
    game_id = create_game(db, user_id, status="finished", kind="ranked")
    db.execute("INSERT INTO ratings VALUES (%s, 1000, 0, now(), now())", (user_id,))

    def apply(connection: Database, _number: int) -> None:
        # One statement is one transaction: a refused change undoes the update.
        connection.execute(
            "WITH change AS (INSERT INTO rating_changes "
            "VALUES (%s, %s, 1000, 1025, now()) RETURNING user_id) "
            "UPDATE ratings SET rating = rating + 25, games_played = games_played + 1 "
            "FROM change WHERE ratings.user_id = change.user_id",
            (game_id, user_id),
        )

    assert _winners_of_a_race(db, apply) == 1
    assert db.fetch_one("SELECT rating, games_played FROM ratings") == (1025, 1)
    with pytest.raises(UniqueViolation, match="ratings_pkey"):
        db.execute("INSERT INTO ratings VALUES (%s, 1, 0, now(), now())", (user_id,))
