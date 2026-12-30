"""A browser's end of the WebSocket at /ws (contracts/socket.md).

It keeps every frame it receives in ``received``, as the exact text, and checks each
one against the contract.
"""

from __future__ import annotations

import functools
import json
import threading
import time
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any

from jsonschema_rs import Draft202012Validator, Registry
from websockets.exceptions import ConnectionClosed
from websockets.sync.client import connect

from tests.e2e.stack import FRONTEND_URL, PATIENCE_S
from tests.e2e.transcript import CONTRACTS, PROTOCOL, fixed

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from tests.e2e.stack import LiveServer
    from tests.e2e.transcript import Expected, Message


@functools.cache
def contract(definition: str) -> Draft202012Validator:
    """Return the validator of one definition of the socket contract."""
    schemas = [
        json.loads((CONTRACTS / name).read_text())
        for name in ("socket.schema.json", "engine.schema.json")
    ]
    return Draft202012Validator(
        {"$ref": f"{schemas[0]['$id']}#/$defs/{definition}"},
        registry=Registry([(schema["$id"], schema) for schema in schemas]),
    )


def check(message: Message) -> None:
    """Check a message of the server against the definition of its own type."""
    name = "".join(word.capitalize() for word in message["type"].split("_"))
    contract(f"Server{name}").validate(message)


@contextmanager
def open_sockets(server: LiveServer) -> Iterator[list[SocketClient]]:
    """Close the sockets of the list at the end, and wait until the server is done with
    them: it still stores that the players left."""
    mark = server.log.mark()
    sockets: list[SocketClient] = []
    yield sockets
    for socket in sockets:
        socket.close()
    deadline = time.monotonic() + PATIENCE_S
    while time.monotonic() < deadline:
        events = server.log.events(mark)
        if sum(e["message"] == "socket_closed" for e in events) >= len(sockets):
            return
        time.sleep(0.01)
    raise AssertionError("the server did not finish with every socket")


class SocketClient:
    def __init__(
        self,
        base_url: str,
        *,
        origin: str | None = FRONTEND_URL,
        validate: bool = True,
        **options: Any,
    ) -> None:
        self.url = base_url.replace("http", "ws", 1) + "/ws"
        self._opened = connect(self.url, origin=origin, proxy=None, **options)
        self.socket = self._opened.__enter__()
        self.received: list[str] = []
        # When each of them arrived.
        self.arrived: list[float] = []
        # What it should receive, if the test keeps count (transcript.py).
        self.script: list[Expected] = []
        self._validate = validate
        # Messages that `receive` passed over while it looked for another one.
        self._skipped: list[Message] = []
        self._reader: threading.Thread | None = None
        self._stop = threading.Event()

    # --- Send ---------------------------------------------------------------

    def send(self, message: Message) -> None:
        self.socket.send(json.dumps(message))

    def hello(self, token: str, protocol: int = PROTOCOL) -> Message:
        self.send({"type": "hello", "protocol": protocol, "token": token})
        return self.receive("welcome")

    # --- Receive ------------------------------------------------------------

    def next(self, timeout: float = PATIENCE_S) -> Message:
        """Return the next message, whatever it is."""
        if self._skipped:
            return self._skipped.pop(0)
        return self._read(timeout)

    def receive(
        self,
        kind: str,
        where: Callable[[Message], bool] = lambda _: True,
        timeout: float = PATIENCE_S,
    ) -> Message:
        """Return the next message of this type; keep the others for later."""
        for index, message in enumerate(self._skipped):
            if message["type"] == kind and where(message):
                return self._skipped.pop(index)
        deadline = time.monotonic() + timeout
        while True:
            message = self._read(deadline - time.monotonic())
            if message["type"] == kind and where(message):
                return message
            self._skipped.append(message)

    def _read(self, timeout: float) -> Message:
        try:
            text = self.socket.recv(timeout=max(timeout, 0.001))
        except ConnectionClosed as closed:
            # Say why the server closed it, if a caller waited for something else.
            reasons = [m["reason"] for m in self._skipped if m["type"] == "closing"]
            closed.add_note(f"`closing` said: {reasons or 'nothing'}")
            raise
        assert isinstance(text, str), "a binary frame"
        self.received.append(text)
        self.arrived.append(time.time())
        message: Message = json.loads(text)
        if self._validate:
            check(message)
        return message

    def is_quiet(self, seconds: float = 0.3) -> bool:
        """Tell whether nothing arrives for a while."""
        try:
            self._skipped.append(self._read(seconds))
        except TimeoutError:
            return not self._skipped
        return False

    # --- In the background --------------------------------------------------

    def read_along(self) -> None:
        """Read in a thread, so that ``arrived`` is right while the test does something
        else. ``receive`` and ``next`` find the messages after ``stop_reading``."""
        self._stop.clear()

        def read() -> None:
            while not self._stop.is_set():
                try:
                    self._skipped.append(self._read(0.1))
                except TimeoutError:
                    continue
                except ConnectionClosed:
                    return

        self._reader = threading.Thread(target=read, daemon=True)
        self._reader.start()

    def stop_reading(self) -> None:
        if self._reader is not None:
            self._stop.set()
            self._reader.join()
            self._reader = None

    def ping(self) -> None:
        """Wait until everything the server sent so far has arrived."""
        self.send({"type": "ping"})
        self.receive("pong")
        self.script.append(fixed({"type": "pong"}, 0))

    def drain(self) -> None:
        """Forget everything that arrived so far."""
        self.ping()
        self._skipped.clear()

    # --- Close --------------------------------------------------------------

    def closing(self, timeout: float = PATIENCE_S) -> Message:
        """Return ``closing``, and check that nothing follows but the close."""
        message = self.receive("closing", timeout=timeout)
        try:
            extra = self.socket.recv(timeout=timeout)
        except ConnectionClosed as closed:
            assert closed.rcvd is not None, "the connection was cut"
            assert closed.rcvd.code == 4000
        else:
            raise AssertionError(f"a message after `closing`: {extra!r}")
        return message

    def close(self) -> None:
        self.stop_reading()
        self._opened.__exit__(None, None, None)
