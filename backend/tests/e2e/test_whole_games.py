"""Whole games over real sockets, from the first roll to ``game_over``.

``make play-prove`` plays 1,000 of them (``whole_games.py``).
"""

from __future__ import annotations

import json
import time
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

import pytest

from tests.e2e import transcript
from tests.e2e.audit import Leak, Replay, audit
from tests.e2e.helpers import create_room, join_room, public_profile
from tests.e2e.sockets import SocketClient, contract, open_sockets
from tests.e2e.table import Table, start_game, watch_game
from tests.e2e.whole_games import Result, play_and_audit, told_by_time

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.e2e.helpers import Guest
    from tests.e2e.transcript import Viewer

    Edit = Callable[[str], str]
    from tests.e2e.stack import Database, LiveServer


def test_no_viewer_receives_what_they_may_not_know(
    fast_server: LiveServer, db: Database
) -> None:
    """Four players on the variable board. The next test has three on the fixed one."""
    result = play_and_audit(db, [fast_server.base_url], seed=3)

    # Hidden victory points and bluffs are in nearly every game, but not in all:
    # `whole_games.py` asks for them over many.
    for secret in ("hands", "thefts", "purchases"):
        assert result.at_stake[secret], result.at_stake


def sit_down(
    server: LiveServer, guests: list[Guest], sockets: list[SocketClient]
) -> list[dict[str, Any]]:
    """Open a socket for each guest, and return their public profiles."""
    people = [public_profile(guest.client, guest.session_id) for guest in guests]
    for guest, person in zip(guests, people, strict=True):
        since = time.time()
        sockets.append(SocketClient(server.base_url))
        sockets[-1].hello(guest.session_id)
        sockets[-1].script.append(transcript.welcome(person, None, since))
    return people


@pytest.fixture
def short_game(
    fast_server: LiveServer, db: Database, new_guest: Callable[..., Guest]
) -> Any:
    """What four players and a spectator received of a few moves, with a refused bluff
    and somebody who watched again. Then seat 3 leaves, watches as a stranger, and a bot
    plays on."""
    guests = [new_guest() for _ in range(5)]
    with open_sockets(fast_server) as sockets:
        people = sit_down(fast_server, guests, sockets)
        ids = [guest.id for guest in guests]
        game_id = start_game(db, ids[:4], spectators=ids[3:])
        table = Table(game_id, sockets[:4], sockets[4], seed=3)

        def has_bluffed(t: Table) -> bool:
            # Seat 3 leaves in the turn of somebody else, so that its bot waits.
            if t.phase["type"] != "main" or t.phase["turn"]["active"] == 3:
                return False
            # Chance brings the bluff, and 1 game in 100 ended without it: do not wait for it.
            is_late = t.phase["turn"]["number"] >= 8
            return bool(t.cancel_after_refusal) or (
                is_late and t.bluff(always_confirm=True)
            )

        table.play_until(has_bluffed)
        for viewer, socket in table.viewers.items():
            table.watch(viewer, socket)

        def come_back() -> SocketClient:
            sit_down(fast_server, guests[3:4], sockets)
            return sockets[-1]

        def leave_game(seat: int) -> None:
            left = guests[seat].client.post(f"/games/{game_id}/leave")
            assert left.is_success, left.text

        table.leave_game = leave_game
        table.leave(3, come_back)
        table.play_beside_a_bot(1)
        for socket in table.viewers.values():
            socket.ping()
        table.catch_up()
        yield table, Replay(db, game_id, people[:4])


# In place of a viewer: who left the game and watches again.
STRANGER = -1


def _edit(change: Callable[[dict[str, Any]], object]) -> Edit:
    """Change the message and write it again exactly as the server writes."""

    def edit(text: str) -> str:
        message = json.loads(text)
        change(message)
        return json.dumps(message, separators=(",", ":"))

    return edit


