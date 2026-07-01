"""Question Bank Management Microservice.

Manages IELTS speaking questions, categories, cue cards for IELTS Parts 1/2/3,
and tracks question usage to avoid repetition.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from libs.database.engine import get_db
from libs.database.repositories.question_repository import (
    QuestionRepository,
)
from libs.shared.config import get_settings
from libs.shared.error_handlers import register_exception_handlers
from libs.shared.log_config import setup_logging
from libs.shared.middleware import register_middleware
from libs.shared.redis import close_redis, get_redis

logger = logging.getLogger(__name__)
settings = get_settings()


# ─── Request/Response Models ─────────────────────────────────────────────


class NextQuestionRequest(BaseModel):
    """Request for the next question."""
    user_id: str
    mode: str = "quick"
    part: int | None = None
    difficulty: str | None = None
    category: str | None = None


class QuestionResponse(BaseModel):
    """Response with a question."""
    question_id: str
    question_text: str
    part: int
    difficulty: str
    category: str
    cue_card_points: list[str] | None = None
    follow_up_topics: list[str] | None = None


class QuestionStatsResponse(BaseModel):
    """Response with question bank statistics."""
    total_questions: int
    by_part: dict[str, int]
    by_difficulty: dict[str, int]
    user_usage_count: int


# ─── Application State ────────────────────────────────────────────────────────


class AppState:
    def __init__(self) -> None:
        self.startup_time: str | None = None


state = AppState()


# ─── Lifecycle ────────────────────────────────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(
        level=settings.LOG_LEVEL.value,
        json_output=settings.ENVIRONMENT.value == "production",
    )
    state.startup_time = __import__("datetime").datetime.now(
        __import__("datetime").timezone.utc
    ).isoformat()

    try:
        await get_redis()
        logger.info("Redis connected")
    except Exception:
        logger.warning("Redis connection failed")

    logger.info("Question service starting")
    yield
    logger.info("Question service shutting down")
    await close_redis()


# ─── FastAPI App ─────────────────────────────────────────────────────────────

app = FastAPI(
    title="IELTS Speaking Coach — Question Service",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)
register_middleware(app)
register_exception_handlers(app)


# ─── Endpoints ────────────────────────────────────────────────────────────────


@app.post("/internal/questions/next")
async def get_next_question(
    request: NextQuestionRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Get the next appropriate question for a user.

    Considers:
    - User's recent usage history (avoid repetition)
    - Mode (quick/full/focused)
    - Part filtering
    - Difficulty filtering
    """
    from uuid import UUID

    question_repo = QuestionRepository(db)
    user_id = UUID(request.user_id)

    questions = await question_repo.get_random_for_user(
        user_id,
        part=request.part,
        difficulty=request.difficulty,
        limit=1,
    )

    if not questions:
        # Fall back: try without user exclusion
        questions = await question_repo.get_random_for_user(
            user_id,
            part=request.part,
            difficulty=request.difficulty,
            exclude_used=False,
            limit=1,
        )

    if not questions:
        return {"data": None, "message": "No questions available matching your criteria"}

    q = questions[0]
    return {
        "data": {
            "question_id": str(q.question_id),
            "question_text": q.question_text,
            "part": q.part,
            "difficulty": q.difficulty,
            "category": q.category.category_name if q.category else "General",
            "cue_card_points": q.cue_card_points,
            "follow_up_topics": q.follow_up_topics,
        }
    }


@app.get("/internal/questions/{question_id}")
async def get_question(
    question_id: str,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Get a specific question by ID."""
    from uuid import UUID

    repo = QuestionRepository(db)
    question = await repo.get_with_category(UUID(question_id))
    if not question:
        return {"data": None, "message": "Question not found"}

    return {
        "data": {
            "question_id": str(question.question_id),
            "question_text": question.question_text,
            "part": question.part,
            "difficulty": question.difficulty,
            "category": question.category.category_name if question.category else "General",
            "cue_card_points": question.cue_card_points,
            "follow_up_topics": question.follow_up_topics,
        }
    }


@app.get("/internal/questions/stats")
async def get_question_stats(
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Get question bank statistics."""
    repo = QuestionRepository(db)
    total = await repo.count(is_active=True)
    by_part = await repo.get_question_count()

    return {
        "data": {
            "total_questions": total,
            "by_part": by_part,
        }
    }


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "healthy", "service": "question-service", "version": settings.APP_VERSION}


@app.get("/ready")
async def readiness() -> dict[str, Any]:
    return {"status": "ready", "service": "question-service", "version": settings.APP_VERSION}
