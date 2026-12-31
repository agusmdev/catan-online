"""Whole games of Murallas y Estandartes over real sockets, and a search of every message
that each seat and a spectator received (O-MVIEW). ``audit.py`` says what it looks for."""

from __future__ import annotations

import json
import time
from collections import Counter
from typing import TYPE_CHECKING, Any

import pytest

from tests.e2e import engine, murallas, transcript
from tests.e2e.audit import Leak, Replay, audit, check_facts
from tests.e2e.helpers import create_room, join_room, public_profile
from tests.e2e.murallas import MURALLAS, phase_of
from tests.e2e.past_games import count_from_states
from tests.e2e.sockets import SocketClient, open_sockets
from tests.e2e.stack import LiveServer, unlimited_environment
from tests.e2e.table import Table, start_game
from tests.e2e.whole_games import MURALLAS_SECRETS, play_and_audit

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.e2e.helpers import Guest
    from tests.e2e.stack import Database


@pytest.mark.parametrize("players", [3, 4, 5, 6])
def test_nobody_receives_the_cards_of_others(
    fast_server: LiveServer, db: Database, players: int
) -> None:
    """To the end, with a spectator, refused bluffs and people who open another tab."""
    result = play_and_audit(
        db, [fast_server.base_url], seed=2, expansion=MURALLAS, players=players
    )
    for secret in MURALLAS_SECRETS:
        assert result.at_stake[secret], (secret, result.at_stake)


def test_who_left_sees_no_cards_any_more(fast_server: LiveServer, db: Database) -> None:
    """A bot plays on for them, and they watch as a stranger."""
    result = play_and_audit(
        db, [fast_server.base_url], seed=5, expansion=MURALLAS, players=4
    )
    assert result.at_stake["goods"], result.at_stake
    assert result.at_stake["actions"], result.at_stake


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
    for secret in MURALLAS_SECRETS:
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


@pytest.mark.parametrize("position", ["sack", "retreat", "main"])
def test_a_rare_phase_shows_no_cards_either(
    fast_server: LiveServer,
    db: Database,
    new_guest: Callable[..., Guest],
    position: str,
) -> None:
    """Several people who choose at once, a banner that withdraws, and a robber who is
    chased. Only the seats: a game that starts here cannot be shown to spectators."""
    start = getattr(murallas, position)()
    guests = [new_guest() for _ in range(3)]
    with open_sockets(fast_server) as sockets:
        people = _sit_down(fast_server, guests, sockets)
        ids = [guest.id for guest in guests]
        game_id = start_game(db, ids, state=start, expansion=MURALLAS)
        table = Table(game_id, list(sockets), seed=6)
        if position == "main":
            table.play(0, murallas.chase())
            there = murallas.hex_of_two_opponents()
            table.play(0, {"type": "move_robber", "hex": there})
            table.play(0, engine.legal(table.views[0])["default"])
        while phase_of(table.views[0]["public"]) != "main":
            seat = table.views[0]["public"]["must_act"][-1]
            table.play(seat, engine.legal(table.views[seat])["default"])
        for _ in range(20):
            table.step()
        for socket in table.players:
            socket.ping()
        replay = Replay(db, game_id, people, start=start)
        tokens = [guest.session_id for guest in guests]
        at_stake = audit(replay, table.sockets, tokens)
    for secret in ("goods", "actions", "action decks", "other cards"):
        assert at_stake[secret], (secret, at_stake)


@pytest.fixture
def short_game(
    fast_server: LiveServer, db: Database, new_guest: Callable[..., Guest]
) -> tuple[Table, Replay]:
    """What three people and a spectator received until all hold cards of both sorts, and
    somebody drew an action card."""
    guests = [new_guest() for _ in range(4)]
    with open_sockets(fast_server) as sockets:
        people = _sit_down(fast_server, guests, sockets)
        ids = [guest.id for guest in guests]
        game_id = start_game(db, ids[:3], spectators=ids[3:], expansion=MURALLAS)
        table = Table(game_id, sockets[:3], sockets[3], seed=9)

        def has_secrets(table: Table) -> bool:
            owns = [view["own"] for view in table.views.values()]
            goods = [len(own["resources"]) > 5 for own in owns]
            actions = [any(own["expansion"]["actions"].values()) for own in owns]
            drawn = any("action_drawn_hidden" in t for t in table.players[0].received)
            return table.phase["type"] == "main" and all([*goods, *actions, drawn])

        table.play_until(has_secrets)
        table.catch_up()
        for socket in table.players:
            socket.ping()
        return table, Replay(db, game_id, people[:3])


