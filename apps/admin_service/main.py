"""Admin Dashboard Service — FastAPI Application.

Web-based admin interface as defined in the API Design Specification (Section 6).
Provides user management, content management, system monitoring, and configuration.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from libs.shared.config import get_settings
from libs.shared.error_handlers import register_exception_handlers
from libs.shared.log_config import setup_logging
from libs.shared.middleware import register_middleware
from libs.shared.redis import close_redis, get_redis

logger = logging.getLogger(__name__)
settings = get_settings()


# ─── Lifecycle ────────────────────────────────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan."""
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
        logger.warning("Redis connection failed")

    logger.info("Admin service starting")
    yield
    logger.info("Admin service shutting down")
    await close_redis()


# ─── Application State ────────────────────────────────────────────────────────


class AppState:
    def __init__(self) -> None:
        self.startup_time: str | None = None


state = AppState()


# ─── FastAPI App ─────────────────────────────────────────────────────────────

app = FastAPI(
    title="IELTS Speaking Coach — Admin Dashboard",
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


# ─── Health ───────────────────────────────────────────────────────────────────


@app.get("/health")
async def health_check() -> dict[str, Any]:
    return {
        "status": "healthy",
        "service": "admin-service",
        "version": settings.APP_VERSION,
        "startup_time": state.startup_time,
    }


@app.get("/ready")
async def readiness_check() -> dict[str, Any]:
    issues = []
    try:
        from libs.shared.redis import check_redis_health
        if not await check_redis_health():
            issues.append("Redis unreachable")
    except Exception:
        issues.append("Redis check failed")

    if issues:
        return {"status": "not_ready", "issues": issues}

    return {"status": "ready", "service": "admin-service", "version": settings.APP_VERSION}


# ─── User Management ──────────────────────────────────────────────────────────


@app.get("/api/v1/admin/users")
async def list_users(request: Request) -> dict[str, Any]:
    """List users with pagination and filtering."""
    # TODO: Implement with UserRepository
    return {
        "data": [],
        "pagination": {"page": 1, "pageSize": 20, "totalItems": 0, "totalPages": 0},
    }


@app.get("/api/v1/admin/users/{user_id}")
async def get_user(user_id: str) -> dict[str, Any]:
    """Get user details with masked PII."""
    # TODO: Implement with UserRepository
    return {"data": None}


@app.post("/api/v1/admin/users/{user_id}/suspend")
async def suspend_user(user_id: str) -> dict[str, Any]:
    """Suspend a user account."""
    # TODO: Implement with UserRepository
    return {"data": {"status": "suspended"}}


# ─── Content Management ───────────────────────────────────────────────────────


@app.get("/api/v1/admin/questions")
async def list_questions() -> dict[str, Any]:
    """List all questions with filtering."""
    # TODO: Implement with QuestionRepository
    return {"data": [], "pagination": {}}


@app.post("/api/v1/admin/questions")
async def create_question() -> dict[str, Any]:
    """Create a new question."""
    # TODO: Implement with QuestionRepository
    return {"data": None}


# ─── System Metrics ───────────────────────────────────────────────────────────


@app.get("/api/v1/admin/metrics")
async def get_system_metrics() -> dict[str, Any]:
    """Get system health and usage metrics."""
    # TODO: Implement metrics aggregation from database
    return {
        "data": {
            "active_users": 0,
            "evaluations_today": 0,
            "average_latency_ms": 0,
            "error_rate": 0,
        }
    }


@app.get("/api/v1/admin/feature-flags")
async def list_feature_flags() -> dict[str, Any]:
    """List all feature flags."""
    # TODO: Implement with database query
    return {"data": []}


@app.get("/api/v1/admin/system-config")
async def get_system_config() -> dict[str, Any]:
    """Get system configuration."""
    # TODO: Implement with database query
    return {"data": {}}
