"""Rooms: create, join, choose seat and colour, what the host decides, and who sees it."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

import psycopg
import pytest

from tests.e2e.helpers import (
    NUL,
    ROOM_SETTINGS,
    assert_error,
    create_guest,
    create_room,
    join_room,
    new_player,
    seated,
    start_room,
)
from tests.e2e.stack import LiveServer, server_environment

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    import httpx

    from tests.e2e.helpers import (
        Player,
    )
    from tests.e2e.stack import Database, ServerLogView

    NewPlayer = Callable[..., Player]


@pytest.fixture
def player(api: httpx.Client, make_client: Callable[..., httpx.Client]) -> NewPlayer:
    return lambda name="Visita": new_player(api, make_client, name)


@pytest.fixture
def ana(player: NewPlayer) -> Player:
    """The host in most tests."""
    return player("Ana")


@pytest.fixture
def beto(player: NewPlayer) -> Player:
    return player("Beto")


def _colours(room: dict[str, Any]) -> list[str | None]:
    return [seat["colour"] for seat in room["seats"]]


def _put(who: Player, room: dict[str, Any], what: str, **body: Any) -> httpx.Response:
    return who.client.put(f"/rooms/{room['room_id']}/{what}", json=body)


def _changed(response: httpx.Response) -> dict[str, Any]:
    assert response.status_code == 200, response.text
    return response.json()


def _me(who: Player) -> dict[str, Any]:
    return _changed(who.client.get("/users/me"))


def _get(who: Player, room: dict[str, Any]) -> dict[str, Any]:
    return _changed(who.client.get(f"/rooms/{room['room_id']}"))


def _start(who: Player, room: dict[str, Any]) -> httpx.Response:
    return who.client.post(f"/rooms/{room['room_id']}/start")


# --- Create -------------------------------------------------------------------


def test_the_host_gets_the_whole_room(ana: Player) -> None:
    room = create_room(ana.client, bots="hard")

    me = ana.client.get("/users/me").json()
    empty = {"colour": None, "occupant": {"type": "empty"}}
    assert room == {
        "room_id": room["room_id"],
        "version": 1,
        "code": room["code"],
        "host": ana.id,
        "settings": {**ROOM_SETTINGS, "bots": "hard"},
        "seats": [
            {
                "seat": 0,
                "colour": None,
                "occupant": {
                    "type": "person",
                    "player": {
                        "user_id": ana.id,
                        "display_name": "Ana",
                        "avatar": me["avatar"],
                        "is_guest": True,
                    },
                    "ready": False,
                    "connected": False,
                },
            },
            *({"seat": seat, **empty} for seat in (1, 2, 3)),
        ],
        "game_id": None,
    }
    assert _get(ana, room) == room


@pytest.mark.parametrize(
    "wrong",
    [
        {"players": 7},
        {"turn_seconds": 10},
        {"board": "random"},
        {"bots": "expert"},
    ],
)
def test_wrong_settings_are_rejected(ana: Player, wrong: dict[str, Any]) -> None:
    response = ana.client.post("/rooms", json={**ROOM_SETTINGS, **wrong})
    body = assert_error(response, 422, "validation_error")
    assert body["detail"][0]["loc"][:2] == ["body", next(iter(wrong))]


def test_rooms_need_a_session(api: httpx.Client) -> None:
    assert_error(api.post("/rooms", json=ROOM_SETTINGS), 401, "http_error")
    assert_error(api.post("/rooms/join", json={"code": "X"}), 401, "http_error")


# --- Join ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "typed",
    [
        str,
        str.lower,
        lambda code: f"{code[:4]}-{code[4:]}",
        lambda code: f"  {code[:4].lower()} {code[4:]} ",
        lambda code: f"{code[:4]}\u2013{code[4:]}",
        lambda code: f"{code[:4]}.{code[4:]}.",
        lambda code: f"{code[:4]}\u00a0{code[4:]}\n",
        lambda code: f"\u00ab{code}\u200b\u00bb",
    ],
    ids=[
        "as is",
        "lower case",
        "hyphen",
        "spaces",
        "en dash",
        "dots",
        "no-break space and line break",
        "quotes and a character nobody sees",
    ],
)
def test_join_with_the_code_as_people_type_it(
    ana: Player, beto: Player, typed: Callable[[str], str]
) -> None:
    room = create_room(ana.client)

    response = beto.client.post("/rooms/join", json={"code": typed(room["code"])})

    joined = _changed(response)
    assert seated(joined) == [ana.id, beto.id, None, None]
    assert joined["version"] > room["version"]
    assert _get(ana, room) == joined


def test_joining_again_changes_nothing(ana: Player, beto: Player) -> None:
    room = create_room(ana.client)
    joined = join_room(beto.client, room)
    assert join_room(beto.client, room) == joined


@pytest.mark.parametrize("code", ["CDFGHJKM", "", "ñ", "0OIL"])
def test_a_code_that_never_existed(ana: Player, code: str) -> None:
    response = ana.client.post("/rooms/join", json={"code": code})
    assert_error(response, 404, "room_not_found")


@pytest.mark.parametrize("code", [NUL, "C" * 41, None])
def test_a_code_that_cannot_be_one(ana: Player, code: str | None) -> None:
    response = ana.client.post("/rooms/join", json={"code": code})
    assert_error(response, 422, "validation_error")


def test_a_full_room(ana: Player, player: NewPlayer) -> None:
    room = create_room(ana.client, players=3)
    for _ in range(2):
        join_room(player().client, room)

    response = player().client.post("/rooms/join", json={"code": room["code"]})

    assert_error(response, 409, "room_full")


def test_a_closed_room(ana: Player, beto: Player) -> None:
    room = create_room(ana.client)
    assert ana.client.delete(f"/rooms/{room['room_id']}").status_code == 204

    response = beto.client.post("/rooms/join", json={"code": room["code"].lower()})

    assert_error(response, 410, "room_closed")


def test_a_started_room(ana: Player, beto: Player, player: NewPlayer) -> None:
    room = start_room(ana.client, beto.client)

    response = player().client.post("/rooms/join", json={"code": room["code"]})
    assert_error(response, 409, "room_started")

    # Its members still get it, by id and by link, with the game to watch.
    for mine in (_get(beto, room), join_room(beto.client, room)):
        assert mine["game_id"] == room["room_id"]
    # It cannot change any more.
    path = f"/rooms/{room['room_id']}"
    for response in (
        _put(ana, room, "ready", ready=True),
        _put(ana, room, "settings", **ROOM_SETTINGS),
        ana.client.post(f"{path}/leave"),
        ana.client.post(f"{path}/start"),
        ana.client.delete(path),
    ):
        assert_error(response, 409, "room_started")


def test_nobody_waits_for_a_running_game_to_be_refused(
    ana: Player, beto: Player, db: Database
) -> None:
    """Else a crowd of strangers could hold up those who play."""
    started = start_room(ana.client)
    code = {"code": started["code"]}
    path = f"/rooms/{started['room_id']}"
    ready = {"ready": True}
    with psycopg.connect(db.url) as blocker:
        blocker.execute("SELECT 1 FROM games FOR UPDATE")
        stranger = beto.client.put(f"{path}/ready", json=ready)
        assert_error(stranger, 404, "not_found")
        assert_error(beto.client.post("/rooms/join", json=code), 409, "room_started")
        assert_error(ana.client.put(f"{path}/ready", json=ready), 409, "room_started")


def test_one_game_at_a_time(ana: Player, beto: Player) -> None:
    started = start_room(ana.client)
    room = create_room(beto.client)
    code = {"code": room["code"]}

    assert_error(ana.client.post("/rooms/join", json=code), 409, "already_playing")
    create = ana.client.post("/rooms", json=ROOM_SETTINGS)
    assert_error(create, 409, "already_playing")
    assert seated(_get(ana, started))[0] == ana.id

    # Leaving for good sets them free.
    left = ana.client.post(f"/games/{started['game_id']}/leave")
    assert left.status_code == 200, left.text
    # From now on they are a stranger to the game (WS-WATCH-2).
    assert_error(ana.client.get(f"/games/{started['game_id']}"), 404, "not_found")
    for asked in ("true", "false"):
        listed = ana.client.get("/games", params={"left": asked}).json()
        assert (listed["items"], listed["total"]) == ([], 0)
    assert seated(join_room(ana.client, room))[1] == ana.id


def test_a_guest_gets_an_avatar_that_is_free_in_the_room(
    ana: Player, beto: Player
) -> None:
    for who in (ana, beto):
        who.client.patch("/users/me", json={"avatar": "frog"}).raise_for_status()

    room = join_room(beto.client, create_room(ana.client))

    avatars = [
        seat["occupant"]["player"]["avatar"]
        for seat in room["seats"]
        if seat["occupant"]["type"] == "person"
    ]
    assert avatars[0] == "frog"
    assert avatars[1] != "frog"
    assert beto.client.get("/users/me").json()["avatar"] == avatars[1]


# --- One room at a time ---------------------------------------------------------


def test_joining_another_room_leaves_the_first(
    ana: Player, beto: Player, player: NewPlayer
) -> None:
    carla = player("Carla")
    first, second = create_room(ana.client), create_room(beto.client)
    join_room(carla.client, first)

    joined = join_room(carla.client, second)

    assert seated(joined) == [beto.id, carla.id, None, None]
    left = _get(ana, first)
    assert seated(left) == [ana.id, None, None, None]
    assert left["version"] > 2
    assert_error(carla.client.get(f"/rooms/{first['room_id']}"), 404, "not_found")


def test_creating_a_room_leaves_the_first(ana: Player, beto: Player) -> None:
    first = create_room(ana.client)
    join_room(beto.client, first)

    second = create_room(ana.client)

    assert _get(beto, first)["host"] == beto.id
    assert seated(second)[0] == ana.id


def test_a_failed_join_keeps_the_first_room(
    ana: Player, beto: Player, player: NewPlayer
) -> None:
    mine, full = create_room(ana.client), create_room(beto.client, players=3)
    for _ in range(2):
        join_room(player().client, full)

    response = ana.client.post("/rooms/join", json={"code": full["code"]})

    assert_error(response, 409, "room_full")
    assert _get(ana, mine) == mine


# --- Who sees it ----------------------------------------------------------------


def test_a_room_of_others_is_not_found(ana: Player, beto: Player) -> None:
    room = create_room(ana.client)

    for room_id in (room["room_id"], str(uuid.uuid4())):
        path = f"/rooms/{room_id}"
        for method, what, body in (
            ("GET", "", None),
            ("DELETE", "", None),
            ("PUT", "/settings", ROOM_SETTINGS),
            ("POST", "/leave", None),
            ("PUT", "/seat", {"seat": 1}),
            ("PUT", "/colour", {"colour": "red"}),
            ("PUT", "/ready", {"ready": True}),
            ("PUT", "/seats/1/bot", {}),
            ("DELETE", "/seats/1/bot", None),
            ("DELETE", f"/players/{ana.id}", None),
            ("PUT", "/host", {"user_id": beto.id}),
            ("POST", "/start", None),
        ):
            response = beto.client.request(method, path + what, json=body)
            assert_error(response, 404, "not_found", f"Room {room_id} not found")
    assert _get(ana, room) == room


def test_the_code_is_never_logged(
    ana: Player, beto: Player, server_log: ServerLogView
) -> None:
    room = create_room(ana.client)
    join_room(beto.client, room)
    beto.client.post("/rooms/join", json={"code": "WRNGCDXY"})

    assert room["code"] not in server_log.text()
    assert "WRNGCDXY" not in server_log.text()


def test_equal_names_can_be_told_apart(ana: Player, player: NewPlayer) -> None:
    other = player("Ana")
    room = create_room(ana.client)
    join_room(other.client, room)
    _put(ana, room, "colour", colour="red")
    room = _changed(_put(other, room, "colour", colour="blue"))

    people = [seat["occupant"]["player"] for seat in room["seats"][:2]]
    assert [person["display_name"] for person in people] == ["Ana", "Ana"]
    assert [person["user_id"] for person in people] == [ana.id, other.id]
    assert all(person["avatar"] for person in people)
    assert _colours(room)[:2] == ["red", "blue"]


# --- Seat, colour, ready ----------------------------------------------------------


def test_move_to_a_free_seat(ana: Player, beto: Player) -> None:
    room = create_room(ana.client)
    joined = join_room(beto.client, room)
    _put(beto, room, "colour", colour="red")
    _put(beto, room, "ready", ready=True)

    moved = _changed(_put(beto, room, "seat", seat=3))

    assert seated(moved) == [ana.id, None, None, beto.id]
    assert _colours(moved) == [None, None, None, "red"]
    assert moved["seats"][3]["occupant"]["ready"] is True
    assert moved["version"] > joined["version"]


def test_a_seat_that_is_not_free(ana: Player, beto: Player) -> None:
    room = create_room(ana.client, players=3, bots="easy")
    join_room(beto.client, room)
    _changed(_put(ana, room, "seats/2/bot"))

    # Of a person, of a bot, and one that 3 players do not have.
    for seat in (0, 2, 3):
        response = _put(beto, room, "seat", seat=seat)
        assert_error(response, 409, "seat_not_available")
    assert_error(_put(beto, room, "seat", seat=6), 422, "validation_error")
    assert seated(_changed(_put(beto, room, "seat", seat=1)))[1] == beto.id


def test_choose_and_change_colour(ana: Player, beto: Player) -> None:
    room = create_room(ana.client)
    join_room(beto.client, room)
    assert _colours(_changed(_put(ana, room, "colour", colour="white")))[0] == "white"

    response = _put(beto, room, "colour", colour="white")
    assert_error(response, 409, "colour_taken")

    _changed(_put(ana, room, "colour", colour="blue"))
    changed = _changed(_put(beto, room, "colour", colour="white"))
    assert _colours(changed)[:2] == ["blue", "white"]
    # Only a game of 5 or 6 has green (R-BIG-7), and no game has pink.
    response = _put(beto, room, "colour", colour="green")
    assert_error(response, 409, "colour_not_allowed")
    assert_error(_put(beto, room, "colour", colour="pink"), 422, "validation_error")


def test_white_on_the_fixed_board_with_3_players(ana: Player, beto: Player) -> None:
    room = create_room(ana.client, board="variable", players=3)
    join_room(beto.client, room)
    _changed(_put(ana, room, "colour", colour="red"))
    _changed(_put(beto, room, "colour", colour="white"))

    fixed = {**ROOM_SETTINGS, "board": "fixed", "players": 3}
    changed = _changed(_put(ana, room, "settings", **fixed))

    assert _colours(changed) == ["red", None, None]
    response = _put(beto, room, "colour", colour="white")
    assert_error(response, 409, "colour_not_allowed")
    _changed(_put(ana, room, "settings", **{**fixed, "players": 4}))
    assert _colours(_changed(_put(beto, room, "colour", colour="white")))[1] == "white"


def test_a_room_for_six(ana: Player, beto: Player) -> None:
    room = create_room(ana.client, players=6, bots="easy")
    assert len(room["seats"]) == 6
    join_room(beto.client, room)
    assert seated(_changed(_put(beto, room, "seat", seat=5)))[5] == beto.id
    changed = _changed(_put(beto, room, "colour", colour="green"))
    assert _colours(changed)[5] == "green"

    # Four players have neither that seat nor that colour.
    smaller = {**ROOM_SETTINGS, "players": 4, "bots": "easy"}
    changed = _changed(_put(ana, room, "settings", **smaller))
    assert seated(changed) == [ana.id, beto.id, None, None]
    assert _colours(changed) == [None] * 4


@pytest.mark.parametrize("players", [5, 6])
def test_the_fixed_board_is_not_for_five_or_six(ana: Player, players: int) -> None:
    settings = {**ROOM_SETTINGS, "board": "fixed", "players": players}
    assert_error(ana.client.post("/rooms", json=settings), 422, "validation_error")
    room = create_room(ana.client)
    response = _put(ana, room, "settings", **settings)
    assert_error(response, 422, "validation_error")
    assert _get(ana, room) == room


@pytest.mark.parametrize("players", [5, 6])
def test_start_a_game_of_five_or_six(ana: Player, players: int) -> None:
    room = create_room(ana.client, players=players, bots="easy")
    for seat in range(1, players):
        _changed(_put(ana, room, f"seats/{seat}/bot"))
    response = ana.client.post(f"/rooms/{room['room_id']}/start")
    assert response.status_code == 200, response.text
    game = ana.client.get(f"/games/{room['room_id']}").json()
    assert game["players"] == players
    colours = [seat["colour"] for seat in game["seats"]]
    assert len(set(colours)) == players
    assert None not in colours


def test_ready_and_not_ready(ana: Player, beto: Player) -> None:
    room = create_room(ana.client)
    join_room(beto.client, room)

    for ready in (True, False):
        changed = _changed(_put(beto, room, "ready", ready=ready))
        assert changed["seats"][1]["occupant"]["ready"] is ready


# --- Settings ---------------------------------------------------------------------


def test_new_settings_ask_everybody_again(ana: Player, beto: Player) -> None:
    room = create_room(ana.client)
    join_room(beto.client, room)
    _put(beto, room, "ready", ready=True)

    same = _changed(_put(ana, room, "settings", **ROOM_SETTINGS))
    assert same["seats"][1]["occupant"]["ready"] is True

    new = {
        "board": "fixed",
        "expansion": None,
        "players": 4,
        "turn_seconds": None,
        "bots": "easy",
    }
    changed = _changed(_put(ana, room, "settings", **new))
    assert changed["settings"] == new
    assert changed["seats"][1]["occupant"]["ready"] is False


def test_fewer_seats_move_the_last_person_down(ana: Player, beto: Player) -> None:
    room = create_room(ana.client)
    join_room(beto.client, room)
    _put(beto, room, "seat", seat=3)

    changed = _changed(_put(ana, room, "settings", **{**ROOM_SETTINGS, "players": 3}))

    assert seated(changed) == [ana.id, beto.id, None]


def test_fewer_seats_take_out_a_bot(
    ana: Player, beto: Player, player: NewPlayer
) -> None:
    carla = player("Carla")
    settings = {**ROOM_SETTINGS, "bots": "easy"}
    room = create_room(ana.client, **settings)
    join_room(beto.client, room)
    join_room(carla.client, room)
    _put(carla, room, "seat", seat=3)
    _changed(_put(ana, room, "seats/2/bot"))

    changed = _changed(_put(ana, room, "settings", **{**settings, "players": 3}))

    assert seated(changed) == [ana.id, beto.id, carla.id]


def test_fewer_seats_than_people(ana: Player, player: NewPlayer) -> None:
    room = create_room(ana.client)
    for _ in range(3):
        room = join_room(player().client, room)

    response = _put(ana, room, "settings", **{**ROOM_SETTINGS, "players": 3})

    assert_error(response, 409, "too_many_players")
    assert _get(ana, room) == room


# --- Bots ---------------------------------------------------------------------------


def test_add_change_and_remove_a_bot(ana: Player) -> None:
    room = create_room(ana.client, bots="medium")

    assert seated(_changed(_put(ana, room, "seats/2/bot")))[2] == "bot medium"
    changed = _changed(_put(ana, room, "seats/2/bot", level="hard"))
    assert seated(changed) == [ana.id, None, "bot hard", None]

    path = f"/rooms/{room['room_id']}/seats"
    assert seated(_changed(ana.client.delete(f"{path}/2/bot"))) == [ana.id] + [None] * 3
    # A person is not a bot.
    assert seated(_changed(ana.client.delete(f"{path}/0/bot")))[0] == ana.id
    assert_error(_put(ana, room, "seats/0/bot"), 409, "seat_not_available")


def test_a_new_level_is_for_the_bots_at_the_table_too(ana: Player) -> None:
    room = create_room(ana.client, bots="easy")
    _put(ana, room, "seats/1/bot")
    _put(ana, room, "seats/2/bot", level="hard")

    settings = {**room["settings"], "turn_seconds": 60}
    changed = _changed(_put(ana, room, "settings", **settings))
    assert seated(changed) == [ana.id, "bot easy", "bot hard", None]

    changed = _changed(_put(ana, room, "settings", **settings | {"bots": "medium"}))
    assert seated(changed) == [ana.id, "bot medium", "bot medium", None]


def test_bots_must_be_allowed(ana: Player) -> None:
    room = create_room(ana.client, bots=None)
    response = _put(ana, room, "seats/1/bot", level="easy")
    assert_error(response, 409, "bots_not_allowed")

    _changed(_put(ana, room, "settings", **{**ROOM_SETTINGS, "bots": "easy"}))
    _changed(_put(ana, room, "seats/1/bot"))
    changed = _changed(_put(ana, room, "settings", **ROOM_SETTINGS))
    assert seated(changed) == [ana.id, None, None, None]


def test_a_person_takes_the_place_of_a_bot(ana: Player, beto: Player) -> None:
    room = create_room(ana.client, players=3, bots="easy")
    for seat in (1, 2):
        _changed(_put(ana, room, f"seats/{seat}/bot"))

    assert seated(join_room(beto.client, room)) == [ana.id, beto.id, "bot easy"]


# --- The host -------------------------------------------------------------------------


def test_only_the_host_decides(ana: Player, beto: Player) -> None:
    room = create_room(ana.client, bots="easy")
    room = join_room(beto.client, room)
    path = f"/rooms/{room['room_id']}"

    for response in (
        _put(beto, room, "settings", **ROOM_SETTINGS),
        _put(beto, room, "seats/2/bot"),
        beto.client.delete(f"{path}/seats/2/bot"),
        beto.client.delete(f"{path}/players/{ana.id}"),
        _put(beto, room, "host", user_id=beto.id),
        beto.client.post(f"{path}/start"),
        beto.client.delete(path),
    ):
        assert_error(response, 403, "not_room_host")
    assert _get(ana, room) == room


def test_hand_over_the_host(ana: Player, beto: Player, player: NewPlayer) -> None:
    room = create_room(ana.client)
    join_room(beto.client, room)

    response = _put(ana, room, "host", user_id=player().id)
    assert_error(response, 404, "player_not_in_room")

    assert _changed(_put(ana, room, "host", user_id=beto.id))["host"] == beto.id
    assert_error(_put(ana, room, "host", user_id=ana.id), 403, "not_room_host")


def test_remove_a_player(ana: Player, beto: Player) -> None:
    room = create_room(ana.client)
    join_room(beto.client, room)
    players = f"/rooms/{room['room_id']}/players"

    changed = _changed(ana.client.delete(f"{players}/{beto.id}"))

    assert seated(changed) == [ana.id, None, None, None]
    assert_error(beto.client.get(f"/rooms/{room['room_id']}"), 404, "not_found")
    gone = ana.client.delete(f"{players}/{beto.id}")
    assert_error(gone, 404, "player_not_in_room")
    myself = ana.client.delete(f"{players}/{ana.id}")
    assert_error(myself, 409, "cannot_remove_yourself")


def test_a_removed_person_comes_back_only_if_the_host_says_so(
    ana: Player, beto: Player, player: NewPlayer
) -> None:
    room, other = create_room(ana.client), create_room(beto.client)
    carla = player("Carla")
    join_room(carla.client, other)
    join_room(beto.client, room)
    path = f"/rooms/{room['room_id']}"
    _changed(ana.client.delete(f"{path}/players/{beto.id}"))

    for way_in in ("join", "preview"):
        answer = beto.client.post(f"/rooms/{way_in}", json={"code": room["code"]})
        assert_error(answer, 403, "removed_from_room")
    # Not somebody else, and not in another room.
    join_room(carla.client, room)
    beto.client.post("/rooms", json=ROOM_SETTINGS)

    removed = f"{path}/removed"
    assert [p["id"] for p in _changed(ana.client.get(removed))] == [beto.id]
    assert_error(carla.client.get(removed), 403, "not_room_host")
    assert_error(beto.client.get(removed), 404, "not_found")
    assert_error(carla.client.delete(f"{removed}/{beto.id}"), 403, "not_room_host")
    for _ in range(2):  # A second click changes nothing.
        assert ana.client.delete(f"{removed}/{beto.id}").status_code == 204

    assert _changed(ana.client.get(removed)) == []
    assert beto.id in seated(join_room(beto.client, room))


def test_a_started_room_forgets_whom_it_removed(
    ana: Player, beto: Player, db: Database
) -> None:
    room = create_room(ana.client, players=3, bots="easy")
    join_room(beto.client, room)
    _changed(ana.client.delete(f"/rooms/{room['room_id']}/players/{beto.id}"))
    for seat in (1, 2):
        _put(ana, room, f"seats/{seat}/bot")
    _changed(_start(ana, room))
    assert db.fetch_one("SELECT count(*) FROM room_removals") == (0,)


# --- Look before entering -----------------------------------------------------


def test_the_code_tells_names_and_avatars_and_no_more(
    ana: Player, beto: Player, player: NewPlayer
) -> None:
    room = create_room(ana.client, bots="easy")
    join_room(beto.client, room)
    _put(ana, room, "seats/3/bot")
    _put(ana, room, "host", user_id=beto.id)

    seen = player().client.post("/rooms/preview", json={"code": room["code"]})

    profiles = {
        who.id: {k: v for k, v in _me(who).items() if k in ("display_name", "avatar")}
        for who in (ana, beto)
    }
    assert _changed(seen) == {
        "host": profiles[beto.id],
        "others": [profiles[ana.id]],
        "can_watch": False,
        "started": False,
        "is_player": False,
    }
    # Looking does not take a seat.
    assert seated(_get(ana, room)) == [ana.id, beto.id, None, "bot easy"]


def test_a_look_fails_as_entering_does(
    ana: Player, beto: Player, player: NewPlayer
) -> None:
    def look(who: Player, code: str) -> httpx.Response:
        return who.client.post("/rooms/preview", json={"code": code})

    assert_error(look(ana, "CDFGHJKM"), 404, "room_not_found")
    room = create_room(ana.client)
    ana.client.delete(f"/rooms/{room['room_id']}")
    assert_error(look(beto, room["code"]), 410, "room_closed")
    room = create_room(ana.client, players=3, bots="easy")
    for seat in (1, 2):
        _put(ana, room, f"seats/{seat}/bot")
    _changed(_start(ana, room))
    assert_error(look(beto, room["code"]), 409, "room_started")
    # Whoever has a seat goes back to it.
    assert _changed(look(ana, room["code"]))["is_player"] is True


def test_closing_the_room_sends_everybody_out(ana: Player, beto: Player) -> None:
    room = create_room(ana.client)
    join_room(beto.client, room)

    response = ana.client.delete(f"/rooms/{room['room_id']}")

    assert (response.status_code, response.text) == (204, "")
    for who in (ana, beto):
        assert_error(who.client.get(f"/rooms/{room['room_id']}"), 404, "not_found")
        # It never was a game, so it is not in their history.
        assert who.client.get("/games").json()["total"] == 0


# --- Start ----------------------------------------------------------------------------


def test_start_needs_full_seats_and_ready_people(ana: Player, beto: Player) -> None:
    room = create_room(ana.client, players=3, bots="easy")
    join_room(beto.client, room)
    assert_error(_start(ana, room), 409, "seats_empty")

    _changed(_put(ana, room, "seats/2/bot"))
    assert_error(_start(ana, room), 409, "players_not_ready")

    _changed(_put(ana, room, "colour", colour="orange"))
    before = _changed(_put(beto, room, "ready", ready=True))
    # The host need not be ready.
    started = _changed(_start(ana, room))

    assert started["game_id"] == room["room_id"]
    assert started["version"] > before["version"]
    assert seated(started) == seated(before)
    # Who chose keeps the colour, and the others get a free one (O-SEAT-1).
    colours = _colours(started)
    assert colours[0] == "orange"
    assert len(set(colours) - {None}) == 3
    assert _get(beto, room) == started
    game = beto.client.get(f"/games/{room['room_id']}").json()
    assert (game["status"], game["seq"]) == ("running", 0)
    assert [seat["colour"] for seat in game["seats"]] == colours
    # Everybody rolls for the first turn (R-FIRST-1).
    assert game["awaited_seats"] == [0, 1, 2]


@pytest.mark.parametrize("board", ["fixed", "variable"])
@pytest.mark.parametrize("players", [3, 4])
def test_start_every_kind_of_game(ana: Player, board: str, players: int) -> None:
    room = create_room(ana.client, board=board, players=players, bots="easy")
    for seat in range(1, players):
        _changed(_put(ana, room, f"seats/{seat}/bot"))

    colours = _colours(_changed(_start(ana, room)))

    assert len(set(colours) - {None}) == players
    if (board, players) == ("fixed", 3):
        assert "white" not in colours


def test_a_failed_start_changes_nothing(
    ana: Player, db: Database, tmp_path: Path
) -> None:
    room = create_room(ana.client, players=3, bots="easy")
    for seat in (1, 2):
        before = _changed(_put(ana, room, f"seats/{seat}/bot"))

    # Another server on the same database, whose engine cannot be loaded.
    (tmp_path / "1").mkdir()
    (tmp_path / "1/libengine.so").write_bytes(b"not a library")
    broken = LiveServer(
        {**server_environment(db.url), "ENGINE_LIBRARY_DIR": str(tmp_path)}
    )
    try:
        broken.start(ready_status=503)
        response = ana.client.post(f"{broken.base_url}/rooms/{room['room_id']}/start")
    finally:
        broken.stop()

    assert_error(response, 503, "start_not_available")
    assert _get(ana, room) == before
    assert _changed(_start(ana, room))["game_id"]


# --- Limits ---------------------------------------------------------------------------


def _attempts(db: Database, kind: str, address: str, count: int) -> None:
    """What many other people did from one address."""
    db.execute(
        "INSERT INTO room_attempts (id, kind, client_address, created_at, updated_at)"
        " SELECT gen_random_uuid(), %s, %s, now(), now() FROM generate_series(1, %s)",
        (kind, address, count),
    )


def _join_from(who: Player, code: str, address: str) -> httpx.Response:
    # The suite connects from 127.0.0.1, the proxy uvicorn trusts by default.
    headers = {"X-Forwarded-For": address}
    return who.client.post("/rooms/join", json={"code": code}, headers=headers)


def test_wrong_codes_have_a_limit_for_each_person(
    ana: Player, beto: Player, player: NewPlayer, db: Database
) -> None:
    room = create_room(ana.client)
    for n in range(30):
        wrong = _join_from(beto, "CDFGHJKM", f"9.9.9.{n}")
        assert_error(wrong, 404, "room_not_found")

    # The right code stops working too, or the guesses could go on.
    for code in ("CDFGHJKM", room["code"]):
        assert_error(_join_from(beto, code, "9.9.9.9"), 429, "too_many_wrong_codes")
    look = beto.client.post("/rooms/preview", json={"code": room["code"]})
    assert_error(look, 429, "too_many_wrong_codes")
    # Somebody in the same home has done nothing wrong.
    assert _join_from(player(), room["code"], "9.9.9.9").status_code == 200
    db.execute("UPDATE room_attempts SET created_at = now() - interval '61 minutes'")
    assert _join_from(beto, room["code"], "9.9.9.9").status_code == 200


def test_wrong_codes_have_a_high_limit_for_an_address(
    ana: Player, beto: Player, db: Database
) -> None:
    room = create_room(ana.client)
    _attempts(db, "wrong_code", "9.9.9.9", 299)
    assert_error(_join_from(beto, "CDFGHJKM", "9.9.9.9"), 404, "room_not_found")
    limited = _join_from(beto, room["code"], "9.9.9.9")
    assert_error(limited, 429, "too_many_wrong_codes")
    # Somebody who is already in the room gets back in, and others are not affected.
    assert _join_from(ana, room["code"], "9.9.9.9").status_code == 200
    assert _join_from(beto, room["code"], "8.8.8.8").status_code == 200


def test_new_rooms_have_a_limit_for_a_person_and_for_an_address(
    ana: Player, beto: Player, db: Database
) -> None:
    def create(who: Player, address: str) -> httpx.Response:
        headers = {"X-Forwarded-For": address}
        return who.client.post("/rooms", json=ROOM_SETTINGS, headers=headers)

    statuses = [create(ana, f"9.9.9.{n}").status_code for n in range(10)]
    assert statuses == [201] * 10
    assert_error(create(ana, "9.9.9.9"), 429, "room_limit_reached")
    assert create(beto, "9.9.9.9").status_code == 201
    # One person, one waiting room.
    open_rooms = db.fetch_one("SELECT count(*) FROM games WHERE status = 'lobby'")
    assert open_rooms == (2,)

    # An IPv6 client owns a whole /64 network.
    _attempts(db, "create", "2001:db8:1:2::/64", 100)
    assert_error(create(beto, "2001:db8:1:2::ffff"), 429, "room_limit_reached")
    assert create(beto, "2001:db8:1:3::1").status_code == 201


def test_a_guest_who_registers_keeps_the_seat(
    ana: Player, api: httpx.Client, make_client: Callable[..., httpx.Client]
) -> None:
    guest = make_client(create_guest(api, display_name="Visita")["id"])
    room = join_room(guest, create_room(ana.client))
    account = {
        "email": f"{uuid.uuid4().hex}@example.com",
        "raw_password": "long-enough",
    }

    session = guest.post("/auth/guest/register", json=account).json()

    after = make_client(session["id"]).get(f"/rooms/{room['room_id']}").json()
    room["seats"][1]["occupant"]["player"]["is_guest"] = False
    assert after == room
