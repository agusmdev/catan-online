"""Whole games of Murallas y Estandartes over real sockets, and a search of every message
that each seat and a spectator received (O-MVIEW). ``audit.py`` says what it looks for."""

from __future__ import annotations

import json
import time
from collections import Counter
from typing import TYPE_CHECKING, Any

import pytest
from jsonschema_rs import ValidationError

from tests.e2e import engine, murallas, transcript
from tests.e2e.audit import Replay, audit, check_facts
from tests.e2e.helpers import create_room, join_room, public_profile
from tests.e2e.murallas import MURALLAS
from tests.e2e.past_games import count_from_states
from tests.e2e.sockets import SocketClient, open_sockets
from tests.e2e.stack import LiveServer, unlimited_environment
from tests.e2e.table import Table, start_game
from tests.e2e.whole_games import play_and_audit

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.e2e.helpers import Guest
    from tests.e2e.stack import Database

# In nearly every game. `whole_games.py --murallas` asks for the others over many.
SECRETS = ("hands", "goods", "other cards", "thefts")


@pytest.mark.parametrize("players", [3, 4, 5, 6])
def test_nobody_receives_the_cards_of_others(
    fast_server: LiveServer, db: Database, players: int
) -> None:
    """To the end, with a spectator, refused bluffs and people who open another tab. The
    statistics agree with a count from the states."""
    result = play_and_audit(
        db, [fast_server.base_url], seed=2, expansion=MURALLAS, players=players
    )
    for secret in SECRETS:
        assert result.at_stake[secret], (secret, result.at_stake)


def test_who_left_sees_no_cards_any_more(fast_server: LiveServer, db: Database) -> None:
    """A bot plays on for them, and they watch as a stranger."""
    play_and_audit(db, [fast_server.base_url], seed=5, expansion=MURALLAS, players=4)


def test_two_processes_tell_no_more_than_one(
    fast_server: LiveServer, db: Database
) -> None:
    """The people of the table are in different ones, and change between them."""
    other = LiveServer(unlimited_environment(db.url))
    other.start()
    try:
        urls = [fast_server.base_url, other.base_url]
        result = play_and_audit(db, urls, seed=3, expansion=MURALLAS, players=3)
    finally:
        other.stop()
    for secret in SECRETS:
        assert result.at_stake[secret], (secret, result.at_stake)


def _sit_down(
    server: LiveServer, guests: list[Guest], sockets: list[SocketClient]
) -> list[Any]:
    people = [public_profile(guest.client, guest.session_id) for guest in guests]
    for guest, person in zip(guests, people, strict=True):
        since = time.time()
        sockets.append(SocketClient(server.base_url))
        sockets[-1].hello(guest.session_id)
        sockets[-1].script.append(transcript.welcome(person, None, since))
    return people


def test_no_edict_tells_a_card(
    fast_server: LiveServer, db: Database, new_guest: Callable[..., Guest]
) -> None:
    """Each of the twelve, which bots proclaim more or less often. Only the seats watch: a
    game that starts in the middle cannot be shown to spectators."""
    guests = [new_guest() for _ in range(3)]
    ids = [guest.id for guest in guests]
    at_stake: Counter[str] = Counter()
    for edict in murallas.EVERY_EDICT:
        start = murallas.with_edict(edict)
        with open_sockets(fast_server) as sockets:
            people = _sit_down(fast_server, guests, sockets)
            game_id = start_game(db, ids, state=start, expansion=MURALLAS)
            table = Table(game_id, list(sockets), seed=6)
            table.play(0, murallas.pick(table.views[0], edict))
            for _ in range(5):
                table.step()
            for socket in table.players:
                socket.ping()
            replay = Replay(db, game_id, people, start=start)
            found = audit(replay, table.sockets, [guest.session_id for guest in guests])
        if edict == "toll":
            assert found["thefts"], "nobody paid"
        at_stake += found
        # They are free for the next one.
        db.execute(
            "UPDATE games SET status = 'finished', winner_seat = 0, finished_at = now(), "
            "deadline = NULL, awaited_seats = '{}', empty_since = NULL"
        )
    for secret in SECRETS:
        assert at_stake[secret], (secret, at_stake)


