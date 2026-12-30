"""Refuse what can wait while this process is too busy (``app/core/busy.py``)."""

import re

from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.busy import busy
from app.core.metrics import refused_when_busy
from app.exceptions import ErrorResponse

RETRY_AFTER_S = 10
_ID = "[^/]+"
# What starts something, and the pages that cost most. Never what somebody in a game or
# in a room needs: who they are, their games, joining the friends who wait, leaving.
_CAN_WAIT = re.compile(
    "POST /(auth/guest|auth/register|queue|rooms|rooms/watch"
    f"|rooms/{_ID}/(start|rematch))"
    f"|GET /(ratings|users/{_ID}/games|games/{_ID}/(statistics|replay))"
)


class BusyMiddleware:
    """503 ``server_busy``, before anything is read or asked."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (
            busy.is_busy
            and scope["type"] == "http"
            and _CAN_WAIT.fullmatch(f"{scope['method']} {scope['path']}")
        ):
            refused_when_busy()
            content = ErrorResponse(
                detail="Too many people play now. Try again in a moment.",
                error_code="server_busy",
            )
            response = JSONResponse(
                content.model_dump(mode="json"),
                status_code=503,
                headers={"Retry-After": str(RETRY_AFTER_S)},
            )
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)
