"""API Gateway Service — FastAPI Application.

Single entry point for all backend communication as defined in the
API Design Specification (Section 2). Handles:
- TLS termination
- Authentication (JWT, API Key, mTLS)
- Rate limiting
- Request validation
- Request routing to internal services
- Correlation ID propagation
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from libs.shared.config import get_settings
from libs.shared.error_handlers import register_exception_handlers
from libs.shared.log_config import setup_logging
from libs.shared.middleware import register_middleware
from libs.shared.redis import check_redis_health, close_redis, get_redis

logger = logging.getLogger(__name__)
settings = get_settings()


# ─── Rate Limiter ─────────────────────────────────────────────────────────────


class TokenBucketRateLimiter:
    """In-memory token bucket rate limiter.

    For production, this should be replaced with the Redis-based rate limiter
    in libs/shared/redis.py. This in-memory version is only suitable for
    single-process deployments or as a fallback.
    """

    def __init__(self) -> None:
        self.buckets: dict[str, dict[str, Any]] = {}

    def check(self, key: str, max_requests: int = 100, window_seconds: int = 3600) -> bool:
        """Check if a request is within the rate limit."""
        import time

        now = time.time()
        bucket = self.buckets.get(key)

        if bucket is None or now >= bucket["reset_at"]:
            self.buckets[key] = {
                "count": 1,
                "reset_at": now + window_seconds,
            }
            return True

        if bucket["count"] >= max_requests:
            return False

        bucket["count"] += 1
        return True


rate_limiter = TokenBucketRateLimiter()


# ─── Application State ────────────────────────────────────────────────────────


class AppState:
    def __init__(self) -> None:
        self.startup_time: str | None = None


state = AppState()


# ─── Lifecycle ────────────────────────────────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan."""
    # Configure logging
    setup_logging(
        level=settings.LOG_LEVEL.value,
        json_output=settings.ENVIRONMENT.value == "production",
    )

    state.startup_time = datetime.now(UTC).isoformat()

    # Initialize Redis
    try:
        await get_redis()
        logger.info("Redis connected")
    except Exception:
        logger.warning("Redis connection failed — rate limiting degraded to in-memory")

    logger.info("API Gateway starting", extra={"version": settings.APP_VERSION})
    yield
    logger.info("API Gateway shutting down")
    await close_redis()


# ─── FastAPI App ─────────────────────────────────────────────────────────────

app = FastAPI(
    title="IELTS Speaking Coach — API Gateway",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
register_middleware(app)
register_exception_handlers(app)


# ─── Rate Limit Middleware ────────────────────────────────────────────────────


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next: Any) -> Response:
    """Apply rate limiting based on client IP or auth token."""
    client_ip = request.client.host if request.client else "unknown"
    key = f"ip:{client_ip}"

    # Allow health checks without rate limiting
    if request.url.path in ("/health", "/ready", "/docs", "/openapi.json"):
        return await call_next(request)

    # Try Redis-based rate limiting first, fall back to in-memory
    try:
        from libs.shared.redis import check_rate_limit
        allowed, remaining, retry_after = await check_rate_limit(
            key=f"gateway:{key}",
            max_requests=settings.RATE_LIMIT_MAX_REQUESTS_PER_WINDOW,
            window_seconds=settings.RATE_LIMIT_WINDOW_SECONDS,
        )
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={
                    "error": {
                        "code": "RATE_LIMIT_EXCEEDED",
                        "message": "Too many requests. Please wait before trying again.",
                        "status": 429,
                        "retryAfter": retry_after,
                    }
                },
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(settings.RATE_LIMIT_MAX_REQUESTS_PER_WINDOW),
                    "X-RateLimit-Remaining": "0",
                },
            )
    except Exception:
        # Fall back to in-memory rate limiter
        if not rate_limiter.check(key):
            return JSONResponse(
                status_code=429,
                content={
                    "error": {
                        "code": "RATE_LIMIT_EXCEEDED",
                        "message": "Too many requests. Please wait before trying again.",
                        "status": 429,
                    }
                },
                headers={"Retry-After": "60"},
            )

    response = await call_next(request)
    return response


# ─── Health Check ─────────────────────────────────────────────────────────────


@app.get("/health")
async def health_check() -> dict[str, Any]:
    """Liveness check."""
    return {
        "status": "healthy",
        "service": "api-gateway",
        "version": settings.APP_VERSION,
        "startup_time": state.startup_time,
    }


@app.get("/ready")
async def readiness_check() -> dict[str, Any]:
    """Readiness check — verifies all dependencies."""
    issues = []

    # Check Redis
    try:
        if not await check_redis_health():
            issues.append("Redis unreachable")
    except Exception:
        issues.append("Redis check failed")

    if issues:
        return {"status": "not_ready", "issues": issues}

    return {
        "status": "ready",
        "service": "api-gateway",
        "version": settings.APP_VERSION,
    }


# ─── API Routes ───────────────────────────────────────────────────────────────


@app.get("/api/v1/system/info")
async def system_info() -> dict[str, Any]:
    """Return system metadata."""
    return {
        "data": {
            "name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "environment": settings.ENVIRONMENT.value,
            "startup_time": state.startup_time,
        }
    }
