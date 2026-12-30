"""What a browser may do with an answer of the API."""

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.config import settings


class SecurityHeadersMiddleware:
    """Add the headers for an API: its answers are data, never a page.

    The pages have their own: frontend/src/security-headers.ts.
    """

    def __init__(self, app: ASGIApp, pages: tuple[str, ...] = ()) -> None:
        self.app = app
        self._headers = {
            "x-content-type-options": "nosniff",
            "referrer-policy": "no-referrer",
        }
        if settings.FRONTEND_URL.startswith("https://"):
            # Then this address is https too: a browser ignores the header without it.
            self._headers["strict-transport-security"] = "max-age=31536000"
        self._pages = pages

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers.update(self._headers)
                if not scope["path"].startswith(self._pages):
                    headers["content-security-policy"] = (
                        "default-src 'none'; frame-ancestors 'none'"
                    )
            await send(message)

        await self.app(scope, receive, send_with_headers)