def test_the_search_finds_every_leak(short_game: Any) -> None:
    """A search that finds nothing proves nothing unless it can find something."""
    table, replay = short_game
    _, stranger = table.late

    def search(
        viewer: Viewer = 0,
        kind: str = "",
        edit: Edit = lambda text: text,
        extra: str | None = None,
        early: float = 0,
    ) -> None:
        """Audit a copy, with the last message of a kind changed or one more added."""
        copies = []
        for who, socket in table.sockets:
            texts, arrived = list(socket.received), list(socket.arrived)
            if (socket is stranger) != (viewer == STRANGER):
                pass  # The one who left and came back is no other spectator.
            elif (who == viewer or viewer == STRANGER) and kind:
                last = max(i for i, text in enumerate(texts) if f'{kind}"' in text[:35])
                assert (changed := edit(texts[last])) != texts[last], "nothing planted"
                texts[last] = changed
            if extra and (socket is stranger if viewer == STRANGER else who == viewer):
                texts.insert(-3, extra)
                arrived.insert(-3, arrived[-3])
            if who is None:
                arrived = [at - early for at in arrived]
            copies.append(
                (
                    who,
                    SimpleNamespace(
                        received=texts, arrived=arrived, script=socket.script
                    ),
                )
            )
        audit(replay, copies, ["the token of a session"])

    search()  # The game itself is clean.

    def last(viewer: int, kind: str) -> Any:
        texts = table.players[viewer].received
        return json.loads(next(t for t in reversed(texts) if f'{kind}"' in t[:35]))

    other, past = last(1, "_update"), last(1, "_snapshot")["recent"]
    hand = "".join(str(n) for n in other["view"]["own"]["resources"].values())
    refusal = next(
        text
        for socket in table.players
        for text in socket.received
        if "move_rejected" in text[:35]
    )
    game_id = table.game_id
    reaction = {"type": "phrase", "key": "sorry"}
    said = {"type": "reaction", "game_id": game_id, "seat": 1, "reaction": reaction}
    told = {"type": "error", "code": "not_allowed", "about": "react"}
    update, shown = "_update", "_snapshot"

    def gone(message: dict[str, Any]) -> Any:
        return message["players"][3]

    leaks: dict[str, dict[str, Any]] = {
        "another seat's view": {
            "kind": update,
            "edit": _edit(lambda m: m.update(view=other["view"])),
        },
        "another seat's cards, for the spectator": {
            "viewer": None,
            "kind": update,
            "edit": _edit(lambda m: m["view"].update(own=other["view"]["own"])),
        },
        "another seat's events": {
            "kind": update,
            "edit": _edit(lambda m: m.update(events=past[0]["events"])),
        },
        "another seat's past moves": {
            "kind": shown,
            "edit": _edit(lambda m: m.update(recent=[*reversed(past)])),
        },
        "hidden points": {
            "kind": update,
            "edit": _edit(
                lambda m: m["view"]["public"]["players"][2].update(public_points=9)
            ),
        },
        "a gap in seq": {"kind": update, "edit": _edit(lambda m: m.update(seq=1))},
        "a hand in the time": {
            "kind": update,
            "edit": _edit(
                lambda m: m["clocks"].update(
                    server_time=m["clocks"]["server_time"] // 100_000 * 100_000
                    + int(hand)
                )
            ),
        },
        "a time of its own": {
            "kind": update,
            "edit": _edit(
                lambda m: m["clocks"].update(server_time=m["clocks"]["server_time"] - 1)
            ),
        },
        "a hand in a name": {
            "kind": shown,
            "edit": _edit(
                lambda m: m["players"][1]["player"].update(display_name=f"E2E {hand}")
            ),
        },
        "the order of keys": {
            "kind": update,
            "edit": lambda text: json.dumps(
                dict(reversed(json.loads(text).items())), separators=(",", ":")
            ),
        },
        "trailing spaces": {"kind": update, "edit": lambda text: text + "  "},
        "spaces inside": {
            "kind": update,
            "edit": lambda text: json.dumps(json.loads(text)),
        },
        "a key twice": {
            "kind": update,
            "edit": lambda text: text[:-1] + ',"seq":1' + text[-1],
        },
        "entropy": {
            "kind": update,
            "edit": _edit(lambda m: m.update(note=replay.entropy[3].hex())),
        },
        "the deck": {
            "kind": update,
            "edit": _edit(lambda m: m.update(deck=replay.states[-1]["deck"])),
        },
        "a token": {"kind": update, "edit": lambda t: t + "the token of a session"},
        "the refusal of another player": {"viewer": None, "extra": refusal},
        "an error after it": {"viewer": 2, "extra": json.dumps(told)},
        "a reaction after it": {"viewer": 2, "extra": json.dumps(said)},
        "why a bot plays": {
            "kind": "game_status",
            "edit": _edit(lambda m: gone(m)["control"].update(reason="idle")),
        },
        "the hand they left": {
            "viewer": None,
            "kind": "game_status",
            "edit": _edit(lambda m: gone(m).update(resources=int(hand))),
        },
        "who left, still connected": {
            "kind": "game_status",
            "edit": _edit(lambda m: gone(m).update(connected=True)),
        },
        "an update for who left": {
            "viewer": 3,
            "extra": table.players[0].received[-2],
        },
        "their old cards, when they come back": {
            "viewer": STRANGER,
            "kind": shown,
            "edit": _edit(lambda m: m["view"].update(own=other["view"]["own"])),
        },
        "the bot's cards": {
            "viewer": STRANGER,
            "kind": update,
            "edit": _edit(lambda m: m["view"].update(own=other["view"]["own"])),
        },
        "moves that spectators see too early": {"early": 0.5},
        "a status after it": {
            "viewer": 2,
            "extra": json.dumps(last(2, "game_status")),
        },
    }
    for name, leak in leaks.items():
        with pytest.raises(Leak):
            search(**leak)
            pytest.fail(f"not found: {name}")


