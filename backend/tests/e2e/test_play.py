"""Follow and play a game over the socket (contracts/socket.md).

Every test uses real sockets, the real engine and a real database. ``deal`` starts a game
that the engine made, because the interesting positions are far from the first move.
"""

from __future__ import annotations

import json
import socket as socket_module
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING, Any

import psycopg
import pytest

from tests.e2e import engine
from tests.e2e.helpers import create_game, drop_server_connections
from tests.e2e.player import cards
from tests.e2e.positions import position
from tests.e2e.sockets import SocketClient, open_sockets
from tests.e2e.stack import BACKEND_DIR, LiveServer
from tests.e2e.table import Table, start_game, wait_for_spectators, watch_game

if TYPE_CHECKING:
    from collections.abc import Callable

    from tests.e2e.helpers import Guest
    from tests.e2e.stack import Database

    NewGuest = Callable[..., Guest]
    Deal = Callable[..., Table]

NOTHING = "00000000-0000-4000-8000-000000000100"


@pytest.fixture
def connect(fast_server: LiveServer) -> Any:
    """Factory: a signed-in socket on the server without a rate limit."""
    with open_sockets(fast_server) as sockets:

        def _connect(user: Guest, **options: Any) -> SocketClient:
            socket = SocketClient(fast_server.base_url, **options)
            sockets.append(socket)
            socket.hello(user.session_id)
            return socket

        yield _connect


@pytest.fixture
def deal(connect: Any, new_guest: NewGuest, db: Database) -> Deal:
    """Factory: a game with a socket in every seat; ``table.users`` are the people."""

    def _deal(state: Any = None, players: int = 4, **columns: Any) -> Table:
        users = [new_guest(f"Seat {seat}") for seat in range(players)]
        game_id = start_game(db, [user.id for user in users], state=state, **columns)
        table = Table(game_id, [connect(user) for user in users])
        table.users = users
        settle(table)
        return table

    return _deal


def settle(table: Table) -> None:
    """Forget the messages about who arrived."""
    for socket in table.viewers.values():
        socket.drain()


def legal_move(table: Table, seat: int, kind: str) -> dict[str, Any]:
    moves = engine.legal(table.views[seat])["moves"]
    return next(move for move in moves if move["type"] == kind)


def server_says(reason: str) -> dict[str, Any]:
    return {"type": "server", "reason": reason}


# --- Follow ------------------------------------------------------------------


def test_a_seat_gets_its_snapshot(deal: Deal) -> None:
    table = deal()

    again = table.watch(0, table.players[0])

    assert (again["seq"], again["ranked"], again["outcome"]) == (0, False, None)
    assert (again["view"]["type"], again["view"]["seat"]) == ("seat", 0)
    assert again["clocks"]["seats"] == []
    assert again["players"] == [
        {
            "type": "person",
            "seat": seat,
            "player": {
                "user_id": user.id,
                "display_name": f"Seat {seat}",
                "avatar": user.client.get("/users/me").json()["avatar"],
                "is_guest": True,
            },
            "connected": True,
            "control": {"type": "player"},
        }
        for seat, user in enumerate(table.users)
    ]


def test_games_that_cannot_be_watched_are_not_found(
    connect: Any, new_guest: NewGuest, db: Database
) -> None:
    user, others = new_guest(), [new_guest().id for _ in range(3)]
    # Spectators are only for private games, whatever the table says.
    ranked = start_game(db, others, kind="ranked", spectators=[user.id])
    not_allowed = start_game(db, others, spectators=[user.id], spectators_allowed=False)
    not_invited = start_game(db, others, spectators=others)
    lobby = create_game(db, user.id, status="lobby")
    closed = create_game(db, user.id, status="aborted")
    socket = connect(user)

    for target in (NOTHING, ranked, not_allowed, not_invited, lobby, closed):
        socket.send(watch_game(target))
        assert socket.next() == {"type": "error", "code": "not_found", "about": "watch"}


def test_a_player_who_left_is_like_anyone_else(deal: Deal, db: Database) -> None:
    table = deal()
    db.execute("UPDATE game_seats SET bot_reason = 'left' WHERE seat = 1")

    table.players[1].send(watch_game(table.game_id))

    assert table.players[1].next()["code"] == "not_found"
    table.players[1].send(table.message({"type": "roll_first"}))
    assert table.players[1].receive("move_rejected")["rejection"] == server_says(
        "not_a_player"
    )


