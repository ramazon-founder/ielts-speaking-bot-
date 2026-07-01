"""Processing Orchestrator Service — FastAPI Application.

Coordinates the end-to-end evaluation pipeline as defined in the
Architecture Design Specification (Section 3, Component 3).

Responsibilities:
- Receive evaluation start requests from the bot service
- Dispatch processing jobs to background workers
- Monitor task completion with timeout handling
- Aggregate results and trigger band calculation
- Coordinate feedback generation and report delivery
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from libs.database.engine import get_db
from libs.database.models import EvaluationSession, ProcessingJob, VoiceSubmission
from libs.database.repositories.evaluation_repository import (
    EvaluationRepository,
    ProcessingJobRepository,
    VoiceSubmissionRepository,
)
from libs.database.repositories.user_repository import UserRepository
from libs.shared.config import get_settings
from libs.shared.error_handlers import register_exception_handlers
from libs.shared.log_config import setup_logging
from libs.shared.middleware import register_middleware
from libs.shared.redis import close_redis, get_redis
from libs.shared.schemas import (
    Dimension,
    EvaluationMode,
    EvaluationStatus,
    ProcessingStatus,
)

logger = logging.getLogger(__name__)
settings = get_settings()


# ─── Request/Response Models ─────────────────────────────────────────────


class EvaluationRequest(BaseModel):
    """Request to start an evaluation."""
    user_id: str
    mode: EvaluationMode
    focused_dimension: Dimension | None = None


class VoiceSubmissionRequest(BaseModel):
    """Request to submit a voice message for processing."""
    question_number: int = Field(..., ge=1, le=15)
    ielts_part: int = Field(..., ge=1, le=3)
    telegram_file_id: str
    duration_seconds: float = Field(..., ge=2.0, le=300.0)
    file_size_bytes: int = Field(..., gt=0)


class JobStatusResponse(BaseModel):
    """Response with job processing status."""
    job_id: str
    evaluation_id: str
    status: ProcessingStatus
    service_name: str
    started_at: str | None = None
    completed_at: str | None = None
    error_message: str | None = None
    latency_ms: int | None = None


class EvaluationResultResponse(BaseModel):
    """Response with complete evaluation results."""
    evaluation_id: str
    status: EvaluationStatus
    band_score: float | None = None
    band_score_confidence: float | None = None
    cefr_level: str | None = None
    dimension_scores: list[dict] = Field(default_factory=list)
    processing_latency_ms: int | None = None


# ─── Application State ────────────────────────────────────────────────────────


class AppState:
    def __init__(self) -> None:
        self.startup_time: str | None = None
        self.worker_running: bool = False


state = AppState()


# ─── Lifecycle ────────────────────────────────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(
        level=settings.LOG_LEVEL.value,
        json_output=settings.ENVIRONMENT.value == "production",
    )
    state.startup_time = datetime.now(UTC).isoformat()

    try:
        await get_redis()
        logger.info("Redis connected")
    except Exception:
        logger.warning("Redis connection failed")

    # Start background worker
    from services.pipeline.background import get_worker, register_task
    from services.pipeline.orchestrator_engine import OrchestratorEngine

    engine = OrchestratorEngine()

    async def process_submission_task(payload: dict[str, Any]) -> dict[str, Any]:
        """Background task: process a voice submission through the full pipeline."""
        from libs.database.engine import SessionFactory
        async with SessionFactory() as db:
            return await engine.process_submission(
                db,
                evaluation_id=__import__("uuid").UUID(payload["evaluation_id"]),
                submission_id=__import__("uuid").UUID(payload["submission_id"]),
            )

    register_task("process_submission", process_submission_task)

    worker = get_worker()
    await worker.start()
    state.worker_running = True

    logger.info("Orchestrator service starting (worker started)")

    yield

    logger.info("Orchestrator service shutting down")
    await worker.stop()
    state.worker_running = False
    await close_redis()


# ─── FastAPI App ─────────────────────────────────────────────────────────────

app = FastAPI(
    title="IELTS Speaking Coach — Processing Orchestrator",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)
register_middleware(app)
register_exception_handlers(app)


# ─── API Endpoints ────────────────────────────────────────────────────────────


@app.post("/api/v1/evaluations")
async def create_evaluation(
    request: EvaluationRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Start a new evaluation session."""
    from uuid import UUID

    user = await user_repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    active = await eval_repo.get_active_for_user(user_id)
    if active:
        raise HTTPException(
            status_code=409,
            detail="You have an evaluation in progress. Complete it first.",
        )

    if request.mode == EvaluationMode.FOCUSED and request.focused_dimension is None:
        raise HTTPException(
            status_code=400,
            detail="focused_dimension is required when mode is 'focused'",
        )

    evaluation = EvaluationSession(
        user_id=user_id,
        mode=request.mode.value,
        focused_dimension=request.focused_dimension.value if request.focused_dimension else None,
        status="started",
    )
    await eval_repo.create(evaluation)

    logger.info(
        "Evaluation started",
        extra={"evaluation_id": str(evaluation.evaluation_id), "user_id": request.user_id},
    )

    return {
        "data": {
            "evaluation_id": str(evaluation.evaluation_id),
            "status": "started",
            "mode": request.mode.value,
        }
    }


