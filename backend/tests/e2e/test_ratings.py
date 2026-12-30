"""Ratings: what a ranked game does to them, exactly once."""

from __future__ import annotations

import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING, Any

import psycopg
import pytest

from tests.e2e.helpers import assert_error, create_game, delete_account
from tests.e2e.positions import almost_won
from tests.e2e.sockets import SocketClient, open_sockets
from tests.e2e.stack import PATIENCE_S, LiveServer, quick_environment
from tests.e2e.table import start_game, watch_game

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Sequence

    import httpx

    from tests.e2e.helpers import Guest, RegisteredUser
    from tests.e2e.stack import Database

    Person = RegisteredUser | Guest

END_TURN = {"type": "end_turn"}


@pytest.fixture
def people(register_user: Callable[..., RegisteredUser]) -> list[RegisteredUser]:
    return [register_user() for _ in range(4)]


def ranked_game(
    db: Database,
    people: Sequence[Person],
    ratings: Sequence[int | None] = (),
    **columns: Any,
) -> str:
    """Store a ranked game that the next ``end_turn`` of seat 0 finishes: seat 1 wins,
    then seat 2, then the others. ``ratings`` are those of the start."""
    state = almost_won(len(people))
    ids = [person.id for person in people]
    game_id = start_game(db, ids, state=state, **{"kind": "ranked", **columns})
    for seat, rating in enumerate(ratings):
        db.execute(
            "UPDATE game_seats SET starting_rating = %s WHERE game_id = %s AND seat = %s",
            (rating, game_id, seat),
        )
    return game_id


def set_rating(db: Database, person: Person, rating: int, games: int = 0) -> None:
    db.execute(
        "INSERT INTO ratings VALUES (%s, %s, %s, now(), now())",
        (person.id, rating, games),
    )


def last_move(game_id: str) -> dict[str, Any]:
    return {
        "type": "move",
        "game_id": game_id,
        "expected_seq": 0,
        "client_move_id": str(uuid.uuid4()),
        "move": END_TURN,
    }


def finish(open_socket: Callable[..., Any], player: Person, game_id: str) -> Any:
    """Play the last move of seat 0, and return the outcome that everybody gets."""
    socket = open_socket(player)
    socket.send(watch_game(game_id))
    socket.receive("seat_snapshot")
    socket.send(last_move(game_id))
    return socket.receive("game_over")["outcome"]


def rating_of(person: Person) -> tuple[int | None, int]:
    response = person.client.get(f"/ratings/{person.id}")  # type: ignore[union-attr]
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["user_id"] == person.id
    return body["rating"], body["games_played"]


def changes_of(person: Person, **params: Any) -> list[tuple[str, int, int]]:
    response = person.client.get(f"/ratings/{person.id}/changes", params=params)
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    return [(item["game_id"], item["before"], item["after"]) for item in items]


# --- What a game is worth ----------------------------------------------------


def test_new_players_and_what_everybody_sees(
    people: list[RegisteredUser], db: Database, open_socket: Callable[..., Any]
) -> None:
    assert rating_of(people[0]) == (None, 0)
    game_id = ranked_game(db, people)

    outcome = finish(open_socket, people[0], game_id)

    # K 40, all equal: 40 / 3 for each duel won, less the 0.5 expected of each. The two
    # last ones share their place.
    after = [987, 1020, 1007, 987]
    assert outcome == {
        "ending": "won",
        "ratings": [
            {"seat": seat, "before": 1000, "after": rating}
            for seat, rating in enumerate(after)
        ],
        "rematch_room_id": None,
    }
    assert [rating_of(person) for person in people] == [(r, 1) for r in after]
    assert changes_of(people[1]) == [(game_id, 1000, 1020)]
    # Who comes back later sees the same, and everybody can see a player's rating.
    late = open_socket(people[3])
    late.send(watch_game(game_id))
    assert late.receive("seat_snapshot")["outcome"] == outcome
    other = people[0].client.get(f"/ratings/{people[1].id}").json()
    assert other == {"user_id": people[1].id, "rating": 1020, "games_played": 1}


