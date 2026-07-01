"""Reusable middleware for FastAPI applications.

Provides correlation ID injection, request logging, and timing middleware
following the API Design Specification (Section 9: Request/Response Standards).
"""

from __future__ import annotations

import logging
import time
import uuid

from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

logger = logging.getLogger(__name__)


class CorrelationIDMiddleware(BaseHTTPMiddleware):
    """Injects a correlation ID into every request/response.

    Uses X-Correlation-ID header if provided, otherwise generates a new UUID.
    This enables distributed tracing across services.
    """

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        correlation_id = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
        request.state.correlation_id = correlation_id
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id
        return response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Logs every request with timing information.

    Logs method, path, status code, and latency for all requests.
    Skips health check endpoints to reduce log noise.
    """

    SKIP_PATHS = frozenset({"/health", "/ready", "/docs", "/openapi.json"})

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - start) * 1000

        if request.url.path not in self.SKIP_PATHS:
            correlation_id = getattr(request.state, "correlation_id", "-")
            logger.info(
                "%s %s → %d (%.1fms)",
                request.method,
                request.url.path,
                response.status_code,
                duration_ms,
                extra={
                    "correlation_id": correlation_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": round(duration_ms, 1),
                    "client_ip": request.client.host if request.client else "unknown",
                },
            )

        return response


def register_middleware(app: FastAPI) -> None:
    """Register all middleware on a FastAPI app.

    Middleware is applied in reverse order (last registered = first executed).
    """
    # CORS must be added first via add_middleware (applied in reverse order)
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(CorrelationIDMiddleware)
