"""Play many whole games over real sockets, and search what every viewer received.

    uv run python -m tests.e2e.whole_games --games 1000          the full proof
    uv run python -m tests.e2e.whole_games --games 50 --tables 50 --servers 1 --pace 1 --seconds 30

The second plays 50 games at once on one server, with a move about every second in each,
and stops after 30 s. It starts its own Postgres and servers, with the rate limit of
sockets off, and removes them at the end. ``--processes 2`` gives each database two
server processes, with the players of every game in both. Every game has a socket in each
seat and a spectator. ``--murallas`` plays that expansion, with 3 to 6 people, and compares
the statistics too: it needs whole games. Without ``--pace``, one player in four games leaves after a while, a
bot plays on, and HTTP is asked what it shows about bluffs. ``audit.py`` says what it looks for. The time of a move goes from sending it
until the last of the viewers has its update, on this machine, with the database.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing
import os
import queue
import signal
import statistics
import sys
import threading
import time
import traceback
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

import httpx

from tests.e2e import transcript
from tests.e2e.audit import Replay, audit
from tests.e2e.helpers import guest_session, public_profile
from tests.e2e.murallas import MURALLAS
from tests.e2e.past_games import count_from_states
from tests.e2e.sockets import SocketClient
from tests.e2e.stack import (
    PATIENCE_S,
    Database,
    LiveServer,
    SharedPostgres,
    copy_database,
    unlimited_environment,
)
from tests.e2e.table import Table, start_game

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

# What a game must put at stake, over all games, for the search to mean anything.
SECRETS = ("hands", "victory_points", "thefts", "purchases", "bluffs")
MURALLAS_SECRETS = (*SECRETS, "goods", "other cards")


# So many games of a client process take their seats at once. With hundreds, a server on a
# busy machine would refuse some of the requests, before any game starts.
_ARRIVING = threading.Semaphore(6)


@dataclass
class Result:
    moves: int = 0
    received_bytes: int = 0
    seconds: list[float] = field(default_factory=list)
    after_refusal: list[float] = field(default_factory=list)
    after_nothing: list[float] = field(default_factory=list)
    at_stake: Counter[str] = field(default_factory=Counter)
    problem: str | None = None
    server_cpu: float = 0
    connections: int = 0
    warnings: Counter[str] = field(default_factory=Counter)


def play_and_audit(
    db: Database,
    base_urls: list[str],
    seed: int,
    pace: float = 0,
    seconds: float = float("inf"),
    meet: Callable[[], object] = lambda: None,
    expansion: Any = None,
    players: int | None = None,
) -> Result:
    """Play one game and audit it: to its end, or for some seconds. Without ``players``
    3 or 4, on either board."""
    players = players or 3 + seed % 2
    leaves = not pace and seed % 4 == 1
    with _ARRIVING, httpx.Client(base_url=base_urls[0], timeout=PATIENCE_S) as api:
        sessions = [guest_session(api) for _ in range(players + 1)]
        people = [public_profile(api, session) for session in sessions]

    sockets: list[SocketClient] = []
    game_id = None
    api = httpx.Client(base_url=base_urls[-1], timeout=PATIENCE_S)

    left: set[int] = set()

    def ask(method: str, path: str, seat: int) -> str:
        headers = {"authorization": f"Bearer {sessions[seat]}"}
        response = api.request(method, path, headers=headers)
        assert response.is_success, response.text
        return response.text

    def look(seat: int) -> str:
        return ask("GET", f"/games/{game_id}", seat) + ask("GET", "/games", seat)

    def sit_down(number: int) -> SocketClient:
        # Hello right away: a socket that waits 5 s for it is closed.
        since = time.time()
        # Each next socket on another process, so also a player who changes tabs.
        url = base_urls[(seed + len(sockets)) % len(base_urls)]
        socket = SocketClient(url, validate=False)
        sockets.append(socket)
        socket.hello(sessions[number])
        # A spectator is in no game, and neither is a player who left.
        own_game = game_id if number < players and number not in left else None
        socket.script.append(transcript.welcome(people[number], own_game, since))
        return socket

    try:
        mode = "fixed" if seed % 4 < 2 and not expansion else "variable"
        user_ids = [person["user_id"] for person in people[:players]]
        everybody = [person["user_id"] for person in people]
        with _ARRIVING:
            seated = [sit_down(number) for number in range(players + 1)]
            game_id = start_game(
                db, user_ids, mode, spectators=everybody, expansion=expansion
            )
            table = Table(game_id, seated[:players], seated[players], seed)
        table.reopen = sit_down
        table.pace = pace
        if not pace:
            table.look = look

        def leave_game(seat: int) -> None:
            ask("POST", f"/games/{game_id}/leave", seat)

        table.leave_game = leave_game
        meet()
        if leaves:
            # Not in their own turn, or while an offer is open: the bot would play or answer
            # while they come back to watch.
            seat = table.rng.randrange(1, players)
            table.play_until(
                lambda t: (
                    t.seq > 60
                    and t.phase["type"] == "main"
                    and t.phase["turn"]["active"] != seat
                    and t.phase["trade"]["offer"] is None
                )
            )
            left.add(seat)
            table.leave(seat, lambda: sit_down(seat))
            table.play_beside_a_bot(5)
        else:
            table.play_to_the_end(seconds)
        meet()
        if not left:
            for viewer, socket in table.viewers.items():
                table.watch(viewer, socket)  # The latest moves again, as each saw them.
        table.catch_up()
        if not left:
            for socket in table.late:
                table.watch_late(socket)
        # Whatever is still on its way counts as well.
        for socket in [*table.viewers.values(), *table.late]:
            socket.stop_reading()
            socket.ping()
        replay = Replay(db, game_id, people[:players])
        replay.short_logs = len(base_urls) > 1
        assert table.seq == len(replay.states) - 1, "a move that nobody saw"
        at_stake = audit(replay, table.sockets, sessions)
        if expansion and not left:
            shown = json.loads(ask("GET", f"/games/{game_id}/statistics", 0))
            moves = [(seat, move) for seat, _, move in replay.moves[1:]]
            counted = count_from_states(replay.states, moves)
            assert {key: shown[key] for key in counted} == counted
        return Result(
            moves=table.seq,
            received_bytes=sum(len(text) for s in sockets for text in s.received),
            seconds=table.seconds_per_move,
            after_refusal=table.cancel_after_refusal,
            after_nothing=table.cancel_after_nothing,
            at_stake=at_stake,
        )
    finally:
        api.close()
        for socket in sockets:
            socket.close()


def _worker(
    url: str,
    base_urls: list[str],
    seeds: list[int],
    options: Any,
    results: Any,
    meeting: Any,
) -> None:
    """One client process. Its games run at the same time, each in a thread, and share a
    database connection: Postgres has only 100."""
    db = Database(url)

    def one(seed: int) -> None:
        meetings = 0

        def meet() -> None:
            nonlocal meetings
            meetings += 1
            meeting.wait()

        try:
            result = play_and_audit(
                db,
                base_urls,
                seed,
                options.pace,
                options.seconds,
                meet,
                expansion=MURALLAS if options.murallas else None,
                # Not in step with who leaves, which goes by the seed too.
                players=3 + seed // 4 % 4 if options.murallas else None,
            )
        except Exception as exc:
            while meetings < 2:  # The others would wait for this one for ever.
                meet()
            notes = " ".join(getattr(exc, "__notes__", []))
            frames = traceback.extract_tb(exc.__traceback__)[-3:]
            where = " > ".join(f"{f.name}:{f.lineno} {f.line}" for f in frames)
            problem = f"game {seed}: {type(exc).__name__}: {exc} {notes} at {where}"
            result = Result(problem=problem[:2000])
        results.put(result)

    with ThreadPoolExecutor(-(-options.tables // options.workers)) as pool:
        list(pool.map(one, seeds))
    db.close()


def run(options: Any) -> Iterator[Result]:
    context = multiprocessing.get_context("spawn")
    postgres = SharedPostgres()
    # Each database, with its server processes.
    servers: list[tuple[str, list[LiveServer]]] = []
    processes = []

    def used_cpu() -> float:
        return sum(server.cpu_seconds() for _, group in servers for server in group)

    try:
        template = postgres.start()
        for number in range(options.servers):
            url = copy_database(template, f"whole_games_{number}")
            environment = {
                **unlimited_environment(url),
                "SERVER_PROCESSES": str(options.processes),
                "LOG_LEVEL": "INFO",
                "DB_POOL_PRE_PING": "false",
                "DB_POOL_SIZE": "0",
                "DB_PLAY_POOL_SIZE": "0",
            }
            servers.append(
                (url, [LiveServer(environment) for _ in range(options.processes)])
            )
            for server in servers[-1][1]:
                server.start()
        results = context.Queue()
        # When every game has its own table, they start together, and wait for each other
        # before they check what they received: the time of a move is then only play.
        together = options.games == options.tables
        meeting = context.Barrier(options.games + 1 if together else 1)
        for number in range(options.workers):
            url, group = servers[number % options.servers]
            seeds = list(
                range(
                    options.seed + number,
                    options.seed + options.games,
                    options.workers,
                )
            )
            process = context.Process(
                target=_worker,
                args=(
                    url,
                    [server.base_url for server in group],
                    seeds,
                    options,
                    results,
                    meeting,
                ),
            )
            process.start()
            processes.append(process)
        meeting.wait()
        used = -used_cpu()
        connections = 0
        if together:
            meeting.wait()
            used += used_cpu()
            db = Database(servers[0][0])
            # Those of the servers, without this one and those of the workers.
            (connections,) = db.fetch_one(
                "SELECT count(*) FROM pg_stat_activity "
                "WHERE backend_type = 'client backend'"
            )
            connections -= 1 + options.workers
            db.close()
        for _ in range(options.games):
            while True:
                try:
                    yield results.get(timeout=5)
                    break
                except queue.Empty:
                    if not any(process.is_alive() for process in processes):
                        raise RuntimeError("a worker died") from None
        if not together:
            used += used_cpu()
        warnings = Counter(
            event["message"]
            for _, group in servers
            for server in group
            for event in server.log.events()
            if event["level"] in ("WARNING", "ERROR")
        )
        yield Result(server_cpu=used, connections=connections, warnings=warnings)
    finally:
        for process in processes:
            process.join(timeout=30)
            if process.is_alive():
                process.terminate()
        for _, group in servers:
            for server in group:
                server.stop()
        postgres.stop()


def told_by_time(total: Result) -> list[str]:
    """The next move after a refused bluff must not take longer than after nothing:
    a delay would tell the others about it (O-TRADE-10)."""
    if min(len(total.after_refusal), len(total.after_nothing)) < 20:
        return []
    refusal = statistics.median(total.after_refusal) * 1000
    nothing = statistics.median(total.after_nothing) * 1000
    text = f"after a refused bluff {refusal:.1f} ms, after another {nothing:.1f} ms"
    sys.stdout.write(f"time to cancel an offer: {text}\n")
    # Half as much again and 15 ms: the noise of a busy machine.
    return [f"FAILED {text}"] if refusal > nothing * 1.5 + 15 else []


def _stop(signum: int, frame: Any) -> None:
    raise KeyboardInterrupt(f"stopped by signal {signum}")


def main() -> int:
    # Spectators come late, and each game waits for them. The workers inherit it.
    os.environ.setdefault("SPECTATOR_DELAY_SECONDS", "0.3")
    # `timeout` and the like: remove Postgres and the servers first.
    signal.signal(signal.SIGTERM, _stop)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--games", type=int, default=1000)
    parser.add_argument("--workers", type=int, default=2, help="client processes")
    parser.add_argument("--servers", type=int, default=2)
    parser.add_argument(
        "--processes", type=int, default=1, help="server processes for each database"
    )
    parser.add_argument("--tables", type=int, default=2, help="games at the same time")
    parser.add_argument("--pace", type=float, default=0, help="seconds between moves")
    parser.add_argument(
        "--seconds", type=float, default=float("inf"), help="stop each game after this"
    )
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--murallas", action="store_true", help="play the expansion")
    options = parser.parse_args()

    started = time.monotonic()
    total = Result()
    problems = []
    for number, result in enumerate(run(options), 1):
        if result.problem:
            problems.append(result.problem)
            sys.stdout.write(f"FAILED {result.problem}\n")
        total.moves += result.moves
        total.server_cpu += result.server_cpu
        total.connections += result.connections
        total.warnings += result.warnings
        total.after_refusal += result.after_refusal
        total.after_nothing += result.after_nothing
        total.received_bytes += result.received_bytes
        total.seconds += result.seconds
        total.at_stake += result.at_stake
        if number <= options.games and number % max(1, options.games // 20) == 0:
            minutes = (time.monotonic() - started) / 60
            sys.stdout.write(
                f"{number} games, {total.moves} moves, {minutes:.1f} min\n"
            )
            sys.stdout.flush()

    secrets = MURALLAS_SECRETS if options.murallas else SECRETS
    never = [secret for secret in secrets if not total.at_stake[secret]]
    refused = len(total.after_refusal)
    if refused < options.games:
        never.append("refused bluffs (fewer than one for each game)")
    problems += told_by_time(total)
    if total.seconds:
        percentiles = statistics.quantiles(total.seconds, n=100)
        sys.stdout.write(
            f"time of a move: median {percentiles[49] * 1000:.1f} ms, "
            f"95th percentile {percentiles[94] * 1000:.1f} ms, "
            f"99th {percentiles[98] * 1000:.1f} ms\n"
        )
    sys.stdout.write(
        f"processor time of the server: {total.server_cpu / max(1, total.moves) * 1000:.1f} "
        f"ms for each move; {total.connections} database connections\n"
        f"{options.games} games, {len(problems)} failed; {total.moves} moves, "
        f"{refused} refused bluffs, {total.received_bytes / 1e6:.0f} MB searched\n"
        f"secrets at stake: {dict(total.at_stake)}\n"
        f"warnings of the servers: {dict(total.warnings)}\n"
    )
    if never:
        sys.stdout.write(f"nothing was proven about: {', '.join(never)}\n")
    return 1 if problems or never else 0


if __name__ == "__main__":
    sys.exit(main())