def test_strength_and_experience_count(
    people: list[RegisteredUser], db: Database, open_socket: Callable[..., Any]
) -> None:
    ratings = [1400, 1000, 1200]
    for person, rating, games in zip(people, ratings, [100, 30, 29], strict=False):
        set_rating(db, person, rating, games)

    finish(open_socket, people[0], ranked_game(db, people[:3], ratings))

    # Elo by hand: expected scores 0.909 + 0.760, 0.091 + 0.240 and 0.240 + 0.760, and K
    # is 20, 20 and 40 for one duel of two.
    assert [rating_of(person) for person in people[:3]] == [
        (1383, 101),
        (1017, 31),
        (1200, 30),
    ]


@pytest.mark.parametrize("reason", ["left", "disconnected", "idle"])
def test_who_does_not_finish_loses_even_if_the_seat_wins(
    people: list[RegisteredUser],
    db: Database,
    open_socket: Callable[..., Any],
    reason: str,
) -> None:
    ratings = [1000, 1000, 1000]
    game_id = ranked_game(db, people[:3], ratings)
    db.execute(
        "UPDATE game_seats SET bot_reason = %s WHERE game_id = %s AND seat = 1",
        (reason, game_id),
    )

    outcome = finish(open_socket, people[0], game_id)

    assert [change["after"] for change in outcome["ratings"]] == [1000, 980, 1020]
    (game,) = people[1].client.get("/games").json()["items"]
    assert game["seats"][1]["place"] == 1  # The seat still won (O-BOT-1).


def test_leaving_costs_everybody_something(
    people: list[RegisteredUser], db: Database
) -> None:
    """All leave: nobody was better, but each one lost. And no rating is below 0."""
    ratings = [0, 1, 3000, 1000]
    for person, rating in zip(people, ratings, strict=True):
        set_rating(db, person, rating)
    game_id = ranked_game(db, people, ratings)
    for person in people:
        left = person.client.post(f"/games/{game_id}/leave")
        assert left.json()["counts_as_loss"] is True

    until(lambda: rating_of(people[0])[1] == 1)

    assert [rating_of(person)[0] for person in people] == [0, 0, 2960, 973]


def test_a_private_game_changes_nothing(
    people: list[RegisteredUser], db: Database, open_socket: Callable[..., Any]
) -> None:
    set_rating(db, people[0], 1100)
    game_id = ranked_game(db, people[:3], kind="private")

    assert finish(open_socket, people[0], game_id)["ratings"] == []

    assert [rating_of(person) for person in people[:2]] == [(1100, 0), (None, 0)]
    assert db.fetch_one("SELECT count(*) FROM rating_changes") == (0,)


def test_a_deleted_account_still_counts_for_the_others(
    people: list[RegisteredUser], db: Database, open_socket: Callable[..., Any]
) -> None:
    game_id = ranked_game(db, people[:3], [1000, 1400, 1000])
    assert delete_account(people[2]).status_code == 204
    assert delete_account(people[1]).status_code == 204

    outcome = finish(open_socket, people[0], game_id)

    # Won both duels, one of them against 1400.
    assert outcome["ratings"] == [{"seat": 0, "before": 1000, "after": 1028}]


# --- Exactly once ------------------------------------------------------------


@pytest.fixture
def second_server(database: Database) -> Iterator[LiveServer]:
    server = LiveServer(quick_environment(database.url))
    server.start()
    yield server
    server.stop()


def test_two_servers_end_a_game_at_once(
    people: list[RegisteredUser],
    db: Database,
    server: LiveServer,
    second_server: LiveServer,
) -> None:
    """The same last move through several sockets of both servers, and then again."""
    game_id = ranked_game(db, people[:3])
    move = last_move(game_id)
    with (
        open_sockets(server) as here,
        open_sockets(second_server) as there,
        ThreadPoolExecutor(4) as pool,
    ):
        for _ in range(2):
            for one, sockets in ((server, here), (second_server, there)):
                sockets.append(SocketClient(one.base_url))
                sockets[-1].hello(people[0].session_id)

        def play(socket: SocketClient) -> int:
            socket.send(move)
            return int(socket.receive("move_accepted")["seq"])

        movers = [*here, *there]
        there.append(SocketClient(second_server.base_url))
        there[-1].hello(people[1].session_id)
        there[-1].send(watch_game(game_id))
        there[-1].receive("seat_snapshot")

        assert list(pool.map(play, movers)) == [1] * 4
        # Who watches through the other server sees the same.
        told = there[-1].receive("game_over")["outcome"]["ratings"]
        assert [change["after"] for change in told] == [980, 1020, 1000]

    assert [rating_of(p) for p in people[:3]] == [(980, 1), (1020, 1), (1000, 1)]
    assert len(changes_of(people[1])) == 1