def test_the_search_finds_the_secrets_of_murallas(
    short_game: tuple[Table, Replay],
) -> None:
    """``audit`` compares each byte too. Here the second check has to find them alone, by
    the true state."""
    table, replay = short_game
    state = replay.states[table.seq]
    hands, deck = (state["expansion"][key] for key in ("hands", "deck"))

    def last(viewer: int | None) -> Any:
        socket = table.late[0] if viewer is None else table.players[viewer]
        texts = (json.loads(text) for text in reversed(socket.received))
        return next(message for message in texts if "events" in message)

    def search(viewer: int | None, message: Any) -> None:
        # A public part that was searched before is not searched again.
        replay.checked_public.clear()
        check_facts(replay, viewer, message, json.dumps(message), Counter())

    for viewer in (None, 0, 1, 2):
        search(viewer, last(viewer))  # The game itself is clean.

    def public(message: Any) -> Any:
        return message["view"]["public"]["expansion"]

    def own(message: Any) -> Any:
        return message["view"]["own"]

    # The event as the one who drew it got it.
    seq, seat, drawn = next(
        (seq, seat, event)
        for seq in range(1, len(replay.states))
        for seat in (0, 1, 2)
        for event in replay.events[seq][seat]
        if event["type"] == "expansion_secret"
    )
    wrong_numbers = {**public(last(0))["held"][1], "works": 9}
    leaks: dict[str, tuple[int | None, Callable[[Any], object]]] = {
        "the action cards of another": (
            0,
            lambda m: own(m)["expansion"].update(actions=hands[1]),
        ),
        "the goods of another": (
            0,
            lambda m: own(m).update(resources=state["players"][1]["resources"]),
        ),
        "cards for a spectator": (None, lambda m: m["view"].update(own=own(last(1)))),
        "all hands in the public part": (0, lambda m: public(m).update(hands=hands)),
        "what is left in the decks": (0, lambda m: public(m).update(deck=deck)),
        "the decks in place of their numbers": (
            2,
            lambda m: public(m).update(deck_left=deck),
        ),
        "a hand as cards that were played": (
            1,
            lambda m: public(m).update(played=hands[0]),
        ),
        "a wrong number of action cards": (
            None,
            lambda m: public(m)["held"].__setitem__(1, wrong_numbers),
        ),
        "the exact supply of a good": (
            0,
            lambda m: m["view"]["public"]["supply"].update(tile=7),
        ),
        "which action card another drew": (
            (seat + 1) % 3,
            lambda m: m.update(events=[drawn]),
        ),
        "the same for a spectator": (None, lambda m: m.update(events=[drawn])),
        "the same among the past moves": (
            (seat + 1) % 3,
            lambda m: m.update(recent=[{"seq": seq, "events": [drawn]}]),
        ),
    }
    missed = []
    for name, (viewer, plant) in leaks.items():
        message = last(viewer)
        clean = json.dumps(message)
        plant(message)
        assert json.dumps(message) != clean, f"nothing planted: {name}"
        try:
            search(viewer, message)
        except AssertionError:  # Leak is one, and so is a shape that is not allowed.
            continue
        missed.append(name)
    assert not missed
    # What a viewer sees must not change with the cards of others: here it would.
    mine = json.loads(json.dumps(last(0)["view"]))
    own({"view": mine})["resources"]["wood"] += 1
    with pytest.raises((Leak, AssertionError)):
        search(0, {**last(0), "view": mine})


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

    results = {r["seat"]: r["points"] for r in table.phase["results"]}
    assert results[table.phase["winner"]] >= 14  # R-MWIN-2
    game = host.client.get(f"/games/{table.game_id}").json()
    assert (game["status"], game["winner_seat"]) == ("finished", table.phase["winner"])
    assert {seat["seat"]: seat["points"] for seat in game["seats"]} == results

    replay = Replay(db, table.game_id, [])
    rows = db.fetch_all(
        "SELECT seat, move, entropy FROM game_moves WHERE game_id = %s ORDER BY seq",
        (table.game_id,),
    )
    moves = [(seat, move, bytes(entropy)) for seat, move, entropy in rows]
    counted = friends[0].client.get(f"/games/{table.game_id}/statistics").json()
    expected = count_from_states(replay.states, moves)
    assert {key: counted[key] for key in expected} == expected

    again = host.client.post(f"{path}/rematch")
    assert again.status_code == 200, again.text
    assert again.json()["settings"] == room["settings"]
    path = f"/rooms/{again.json()['room_id']}"
    for seat in (1, 2):
        assert host.client.put(f"{path}/seats/{seat}/bot", json={}).is_success
    assert host.client.post(f"{path}/start").status_code == 200
    ((expansion,),) = db.fetch_all(
        "SELECT expansion FROM games WHERE id = %s", (again.json()["room_id"],)
    )
    assert expansion == MURALLAS
