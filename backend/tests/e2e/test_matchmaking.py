"""The ranked queue: who gets a game, with whom, and never twice."""

from __future__ import annotations

import json
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING, Any

import httpx
import pytest

from tests.e2e.helpers import (
    assert_error,
    at_once,
    create_game,
    create_room,
    join_room,
    seated,
)
from tests.e2e.sockets import SocketClient, open_sockets
from tests.e2e.stack import PATIENCE_S, LiveServer, server_environment
from tests.e2e.table import watch_game

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from tests.e2e.helpers import Guest, RegisteredUser
    from tests.e2e.stack import Database

    AllLogs = Callable[[], list[dict[str, Any]]]
    Connect = Callable[..., Any]
    Register = Callable[..., RegisteredUser]

IDLE = {"type": "idle"}


def join(person: RegisteredUser) -> dict[str, Any]:
    response = person.client.post("/queue")
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    assert body["type"] == "waiting"
    return body


def events_of(all_logs: AllLogs, message: str) -> list[dict[str, Any]]:
    return [event for event in all_logs() if event["message"] == message]


def told(socket: SocketClient, kind: str) -> dict[str, Any]:
    """Wait for the queue status of this type."""
    message = socket.receive("queue", lambda m: m["status"]["type"] == kind)
    status: dict[str, Any] = message["status"]
    return status


def rate(db: Database, person: RegisteredUser, rating: int) -> None:
    db.execute(
        "INSERT INTO ratings VALUES (%s, %s, 0, now(), now())", (person.id, rating)
    )


def wait_longer(db: Database, person: RegisteredUser, seconds: float) -> None:
    """Make a person's wait begin this much earlier."""
    assert db.execute(
        "UPDATE queue_entries SET joined_at = joined_at - %s * interval '1 second' "
        "WHERE user_id = %s",
        (seconds, person.id),
    )


def queued(db: Database) -> set[str]:
    return {str(row[0]) for row in db.fetch_all("SELECT user_id FROM queue_entries")}


def tables(db: Database) -> list[set[str]]:
    """Who sits in each ranked game."""
    rows = db.fetch_all(
        "SELECT array_agg(user_id::text) FROM game_seats JOIN games ON id = game_id "
        "WHERE kind = 'ranked' GROUP BY game_id"
    )
    return [set(row[0]) for row in rows]


def until(done: Callable[[], bool], seconds: float = PATIENCE_S) -> None:
    deadline = time.monotonic() + seconds
    while not done():
        assert time.monotonic() < deadline, "it never happened"
        time.sleep(0.05)


def some_rounds() -> None:
    """Give the server the time to do what it must not do: a round takes 1 s."""
    time.sleep(2.2)


@pytest.fixture
def second_server(database: Database) -> Iterator[LiveServer]:
    server = LiveServer(server_environment(database.url))
    server.start()
    yield server
    server.stop()


# --- Wait and play -----------------------------------------------------------


def test_waiting_is_told_to_every_tab(
    register_user: Register, open_socket: Connect, db: Database
) -> None:
    person = register_user()
    tabs = [open_socket(person) for _ in range(2)]

    join(person)
    for tab in tabs:
        assert told(tab, "waiting")["waited_ms"] < 5000
    wait_longer(db, person, 100)
    assert join(person)["waited_ms"] >= 100_000  # Again changes nothing.
    late = open_socket()
    status = late.hello(person.session_id)["queue"]
    assert status["type"] == "waiting"
    assert status["waited_ms"] >= 100_000

    for _ in range(2):
        assert person.client.delete("/queue").status_code == 204
    for tab in [*tabs, late]:
        assert told(tab, "idle") == IDLE
        tab.ping()
        assert tab.is_quiet()
    assert open_socket().hello(person.session_id)["queue"] == IDLE