def test_watching_something_else_or_nothing_stops_the_updates(deal: Deal) -> None:
    table = deal()
    follower = table.players[1]
    for target in ({"type": "watch", "target": None}, watch_game(NOTHING)):
        follower.send(target)
    follower.receive("error")
    table.left.add(1)
    del table.views[1]

    table.step()

    follower.send({"type": "ping"})
    assert follower.next() == {"type": "pong"}


def test_the_snapshot_has_the_latest_moves(deal: Deal) -> None:
    table = deal()
    table.play_until(lambda t: t.seq > 35)
    updates = [json.loads(text) for text in table.players[1].received]
    log = [
        {key: update[key] for key in ("seq", "origin", "events")}
        for update in updates
        if update["type"] == "seat_update"
    ]

    assert table.watch(1, table.players[1])["recent"] == log[-30:]


# --- Moves -------------------------------------------------------------------


def test_a_move_reaches_every_viewer_once(deal: Deal) -> None:
    table = deal()
    message = table.play(2, {"type": "roll_first"})

    for viewer, socket in table.viewers.items():
        assert socket.is_quiet(), viewer
        assert (message["client_move_id"] in "".join(socket.received)) == (viewer == 2)


def test_a_refused_move_reaches_only_its_sender(deal: Deal) -> None:
    table = deal(position("main"))

    rejection = table.refuse(1, {"type": "end_turn"})

    assert rejection == {
        "type": "rules",
        "error": {"code": "seat_may_not_act", "rule": "R-TURN-6"},
    }
    for socket in table.viewers.values():
        assert socket.is_quiet()
    assert table.watch(0, table.players[0])["seq"] == 0


def test_a_rule_of_caravanas_refuses_a_move_by_its_name(deal: Deal) -> None:
    """CF-LAN-2: too many cards, and then a second bid. The player must get an answer."""
    examples = BACKEND_DIR.parent / "contracts/examples/engine/State"
    state = json.loads((examples / "caravanas_lanterns_bid.json").read_text())
    variants = {"chronicles": True, "gentle_robber": False, "harbour_guild": False}
    expansion = {"type": "caravanas", "scenario": "lanterns", "variants": variants}
    table = deal(state, expansion=expansion)

    def bid(**hand: int) -> dict[str, Any]:
        move = {"type": "place_bid", "cards": cards(**hand)}
        return {"type": "expansion", "move": {"type": "caravanas", "move": move}}

    refused = {"code": "not_enough_cards", "rule": "CF-LAN-2"}
    assert table.refuse(0, bid(ore=5)) == {"type": "rules", "error": refused}
    table.play(0, bid())
    late = {"code": "seat_may_not_act", "rule": "CF-LAN-2"}
    assert table.refuse(0, bid()) == {"type": "rules", "error": late}


def test_a_bluff_stays_a_secret(deal: Deal) -> None:
    """O-TRADE-10: the others cannot tell that the offer could not be paid."""
    state = position("main", seat_0=cards(ore=1), seat_1=cards(wheat=1))
    table = deal(state)
    terms = {"give": cards(wood=1), "get": cards(wheat=1)}
    table.play(0, {"type": "offer_trade", **terms})
    turn = table.phase["turn"]["number"]
    table.play(1, {"type": "accept_trade", "turn": turn, **terms})

    rejection = table.refuse(0, {"type": "confirm_trade", "seat": 1, **terms})

    assert rejection["error"] == {"code": "not_enough_cards", "rule": "O-TRADE-6"}
    for socket in table.viewers.values():
        assert socket.is_quiet()


def test_a_repeated_move_gets_the_same_answer(deal: Deal, db: Database) -> None:
    table = deal(position("main"))
    refused = table.message({"type": "roll_dice"})
    table.players[0].send(refused)
    no = table.players[0].receive("move_rejected")
    accepted = table.play(0, {"type": "end_turn"})
    settle(table)

    # Much later, when neither would get this answer as a new move.
    table.step()
    for message, answer in (
        (refused, no),
        (
            accepted,
            {
                "type": "move_accepted",
                "game_id": table.game_id,
                "client_move_id": accepted["client_move_id"],
                "seq": 1,
            },
        ),
    ):
        table.players[0].send(message)
        assert table.players[0].next() == answer
        table.players[0].send({**message, "move": {"type": "buy_development"}})
        reused = table.players[0].next()
        assert reused["rejection"] == server_says("id_reused")
        # `id_reused` is not stored: the first answer stays.
        table.players[0].send(message)
        assert table.players[0].next() == answer
    assert all(socket.is_quiet() for socket in table.players)
    assert db.fetch_one("SELECT count(*) FROM game_moves") == (2,)


