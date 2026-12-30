"""The match history of a person, and who may see which game."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest

from tests.e2e.helpers import NUL, assert_error, create_game, delete_account
from tests.e2e.test_ratings import finish, ranked_game

if TYPE_CHECKING:
    from collections.abc import Callable

    import httpx

    from tests.e2e.helpers import Guest, RegisteredUser
    from tests.e2e.stack import Database

NOBODY = "00000000-0000-4000-8000-000000000000"


def history(reader: Any, person: Any, **params: Any) -> dict[str, Any]:
    response = reader.client.get(f"/users/{person.id}/games", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def test_a_ranked_game_with_its_result_and_rating(
    register_user: Callable[..., RegisteredUser],
    new_guest: Callable[..., Guest],
    db: Database,
    open_socket: Callable[..., Any],
) -> None:
    people = [register_user(display_name=name) for name in ("Ana", "Bruno", "Carla")]
    game_id = ranked_game(db, people)
    assert people[2].client.post(f"/games/{game_id}/leave").is_success
    assert history(people[0], people[0])["items"] == []  # It still runs.
    finish(open_socket, people[0], game_id)

    stranger = new_guest()
    (match,) = history(stranger, people[1])["items"]

    assert match["seat"] == 1
    assert match["rating_change"] == {"before": 1000, "after": 1020}
    game = match["game"]
    own = people[1].client.get(f"/games/{game_id}").json()
    assert game == {key: own[key] for key in game}
    assert (game["id"], game["kind"], game["winner_seat"]) == (game_id, "ranked", 1)
    assert game["started_at"] < game["finished_at"]
    table = [
        (seat["player"]["display_name"], seat["place"], seat["outcome"])
        for seat in game["seats"]
    ]
    assert table == [
        ("Ana", 3, "finished"),
        ("Bruno", 1, "finished"),
        ("Carla", 2, "abandoned"),
    ]
    assert game["seats"][1]["points"] >= 10
    # The same game, from the seat of who left.
    (left,) = history(stranger, people[2])["items"]
    assert (left["seat"], left["game"]) == (2, game)
    assert left["rating_change"]["after"] < 1000

    # An account that is deleted has no history, and is a seat with no name in others'.
    assert delete_account(people[2]).status_code == 204
    gone = stranger.client.get(f"/users/{people[2].id}/games")
    assert_error(gone, 404, "not_found")
    (match,) = history(stranger, people[1])["items"]
    assert match["game"]["seats"][2]["player"] is None


@pytest.fixture
def played(new_guest: Callable[..., Guest], db: Database) -> tuple[Any, ...]:
    """One, two and a stranger; and the games of one, with their names by id."""
    one, two, stranger = new_guest(), new_guest(), new_guest()
    names = {}
    for name, day, players, values in [
        ("alone", 1, [one.id, None], {}),
        ("together", 2, [two.id, one.id], {}),
        ("ranked", 3, [None, one.id], {"kind": "ranked"}),
        ("stopped", 4, [one.id, two.id], {"status": "aborted"}),
        ("running", 5, [one.id, two.id], {"status": "running", "kind": "ranked"}),
        ("room", 6, [one.id], {"status": "lobby"}),
    ]:
        columns: dict[str, Any] = {"status": "finished", **values}
        if columns["status"] in ("finished", "aborted"):
            columns["finished_at"] = f"2026-01-0{day} 00:00+00"
            columns["started_at"] = f"2025-01-0{9 - day} 00:00+00"
        names[create_game(db, *players, **columns)] = name
    create_game(db, two.id, status="finished", kind="ranked")
    return one, two, stranger, names


def test_a_private_game_is_for_those_who_played_it(played: tuple[Any, ...]) -> None:
    one, two, stranger, names = played

    def seen(reader: Any, **params: Any) -> tuple[list[str], int]:
        page = history(reader, one, **params)
        return [names[item["game"]["id"]] for item in page["items"]], page["total"]

    assert seen(one) == (["ranked", "together", "alone"], 3)
    assert seen(two) == (["ranked", "together"], 2)
    # Not even the number of the others.
    assert seen(stranger) == (["ranked"], 1)
    assert seen(stranger, kind="private") == ([], 0)

    assert seen(one, kind="private") == (["together", "alone"], 2)
    assert seen(one, order_by="finished_at") == (["alone", "together", "ranked"], 3)
    assert seen(one, order_by="-started_at") == (["alone", "together", "ranked"], 3)
    assert seen(one, size=2, page=2) == (["alone"], 3)
    assert seen(one, size=2, page=3) == ([], 3)
    private = history(one, one, kind="private")["items"]
    assert [item["rating_change"] for item in private] == [None, None]


def test_games_that_ended_together_are_on_one_page_each(
    new_guest: Callable[..., Guest], db: Database
) -> None:
    guest = new_guest()
    ended = {"status": "finished", "finished_at": "2026-01-01 00:00+00"}
    ids = {create_game(db, guest.id, **ended) for _ in range(4)}

    listed = [
        item["game"]["id"]
        for page in (1, 2)
        for item in history(guest, guest, size=2, page=page)["items"]
    ]

    assert (len(listed), set(listed)) == (4, ids)


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({"order_by": "state"}, "order_by"),
        ({"order_by": "created_at"}, "order_by"),
        ({"kind": NUL}, "kind"),
        ({"size": 101}, "size"),
    ],
)
def test_invalid_values_are_rejected(
    new_guest: Callable[..., Guest], params: dict[str, Any], field: str
) -> None:
    guest = new_guest()
    response = guest.client.get(f"/users/{guest.id}/games", params=params)
    body = assert_error(response, 422, "validation_error")
    assert body["detail"][0]["loc"][-1] == field


def test_who_can_ask(api: httpx.Client, new_guest: Callable[..., Guest]) -> None:
    path = f"/users/{NOBODY}/games"
    assert_error(api.get(path), 401, "http_error")
    assert_error(new_guest().client.get(path), 404, "not_found")
    operation = api.get("/openapi.json").json()["paths"]["/users/{user_id}/games"]
    assert {p["name"] for p in operation["get"]["parameters"]} == {
        "user_id",
        "page",
        "size",
        "order_by",
        "kind",
    }
