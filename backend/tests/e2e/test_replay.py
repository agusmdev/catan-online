"""Statistics and replay of finished games: exact, and only for who may see them."""

from __future__ import annotations

import json
import socket
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING, Any

import httpx
import pytest

from tests.e2e import engine
from tests.e2e.audit import Replay
from tests.e2e.helpers import assert_error, create_game, guest_session
from tests.e2e.past_games import (
    RECORDED_GAMES,
    count_from_states,
    origin_of,
    play_a_game,
    replay_a_recorded_game,
    store,
)
from tests.e2e.stack import (
    BACKEND_DIR,
    PATIENCE_S,
    server_environment,
)
from tests.e2e.table import let_play, start_game

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator
    from pathlib import Path

    from tests.e2e.helpers import Guest
    from tests.e2e.past_games import (
        PastGame,
    )
    from tests.e2e.stack import Database, LiveServer, ServerLogView

PAGES = ("statistics", "replay")


@pytest.fixture(scope="module")
def past() -> PastGame:
    """One whole game of four bots, for all tests of this file."""
    return play_a_game(seed=5)


def read_replay(client: httpx.Client, game_id: str, size: int = 100) -> tuple[Any, str]:
    """Step through the whole replay as a browser does. Return what is said about it,
    and the exact text of all its steps."""
    texts: list[str] = []
    first, last = 0, 0
    about: Any = None
    while first <= last:
        response = client.get(
            f"/games/{game_id}/replay", params={"from_seq": first, "limit": size}
        )
        assert response.status_code == 200, response.text
        body = response.json()
        steps = body.pop("steps")
        assert about in (None, body)
        assert [step["seq"] for step in steps] == list(
            range(first, min(first + size, body["last_seq"] + 1))
        )
        texts.append(response.text.partition('"steps":[')[2].removesuffix("]}"))
        about, last = body, body["last_seq"]
        first += size
    return about, ",".join(texts)


def expected_steps(game: PastGame, seat: int | None) -> str:
    return ",".join(
        json.dumps(
            {
                "seq": seq,
                "origin": origin_of(seq) if seq else None,
                "events": game.events(seq, seat),
                "view": engine.view(state, seat),
            },
            separators=(",", ":"),
        )
        for seq, state in enumerate(game.states)
    )


def test_every_reader_gets_exactly_what_they_may_see(
    past: PastGame, db: Database, new_guest: Callable[..., Guest]
) -> None:
    """Byte for byte: their own cards, nobody else's, and no entropy."""
    one, two, left, stranger = (new_guest() for _ in range(4))
    game_id = store(db, past, [one.id, None, two.id, left.id], kind="ranked")
    db.execute(
        "UPDATE game_seats SET bot_reason = 'left', outcome = 'abandoned' "
        "WHERE game_id = %s AND seat = 3",
        (game_id,),
    )
    for reader, seat in ((one, 0), (two, 2), (left, None), (stranger, None)):
        about, text = read_replay(reader.client, game_id)
        assert about == {
            "game_id": game_id,
            "rules_version": 1,
            "seat": seat,
            "last_seq": len(past.moves),
        }
        assert text == expected_steps(past, seat)

    replay = one.client.get(f"/games/{game_id}/replay").json()
    assert len(replay["steps"]) == 50
    after = f"/games/{game_id}/replay?from_seq={len(past.moves) + 1}"
    assert one.client.get(after).json()["steps"] == []