def test_answers_survive_a_restart(
    fast_server: LiveServer, deal: Deal, db: Database
) -> None:
    table = deal(position("main"))
    refused = table.message({"type": "roll_dice"})
    table.players[1].send(refused)
    no = table.players[1].receive("move_rejected")
    accepted = table.play(0, {"type": "end_turn"})
    before = table.watch(2, table.players[2])

    restarted = LiveServer(fast_server.env)
    restarted.start()
    try:
        sockets = [SocketClient(restarted.base_url) for _ in table.users]
        for socket, user in zip(sockets, table.users, strict=True):
            welcome = socket.hello(user.session_id)
            assert welcome["game_id"] == table.game_id
        sockets[0].send(accepted)
        assert sockets[0].next()["seq"] == 1
        sockets[1].send(refused)
        assert sockets[1].next() == no
        table.players = sockets
        for seat, socket in enumerate(sockets):
            after = table.watch(seat, socket)
            assert after["seq"] == 1
            assert after["recent"] == []  # Events are not stored.
            if seat == 2:
                assert after["view"] == before["view"]
        settle(table)
        table.step()
        assert table.seq == 2
        for socket in sockets:
            socket.close()
    finally:
        restarted.stop()


def test_a_move_without_a_seat_is_refused(
    deal: Deal, connect: Any, new_guest: NewGuest, db: Database
) -> None:
    table = deal()
    user = new_guest()
    lobby = create_game(db, user.id, status="lobby")
    socket = connect(user)
    for game_id in (table.game_id, NOTHING, lobby):
        message = table.message({"type": "roll_first"}, game_id=game_id)
        socket.send(message)
        assert socket.next() == {
            "type": "move_rejected",
            "game_id": game_id,
            "client_move_id": message["client_move_id"],
            "rejection": server_says("not_a_player"),
        }


def test_strangers_do_not_wait_for_a_game(
    deal: Deal, connect: Any, new_guest: NewGuest, db: Database
) -> None:
    """Who has no seat is refused without the lock of the game, or a crowd of them could
    hold up those who play."""
    table = deal()
    ranked = start_game(db, [new_guest().id for _ in range(3)], kind="ranked")
    stranger = new_guest()
    socket = connect(stranger)
    with psycopg.connect(db.url) as blocker:
        blocker.execute("SELECT 1 FROM games FOR UPDATE")
        socket.send(table.message({"type": "roll_first"}))
        assert socket.next()["rejection"] == server_says("not_a_player")
        socket.send(watch_game(ranked))
        assert socket.next() == {"type": "error", "code": "not_found", "about": "watch"}
        left = stranger.client.post(f"/games/{table.game_id}/leave")
        assert left.status_code == 404


def test_a_move_needs_no_watch(deal: Deal, connect: Any) -> None:
    table = deal()
    socket = connect(table.users[0])
    socket.send(table.message({"type": "roll_first"}))
    assert socket.next()["type"] == "move_accepted"
    table.collect(1)


def test_a_stale_move_is_out_of_date_only_after_an_own_move(deal: Deal) -> None:
    table = deal()
    for seat in (1, 0):
        table.play(seat, {"type": "roll_first"})

    # Two others moved since seq 0, and that does not matter.
    table.players[2].send(table.message({"type": "roll_first"}, expected_seq=0))
    assert table.players[2].receive("move_accepted")["seq"] == 3
    table.collect(3)
    # Their own move does.
    stale = table.message({"type": "roll_first"}, expected_seq=0)
    table.players[2].send(stale)
    answer = table.players[2].receive("move_rejected")
    assert answer["rejection"] == server_says("out_of_date")
    # So does a number from the future.
    table.players[3].send(table.message({"type": "roll_first"}, expected_seq=4))
    answer = table.players[3].receive("move_rejected")
    assert answer["rejection"] == server_says("out_of_date")


def test_a_seat_played_by_a_bot_refuses_the_person(deal: Deal, db: Database) -> None:
    table = deal()
    db.execute("UPDATE game_seats SET bot_reason = 'idle' WHERE seat = 0")

    message = table.message({"type": "roll_first"})
    table.players[0].send(message)
    answer = table.players[0].receive("move_rejected")
    assert answer["rejection"] == server_says("bot_playing")

    # It is final: the same id gets it again, also when the person plays again.
    db.execute("UPDATE game_seats SET bot_reason = NULL")
    table.players[0].send(message)
    assert table.players[0].receive("move_rejected") == answer
    table.play(0, {"type": "roll_first"})