def test_the_search_finds_a_good_of_another(
    fast_server: LiveServer, db: Database, new_guest: Callable[..., Guest]
) -> None:
    """``audit`` compares each byte too. Here the second check has to find them alone, by
    the true state."""
    start = murallas.with_edict("toll")
    guests = [new_guest() for _ in range(3)]
    with open_sockets(fast_server) as sockets:
        people = _sit_down(fast_server, guests, sockets)
        ids = [guest.id for guest in guests]
        game_id = start_game(db, ids, state=start, expansion=MURALLAS)
        table = Table(game_id, list(sockets))
        updates = []
        for _ in range(5):  # The search asks the engine about one move in five.
            kind = "make" if updates else "toll"
            moves = engine.legal(table.views[0])["moves"]
            wanted = [move for move in moves if murallas.kind_of(move) == kind]
            message = table.message(
                (wanted or [murallas.pick(table.views[0], "march")])[0]
            )
            table.players[0].send(message)
            updates.append(table.collect(table.seq + 1))
    replay = Replay(db, game_id, people, start=start)
    toll, last = updates[0], updates[-1]
    hands = [player["resources"] for player in replay.states[-1]["players"]]

    def search(viewer: int, message: Any) -> None:
        # A public part that was searched before is not searched again.
        replay.checked_public.clear()
        check_facts(replay, viewer, message, json.dumps(message), Counter())

    for update in (toll, last):
        for viewer, message in update.items():
            search(viewer, message)  # The game itself is clean.

    def of_everybody(message: Any) -> Any:
        return message["view"]["public"]

    seen = [event for event in toll[0]["events"] if event["type"] == "theft_seen"]
    leaks: dict[str, tuple[int, Any, Callable[[Any], object]]] = {
        "the goods of another": (
            0,
            last,
            lambda m: m["view"]["own"].update(resources=hands[1]),
        ),
        "a hand among what everybody sees": (
            1,
            last,
            lambda m: of_everybody(m)["expansion"].update(cards=hands[0]),
        ),
        "the exact supply of a good": (
            0,
            last,
            lambda m: of_everybody(m)["supply"].update(tile=7),
        ),
        "which card another paid as toll": (
            1,
            toll,
            lambda m: m.update(events=[e for e in seen if e["victim"] == 2]),
        ),
        # No check knows this one by its name: other hands would give another view.
        "something that only the hands of others explain": (
            0,
            last,
            lambda m: of_everybody(m)["expansion"]["raid"].update(
                day=5 - of_everybody(m)["expansion"]["raid"]["day"]
            ),
        ),
    }
    assert len(seen) == 2
    missed = []
    for name, (viewer, update, plant) in leaks.items():
        message = json.loads(json.dumps(update[viewer]))
        plant(message)
        assert message != update[viewer], f"nothing planted: {name}"
        try:
            search(viewer, message)
        except (
            AssertionError,
            ValidationError,
        ):  # A leak, or a shape not in the contract.
            continue
        missed.append(name)
    assert not missed


def test_from_the_room_to_the_rematch(
    fast_server: LiveServer, db: Database, new_guest: Callable[..., Guest]
) -> None:
    """Nothing is stored by hand: three people start it, win it, look at its numbers and
    play again."""
    host, *friends = guests = [new_guest() for _ in range(3)]
    room = create_room(
        host.client, expansion=MURALLAS, players=3, turn_seconds=None, bots="easy"
    )
    path = f"/rooms/{room['room_id']}"
    for friend in friends:
        join_room(friend.client, room)
        assert friend.client.put(f"{path}/ready", json={"ready": True}).is_success
    with open_sockets(fast_server) as sockets:
        _sit_down(fast_server, guests, sockets)
        started = host.client.post(f"{path}/start")
        assert started.is_success, started.text
        table = Table(started.json()["game_id"], list(sockets), seed=4)
        assert table.play_to_the_end()
        for socket in table.players:
            assert socket.receive("game_over")["outcome"]["ending"] == "won"

    results = {result["seat"]: result["points"] for result in table.phase["results"]}
    needed = table.views[0]["public"]["expansion"]["points_to_win"]
    assert results[table.phase["winner"]] >= needed
    game = host.client.get(f"/games/{table.game_id}").json()
    assert (game["status"], game["winner_seat"]) == ("finished", table.phase["winner"])
    assert {seat["seat"]: seat["points"] for seat in game["seats"]} == results

    replay = Replay(db, table.game_id, [])
    counted = friends[0].client.get(f"/games/{table.game_id}/statistics").json()
    moves = [(seat, move) for seat, _, move in replay.moves[1:]]
    expected = count_from_states(replay.states, moves)
    assert {key: counted[key] for key in expected} == expected

    again = host.client.post(f"{path}/rematch")
    assert again.status_code == 200, again.text
    assert again.json()["settings"] == room["settings"]