@pytest.mark.parametrize(
    ("seed", "players", "mode"),
    [(5, 4, "variable"), (11, 3, "fixed"), (12, 4, "fixed"), (13, 3, "variable")],
)
def test_the_numbers_are_those_of_the_moves(
    past: PastGame,
    db: Database,
    new_guest: Callable[..., Guest],
    seed: int,
    players: int,
    mode: str,
) -> None:
    game = past if seed == 5 else play_a_game(seed, players, mode)
    guest = new_guest()
    game_id = store(db, game, [guest.id, *[None] * (players - 1)])

    response = guest.client.get(f"/games/{game_id}/statistics")

    assert response.status_code == 200, response.text
    body = response.json()
    match = guest.client.get(f"/users/{guest.id}/games").json()["items"][0]
    assert body.pop("game") == match["game"]
    assert body.pop("duration_seconds") == 20 * 60 + 30
    assert body == count_from_states(game.states, game.moves)
    # And what no count can get wrong: no card appears or vanishes.
    end = game.states[-1]["players"]
    assert max(seat["points"]["total"] for seat in body["seats"]) >= 10
    assert sum(seat["stolen"] - seat["lost_to_theft"] for seat in body["seats"]) == 0
    assert len(end) == len(body["seats"]) == players


@pytest.mark.parametrize("name", [f"{number:02}.json" for number in range(1, 11)])
def test_the_recorded_games_end_as_recorded(
    db: Database, new_guest: Callable[..., Guest], name: str
) -> None:
    """The games of contracts/games, with every card, both awards and all the ports."""
    end = json.loads((RECORDED_GAMES / name).read_text(encoding="utf-8"))["end"]
    game = replay_a_recorded_game(name)
    guest = new_guest()
    game_id = store(db, game, [guest.id, *[None] * (len(end["players"]) - 1)])

    _, text = read_replay(guest.client, game_id)
    numbers = guest.client.get(f"/games/{game_id}/statistics").json()

    assert text == expected_steps(game, 0)
    last = json.loads(f"[{text}]")[-1]["view"]
    for part in ("board", "robber", "buildings", "roads", "longest_road"):
        assert last["public"][part] == end[part], part
    assert last["public"]["largest_army"] == end["largest_army"]
    phase = last["public"]["phase"]
    assert phase["type"] == end["phase"]["type"] == "finished"
    assert phase["turn"]["active"] == end["phase"]["turn"]["active"]
    assert last["own"]["resources"] == end["players"][0]["resources"]
    counted = count_from_states(game.states, game.moves)
    assert {key: numbers[key] for key in counted} == counted


def test_a_game_that_the_server_played(
    quick_server: tuple[LiveServer, Database],
) -> None:
    """From the first roll to the end by the server's own bots; then the same states."""
    server, db = quick_server
    with httpx.Client(base_url=server.base_url, timeout=PATIENCE_S) as client:
        client.headers["Authorization"] = f"Bearer {guest_session(client)}"
        game_id = start_game(db, [None] * 3, kind="ranked")
        let_play(db, game_id)
        while client.get(f"/games/{game_id}/statistics").status_code == 404:
            time.sleep(0.2)

        about, text = read_replay(client, game_id)
        numbers = client.get(f"/games/{game_id}/statistics").json()

    real = Replay(db, game_id, [])
    steps = json.loads(f"[{text}]")
    assert about["last_seq"] == len(real.states) - 1
    assert [step["view"] for step in steps] == [
        engine.view(state, None) for state in real.states
    ]
    moves = db.fetch_all(
        "SELECT seat, move, entropy FROM game_moves WHERE game_id = %s ORDER BY seq",
        (game_id,),
    )
    counted = count_from_states(real.states, moves)
    assert {key: numbers[key] for key in counted} == counted


def test_nothing_before_the_end_and_nothing_for_strangers(
    past: PastGame, db: Database, new_guest: Callable[..., Guest], api: httpx.Client
) -> None:
    one, stranger = new_guest(), new_guest()
    seats = [one.id, None, None, None]
    running = {"status": "running", "finished_at": None, "winner_seat": None}
    going_on = store(db, past, seats, kind="ranked", **running)
    stopped = store(db, past, seats, status="aborted", winner_seat=None)
    room = create_game(db, one.id, status="lobby")
    private = store(db, past, seats)
    for page in PAGES:
        for game_id in (going_on, stopped, room):
            path = f"/games/{game_id}/{page}"
            assert_error(one.client.get(path), 409, "game_not_finished")
            assert_error(stranger.client.get(path), 404, "not_found")
        # Also after its player asked, when the server has it in memory.
        assert one.client.get(f"/games/{private}/{page}").is_success
        path = f"/games/{private}/{page}"
        detail = f"Game {private} not found"
        assert_error(stranger.client.get(path), 404, "not_found", detail)
        assert_error(api.get(path), 401, "http_error")


