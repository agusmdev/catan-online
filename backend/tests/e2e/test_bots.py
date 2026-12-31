"""Bots in seats from the start (contracts/rules.md O-BOT, engine/README.md "Bots")."""

from __future__ import annotations

import json
import random
import time
from typing import TYPE_CHECKING, Any

import httpx
import pytest

from tests.e2e import engine
from tests.e2e.audit import Replay
from tests.e2e.helpers import guest_session, start_room
from tests.e2e.murallas import MURALLAS
from tests.e2e.player import cards
from tests.e2e.positions import position
from tests.e2e.sockets import SocketClient, contract, open_sockets
from tests.e2e.stack import PATIENCE_S
from tests.e2e.table import let_play, start_game, watch_game

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from tests.e2e.stack import Database, LiveServer

LEVELS = ("easy", "medium", "hard")


@pytest.fixture
def guest(
    quick_server: tuple[LiveServer, Database],
) -> Iterator[Callable[[], tuple[str, SocketClient]]]:
    """Factory: a signed-in socket and the id of its user."""
    server, _ = quick_server
    with (
        open_sockets(server) as sockets,
        httpx.Client(base_url=server.base_url, timeout=PATIENCE_S) as api,
    ):

        def _guest() -> tuple[str, SocketClient]:
            sockets.append(
                SocketClient(server.base_url, validate=False, max_queue=None)
            )
            return sockets[-1].hello(guest_session(api))["user_id"], sockets[-1]

        yield _guest


def start(db: Database, users: list[str | None], level: str, **options: Any) -> str:
    game_id = start_game(db, users, **options)
    db.execute(
        "UPDATE game_seats SET bot_level = %s WHERE game_id = %s AND user_id IS NULL",
        (level, game_id),
    )
    return game_id


@pytest.mark.parametrize(
    ("seats", "level"), [*((4, level) for level in LEVELS), (5, "medium"), (6, "hard")]
)
def test_bots_play_to_the_end(
    quick_server: tuple[LiveServer, Database], guest: Any, seats: int, level: str
) -> None:
    _play_to_the_end(quick_server, guest, seats, level)


@pytest.mark.parametrize("seats", [3, 4, 5, 6])
def test_bots_play_murallas_to_the_end(
    quick_server: tuple[LiveServer, Database], guest: Any, seats: int
) -> None:
    """Its games are longer, and what a bot does in the turn of another is in them."""
    _play_to_the_end(quick_server, guest, seats, "medium", expansion=MURALLAS)


def _play_to_the_end(
    quick_server: tuple[LiveServer, Database],
    guest: Any,
    seats: int,
    level: str,
    **options: Any,
) -> None:
    server, db = quick_server
    mark = server.log.mark()
    watcher_id, watcher = guest()
    game_id = start(db, [None] * seats, level, spectators=[watcher_id], **options)
    watcher.send(watch_game(game_id))
    watcher.receive("spectator_snapshot")
    let_play(db, game_id)

    # Some games of an expansion are several times as long as others.
    over = watcher.receive("game_over", timeout=300 if options else 100)

    assert over["outcome"]["ending"] == "won"
    # The watcher got every move once, in order, and only what everyone may see.
    replay = Replay(db, game_id, [])
    updates = []
    for text in watcher.received[1:]:
        contract("SpectatorGameMessage").validate(message := json.loads(text))
        if message["type"] == "spectator_update":
            updates.append(message)
    assert [update["seq"] for update in updates] == list(range(1, len(replay.states)))
    for update in updates:
        assert update["view"] == engine.view(replay.states[update["seq"]], None)
    assert db.fetch_one(
        "SELECT count(*) FILTER (WHERE origin <> 'bot'), count(*) = max(seq) "
        "FROM game_moves WHERE game_id = %s",
        (game_id,),
    ) == (0, True)
    assert not [e for e in server.log.events(mark) if e["level"] == "ERROR"]


