"""Run the server in several processes that share one port.

    python -m app.modules.play.supervisor --host 0.0.0.0 --port 9095

``SERVER_PROCESSES`` says how many. Each is the usual ``uvicorn`` command, on a socket
that this process opened. This one serves nobody: it starts the others, and replaces one
that ended, whose event loop stands still, or that stays deaf to the others. A server says
once a second how it is (``beat``), from its event loop, on a pipe.

SIGHUP replaces all of them without a gap: the new ones start first, and then the old
ones say goodbye, so a player reconnects once. The database connections of both together
must fit in Postgres (``DB_POOL_SIZE``, ``DB_PLAY_POOL_SIZE``).
"""

import argparse
import asyncio
import os
import select
import signal
import socket
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable

from loguru import logger

from app.core.config import settings

# With the build of the rules engine, which a checkout does at its first start.
_START_S = 90.0
# uvicorn waits for its last requests. Then it is over.
_STOP_S = 15.0
_BEAT_EVERY_S = 1.0
_LOOK_EVERY_S = 0.2
# Connections that wait while nobody accepts them, such as during a start.
_BACKLOG = 2048
# What a server says about itself.
_WELL = b"."
_DEAF = b"d"


async def beat(is_deaf: Callable[[], bool]) -> None:
    """Tell the supervisor how this server is, for ever. Without one, do nothing."""
    pipe = settings.SUPERVISOR_PIPE
    if pipe is None:
        return
    os.set_blocking(pipe, False)
    while True:
        try:
            os.write(pipe, _DEAF if is_deaf() else _WELL)
        except BlockingIOError:
            pass  # It is busy, and has enough of them to read.
        except OSError:
            # It is gone, so nobody would ever stop or replace this process.
            logger.error("supervisor_gone")
            os.kill(os.getpid(), signal.SIGTERM)
            return
        await asyncio.sleep(_BEAT_EVERY_S)


class _Server:
    """One server process."""

    def __init__(self, listener: socket.socket, number: int, shared: str) -> None:
        self.pipe, theirs = os.pipe()
        self._started_at = time.monotonic()
        self._heard_at: float | None = None
        # It works, but hears nothing of the other processes, and cannot repair that.
        self.is_deaf = False
        metrics_port = settings.METRICS_PORT and settings.METRICS_PORT + number
        command = ["uvicorn", "--factory", "app.main:create_app"]
        self.process = subprocess.Popen(
            # No access log: the wide event of each request says all of it, and more.
            [
                *[sys.executable, "-m", *command, "--fd", str(listener.fileno())],
                "--no-access-log",
            ],
            pass_fds=[listener.fileno(), theirs],
            env={
                **os.environ,
                "SUPERVISOR_PIPE": str(theirs),
                "SHARED_FOLDER": shared,
                "METRICS_PORT": str(metrics_port),
            },
        )
        os.close(theirs)

    @property
    def is_ready(self) -> bool:
        return self._heard_at is not None

    def listen(self) -> None:
        """Read what it said, after ``select`` found something."""
        if said := os.read(self.pipe, 4096):
            self._heard_at = time.monotonic()
            self.is_deaf = said.endswith(_DEAF)

    def is_well(self) -> bool:
        if self.process.poll() is not None or self.is_deaf:
            return False
        if self._heard_at is None:
            return time.monotonic() - self._started_at < _START_S
        # After this time the other processes take it for dead too (WS-CLOCK-4).
        return time.monotonic() - self._heard_at < settings.PROCESS_ENDED_SECONDS

    def end(self) -> None:
        """Wait for its end, but not for ever."""
        try:
            self.process.wait(_STOP_S)
        except subprocess.TimeoutExpired:
            self.kill()
        os.close(self.pipe)

    def kill(self) -> None:
        self.process.kill()
        self.process.wait()


class Supervisor:
    def __init__(self, listener: socket.socket, shared: str) -> None:
        """``shared``: a folder that its processes may use together."""
        self._listener = listener
        self._shared = shared
        self._servers: list[_Server] = []
        # The next generation, while it starts.
        self._new: list[_Server] = []
        self._must_stop = False
        self._must_restart = False

    def run(self) -> None:
        for number in (signal.SIGTERM, signal.SIGINT):
            signal.signal(number, self._on_stop)
        signal.signal(signal.SIGHUP, self._on_restart)
        self._servers = self._start_all()
        try:
            while not self._must_stop:
                self._listen()
                self._replace_ill_ones()
                if self._must_restart and not self._new:
                    self._must_restart = False
                    self._new = self._start_all()
                if self._new:
                    self._change_over()
        finally:
            self._stop([*self._servers, *self._new])

    def _on_stop(self, *_: object) -> None:
        self._must_stop = True

    def _on_restart(self, *_: object) -> None:
        self._must_restart = True

    def _start_all(self) -> list[_Server]:
        return [
            _Server(self._listener, n, self._shared)
            for n in range(settings.SERVER_PROCESSES)
        ]

    def _listen(self) -> None:
        # An ended process has a pipe that is always ready: look at the living ones.
        pipes = {
            server.pipe: server
            for server in [*self._servers, *self._new]
            if server.process.poll() is None
        }
        ready, _, _ = select.select(list(pipes), [], [], _LOOK_EVERY_S)
        for pipe in ready:
            pipes[pipe].listen()

    def _replace_ill_ones(self) -> None:
        for index, server in enumerate(self._servers):
            if not server.is_well():
                logger.bind(alert="server_process_replaced").error(
                    "server_process_replaced",
                    pid=server.process.pid,
                    deaf=server.is_deaf,
                )
                if server.is_deaf:
                    server.process.terminate()  # It can still say goodbye.
                else:
                    server.kill()
                server.end()
                self._servers[index] = _Server(self._listener, index, self._shared)
                time.sleep(_LOOK_EVERY_S)  # One that cannot start must not spin.

    def _change_over(self) -> None:
        """Stop the old servers once every new one works, or give the new ones up."""
        if not all(server.is_well() for server in self._new):
            logger.error("restart_failed")  # The old ones go on.
            for server in self._new:
                server.kill()
                server.end()
            self._new = []
        elif all(server.is_ready for server in self._new):
            old, self._servers, self._new = self._servers, self._new, []
            self._stop(old)
            logger.info("restarted", processes=len(self._servers))

    @staticmethod
    def _stop(servers: list[_Server]) -> None:
        for server in servers:
            server.process.terminate()
        for server in servers:
            server.end()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=9095)
    options = parser.parse_args()
    listener = socket.create_server((options.host, options.port), backlog=_BACKLOG)
    # asyncio cannot see that a given socket is TCP, and would leave small messages
    # waiting for each other. Accepted connections take this from the listener.
    listener.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    logger.info("supervisor_started", processes=settings.SERVER_PROCESSES)
    with tempfile.TemporaryDirectory(prefix="comarca-") as shared:
        Supervisor(listener, shared).run()


if __name__ == "__main__":
    main()
