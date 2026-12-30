"""The address of the metrics: a port of its own, never a path of the API.

Players reach the API port, so no mistake in a proxy can show them this. Without
``METRICS_PORT`` nothing listens.
"""

import asyncio

from loguru import logger
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app.core.config import settings
from app.core.metrics.meters import registry

_REQUEST_S = 5.0
_MAX_REQUEST_BYTES = 16 * 1024
_TRY_AGAIN_S = 0.5


async def serve() -> None:
    """Serve ``GET /metrics`` for ever, or return at once if no port is set."""
    if not settings.METRICS_PORT:
        return
    server = await _listen()
    async with server:
        await server.serve_forever()


async def _listen() -> asyncio.Server:
    """Take the port. During a restart the old process has it until it ends."""
    is_told = False
    while True:
        try:
            return await asyncio.start_server(
                _answer,
                settings.METRICS_HOST,
                settings.METRICS_PORT,
                limit=_MAX_REQUEST_BYTES,
            )
        except OSError as error:
            if not is_told:
                logger.warning(
                    "metrics_port_busy", port=settings.METRICS_PORT, reason=str(error)
                )
            is_told = True
            await asyncio.sleep(_TRY_AGAIN_S)


async def _answer(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        async with asyncio.timeout(_REQUEST_S):
            request = await reader.readuntil(b"\r\n\r\n")
            words = request.split(b"\r\n", 1)[0].split(b" ")
            if len(words) == 3 and words[0] == b"GET" and words[1] == b"/metrics":
                status, kind, body = (
                    "200 OK",
                    CONTENT_TYPE_LATEST,
                    generate_latest(registry),
                )
            else:
                status, kind, body = "404 Not Found", "text/plain", b"GET /metrics\n"
            head = (
                f"HTTP/1.1 {status}\r\nContent-Type: {kind}\r\n"
                f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n"
            )
            writer.write(head.encode() + body)
            await writer.drain()
    except (
        TimeoutError,
        ConnectionError,
        asyncio.IncompleteReadError,
        asyncio.LimitOverrunError,
    ):
        pass  # Not a request, or nobody waits for the answer.
    finally:
        writer.close()
