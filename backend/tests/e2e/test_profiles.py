"""Display names and avatars: the rules, the defaults and the public profile."""

from __future__ import annotations

import re
import unicodedata
import uuid
from typing import TYPE_CHECKING

import pytest

from tests.e2e.helpers import (
    DEFAULT_PASSWORD,
    NUL,
    assert_error,
    create_guest,
    deactivate_user,
    unique_email,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    import httpx

    from tests.e2e.helpers import RegisteredUser
    from tests.e2e.stack import Database

AVATARS = [
    "lion",
    "eagle",
    "tower",
    "wolf",
    "stag",
    "boar",
    "bear",
    "griffin",
    "dragon",
    "horse",
    "ship",
    "oak",
    "fox",
    "owl",
    "hare",
    "cat",
    "badger",
    "frog",
    "goose",
    "ram",
]


@pytest.mark.parametrize(
    ("sent", "stored"),
    [
        ("Ana", "Ana"),
        ("Íñigo Núñez-Güell_7", "Íñigo Núñez-Güell_7"),
        ("  Ana   María  ", "Ana María"),
        ("a" * 20, "a" * 20),
        (" " * 30 + "Ana", "Ana"),
        # Some keyboards send "ñ" as "n" plus a combining tilde.
        (unicodedata.normalize("NFD", "Ñandú"), "Ñandú"),
    ],
)
def test_valid_names_are_stored_trimmed_and_composed(
    auth_client: httpx.Client, sent: str, stored: str
) -> None:
    response = auth_client.patch("/users/me", json={"display_name": sent})

    assert response.status_code == 200
    assert auth_client.get("/users/me").json()["display_name"] == stored


@pytest.mark.parametrize("name", ["", "Al", "  A l  "[:4], "a" * 21, "     "])
def test_names_of_the_wrong_length_are_rejected(
    auth_client: httpx.Client, name: str
) -> None:
    response = auth_client.patch("/users/me", json={"display_name": name})

    issue = assert_error(response, 422, "validation_error")["detail"][0]
    assert (issue["loc"], issue["type"]) == (
        ["body", "display_name"],
        "display_name_length",
    )
    assert issue["ctx"] == {"min_length": 3, "max_length": 20}
    assert auth_client.get("/users/me").json()["display_name"] == "E2E User"


@pytest.mark.parametrize(
    "name",
    [
        f"Ana{NUL}",
        "Ana\nLuz",
        "Ana\tLuz",
        "Ana\n",
        "Ana\u200bLuz",  # zero-width space
        "Ana\u00a0Luz",  # no-break space
        "Ana\u3164",  # Hangul filler: invisible, but Unicode calls it a letter
        "\u202eanA",  # right-to-left override
        "Ana\u2066Luz",  # left-to-right isolate
        "\u0410na",  # Cyrillic A
        "Ana\u0301\u0301",  # stacked accents
        "\uff21na",  # full-width A
        "Ana\u0663\u0663",  # Arabic digits
        "Ana 🦁",
        "Ana<b>",
        "ana@example.com",
        "François",
    ],
)
def test_names_with_other_characters_are_rejected(
    auth_client: httpx.Client, name: str
) -> None:
    response = auth_client.patch("/users/me", json={"display_name": name})

    issue = assert_error(response, 422, "validation_error")["detail"][0]
    assert (issue["loc"], issue["type"]) == (
        ["body", "display_name"],
        "display_name_characters",
    )
    assert auth_client.get("/users/me").json()["display_name"] == "E2E User"


@pytest.mark.parametrize("path", ["/auth/register", "/auth/guest"])
def test_new_users_follow_the_same_rules(
    api: httpx.Client, db: Database, path: str
) -> None:
    account = {"email": unique_email(), "raw_password": DEFAULT_PASSWORD}

    for profile, field in (
        ({"display_name": "Al"}, "display_name"),
        ({"display_name": "Ana\u200b"}, "display_name"),
        ({"avatar": "unicorn"}, "avatar"),
    ):
        response = api.post(path, json={**account, **profile})

        body = assert_error(response, 422, "validation_error")
        assert [issue["loc"] for issue in body["detail"]] == [["body", field]]
    assert db.fetch_one('SELECT count(*) FROM "user"') == (0,)


@pytest.mark.parametrize("avatar", AVATARS)
def test_every_avatar_can_be_chosen(auth_client: httpx.Client, avatar: str) -> None:
    response = auth_client.patch("/users/me", json={"avatar": avatar})

    assert response.status_code == 200
    me = auth_client.get("/users/me").json()
    assert (me["avatar"], me["display_name"]) == (avatar, "E2E User")


def test_the_api_docs_list_exactly_these_avatars(api: httpx.Client) -> None:
    schemas = api.get("/openapi.json").json()["components"]["schemas"]

    assert schemas["Avatar"]["enum"] == AVATARS


def test_register_takes_a_name_and_an_avatar(
    api: httpx.Client, make_client: Callable[..., httpx.Client]
) -> None:
    session = api.post(
        "/auth/register",
        json={
            "email": unique_email(),
            "raw_password": DEFAULT_PASSWORD,
            "display_name": " Ada  Luz ",
            "avatar": "griffin",
        },
    )

    assert session.status_code == 201
    me = make_client(session.json()["id"]).get("/users/me").json()
    assert (me["display_name"], me["avatar"]) == ("Ada Luz", "griffin")


def test_register_without_a_profile_gets_a_name_and_an_avatar(
    api: httpx.Client, make_client: Callable[..., httpx.Client]
) -> None:
    session = api.post(
        "/auth/register",
        json={"email": unique_email("secreto"), "raw_password": DEFAULT_PASSWORD},
    ).json()

    me = make_client(session["id"]).get("/users/me").json()
    # Not the email: other players see this name.
    assert re.fullmatch(r"Jugador \d{4}", me["display_name"])
    assert me["avatar"] in AVATARS


def test_two_users_can_have_the_same_name(
    register_user: Callable[..., RegisteredUser],
) -> None:
    first = register_user(display_name="Ana")
    second = register_user(display_name="Ana")

    profiles = [
        first.client.get(f"/users/{user.id}").json() for user in (first, second)
    ]
    assert [profile["display_name"] for profile in profiles] == ["Ana", "Ana"]
    assert profiles[0]["id"] != profiles[1]["id"]


def test_public_profile_shows_only_public_fields(
    register_user: Callable[..., RegisteredUser],
    api: httpx.Client,
    make_client: Callable[..., httpx.Client],
) -> None:
    ada = register_user(display_name="Ada")
    ada.client.patch("/users/me", json={"avatar": "oak"})
    guest = make_client(create_guest(api, display_name="Visita", avatar="ship")["id"])
    guest_id = guest.get("/users/me").json()["id"]

    # A guest may look at an account, and the other way round.
    account_profile = guest.get(f"/users/{ada.id}")
    guest_profile = ada.client.get(f"/users/{guest_id}")

    assert account_profile.status_code == 200
    assert account_profile.json() == {
        "id": ada.id,
        "display_name": "Ada",
        "avatar": "oak",
        "is_guest": False,
    }
    assert guest_profile.json() == {
        "id": guest_id,
        "display_name": "Visita",
        "avatar": "ship",
        "is_guest": True,
    }


def test_public_profile_of_a_deactivated_user_stays_visible(
    register_user: Callable[..., RegisteredUser], db: Database
) -> None:
    # Old games still show who played.
    user = register_user(display_name="Antes")
    deactivate_user(db, user.id)

    response = register_user().client.get(f"/users/{user.id}")

    assert response.status_code == 200
    assert response.json()["display_name"] == "Antes"


def test_unknown_public_profile_is_404(auth_client: httpx.Client) -> None:
    missing = uuid.uuid4()

    response = auth_client.get(f"/users/{missing}")

    assert_error(response, 404, "not_found", f"User {missing} not found")


def test_public_profile_id_must_be_a_uuid(auth_client: httpx.Client) -> None:
    body = assert_error(auth_client.get("/users/ana"), 422, "validation_error")

    assert body["detail"][0]["loc"] == ["path", "user_id"]