def test_four_people_get_a_ranked_game(
    register_user: Register,
    open_socket: Connect,
    db: Database,
    all_logs: AllLogs,
) -> None:
    people = [register_user() for _ in range(4)]
    rate(db, people[0], 1090)
    sockets = [open_socket(person) for person in people]
    for person in people:
        join(person)

    game_ids = {told(socket, "matched")["game_id"] for socket in sockets}

    (game_id,) = game_ids
    game = people[0].client.get(f"/games/{game_id}").json()
    assert (game["kind"], game["status"], game["board"], game["turn_seconds"]) == (
        "ranked",
        "running",
        "variable",
        90,
    )
    assert (game["invite_code"], game["host_id"], game["bots"]) == (None, None, None)
    assert {seat["player"]["id"] for seat in game["seats"]} == {
        person.id for person in people
    }
    assert len({seat["colour"] for seat in game["seats"]}) == 4
    assert set(
        db.fetch_all("SELECT user_id::text, starting_rating FROM game_seats")
    ) == {(people[0].id, 1090), *((person.id, None) for person in people[1:])}
    # Told once, and then the queue is idle again. The game waits for its players.
    for socket in sockets:
        socket.send(watch_game(game_id))
        snapshot = socket.receive("seat_snapshot")
        assert snapshot["ranked"] is True
        socket.drain()
    welcome = open_socket().hello(people[1].session_id)
    assert (welcome["queue"], welcome["game_id"], welcome["room_id"]) == (
        IDLE,
        game_id,
        None,
    )
    assert queued(db) == set()
    until(lambda: bool(events_of(all_logs, "ranked_game_started")))
    # Who plays cannot look for another game, and who left can.
    assert_error(people[0].client.post("/queue"), 409, "already_playing")
    assert people[0].client.post(f"/games/{game_id}/leave").json()["counts_as_loss"]
    join(people[0])


def test_three_play_when_no_fourth_comes(
    register_user: Register, open_socket: Connect, db: Database
) -> None:
    people = [register_user() for _ in range(3)]
    sockets = [open_socket(person) for person in people]
    for person in people:
        join(person)
    some_rounds()
    assert len(queued(db)) == 3

    wait_longer(db, people[1], 30)

    (game_id,) = {told(socket, "matched")["game_id"] for socket in sockets}
    assert people[0].client.get(f"/games/{game_id}").json()["players"] == 3


def test_a_wait_does_not_force_others_at_first(
    register_user: Register, open_socket: Connect, db: Database
) -> None:
    """The strong one would take anybody by now, but the ones who just came would not."""
    strong, *people = [register_user() for _ in range(5)]
    for person, rating in zip(
        (strong, *people), (1500, 950, 1000, 1010, 1040), strict=True
    ):
        rate(db, person, rating)
        open_socket(person)
    join(strong)
    wait_longer(db, strong, 120)
    for person in people[:3]:
        join(person)
    some_rounds()
    assert tables(db) == []

    join(people[3])

    until(lambda: tables(db) == [{person.id for person in people}])
    assert queued(db) == {strong.id}


def test_after_three_minutes_the_others_come_to_you(
    register_user: Register, open_socket: Connect, db: Database
) -> None:
    """They just came and accept 100 points, but they get the gap of the long wait."""
    people = [register_user() for _ in range(5)]
    for person, rating in zip(people, (700, 1000, 1300, 1600, 2200), strict=True):
        rate(db, person, rating)
        open_socket(person)
        join(person)
    some_rounds()
    assert tables(db) == []

    wait_longer(db, people[4], 300)  # They accept 1,600: all, but the nearest play.

    until(lambda: tables(db) == [{person.id for person in people[1:]}])
    assert queued(db) == {people[0].id}


def test_the_accepted_gap_grows(
    register_user: Register, open_socket: Connect, db: Database
) -> None:
    people = [register_user() for _ in range(4)]
    for person, rating in zip(people, (1000, 1010, 1500, 1510), strict=True):
        rate(db, person, rating)
        open_socket(person)
        join(person)
        wait_longer(db, person, 60)  # They accept 400.
    some_rounds()
    assert tables(db) == []

    for person in people:
        wait_longer(db, person, 30)

    until(lambda: tables(db) == [{person.id for person in people}])


# --- One place at a time -----------------------------------------------------


def test_the_queue_and_a_room_exclude_each_other(
    register_user: Register, open_socket: Connect, db: Database
) -> None:
    person, friend = register_user(), register_user()
    socket = open_socket(person)
    room = create_room(person.client)
    join_room(friend.client, room)

    join(person)
    told(socket, "waiting")
    after = friend.client.get(f"/rooms/{room['room_id']}").json()
    assert (after["host"], seated(after)) == (friend.id, [None, friend.id, None, None])

    wrong = person.client.post("/rooms/join", json={"code": "CDFGHJKM"})
    assert_error(wrong, 404, "room_not_found")
    assert queued(db) == {person.id}  # They could not enter, so they still wait.

    join_room(person.client, room)
    assert told(socket, "idle") == IDLE
    assert queued(db) == set()


def test_who_may_join(
    api: httpx.Client, new_guest: Callable[..., Guest], register_user: Register, db: Any
) -> None:
    assert_error(api.post("/queue"), 401, "http_error")
    assert_error(new_guest().client.post("/queue"), 403, "registration_required")
    person = register_user()
    create_game(db, person.id, None, None)
    assert_error(person.client.post("/queue"), 409, "already_playing")