def test_a_delay_after_a_refused_bluff_is_found() -> None:
    fast, slow = [0.02] * 20, [0.12] * 20
    assert told_by_time(Result(after_refusal=fast, after_nothing=fast)) == []
    assert told_by_time(Result(after_refusal=slow, after_nothing=fast))


def _start_from_a_room(guests: list[Guest]) -> str:
    """Everybody goes in with the code and says that they are ready."""
    host, *friends = guests
    room = create_room(
        host.client, players=len(guests), board="fixed", turn_seconds=None
    )
    path = f"/rooms/{room['room_id']}"
    for friend in friends:
        join_room(friend.client, room)
        assert friend.client.put(f"{path}/ready", json={"ready": True}).is_success
    started = host.client.post(f"{path}/start")
    assert started.is_success, started.text
    return str(started.json()["game_id"])


def test_a_game_from_the_room_to_the_end(
    fast_server: LiveServer, db: Database, new_guest: Callable[..., Guest]
) -> None:
    guests = [new_guest() for _ in range(3)]
    with open_sockets(fast_server) as sockets:
        sit_down(fast_server, guests, sockets)
        game_id = _start_from_a_room(guests)
        # Now, because two guests with the same avatar do not keep it in one room.
        people = [public_profile(guest.client, guest.session_id) for guest in guests]
        table = Table(game_id, list(sockets), seed=11)

        assert table.play_to_the_end()
        endings = [socket.receive("game_over") for socket in table.players]

        assert (
            endings
            == [
                {
                    "type": "game_over",
                    "game_id": table.game_id,
                    "outcome": {
                        "ending": "won",
                        "ratings": [],
                        "rematch_room_id": None,
                    },
                }
            ]
            * 3
        )
        results = {r["seat"]: r["points"] for r in table.phase["results"]}
        winner = table.phase["winner"]
        # The public result over HTTP is the same.
        game = guests[0].client.get(f"/games/{table.game_id}").json()
        assert (game["status"], game["winner_seat"]) == ("finished", winner)
        assert {seat["seat"]: seat["points"] for seat in game["seats"]} == results
        places = {seat["seat"]: seat["place"] for seat in game["seats"]}
        assert places[winner] == 1
        assert sorted(places.values())[1] == 2
        assert (game["awaited_seats"], game["seq"]) == ([], table.seq)

        tokens = [guest.session_id for guest in guests]
        for socket in table.players:
            socket.ping()
        audit(Replay(db, game_id, people), table.sockets, tokens)

        # The end stays there for who comes back, and nothing can be added to it.
        sockets[1].send(watch_game(table.game_id))
        snapshot = sockets[1].receive("seat_snapshot")
        contract("ServerSeatSnapshot").validate(snapshot)
        assert snapshot["outcome"] == endings[0]["outcome"]
        assert len(snapshot["recent"]) == 30
        rejection = table.refuse(winner, {"type": "end_turn"})
        assert rejection["error"]["code"] == "game_finished"
        sockets.append(SocketClient(fast_server.base_url))
        assert sockets[-1].hello(guests[0].session_id)["game_id"] is None

        # Neither tokens nor hidden cards are in the server's log.
        log = "\n".join(fast_server.log.lines())
        assert all(guest.session_id not in log for guest in guests)
        assert '"deck"' not in log
        assert '"resources"' not in log
