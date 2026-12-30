"""Who leaves ranked games again and again waits before the next one."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

import pytest

from tests.e2e.helpers import assert_error, create_room
from tests.e2e.positions import almost_won
from tests.e2e.table import start_game, watch_game

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.e2e.helpers import RegisteredUser
    from tests.e2e.stack import Database

MINUTE = 60
HOUR = 60 * MINUTE


@pytest.fixture
def people(register_user: Callable[..., RegisteredUser]) -> list[RegisteredUser]:
    return [register_user() for _ in range(3)]


def _leave_a_game(
    db: Database, people: list[RegisteredUser], kind: str = "ranked"
) -> None:
    others = [None, None] if kind == "private" else [p.id for p in people[1:]]
    game_id = start_game(db, [people[0].id, *others], kind=kind)
    left = people[0].client.post(f"/games/{game_id}/leave")
    assert left.status_code == 200, left.text
    # The others are free for the next one.
    db.execute("UPDATE game_seats SET user_id = NULL WHERE seat > 0")


def _wait_of(person: RegisteredUser) -> int:
    """Try to join the queue. Return the seconds to wait, 0 if they are in it."""
    response = person.client.post("/queue")
    if response.status_code == 200:
        assert person.client.delete("/queue").status_code == 204
        return 0
    detail = assert_error(response, 429, "ranked_wait")["detail"]
    assert response.headers["retry-after"] == str(detail["wait_seconds"])
    return detail["wait_seconds"]


def _pass(db: Database, seconds: float) -> None:
    db.execute(
        "UPDATE game_seats SET abandoned_at = abandoned_at - %s * interval '1 second'",
        (seconds,),
    )


def test_the_wait_grows_and_ends(people: list[RegisteredUser], db: Database) -> None:
    person = people[0]
    for _ in range(3):
        _leave_a_game(db, people, "private")  # Not ranked: free.
    _leave_a_game(db, people)
    assert _wait_of(person) == 0  # One bad evening.

    for wait in (5 * MINUTE, 30 * MINUTE, 2 * HOUR, 8 * HOUR, 24 * HOUR, 24 * HOUR):
        _leave_a_game(db, people)
        assert wait - 20 < _wait_of(person) <= wait
        _pass(db, wait - 30)
        assert 0 < _wait_of(person) <= 30
        _pass(db, 30)
        assert _wait_of(person) == 0

    # After a week without another one, everything is forgotten.
    _pass(db, 7 * 24 * HOUR)
    _leave_a_game(db, people)
    assert _wait_of(person) == 0
    assert _wait_of(people[1]) == 0


def test_a_refusal_changes_nothing(people: list[RegisteredUser], db: Database) -> None:
    """They stay in the room where they were, and private games go on as always."""
    for _ in range(2):
        _leave_a_game(db, people)
    room = create_room(people[0].client)

    assert _wait_of(people[0]) > 0

    assert people[0].client.get(f"/rooms/{room['room_id']}").status_code == 200


def test_a_connection_that_comes_back_does_not_count(
    people: list[RegisteredUser], db: Database, open_socket: Callable[..., Any]
) -> None:
    """Bots took over from everybody. Only the first one takes the seat again."""
    for _ in range(2):
        game_id = start_game(
            db, [p.id for p in people], state=almost_won(), kind="ranked"
        )
        db.execute(
            "UPDATE game_seats SET bot_reason = 'disconnected' WHERE game_id = %s",
            (game_id,),
        )
        socket = open_socket(people[0])
        socket.send(watch_game(game_id))
        socket.receive("seat_snapshot")
        socket.send({"type": "resume_play", "game_id": game_id})
        socket.receive("game_status")
        socket.send(
            {
                "type": "move",
                "game_id": game_id,
                "expected_seq": 0,
                "client_move_id": str(uuid.uuid4()),
                "move": {"type": "end_turn"},
            }
        )
        socket.receive("game_over")
        socket.close()

    assert _wait_of(people[0]) == 0
    assert 4 * MINUTE < _wait_of(people[1]) <= 5 * MINUTE
