"""One WebSocket: what waits to be sent, and how it ends. It knows nothing of games."""

import asyncio
import json
import random
from collections import deque
from contextlib import suppress

from fastapi import WebSocket, WebSocketDisconnect
from loguru import logger

from app.modules.play.messages import (
    CloseAction,
    CloseReason,
    ServerClosing,
    ServerMessage,
)

MAX_WAITING_BYTES = 1024 * 1024
_CLOSE_CODE = 4000
# How long a closing socket may take to receive what was already waiting.
_LAST_MESSAGES_S = 5.0
_RESTART_SPREAD_MS = 3000

# WS-CLOSE-2.
_ACTIONS: dict[CloseReason, CloseAction] = {
    "outdated_client": "reload",
    "hello_expected": "reconnect",
    "sign_in_failed": "sign_in",
    "session_ended": "sign_in",
    "replaced": "stop",
    "server_restart": "reconnect",
    "rate_limited": "reconnect",
    "message_too_large": "stop",
    "too_slow": "reconnect",
}


def _retry_after_ms(reason: CloseReason) -> int:
    if reason == "rate_limited":
        return 30_000
    if reason == "server_restart":
        # So that everybody does not come back at the same moment.
        return random.randint(0, _RESTART_SPREAD_MS)
    return 0


class Connection:
    """``send`` and ``close`` never wait, so one slow browser delays nobody else."""

    def __init__(self, websocket: WebSocket) -> None:
        self._websocket = websocket
        self._outbox: deque[str] = deque()
        self._waiting_bytes = 0
        self._wake = asyncio.Event()
        # It starts with the first message, so a socket that says nothing costs little.
        self._writer: asyncio.Task[None] | None = None
        self._ending: asyncio.Task[None] | None = None
        self.close_reason: CloseReason | None = None
        self._is_lost = False

    @property
    def is_closing(self) -> bool:
        return self.close_reason is not None

    async def accept(self) -> bool:
        """Answer the handshake. False: the browser already left."""
        try:
            await self._websocket.accept()
        except (WebSocketDisconnect, RuntimeError):
            self._is_lost = True
        return not self._is_lost

    def send(self, message: ServerMessage) -> None:
        self.send_text(encode(message))

    def send_text(self, text: str) -> None:
        """Send a message from ``encode``. After ``close`` it does nothing."""
        if self.is_closing:
            return
        self._outbox.append(text)
        if self._writer is None:
            self._writer = asyncio.create_task(self._write())
        self._waiting_bytes += len(text)
        self._wake.set()
        if self._waiting_bytes > MAX_WAITING_BYTES:
            logger.warning("socket_too_slow")
            self.close("too_slow")

    def close(self, reason: CloseReason) -> None:
        """Send what waits, then ``closing``, then close (WS-CLOSE-1)."""
        if self.is_closing:
            return
        self.close_reason = reason
        if reason == "too_slow":
            self._outbox.clear()
            if self._writer is not None:
                self._writer.cancel()
        self._wake.set()
        self._ending = asyncio.create_task(self._end(reason))

    async def receive(self) -> str | bytes | None:
        """Return the next message, or None when the socket is closed, now and later."""
        while not self._is_lost:
            event = await self._websocket.receive()
            if event["type"] == "websocket.disconnect":
                self._is_lost = True
                return None
            if self.is_closing:
                continue
            text = event.get("text")
            return text if text is not None else event["bytes"]
        return None

    async def finish(self) -> None:
        """Clean up, once ``receive`` returned None or the server gave up."""
        if self._ending is None:
            if self._writer is not None:
                self._writer.cancel()
            if not self._is_lost:
                with suppress(WebSocketDisconnect, RuntimeError):
                    # 1011, "internal error". Not when the browser left: if it did before
                    # the handshake was complete, there is nothing to close, and
                    # `websockets` fails.
                    await self._websocket.close(1011)
        await asyncio.gather(
            *filter(None, [self._writer, self._ending]), return_exceptions=True
        )

    async def _write(self) -> None:
        # A lost connection ends this task; `receive` tells the rest of the server.
        with suppress(WebSocketDisconnect, RuntimeError):
            while True:
                while self._outbox:
                    text = self._outbox.popleft()
                    await self._websocket.send_text(text)
                    self._waiting_bytes -= len(text)
                if self.is_closing:
                    return
                self._wake.clear()
                await self._wake.wait()

    async def _end(self, reason: CloseReason) -> None:
        # Let the writer finish its queue. If the browser reads nothing, give up on it.
        if self._writer is not None:
            await asyncio.wait([self._writer], timeout=_LAST_MESSAGES_S)
            self._writer.cancel()
        closing = ServerClosing(
            type="closing",
            reason=reason,
            action=_ACTIONS[reason],
            retry_after_ms=_retry_after_ms(reason),
        )
        with suppress(WebSocketDisconnect, RuntimeError, TimeoutError):
            await asyncio.wait_for(
                self._websocket.send_text(encode(closing)), _LAST_MESSAGES_S
            )
        with suppress(WebSocketDisconnect, RuntimeError):
            await self._websocket.close(_CLOSE_CODE)


def encode(message: ServerMessage) -> str:
    """Return the text to send. It is ASCII, so its length is its size in bytes."""
    return json.dumps(message, separators=(",", ":"))
