"""Checks on every request body, before any endpoint or validation sees it."""

import asyncio
import json
from typing import Any

from fastapi.responses import JSONResponse
from starlette.datastructures import Headers
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.exceptions import ErrorResponse

# The API takes small JSON documents. An endpoint for uploads would need its own limit.
MAX_REQUEST_BODY_BYTES = 64 * 1024
# For all of it. uvicorn waits for ever. What it takes before that, for the headers, only
# the proxy can limit: docs/nginx.conf.
BODY_SECONDS = 10

type _Place = tuple[_Place | None, str | int]


class RequestBodyMiddleware:
    """Refuse a body that is too large (413), too slow (408) or not Unicode (422).

    JSON can spell half of a surrogate pair ("\\ud800"). Python keeps it in a
    ``str`` that cannot be encoded, so hashing it, storing it or sending it back
    fails later. Refused here, no endpoint has to think about it.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        declared = headers.get("content-length", "")
        if declared.isdecimal() and int(declared) > MAX_REQUEST_BODY_BYTES:
            await _too_large()(scope, receive, send)
            return

        # A chunked body declares no length, so count what arrives too.
        body = b""
        disconnect: Message | None = None
        more_body = True
        try:
            async with asyncio.timeout(BODY_SECONDS):
                while more_body:
                    message = await receive()
                    if message["type"] != "http.request":
                        disconnect = message
                        break
                    body += message.get("body", b"")
                    if len(body) > MAX_REQUEST_BODY_BYTES:
                        break
                    more_body = message.get("more_body", False)
        except TimeoutError:
            await _too_slow()(scope, receive, send)
            return
        if len(body) > MAX_REQUEST_BODY_BYTES:
            await _too_large()(scope, receive, send)
            return

        if disconnect is None and _is_json(headers.get("content-type")):
            location = _find_invalid_text(body)
            if location is not None:
                await _invalid_text(location)(scope, receive, send)
                return

        replay: list[Message] = [
            {
                "type": "http.request",
                "body": body,
                "more_body": disconnect is not None,
            }
        ]
        if disconnect is not None:
            replay.append(disconnect)

        async def receive_again() -> Message:
            return replay.pop(0) if replay else await receive()

        await self.app(scope, receive_again, send)


def _is_json(content_type: str | None) -> bool:
    # FastAPI also reads a body without a content type as JSON.
    return content_type is None or "json" in content_type.lower()


def _find_invalid_text(body: bytes) -> list[str | int] | None:
    """Return where the first text that is not valid Unicode is, or None.

    A body that is not JSON at all is left to FastAPI, which has an answer for it.
    """
    if not body:
        return None
    try:
        document = json.loads(body)
    except UnicodeDecodeError:
        return []
    except (ValueError, RecursionError):
        return None
    # A list of work, not recursion: the client chooses how deep the JSON goes. So a
    # place is only its key and a link to its parent: whole paths for thousands of values
    # at a depth of thousands take gigabytes.
    pending: list[tuple[_Place | None, Any]] = [(None, document)]
    while pending:
        place, value = pending.pop()
        if isinstance(value, str):
            if not _is_unicode(value):
                return _path_to(place)
        elif isinstance(value, dict):
            if not all(_is_unicode(key) for key in value):
                return _path_to(place)
            pending += [((place, key), item) for key, item in value.items()]
        elif isinstance(value, list):
            pending += [((place, index), item) for index, item in enumerate(value)]
    return None


def _path_to(place: _Place | None) -> list[str | int]:
    path: list[str | int] = []
    while place is not None:
        place, key = place
        path.append(key)
    return path[::-1]


def _is_unicode(text: str) -> bool:
    try:
        text.encode()
    except UnicodeEncodeError:
        return False
    return True


def _too_large() -> JSONResponse:
    return _error(413, "The request body is too large", error_code="request_too_large")


def _too_slow() -> JSONResponse:
    response = _error(
        408, "The request body took too long", error_code="request_timeout"
    )
    response.headers["connection"] = "close"  # or uvicorn waits for the rest
    return response


def _invalid_text(location: list[str | int]) -> JSONResponse:
    issue = {
        "type": "string_unicode",
        "loc": ["body", *location],
        "msg": "Text must be valid Unicode",
    }
    return _error(422, [issue], error_code="validation_error")


def _error(status_code: int, detail: Any, *, error_code: str) -> JSONResponse:
    content = ErrorResponse(detail=detail, error_code=error_code)
    return JSONResponse(content.model_dump(mode="json"), status_code=status_code)