def test_join_against_entering_a_room(register_user: Register, db: Database) -> None:
    person = register_user()
    for _ in range(6):
        responses = at_once(
            lambda: person.client.post("/queue"),
            lambda: create_room_response(person),
            lambda: person.client.post("/queue"),
        )
        assert all(response.is_success for response in responses)
        lobbies = db.fetch_one(
            "SELECT count(*) FROM game_seats WHERE user_id = %s", (person.id,)
        )[0]
        assert lobbies + len(queued(db)) == 1


def create_room_response(person: RegisteredUser) -> httpx.Response:
    settings = {"board": "fixed", "players": 3, "turn_seconds": None, "bots": None}
    return person.client.post("/rooms", json=settings)


def test_a_match_against_leaving_and_entering_a_room(
    register_user: Register, open_socket: Connect, db: Database
) -> None:
    """The fourth joins while another one goes: a game with all four, or none."""
    people = [register_user() for _ in range(4)]
    for person in people:
        open_socket(person)
    goes, last = people[0], people[3]
    ways: list[Callable[[], httpx.Response]] = [
        lambda: goes.client.delete("/queue"),
        lambda: create_room_response(goes),
    ]
    for go in ways * 2:
        for person in people[:3]:
            join(person)

        _, gone = at_once(lambda: last.client.post("/queue"), go)

        until(lambda: bool(tables(db)) or goes.id not in queued(db))
        some = tables(db)
        if some:
            assert some == [{person.id for person in people}]
            assert queued(db) == set()
            assert gone.is_success is (gone.request.method == "DELETE")
        else:
            assert gone.is_success
            assert queued(db) == {person.id for person in people[1:]}
        seats = db.fetch_all("SELECT user_id FROM game_seats")
        assert max(Counter(seats).values(), default=1) == 1
        db.execute("DELETE FROM queue_entries")
        db.execute("TRUNCATE games CASCADE")


# --- Several servers ---------------------------------------------------------


def test_two_servers_fill_tables_at_once(
    register_user: Register,
    db: Database,
    server: LiveServer,
    second_server: LiveServer,
) -> None:
    """Sixteen people, each with a socket on one server and the request on the other."""
    people = [register_user() for _ in range(16)]
    both = (server, second_server)
    with open_sockets(server) as here, open_sockets(second_server) as there:
        for number, person in enumerate(people):
            sockets = (here, there)[number % 2]
            sockets.append(SocketClient(both[number % 2].base_url))
            sockets[-1].hello(person.session_id)

        def ask(number: int) -> int:
            return httpx.post(
                f"{both[1 - number % 2].base_url}/queue",
                headers={"Authorization": f"Bearer {people[number].session_id}"},
                timeout=15,
            ).status_code

        with ThreadPoolExecutor(16) as pool:
            assert list(pool.map(ask, range(16))) == [200] * 16
        matches = [told(socket, "matched")["game_id"] for socket in [*here, *there]]

        assert sorted(Counter(matches).values()) == [4, 4, 4, 4]
        assert sorted(user for table in tables(db) for user in table) == sorted(
            person.id for person in people
        )
        assert queued(db) == set()
        for socket in [*here, *there]:  # Told once.
            socket.ping()
        statuses = [
            message["status"]["type"]
            for socket in [*here, *there]
            for message in map(json.loads, socket.received)
            if message["type"] == "queue"
        ]
        assert statuses.count("matched") == 16
        assert "idle" not in statuses


def test_two_servers_choose_the_same_people(
    register_user: Register,
    open_socket: Connect,
    db: Database,
    all_logs: AllLogs,
    second_server: LiveServer,
) -> None:
    """The last one has tabs on both servers. If they join on one, the other may hear of
    the game before it heard of the wait. If they join on both, both start the game, and
    that one is too late is no error.
    """
    people = [register_user() for _ in range(4)]
    *waiting, last = people
    for person in people:
        open_socket(person)
    headers = {"Authorization": f"Bearer {last.session_id}"}
    with (
        open_sockets(second_server) as there,
        httpx.Client(
            base_url=second_server.base_url, headers=headers, timeout=PATIENCE_S
        ) as client,
    ):
        tabs = [SocketClient(second_server.base_url) for _ in range(2)]
        there += tabs
        for tab in tabs:
            tab.hello(last.session_id)
        for number in range(6):
            for person in waiting:
                join(person)
            until(lambda: _present(db) == 3)

            ways = [lambda: last.client.post("/queue"), lambda: client.post("/queue")]
            at_once(*ways[: 1 + min(number, 1)])

            (game_id,) = {told(tab, "matched")["game_id"] for tab in tabs}
            assert tables(db) == [{person.id for person in people}]
            for tab in tabs:
                tab.drain()
            if number == 0:
                late = SocketClient(second_server.base_url)
                there.append(late)
                assert late.hello(last.session_id)["game_id"] == game_id
                some_rounds()
                for tab in (*tabs, late):  # Nobody hears it twice.
                    assert tab.is_quiet()
            until(lambda: queued(db) == set())
            for person in people:
                left = person.client.post(f"/games/{game_id}/leave")
                assert left.status_code == 200, left.text
            # In one statement: the bots who took over may be storing a move.
            db.execute("TRUNCATE games CASCADE")
    events = [*all_logs(), *second_server.log.events()]
    assert "queued_and_busy" not in [event["message"] for event in events]


