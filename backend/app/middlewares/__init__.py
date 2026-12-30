"""Cross-cutting HTTP middleware."""

from app.middlewares.busy import BusyMiddleware
from app.middlewares.compression import CompressionMiddleware, may_be_compressed
from app.middlewares.request_body import RequestBodyMiddleware
from app.middlewares.security_headers import SecurityHeadersMiddleware

__all__ = [
    "BusyMiddleware",
    "CompressionMiddleware",
    "RequestBodyMiddleware",
    "SecurityHeadersMiddleware",
    "may_be_compressed",
]
