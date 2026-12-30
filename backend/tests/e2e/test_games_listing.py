"""GET /games: a user's active games and match history, with filters, order and pages."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest

from tests.e2e.helpers import NUL, assert_error, create_game

if TYPE_CHECKING:
    from collections.abc import Callable

    import httpx

    from tests.e2e.helpers import RegisteredUser
    from tests.e2e.stack import Database


@pytest.fixture
def games(
    register_user: Callable[..., RegisteredUser], db: Database
) -> tuple[httpx.Client, dict[str, str]]:
    """A user with five games, and the name of each by id. Others play too."""
    user, other = register_user(), register_user()
    names = {}
    # The order of the end is not the order of creation.
    for name, day, values in [
        ("long", 1, {"status": "finished", "finished_at": "2026-01-09 00:00+00"}),
        ("short", 2, {"status": "finished", "finished_at": "2026-01-03 00:00+00"}),
        ("stopped", 3, {"status": "aborted", "finished_at": "2026-01-04 00:00+00"}),
        ("ranked", 4, {"status": "running", "kind": "ranked"}),
        ("room", 5, {"status": "lobby"}),
    ]:
        created_at = f"2026-01-0{day} 00:00+00"
        game_id = create_game(db, other.id, user.id, created_at=created_at, **values)
        names[game_id] = name
    create_game(db, other.id, status="finished")
    create_game(db, other.id, None)
    return user.client, names


def _names(games: tuple[httpx.Client, dict[str, str]], **params: Any) -> list[str]:
    client, names = games
    response = client.get("/games", params=params)
    assert response.status_code == 200, response.text
    return [names[game["id"]] for game in response.json()["items"]]


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({}, ["room", "ranked", "stopped", "short", "long"]),  # newest first
        ({"order_by": "created_at"}, ["long", "short", "stopped", "ranked", "room"]),
        ({"status__in": "lobby,running"}, ["room", "ranked"]),
        ({"status": "finished", "order_by": "-finished_at"}, ["long", "short"]),
        ({"status": "finished", "order_by": "finished_at"}, ["short", "long"]),
        ({"status": "finished", "order_by": "-started_at"}, ["short", "long"]),
        ({"kind": "ranked"}, ["ranked"]),
        ({"kind": "private", "status": "running"}, []),
        ({"size": 2, "page": 2}, ["stopped", "short"]),
        ({"status": "finished", "size": 1, "page": 2}, ["long"]),
    ],
)
def test_filters_order_and_pages(
    games: tuple[httpx.Client, dict[str, str]],
    params: dict[str, Any],
    expected: list[str],
) -> None:
    assert _names(games, **params) == expected


def test_pages_count_only_the_users_games(
    games: tuple[httpx.Client, dict[str, str]],
) -> None:
    client, _ = games

    page = client.get("/games", params={"size": 2, "page": 3}).json()
    after_the_last = client.get("/games", params={"size": 2, "page": 4}).json()

    assert (page["total"], page["pages"], page["page"], page["size"]) == (5, 3, 3, 2)
    assert len(page["items"]) == 1
    assert (after_the_last["items"], after_the_last["total"]) == ([], 5)


def test_a_listed_game_is_the_game(
    games: tuple[httpx.Client, dict[str, str]],
) -> None:
    client, _ = games

    for game in client.get("/games").json()["items"]:
        assert client.get(f"/games/{game['id']}").json() == game
        assert [seat["seat"] for seat in game["seats"]] == [0, 1]


def test_games_of_the_same_moment_are_on_one_page_each(
    register_user: Callable[..., RegisteredUser], db: Database
) -> None:
    user = register_user()
    ids = {create_game(db, user.id, created_at="2026-01-01 00:00+00") for _ in range(6)}

    pages = [
        user.client.get("/games", params={"size": 2, "page": page}).json()["items"]
        for page in (1, 2, 3)
    ]

    listed = [game["id"] for page in pages for game in page]
    assert len(listed) == 6
    assert set(listed) == ids


def test_a_user_without_games_gets_an_empty_page(auth_client: httpx.Client) -> None:
    page = auth_client.get("/games").json()

    assert (page["items"], page["total"], page["pages"]) == ([], 0, 0)


# "state", "initial_entropy" and "config" are columns, "metadata" is an attribute.
@pytest.mark.parametrize(
    "order_by",
    [
        "nope",
        "metadata",
        "state",
        "-initial_entropy",
        "config",
        "created_at,-created_at",
    ],
)
def test_order_by_rejects_other_fields(
    auth_client: httpx.Client, order_by: str
) -> None:
    response = auth_client.get("/games", params={"order_by": order_by})

    body = assert_error(response, 422, "validation_error")
    assert body["detail"][0]["loc"][-1] == "order_by"


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({"size": 101}, "size"),
        ({"size": 0}, "size"),
        ({"page": 0}, "page"),
        ({"status": "won"}, "status"),
        ({"status": NUL}, "status"),
        ({"kind": "friendly"}, "kind"),
    ],
)
def test_invalid_values_are_rejected(
    auth_client: httpx.Client, params: dict[str, Any], field: str
) -> None:
    body = assert_error(
        auth_client.get("/games", params=params), 422, "validation_error"
    )
    assert body["detail"][0]["loc"][-1] == field


def test_the_filters_are_query_parameters(api: httpx.Client) -> None:
    # A plain Depends() would move the list fields to a request body.
    operation = api.get("/openapi.json").json()["paths"]["/games"]["get"]

    assert "requestBody" not in operation
    assert {parameter["name"] for parameter in operation["parameters"]} == {
        "page",
        "size",
        "order_by",
        "status",
        "status__in",
        "kind",
        "left",
    }