def _present(db: Database) -> int:
    count: int = db.fetch_one("SELECT count(*) FROM queue_entries WHERE connected")[0]
    return count


def test_who_waits_and_plays_is_an_error(
    register_user: Register,
    open_socket: Connect,
    db: Database,
    all_logs: AllLogs,
) -> None:
    """No request can do this. If a bug does, nobody plays twice and the rest go on."""
    people = [register_user() for _ in range(4)]
    for person in people[:3]:
        open_socket(person)
        join(person)
    create_game(db, people[0].id, None, None)

    open_socket(people[3])
    join(people[3])

    until(lambda: bool(events_of(all_logs, "queued_and_busy")))
    (event,) = events_of(all_logs, "queued_and_busy")
    assert (event["level"], event["user_ids"]) == ("ERROR", [people[0].id])
    until(lambda: queued(db) == {person.id for person in people[1:]})
    assert tables(db) == []


# --- Who is not here ---------------------------------------------------------


def test_nobody_gets_a_game_without_a_connection(
    register_user: Register, open_socket: Connect, db: Database, server: LiveServer
) -> None:
    absent, *people = [register_user() for _ in range(4)]
    sockets = [open_socket(person) for person in people]
    with open_sockets(server) as gone:
        gone.append(SocketClient(server.base_url))
        gone[0].hello(absent.session_id)
        join(absent)
        told(gone[0], "waiting")
    for person in people:
        join(person)
    some_rounds()
    assert tables(db) == []
    assert absent.id in queued(db)  # A reload does not cost the place in the queue.

    back = open_socket()
    assert back.hello(absent.session_id)["queue"]["type"] == "waiting"
    told(back, "matched")
    for socket in sockets:
        told(socket, "matched")


def test_who_stays_away_leaves_the_queue(
    register_user: Register, open_socket: Connect, db: Database
) -> None:
    here, away = register_user(), register_user()
    open_socket(here)
    for person in (here, away):
        join(person)
    # A round that began before they joined does not know yet who of them is here.
    seen = "SELECT connected FROM queue_entries WHERE user_id = %s"
    until(lambda: db.fetch_one(seen, (here.id,)) == (True,))
    # A minute without a sign takes a person out, and any server on this database may do
    # it. So who is here gets 50 s: enough to see that their own server says it again.
    db.execute(
        "UPDATE queue_entries SET seen_at = seen_at - "
        "CASE WHEN user_id = %s THEN interval '50 s' ELSE interval '61 s' END",
        (here.id,),
    )

    until(lambda: away.id not in queued(db))
    again = (
        "SELECT seen_at > now() - interval '5 s' FROM queue_entries WHERE user_id = %s"
    )
    until(lambda: db.fetch_one(again, (here.id,)) == (True,))

    assert queued(db) == {here.id}


def test_the_people_of_a_dead_server_are_not_here(
    register_user: Register,
    open_socket: Connect,
    db: Database,
    second_server: LiveServer,
) -> None:
    lost, *people = [register_user() for _ in range(4)]
    socket = SocketClient(second_server.base_url)
    socket.hello(lost.session_id)
    join(lost)
    until(lambda: db.fetch_one("SELECT connected FROM queue_entries") == (True,))
    second_server.kill()
    socket.socket.close()
    # Nobody could store that they are gone. After 5 s without a word, that is clear.
    db.execute("UPDATE queue_entries SET seen_at = seen_at - interval '5 seconds'")
    for person in people:
        open_socket(person)
        join(person)
    some_rounds()
    assert tables(db) == []
    assert db.fetch_one("SELECT count(*) FROM queue_entries WHERE connected") == (4,)

    told(open_socket(lost), "matched")