@pytest.fixture
def processes(
    database: Database, tmp_path: Path
) -> Iterator[tuple[str, Callable[[], list[Any]]]]:
    """The server as in production: three processes on one address. And what they log."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = str(probe.getsockname()[1])
    base_url = f"http://127.0.0.1:{port}"
    log = tmp_path / "log"
    with log.open("a") as output:
        supervisor = subprocess.Popen(
            [sys.executable, "-m", "app.modules.play.supervisor", "--port", port],
            cwd=BACKEND_DIR,
            env={**server_environment(database.url), "SERVER_PROCESSES": "3"},
            stdout=output,
            stderr=subprocess.STDOUT,
        )

    def events() -> list[Any]:
        lines = log.read_text().splitlines(keepends=True)
        whole = [li for li in lines if li.startswith("{") and li.endswith("\n")]
        return [json.loads(line)["record"] for line in whole]

    def known() -> int:
        try:
            return httpx.get(f"{base_url}/health", timeout=5).json()["processes"]
        except httpx.TransportError:
            return 0

    try:
        deadline = time.monotonic() + PATIENCE_S
        while known() < 3:
            assert time.monotonic() < deadline, "the processes did not start"
            time.sleep(0.1)
        yield base_url, events
    finally:
        supervisor.terminate()
        supervisor.wait(30)


def test_the_processes_share_the_work_and_nothing_else(
    past: PastGame,
    db: Database,
    new_guest: Callable[..., Guest],
    api: httpx.Client,
    processes: tuple[str, Callable[[], list[Any]]],
) -> None:
    """A game ends, and everybody opens its summary at once. It is counted one time, and
    each gets the bytes that one process alone gives them, or the same refusal."""
    base_url, events = processes
    one, two, left, stranger = (new_guest() for _ in range(4))
    game_id = store(db, past, [one.id, None, two.id, left.id])
    db.execute(
        "UPDATE game_seats SET bot_reason = 'left', outcome = 'abandoned' "
        "WHERE game_id = %s AND seat = 3",
        (game_id,),
    )
    numbers = f"/games/{game_id}/statistics"
    steps = f"/games/{game_id}/replay?from_seq=300&limit=20"

    def ask(guest: Guest | None, path: str) -> httpx.Response:
        # A connection of its own, so that any of the processes may get it.
        headers = {"Authorization": f"Bearer {guest.session_id}"} if guest else {}
        return httpx.get(base_url + path, headers=headers, timeout=PATIENCE_S)

    readers = [one, two, left, stranger, None] * 6
    together = threading.Barrier(len(readers))

    def ask_at_once(reader: Guest | None) -> httpx.Response:
        # To make a client takes longer than an answer. On a slow machine they would come
        # one after the other, and one process could serve them all.
        headers = {"Authorization": f"Bearer {reader.session_id}"} if reader else {}
        with httpx.Client(headers=headers, timeout=PATIENCE_S) as client:
            together.wait(PATIENCE_S)
            return client.get(base_url + numbers)

    with ThreadPoolExecutor(len(readers)) as crowd:
        answers = list(crowd.map(ask_at_once, readers))

    alone = one.client.get(numbers)
    assert alone.status_code == 200
    for reader, answer in zip(readers, answers, strict=True):
        if reader is None:
            assert_error(answer, 401, "http_error")
        elif reader is stranger:
            # Also when another process has already counted it.
            assert_error(answer, 404, "not_found", f"Game {game_id} not found")
        else:
            assert answer.content == alone.content

    def asked() -> set[int]:
        return {
            event["process"]["id"]
            for event in events()
            if event["message"] == "request_completed"
            and event["extra"]["path"] == numbers
        }

    # On a busy machine the first process to wake up may take the whole crowd.
    for _ in range(50):
        if len(asked()) > 1:
            break
        assert ask(two, numbers).content == alone.content
    assert len(asked()) > 1, "one process got all the requests"
    log = events()
    assert [event["message"] for event in log].count("game_played_again") == 1

    # The steps are not shared: they have hands. Each reader still gets only their own.
    for reader in (one, two, left) * 3:
        expected = reader.client.get(steps)
        assert expected.status_code == 200
        assert ask(reader, steps).content == expected.content
    assert ask(one, steps).content != ask(two, steps).content
    for _ in range(3):
        refused = ask(stranger, steps)
        assert_error(refused, 404, "not_found", f"Game {game_id} not found")


def test_a_replay_that_would_be_wrong_is_not_shown(
    past: PastGame,
    db: Database,
    new_guest: Callable[..., Guest],
    server_log: ServerLogView,
) -> None:
    """An engine that is gone, and moves that no longer give the stored end."""
    guest = new_guest()
    seats = [guest.id, None, None, None]
    old = store(db, past, seats, rules_version=99)
    short = store(db, past, seats)
    other = store(db, past, seats)
    db.execute(
        "DELETE FROM game_moves WHERE game_id = %s AND seq = %s",
        (short, len(past.moves)),
    )
    db.execute(
        "UPDATE game_moves SET entropy = %s WHERE game_id = %s "
        "AND seq = (SELECT min(seq) FROM game_moves WHERE game_id = %s "
        "AND move->>'type' = 'roll_dice')",
        (bytes(8), other, other),
    )
    for game_id in (old, short, other):
        for page in PAGES * 2:
            response = guest.client.get(f"/games/{game_id}/{page}")
            assert_error(response, 409, "replay_not_available")
        # The game itself is still in the history.
        assert guest.client.get(f"/games/{game_id}").is_success

    # Only of these games: a bot may still have played one of the last test when its
    # tables were emptied.
    mine = (old, short, other)
    alerts = [
        event
        for event in server_log.events()
        if event.get("alert") and event["game_id"] in mine
    ]
    assert [(event["alert"], event["game_id"]) for event in alerts] == [
        ("replay_differs", short),
        ("replay_differs", other),
    ]


@pytest.mark.parametrize("params", [{"from_seq": -1}, {"limit": 0}, {"limit": 101}])
def test_invalid_steps_are_rejected(
    new_guest: Callable[..., Guest], params: dict[str, int]
) -> None:
    path = "/games/00000000-0000-4000-8000-000000000000/replay"
    response = new_guest().client.get(path, params=params)
    assert_error(response, 422, "validation_error")


def test_a_large_replay_is_compressed_only_for_who_accepts_it(
    past: PastGame, db: Database, new_guest: Callable[..., Guest]
) -> None:
    guest = new_guest()
    path = f"/games/{store(db, past, [guest.id, None, None, None])}/replay?limit=100"

    small = guest.client.get(path, headers={"accept-encoding": "gzip"})
    plain = guest.client.get(path, headers={"accept-encoding": "gzip;q=0"})

    assert small.headers["content-encoding"] == "gzip"
    assert "content-encoding" not in plain.headers
    assert "Accept-Encoding" in plain.headers["vary"]
    assert small.json() == plain.json()
    assert int(small.headers["content-length"]) * 5 < len(plain.content)
    # An answer with secrets never is, whatever its size.
    me = guest.client.get("/users/me", headers={"accept-encoding": "gzip"})
    assert "Accept-Encoding" not in me.headers.get("vary", "")