def test_a_stopped_game_takes_no_moves(deal: Deal, db: Database) -> None:
    table = deal()
    db.execute(
        "UPDATE games SET status = 'aborted', finished_at = now(), awaited_seats = '{}'"
    )

    assert table.refuse(0, {"type": "roll_first"}) == {
        "type": "rules",
        "error": {"code": "game_finished", "rule": "O-MOVE-1"},
    }
    assert table.watch(0, table.players[0])["outcome"] == {
        "ending": "stopped",
        "ratings": [],
        "rematch_room_id": None,
    }


@pytest.mark.parametrize("broken", ["state", "version"])
def test_a_broken_engine_stores_nothing(
    deal: Deal, db: Database, fast_server: LiveServer, broken: str
) -> None:
    table = deal()
    mark = fast_server.log.mark()
    good = db.fetch_one("SELECT state::text, rules_version FROM games")
    if broken == "state":
        db.execute("""UPDATE games SET state = '{"rules_version": 1}'""")
    else:
        db.execute("UPDATE games SET rules_version = 99")
    message = table.message({"type": "roll_first"})

    table.players[0].send(message)
    answer = table.players[0].receive("move_rejected")
    assert answer["rejection"] == server_says("server_error")
    table.players[1].send(watch_game(table.game_id))
    assert table.players[1].receive("error") == {
        "type": "error",
        "code": "server_error",
        "about": "watch",
    }

    fast_server.log.wait_for(lambda e: e.get("alert") == "engine_fault", since=mark)
    assert db.fetch_one("SELECT count(*) FROM game_moves") == (0,)
    assert db.fetch_one("SELECT count(last_rejection) FROM game_seats") == (0,)
    # The same message counts once the engine works again (WS-MOVE-8).
    db.execute("UPDATE games SET state = %s, rules_version = %s", good)
    table.players[0].send(message)
    assert table.players[0].receive("move_accepted")["seq"] == 1


def test_an_outage_is_not_a_final_answer(
    open_socket: Any, new_guest: NewGuest, db: Database
) -> None:
    users = [new_guest() for _ in range(3)]
    game_id = start_game(db, [user.id for user in users])
    table = Table(game_id, [open_socket(user) for user in users])
    settle(table)
    message = table.message({"type": "roll_first"})

    with drop_server_connections(db, users[0].client):
        table.players[0].send(message)
        answer = table.players[0].receive("move_rejected")
        assert answer["rejection"] == server_says("server_error")

    table.players[0].send(message)
    assert table.players[0].receive("move_accepted")["seq"] == 1


def test_a_stored_move_that_nobody_heard_of_is_shown(deal: Deal, db: Database) -> None:
    """The connection to the database breaks during the commit: the move is there, but
    the server cannot know, and says that it failed (WS-WATCH-4)."""
    table = deal()
    message = table.message({"type": "roll_first"})
    (state,) = db.fetch_one("SELECT state FROM games")
    after = engine.apply(state, 0, message["move"], bytes(8))["state"]
    db.execute(
        "INSERT INTO game_moves "
        "(game_id, seq, seat, origin, client_move_id, move, entropy, created_at) "
        "VALUES (%s, 1, 0, 'player', %s, %s, %s, now())",
        (
            table.game_id,
            message["client_move_id"],
            json.dumps(message["move"]),
            bytes(8),
        ),
    )
    db.execute("UPDATE games SET seq = 1, state = %s", (json.dumps(after),))

    table.players[0].send(message)

    assert table.players[0].receive("move_accepted")["seq"] == 1
    for seat, socket in enumerate(table.players):
        snapshot = socket.receive("seat_snapshot")
        assert (snapshot["seq"], snapshot["recent"]) == (1, [])
        assert snapshot["view"] == engine.view(after, seat)


# --- Races -------------------------------------------------------------------


def _all_at_once(sends: list[tuple[SocketClient, dict[str, Any]]]) -> None:
    with ThreadPoolExecutor(len(sends)) as pool:
        list(pool.map(lambda pair: pair[0].send(pair[1]), sends))


def _answers(table: Table, seats: list[int]) -> list[int]:
    return sorted(table.players[seat].receive("move_accepted")["seq"] for seat in seats)


