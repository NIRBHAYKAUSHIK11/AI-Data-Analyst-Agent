"""Production hardening middleware: security headers, request IDs, slow-log."""
from __future__ import annotations

import secrets
import time
import uuid
from typing import Awaitable, Callable

import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = structlog.get_logger(__name__)

# Headers we set on every response to harden the surface area.
_SECURITY_HEADERS: dict[str, str] = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
    "Cross-Origin-Opener-Policy": "same-origin",
    # CSP deliberately minimal — UI is React-served from same origin, no third-party scripts.
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'",
}

# Requests slower than this are logged at WARNING for capacity planning.
_SLOW_REQUEST_MS = 2_000


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach the security headers to every response."""

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        response = await call_next(request)
        for k, v in _SECURITY_HEADERS.items():
            response.headers.setdefault(k, v)
        return response


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Assign a request id and bind it to the structlog context.

    Clients can supply ``X-Request-ID``; otherwise we generate a UUID4. The
    same id is echoed back in the response so log lines and downstream
    events (e.g. SSE) can be correlated across services.
    """

    def __init__(self, app, header: str = "X-Request-ID") -> None:  # noqa: D401
        super().__init__(app)
        self.header = header

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        rid = request.headers.get(self.header) or str(uuid.uuid4())
        # Bind for downstream logs
        structlog.contextvars.bind_contextvars(request_id=rid, path=request.url.path)
        try:
            response = await call_next(request)
        finally:
            structlog.contextvars.unbind_contextvars("request_id", "path")
        response.headers[self.header] = rid
        return response


class SlowRequestLogMiddleware(BaseHTTPMiddleware):
    """Emit a warning log line for requests exceeding the slow threshold."""

    def __init__(self, app, slow_ms: int = _SLOW_REQUEST_MS) -> None:
        super().__init__(app)
        self.slow_ms = slow_ms

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = int((time.perf_counter() - start) * 1000)
        if duration_ms >= self.slow_ms:
            logger.warning(
                "slow_request",
                method=request.method,
                path=request.url.path,
                status=response.status_code,
                duration_ms=duration_ms,
            )
        return response


def new_csrf_token() -> str:
    """Generate a CSRF token for cookie-based auth flows."""
    return secrets.token_urlsafe(24)