def test_two_games_of_the_same_people_end_at_once(
    people: list[RegisteredUser], db: Database, open_socket: Callable[..., Any]
) -> None:
    """Each left one game and plays the other: both changes count."""
    one, two, three, four = people
    for _ in range(3):
        db.execute("DELETE FROM rating_changes")
        db.execute("DELETE FROM ratings")
        games = [
            ranked_game(db, [one, two, three]),
            ranked_game(db, [four, three, two]),
        ]
        sockets = [open_socket(one), open_socket(four)]
        for socket, game_id in zip(sockets, games, strict=True):
            socket.send(last_move(game_id))
        for socket in sockets:
            socket.receive("move_accepted")

        # Seat 1 wins 20 and seat 2 nothing, in whatever order the two games end.
        assert [rating_of(p) for p in people] == [
            (980, 1),
            (1020, 2),
            (1020, 2),
            (980, 1),
        ]
        for person in (two, three):
            (_, start, middle), (_, before, end) = reversed(changes_of(person))
            assert (start, middle, end) == (1000, before, 1020)


def test_a_server_dies_between_the_end_and_the_rating(
    people: list[RegisteredUser], db: Database, server: LiveServer
) -> None:
    """Neither of them is stored without the other, and the retry stores both."""
    set_rating(db, people[1], 1000)
    game_id = ranked_game(db, people[:3])
    move = last_move(game_id)
    dying = LiveServer(quick_environment(db.url))
    dying.start()
    socket = SocketClient(dying.base_url)
    socket.hello(people[0].session_id)
    with psycopg.connect(db.url) as other:
        other.execute("SELECT * FROM ratings FOR UPDATE")
        socket.send(move)
        # The game has ended inside its transaction, which now waits for a rating.
        until(
            lambda: (
                db.fetch_one(
                    "SELECT count(*) FROM pg_stat_activity WHERE wait_event_type = 'Lock' "
                    "AND datname = current_database() AND query LIKE '%%ratings%%'"
                )[0]
                > 0
            )
        )
        dying.kill()
        socket.socket.close()
    assert db.fetch_one("SELECT status::text, seq FROM games") == ("running", 0)
    assert rating_of(people[1]) == (1000, 0)

    with open_sockets(server) as sockets:
        sockets.append(SocketClient(server.base_url))
        sockets[0].hello(people[0].session_id)
        for _ in range(2):  # The second time it is only a retry.
            sockets[0].send(move)
            assert sockets[0].receive("move_accepted")["seq"] == 1

    assert [rating_of(p) for p in people[:3]] == [(980, 1), (1020, 1), (1000, 1)]


# --- Read --------------------------------------------------------------------


def test_the_list_of_changes(people: list[RegisteredUser], db: Database) -> None:
    person = people[0]
    games = [
        create_game(db, person.id, status="finished", kind="ranked") for _ in range(3)
    ]
    for hour, game_id in enumerate(games):
        db.execute(
            "INSERT INTO rating_changes VALUES "
            "(%s, %s, %s, %s, now() + %s * interval '1 hour')",
            (game_id, person.id, 1000 + hour, 1001 + hour, hour),
        )
    newest_first = [(game_id, 1000 + n, 1001 + n) for n, game_id in enumerate(games)][
        ::-1
    ]

    assert changes_of(person) == newest_first
    assert changes_of(person, order_by="created_at") == newest_first[::-1]
    assert changes_of(person, page=2, size=2) == newest_first[2:]
    assert changes_of(person, game_id=games[1]) == newest_first[1:2]
    assert changes_of(people[1]) == []


def test_who_can_ask(
    api: httpx.Client, new_guest: Callable[..., Guest], people: list[RegisteredUser]
) -> None:
    guest, nobody = new_guest(), uuid.uuid4()
    assert guest.client.get(f"/ratings/{people[0].id}").json()["rating"] is None
    assert rating_of(guest) == (None, 0)
    for path in (f"/ratings/{nobody}", f"/ratings/{nobody}/changes"):
        assert_error(guest.client.get(path), 404, "not_found")
        assert_error(api.get(path), 401, "http_error")


def until(done: Callable[[], bool], seconds: float = PATIENCE_S) -> None:
    deadline = time.monotonic() + seconds
    while not done():
        assert time.monotonic() < deadline, "it never happened"
        time.sleep(0.05)