@pytest.mark.parametrize("level", LEVELS)
def test_one_person_and_three_bots_play_to_the_end(
    quick_server: tuple[LiveServer, Database], guest: Any, level: str
) -> None:
    server, db = quick_server
    mark = server.log.mark()
    user_id, socket = guest()
    game_id = start(db, [None, user_id, None, None], level, turn_seconds=60)
    socket.send(watch_game(game_id))
    message = socket.receive("seat_snapshot")
    assert message["players"][0] == {"type": "bot", "seat": 0, "level": level}
    rng = random.Random(7)
    number = 0
    while message["view"]["public"]["phase"]["type"] != "finished":
        view = message["view"]
        move = None
        if 1 in view["public"]["must_act"] or rng.random() < 0.5:
            move = engine.bot(view, rng.randbytes(8))
        if move is not None:
            number += 1
            socket.send(
                {
                    "type": "move",
                    "game_id": game_id,
                    "expected_seq": message["seq"],
                    "client_move_id": f"00000000-0000-4000-8000-{number:012}",
                    "move": move,
                }
            )
        # Its own move, one of a bot, or both: go on from the newest view.
        message = _newest(socket, message, sent=move is not None)
    endings = [m for m in map(json.loads, socket.received) if m["type"] == "game_over"]
    if not endings:
        endings = [socket.receive("game_over")]
    assert [over["outcome"]["ending"] for over in endings] == ["won"]
    assert [c["seat"] for c in message["clocks"]["seats"]] == []
    assert not [e for e in server.log.events(mark) if e["level"] == "ERROR"]


def _newest(socket: SocketClient, message: Any, *, sent: bool) -> Any:
    """Read until the answer to the move, or else the next update."""
    newest = message
    while True:
        got = socket.next()
        if got["type"] == "seat_update":
            assert got["seq"] == newest["seq"] + 1
            newest = got
            if not sent:
                return newest
        elif got["type"] == "move_accepted" and newest["seq"] >= got["seq"]:
            return newest
        elif got["type"] == "move_rejected":
            return newest


def test_a_bot_waits_for_answers_to_its_offer(
    quick_server: tuple[LiveServer, Database], guest: Any
) -> None:
    """Silence is a no after a while; when everybody answered it goes on at once."""
    _, db = quick_server
    user_id, socket = guest()
    state = position("main")
    terms = {"give": cards(wood=1), "get": cards(ore=1)}
    state["phase"]["trade"] = {
        "offer": {"type": "offer", **terms, "answers": []},
        "proposals": [],
    }
    game_id = start(db, [None, user_id, None, None], "medium", state=state, seq=1)
    db.execute(
        "INSERT INTO game_moves (game_id, seq, seat, origin, move, entropy, created_at) "
        """VALUES (%s, 1, 0, 'bot', '{"type": "offer_trade"}', '', now())""",
        (game_id,),
    )
    started = time.monotonic()
    socket.send(watch_game(game_id))
    socket.receive("seat_snapshot")

    def by_seat(seat: int) -> Any:
        return (
            lambda m: seat
            == db.fetch_one(
                "SELECT seat FROM game_moves WHERE game_id = %s AND seq = %s",
                (game_id, m["seq"]),
            )[0]
        )

    socket.receive("seat_update", by_seat(0))
    assert time.monotonic() - started > 0.25


def test_a_room_with_bots_becomes_a_game_that_goes_on(
    quick_server: tuple[LiveServer, Database],
) -> None:
    """From the room over HTTP to the first moves, with nothing stored by hand."""
    server, _ = quick_server
    with (
        open_sockets(server) as sockets,
        httpx.Client(base_url=server.base_url, timeout=PATIENCE_S) as api,
    ):
        token = guest_session(api)
        api.headers["Authorization"] = f"Bearer {token}"
        room = start_room(api)
        sockets.append(SocketClient(server.base_url))
        assert sockets[0].hello(token)["game_id"] == room["game_id"]
        sockets[0].send(watch_game(room["game_id"]))
        snapshot = sockets[0].receive("seat_snapshot")
        me = snapshot["view"]["seat"]
        assert [p["type"] for p in snapshot["players"]].count("bot") >= 2
        assert snapshot["players"][me]["control"] == {"type": "player"}

        origins = [m["origin"] for m in snapshot["recent"]]
        while len(origins) < 2:
            origins.append(sockets[0].receive("seat_update")["origin"])
        assert origins == ["bot", "bot"]
        assert api.post(f"/games/{room['game_id']}/leave").json() == {
            "game_id": room["game_id"],
            "ranked": False,
            "counts_as_loss": False,
        }
        # Free for another game at once.
        assert start_room(api)["game_id"] != room["game_id"]