@app.post("/api/v1/evaluations/{evaluation_id}/submit")
async def submit_voice(
    evaluation_id: str,
    request: VoiceSubmissionRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Submit a voice message for an evaluation.

    Immediately returns 200 to acknowledge receipt. Processing happens
    in the background via the worker pool.
    """
    from uuid import UUID

    eval_repo = EvaluationRepository(db)
    sub_repo = VoiceSubmissionRepository(db)

    uid = UUID(evaluation_id)
    evaluation = await eval_repo.get_by_id(uid)
    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")

    if evaluation.status in ("completed", "abandoned", "failed"):
        raise HTTPException(status_code=400, detail=f"Evaluation is already {evaluation.status}")

    # Create submission
    submission = VoiceSubmission(
        evaluation_id=uid,
        question_number=request.question_number,
        ielts_part=request.ielts_part,
        duration_seconds=request.duration_seconds,
        telegram_file_id=request.telegram_file_id,
        file_size_bytes=request.file_size_bytes,
        processing_status="pending",
    )
    await sub_repo.create(submission)

    # Update evaluation status to in_progress
    if evaluation.status == "started":
        from sqlalchemy import update
        stmt = (
            update(EvaluationSession)
            .where(EvaluationSession.evaluation_id == uid)
            .values(status="in_progress")
        )
        await db.execute(stmt)

    # Create processing jobs for each AI service
    ai_services = [
        "asr", "pronunciation", "fluency", "grammar",
        "vocabulary", "coherence", "confidence", "feedback",
    ]
    job_repo = ProcessingJobRepository(db)
    for service_name in ai_services:
        job = ProcessingJob(
            evaluation_id=uid,
            service_name=service_name,
            status="queued",
        )
        await job_repo.create(job)

    await db.commit()

    # Dispatch background processing
    from services.pipeline.background import get_dispatcher
    dispatcher = get_dispatcher()
    await dispatcher.dispatch(
        task_name="process_submission",
        payload={
            "evaluation_id": str(uid),
            "submission_id": str(submission.submission_id),
        },
        priority=10,  # Voice processing is high priority
        max_retries=settings.PROCESSING_RETRY_MAX_ATTEMPTS,
    )

    logger.info(
        "Voice submission received and dispatched",
        extra={
            "evaluation_id": evaluation_id,
            "submission_id": str(submission.submission_id),
            "question_number": request.question_number,
        },
    )

    return {
        "data": {
            "submission_id": str(submission.submission_id),
            "status": "processing",
            "jobs_created": len(ai_services),
            "message": "Processing started in background. Check status at /api/v1/evaluations/{id}",
        }
    }


@app.get("/api/v1/evaluations/{evaluation_id}")
async def get_evaluation(
    evaluation_id: str,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Get the evaluation result."""
    from uuid import UUID

    eval_repo = EvaluationRepository(db)
    evaluation = await eval_repo.get_with_relations(UUID(evaluation_id))
    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")

    dimension_scores = []
    if evaluation.dimension_scores:
        dimension_scores = [
            {
                "dimension": ds.dimension,
                "score": ds.score,
                "confidence": ds.confidence,
                "strongest_aspect": ds.strongest_aspect,
                "weakest_aspect": ds.weakest_aspect,
            }
            for ds in evaluation.dimension_scores
        ]

    return {
        "data": {
            "evaluation_id": str(evaluation.evaluation_id),
            "status": evaluation.status,
            "mode": evaluation.mode,
            "band_score": evaluation.band_score,
            "band_score_confidence": evaluation.band_score_confidence,
            "cefr_level": evaluation.cefr_level,
            "total_speech_duration_seconds": evaluation.total_speech_duration_seconds,
            "total_word_count": evaluation.total_word_count,
            "processing_latency_ms": evaluation.processing_latency_ms,
            "started_at": evaluation.started_at.isoformat(),
            "completed_at": evaluation.completed_at.isoformat() if evaluation.completed_at else None,
            "dimension_scores": dimension_scores,
            "submissions_count": len(evaluation.submissions) if evaluation.submissions else 0,
        }
    }


@app.get("/api/v1/evaluations/{evaluation_id}/jobs")
async def get_evaluation_jobs(
    evaluation_id: str,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Get processing jobs for an evaluation."""
    from uuid import UUID

    job_repo = ProcessingJobRepository(db)
    jobs = await job_repo.get_jobs_for_evaluation(UUID(evaluation_id))

    return {
        "data": [
            {
                "job_id": str(job.job_id),
                "service_name": job.service_name,
                "status": job.status,
                "started_at": job.started_at.isoformat() if job.started_at else None,
                "completed_at": job.completed_at.isoformat() if job.completed_at else None,
                "error_message": job.error_message,
                "latency_ms": job.latency_ms,
            }
            for job in jobs
        ]
    }


@app.post("/api/v1/evaluations/{evaluation_id}/cancel")
async def cancel_evaluation(
    evaluation_id: str,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Cancel an in-progress evaluation."""
    from datetime import datetime, timezone
    from uuid import UUID

    eval_repo = EvaluationRepository(db)
    uid = UUID(evaluation_id)
    evaluation = await eval_repo.get_by_id(uid)
    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")

    if evaluation.status not in ("started", "in_progress"):
        raise HTTPException(status_code=400, detail=f"Cannot cancel evaluation in '{evaluation.status}' status")

    from sqlalchemy import update
    stmt = (
        update(EvaluationSession)
        .where(EvaluationSession.evaluation_id == uid)
        .values(
            status="abandoned",
            completed_at=datetime.now(timezone.utc),
            abort_reason="Cancelled by user",
        )
    )
    await db.execute(stmt)
    await db.commit()

    return {"data": {"evaluation_id": evaluation_id, "status": "abandoned"}}


@app.post("/api/v1/recovery/run")
async def run_recovery(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Trigger a recovery cycle for stale jobs and evaluations."""
    from services.pipeline.recovery import RecoveryManager

    manager = RecoveryManager()
    result = await manager.run_recovery_cycle(db)
    return {"data": result}


@app.get("/health")
async def health() -> dict[str, Any]:
    return {
        "status": "healthy",
        "service": "orchestrator",
        "version": settings.APP_VERSION,
        "worker_running": state.worker_running,
    }


@app.get("/ready")
async def readiness() -> dict[str, Any]:
    issues = []
    if not state.worker_running:
        issues.append("Background worker not running")

    try:
        from libs.shared.redis import check_redis_health
        if not await check_redis_health():
            issues.append("Redis unreachable")
    except Exception:
        issues.append("Redis check failed")

    try:
        from libs.database.engine import check_database_health
        if not await check_database_health():
            issues.append("Database unreachable")
    except Exception:
        issues.append("Database check failed")

    if issues:
        return {"status": "not_ready", "issues": issues}

    return {"status": "ready", "service": "orchestrator", "version": settings.APP_VERSION}
