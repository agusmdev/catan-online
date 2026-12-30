"""Smaller answers, only where an endpoint says that it is safe."""

import asyncio
import gzip
import re

from fastapi import Request
from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

# Below this an answer fits in a few packets, and compressing it gains nothing.
MIN_BYTES = 4 * 1024
_ALLOWED = "may_be_compressed"


def may_be_compressed(request: Request) -> None:
    """A dependency for endpoints whose answers never hold a secret.

    The size of a compressed answer tells whether two parts of it are equal. So if an
    answer has a secret (a session, an invite code, the email, a hand in a running game)
    beside text that somebody else chose (a name), who sees the sizes on the network can
    guess the secret bit by bit (BREACH). It needs no cookies here, because others can
    change their names while the victim's page asks again. Hence no answer is compressed
    unless its endpoint says so, and a new one is safe by default.
    """
    setattr(request.state, _ALLOWED, True)


class CompressionMiddleware:
    """gzip for the large answers of endpoints with ``may_be_compressed``."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        # The endpoint writes into this same dictionary, through ``request.state``.
        state = scope.setdefault("state", {})
        accepted = _accepts_gzip(Headers(scope=scope).get("accept-encoding", ""))
        start: Message | None = None

        async def send_compressed(message: Message) -> None:
            nonlocal start
            if message["type"] == "http.response.start" and state.get(_ALLOWED):
                start = message  # Its headers depend on the body.
                return
            if start is not None:
                headers = MutableHeaders(scope=start)
                headers.add_vary_header("Accept-Encoding")
                body = message.get("body", b"")
                is_whole = not message.get("more_body", False)
                if accepted and is_whole and len(body) >= MIN_BYTES:
                    # In a thread: it takes some milliseconds, and moves must not wait.
                    body = await asyncio.to_thread(gzip.compress, body, 6)
                    headers["content-encoding"] = "gzip"
                    headers["content-length"] = str(len(body))
                    message = {**message, "body": body}
                await send(start)
                start = None
            await send(message)

        await self.app(scope, receive, send_compressed)


def _accepts_gzip(accepted: str) -> bool:
    """ "gzip, br" yes; "gzip;q=0" no."""
    return any(
        re.fullmatch(r"\s*gzip\s*(;\s*q=(?!0(\.0*)?\s*$).*)?", entry, re.I)
        for entry in accepted.split(",")
    )