def test_two_moves_of_one_seat_at_once_count_once(deal: Deal, connect: Any) -> None:
    table = deal(position("main"))
    sockets = [connect(table.users[0]) for _ in range(3)]

    _all_at_once([(s, table.message({"type": "end_turn"})) for s in sockets])

    answers = [socket.next() for socket in sockets]
    assert sorted(answer["type"] for answer in answers) == [
        "move_accepted",
        "move_rejected",
        "move_rejected",
    ]
    for answer in answers:
        if answer["type"] == "move_rejected":
            assert answer["rejection"] == server_says("out_of_date")
    table.collect(1)
    assert all(socket.is_quiet() for socket in table.players)


def test_one_move_sent_twice_at_once_counts_once(deal: Deal, connect: Any) -> None:
    table = deal(position("main"))
    sockets = [connect(table.users[0]) for _ in range(3)]
    message = table.message({"type": "end_turn"})

    _all_at_once([(socket, message) for socket in sockets])

    assert [socket.next()["seq"] for socket in sockets] == [1, 1, 1]
    table.collect(1)
    assert all(socket.is_quiet() for socket in table.players)


def test_four_discards_at_once(deal: Deal) -> None:
    state = position("main")
    state["phase"] = {
        "type": "discard",
        "turn": state["phase"]["turn"],
        "dice": [3, 4],
        "pending": [0, 1, 2, 3],
    }
    table = deal(state)
    half = {"type": "discard", "cards": cards(wood=2, brick=2, wool=1)}

    _all_at_once([(socket, table.message(half)) for socket in table.players])

    order = []
    for seq in range(1, 5):
        seats = {u["events"][0]["seat"] for u in table.collect(seq).values()}
        assert len(seats) == 1, "the viewers saw different orders"
        order += seats
    assert sorted(order) == [0, 1, 2, 3]
    assert _answers(table, [0, 1, 2, 3]) == [1, 2, 3, 4]
    assert table.phase["type"] == "move_robber"


def test_three_crossing_trade_answers(deal: Deal) -> None:
    table = deal(position("main"))
    terms = {"give": cards(wood=1), "get": cards(ore=1)}
    table.play(0, {"type": "offer_trade", **terms})
    answer = {"turn": table.phase["turn"]["number"], **terms}
    saw = table.seq

    # All three saw the same position, and all three count.
    _all_at_once(
        [
            (table.players[1], table.message({"type": "accept_trade", **answer})),
            (table.players[2], table.message({"type": "decline_trade", **answer})),
            (table.players[3], table.message({"type": "accept_trade", **answer})),
        ]
    )

    for seq in (saw + 1, saw + 2, saw + 3):
        table.collect(seq)
    assert _answers(table, [1, 2, 3]) == [saw + 1, saw + 2, saw + 3]
    assert table.phase["trade"]["offer"]["answers"] == [
        {"seat": 1, "accepted": True},
        {"seat": 2, "accepted": False},
        {"seat": 3, "accepted": True},
    ]


def test_an_answer_to_a_closed_offer_is_refused(deal: Deal) -> None:
    """The example "Crossing answers" of the contract."""
    table = deal(position("main"))
    terms = {"give": cards(wood=1), "get": cards(ore=1)}
    table.play(0, {"type": "offer_trade", **terms})
    late = table.message(
        {"type": "accept_trade", "turn": table.phase["turn"]["number"], **terms}
    )
    table.play(0, {"type": "end_turn"})

    table.players[3].send(late)
    rejection = table.players[3].receive("move_rejected")["rejection"]
    assert rejection["type"] == "rules"
    assert rejection["error"]["code"] in ("wrong_phase", "illegal_target")


# --- Tabs and lost connections -----------------------------------------------


def _connected(message: dict[str, Any]) -> list[bool]:
    return [player["connected"] for player in message["players"]]


def test_the_newest_tab_plays(deal: Deal, connect: Any) -> None:
    table = deal()
    old, new = table.players[0], connect(table.users[0])

    table.watch(0, new)

    assert old.closing() == {
        "type": "closing",
        "reason": "replaced",
        "action": "stop",
        "retry_after_ms": 0,
    }
    # Nobody else noticed: the seat was never empty.
    for seat in (1, 2, 3):
        assert table.players[seat].is_quiet()
    table.play(0, {"type": "roll_first"})


