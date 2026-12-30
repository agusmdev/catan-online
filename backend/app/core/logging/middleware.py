"""Wide event middleware for structured logging."""

import time
import uuid
from collections.abc import Awaitable, Callable
from typing import Literal

import sentry_sdk
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.routing import Match

from app.core.client_address import get_client_address
from app.core.logging.context import (
    WideEventContext,
    clear_wide_event_context,
    set_wide_event_context,
)
from app.core.logging.sanitizer import clean_trace_id, sanitize_query_string
from app.database.base import remove_error_detail
from app.exceptions import ErrorResponse


class WideEventMiddleware(BaseHTTPMiddleware):
    """Middleware that emits one comprehensive log event per request.

    This implements the wide events (canonical log lines) pattern:
    - One log entry per request at completion
    - High cardinality fields (user_id, request_id, etc.)
    - High dimensionality (many fields per event)
    - Business context from handlers

    It also turns an unhandled exception into the JSON error contract (500,
    ``{detail, error_code}``). It runs inside CORSMiddleware, so the 500 keeps
    its CORS headers and the browser can read it.
    """

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        # Create context for this request
        request_id = str(uuid.uuid4())
        ctx = WideEventContext(request_id=request_id)
        set_wide_event_context(ctx)

        # Populate request metadata
        ctx.method = request.method
        ctx.path = request.url.path
        ctx.client_ip = get_client_address(request)
        ctx.path_template = self._get_route_template(request)
        ctx.trace_id = clean_trace_id(
            request.headers.get("x-trace-id")
        ) or clean_trace_id(request.headers.get("x-request-id"))

        # Capture query string, with the values of sensitive params redacted
        if request.url.query:
            ctx.query_string = sanitize_query_string(request.url.query)

        start_time = time.perf_counter()
        unhandled: Exception | None = None

        try:
            response = await call_next(request)
        except Exception as exc:
            # A bug or an outage (e.g. the database is down). Do not re-raise:
            # uvicorn would answer with plain text, without CORS headers, and
            # close the connection.
            unhandled = exc
            # The engine does this too, but not for a driver used without it.
            remove_error_detail(exc)
            sentry_sdk.capture_exception(exc)  # no-op when Sentry is off
            ctx.set_error(type(exc).__name__, str(exc))
            response = JSONResponse(
                status_code=500,
                content=ErrorResponse().model_dump(mode="json"),
            )

        try:
            duration_ms = (time.perf_counter() - start_time) * 1000
            ctx.finalize(response.status_code, duration_ms)
            self._emit_wide_event(ctx, unhandled)
        finally:
            clear_wide_event_context()
        return response

    def _get_route_template(self, request: Request) -> str | None:
        """Extract the route template (e.g., /rooms/{room_id}) if available."""
        # Try to match the route to get the path template
        if request.app and hasattr(request.app, "routes"):
            for route in request.app.routes:
                match, _ = route.matches(request.scope)
                if match == Match.FULL:
                    if hasattr(route, "path"):
                        return route.path
        return None

    def _emit_wide_event(
        self, ctx: WideEventContext, exc: Exception | None = None
    ) -> None:
        """Emit the wide event log, with the traceback of an unhandled exception.

        The log sinks never print variable values (see configure_logging), so
        the traceback shows code only, not the passwords or tokens in it.
        """
        event_data = ctx.to_dict()

        # Determine log level based on status code
        level: Literal["ERROR", "WARNING", "INFO"]
        if ctx.path == "/health" and ctx.status_code == 503:
            # Asked every few seconds. What broke has its own ERROR line, once.
            level = "WARNING"
        elif ctx.error or ctx.status_code >= 500:
            level = "ERROR"
        elif ctx.status_code >= 400:
            level = "WARNING"
        else:
            level = "INFO"

        # Log with all context bound
        logger.bind(**event_data).opt(exception=exc).log(level, "request_completed")
