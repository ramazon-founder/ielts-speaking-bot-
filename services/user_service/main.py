"""User Management Microservice.

Handles user registration, profile management, preferences, and consent tracking.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from libs.database.engine import get_db
from libs.database.repositories.user_repository import UserRepository
from libs.shared.config import get_settings
from libs.shared.error_handlers import register_exception_handlers
from libs.shared.log_config import setup_logging
from libs.shared.middleware import register_middleware
from libs.shared.redis import close_redis, get_redis

logger = logging.getLogger(__name__)
settings = get_settings()


# ─── Request/Response Models ─────────────────────────────────────────────


class CreateUserRequest(BaseModel):
    """Request to create a new user."""
    telegram_user_id: int
    telegram_username: str | None = None
    first_name: str
    language_preference: str = "en"


class UserResponse(BaseModel):
    """Response with user data."""
    user_id: str
    telegram_user_id: int
    first_name: str
    telegram_username: str | None = None
    language_preference: str
    account_status: str
    evaluation_count: int
    created_at: str


# ─── Lifecycle ────────────────────────────────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(
        level=settings.LOG_LEVEL.value,
        json_output=settings.ENVIRONMENT.value == "production",
    )

    try:
        await get_redis()
        logger.info("Redis connected")
    except Exception:
        logger.warning("Redis connection failed")

    logger.info("User service starting")
    yield
    logger.info("User service shutting down")
    await close_redis()


# ─── Application State ────────────────────────────────────────────────────────


class AppState:
    def __init__(self) -> None:
        self.startup_time: str | None = None


state = AppState()


# ─── FastAPI App ─────────────────────────────────────────────────────────────

app = FastAPI(
    title="IELTS Speaking Coach — User Service",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)
register_middleware(app)
register_exception_handlers(app)


# ─── Endpoints ────────────────────────────────────────────────────────────────


@app.get("/internal/users/{telegram_user_id}")
async def get_user_by_telegram_id(
    telegram_user_id: int,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Look up a user by Telegram user ID."""
    repo = UserRepository(db)
    user = await repo.get_by_telegram_id(telegram_user_id)
    if not user:
        return {"data": None}

    return {
        "data": {
            "user_id": str(user.user_id),
            "telegram_user_id": user.telegram_user_id,
            "first_name": user.first_name,
            "telegram_username": user.telegram_username,
            "language_preference": user.language_preference,
            "account_status": user.account_status,
            "evaluation_count": user.evaluation_count,
            "created_at": user.created_at.isoformat(),
        }
    }


@app.post("/internal/users")
async def create_user(
    request: CreateUserRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Create a new user or return existing user."""
    repo = UserRepository(db)
    user, is_new = await repo.get_or_create_by_telegram_id(
        request.telegram_user_id,
        first_name=request.first_name,
        telegram_username=request.telegram_username,
        language_preference=request.language_preference,
    )

    return {
        "data": {
            "user_id": str(user.user_id),
            "telegram_user_id": user.telegram_user_id,
            "first_name": user.first_name,
            "is_new": is_new,
        }
    }


@app.get("/internal/users/{user_id}/progress")
async def get_user_progress(
    user_id: str,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Get user progress summary."""
    from uuid import UUID

    from libs.database.repositories.evaluation_repository import (
        DimensionScoreRepository,
        EvaluationRepository,
    )

    eval_repo = EvaluationRepository(db)
    dim_repo = DimensionScoreRepository(db)
    uid = UUID(user_id)

    total = await eval_repo.get_completed_count(uid)
    best_score = await eval_repo.get_best_band_score(uid)
    latest_score = await eval_repo.get_latest_band_score(uid)
    dimension_avgs = await dim_repo.get_user_dimension_averages(uid)

    return {
        "data": {
            "total_evaluations": total,
            "best_band_score": best_score,
            "latest_band_score": latest_score,
            "dimension_averages": dimension_avgs,
        }
    }


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "healthy", "service": "user-service", "version": settings.APP_VERSION}


@app.get("/ready")
async def readiness() -> dict[str, Any]:
    return {"status": "ready", "service": "user-service", "version": settings.APP_VERSION}