def test_a_lost_connection_and_a_new_watch(deal: Deal, connect: Any) -> None:
    table = deal()
    lost, others = table.players[0], table.players[1:]
    lost.socket.socket.shutdown(socket_module.SHUT_RDWR)
    for other in others:
        assert _connected(other.receive("game_status")) == [False, True, True, True]
    # The rest of the table plays on.
    table.players[1].send(table.message({"type": "roll_first"}))
    for other in others:
        other.receive("seat_update")

    snapshot = table.watch(0, connect(table.users[0]))

    assert snapshot["seq"] == 1
    assert [move["seq"] for move in snapshot["recent"]] == [1]
    assert _connected(snapshot) == [True] * 4
    for other in others:
        status = other.receive("game_status")
        assert (_connected(status), status["seq"]) == ([True] * 4, 1)


def test_a_sixth_socket_spares_the_ones_that_play(deal: Deal, connect: Any) -> None:
    table = deal()
    idle = connect(table.users[0])
    more = [connect(table.users[0]) for _ in range(4)]

    assert idle.closing()["reason"] == "replaced"
    table.play(0, {"type": "roll_first"})
    for socket in more:
        socket.send({"type": "ping"})
        assert socket.next() == {"type": "pong"}


def test_a_slow_receiver_is_cut_and_the_others_play_on(
    deal: Deal, connect: Any, new_guest: NewGuest, fast_server: LiveServer
) -> None:
    watcher = new_guest()
    table = deal(spectators=[watcher.id])
    for _ in range(30):  # With a full event log a snapshot is 3 times as big.
        table.step()
    wait_for_spectators()
    # A small window and a queue of 1: the network holds little, and nobody reads it.
    raw = socket_module.socket()
    raw.setsockopt(socket_module.SOL_SOCKET, socket_module.SO_RCVBUF, 4096)
    raw.connect(("127.0.0.1", fast_server.port))
    # Without pings, as in a browser: the server cannot answer one while it is stuck.
    slow = connect(
        watcher,
        sock=raw,
        compression=None,
        max_queue=1,
        validate=False,
        ping_interval=None,
    )
    mark = fast_server.log.mark()
    for _ in range(1000):  # It asks for far more than 1 MB.
        slow.send(watch_game(table.game_id))

    table.step()

    fast_server.log.wait_for(
        lambda event: event["message"] == "socket_too_slow", since=mark, timeout=60
    )
    assert slow.closing() == {
        "type": "closing",
        "reason": "too_slow",
        "action": "reconnect",
        "retry_after_ms": 0,
    }
    # It got what the network had taken, not what was still waiting in the server.
    assert len(slow.received) < 1000
    table.step()


# --- Talk, and the seat of a person who plays --------------------------------


@pytest.mark.parametrize("players", [4, 6])
def test_a_reaction_reaches_everyone(deal: Deal, players: int) -> None:
    table = deal(players=players)
    reaction = {"type": "phrase", "key": "nice_move"}
    message = {"type": "react", "game_id": table.game_id, "reaction": reaction}

    table.players[2].send(message)

    for socket in table.viewers.values():
        assert socket.next() == {
            "type": "reaction",
            "game_id": table.game_id,
            "seat": 2,
            "reaction": reaction,
        }
    table.players[2].send(message)
    assert table.players[2].next() == {
        "type": "error",
        "code": "rate_limited",
        "about": "react",
    }
    assert table.players[1].is_quiet()


@pytest.mark.parametrize("kind", ["react", "resume_play"])
def test_only_a_seat_that_watches_may_talk_or_resume(
    deal: Deal, connect: Any, kind: str
) -> None:
    table = deal()
    message: dict[str, Any] = {"type": kind, "game_id": table.game_id}
    if kind == "react":
        message["reaction"] = {"type": "emote", "key": "laugh"}

    not_watching = connect(table.users[0])
    elsewhere = table.players[1]
    for socket, game_id in (
        (not_watching, table.game_id),
        (elsewhere, str(uuid.uuid4())),
    ):
        socket.send({**message, "game_id": game_id})
        assert socket.next() == {"type": "error", "code": "not_allowed", "about": kind}


def test_resume_play_changes_nothing_for_who_already_plays(deal: Deal) -> None:
    table = deal()
    table.players[0].send({"type": "resume_play", "game_id": table.game_id})
    status = table.players[0].next()
    assert (status["type"], status["seq"]) == ("game_status", 0)
    assert status["players"][0]["control"] == {"type": "player"}
    assert table.players[1].is_quiet()
