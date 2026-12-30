"""The leaderboard: who is on it, in which order, and where a player stands."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest

from tests.e2e.helpers import assert_error, deactivate_user, delete_account
from tests.e2e.test_ratings import finish, ranked_game, set_rating

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.e2e.helpers import Guest, RegisteredUser
    from tests.e2e.stack import Database

NOBODY = "00000000-0000-4000-8000-000000000000"


@pytest.fixture
def people(register_user: Callable[..., RegisteredUser]) -> list[RegisteredUser]:
    names = ["Ana", "Bruno", "Carla", "Dario", "Elena"]
    return [register_user(display_name=name) for name in names]


def leaderboard(person: RegisteredUser | Guest, **params: Any) -> dict[str, Any]:
    response = person.client.get("/ratings", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def lines(page: dict[str, Any]) -> list[tuple[int, str, int, int]]:
    return [
        (
            line["place"],
            line["player"]["display_name"],
            line["rating"],
            line["games_played"],
        )
        for line in page["items"]
    ]


def test_order_ties_and_too_few_games(
    people: list[RegisteredUser], db: Database, new_guest: Callable[..., Guest]
) -> None:
    ana, bruno, carla, dario, elena = people
    for person, rating, games in [
        (ana, 1100, 5),
        (bruno, 1250, 80),
        (carla, 1100, 6),
        (dario, 900, 40),
        (elena, 1400, 4),  # The best, but too soon to tell.
    ]:
        set_rating(db, person, rating, games)
    tied = sorted([ana, carla], key=lambda person: person.id)
    expected = [
        (1, "Bruno", 1250, 80),
        *((2, person.display_name, 1100, 5 if person is ana else 6) for person in tied),
        (4, "Dario", 900, 40),
    ]

    page = leaderboard(ana)
    assert lines(page) == expected
    assert page["total"] == 4
    guest = new_guest()
    pages = [leaderboard(guest, size=1, page=number) for number in range(1, 6)]
    assert [line for one in pages for line in lines(one)] == expected
    assert [(one["total"], one["pages"]) for one in pages] == [(4, 4)] * 5

    # Anybody's own place, whatever the page, is the same line.
    for person, line in ((dario, page["items"][3]), (tied[1], page["items"][2])):
        place = guest.client.get(f"/ratings/{person.id}/place").json()
        assert place == {
            "entry": line,
            "games_played": line["games_played"],
            "games_needed": 0,
        }
    for person, played in ((elena, 4), (guest, 0)):
        assert person.client.get(f"/ratings/{person.id}/place").json() == {
            "entry": None,
            "games_played": played,
            "games_needed": 5 - played,
        }


def test_accounts_that_are_gone_leave_no_gap(
    people: list[RegisteredUser], db: Database
) -> None:
    for position, person in enumerate(people):
        set_rating(db, person, 1500 - position, 10)
    assert delete_account(people[0]).status_code == 204
    deactivate_user(db, people[2].id)

    page = leaderboard(people[1])

    assert lines(page) == [
        (1, "Bruno", 1499, 10),
        (2, "Dario", 1497, 10),
        (3, "Elena", 1496, 10),
    ]
    gone = people[1].client.get(f"/ratings/{people[0].id}/place")
    assert_error(gone, 404, "not_found")


def test_wins_are_the_ranked_games_a_person_won_themselves(
    people: list[RegisteredUser], db: Database, open_socket: Callable[..., Any]
) -> None:
    """Seat 1 wins each of these games. The fifth game puts everybody on the list."""
    trio = people[:3]
    for person in trio:
        set_rating(db, person, 1000, 2)
    finish(open_socket, trio[0], ranked_game(db, trio))
    finish(open_socket, trio[0], ranked_game(db, trio, kind="private"))
    assert leaderboard(trio[0])["items"] == []
    left = ranked_game(db, trio)
    assert trio[1].client.post(f"/games/{left}/leave").is_success
    finish(open_socket, trio[0], left)
    finish(open_socket, trio[0], ranked_game(db, trio))

    wins = {
        line["player"]["display_name"]: (line["games_played"], line["wins"])
        for line in leaderboard(trio[0])["items"]
    }

    assert wins == {"Ana": (5, 0), "Bruno": (5, 2), "Carla": (5, 0)}


def test_who_can_ask(api: Any, people: list[RegisteredUser]) -> None:
    client = people[0].client
    assert_error(api.get("/ratings"), 401, "http_error")
    assert_error(api.get(f"/ratings/{people[0].id}/place"), 401, "http_error")
    assert_error(client.get(f"/ratings/{NOBODY}/place"), 404, "not_found")
    assert_error(client.get("/ratings?size=101"), 422, "validation_error")
