"""Failure recovery module.

Handles graceful recovery from various failure modes:
- Worker crash recovery (resume interrupted jobs)
- Redis restart (reconnect, restore in-memory state)
- Database reconnect (retry with backoff)
- Duplicate webhook detection (idempotency)
- Duplicate submission detection
- Expired session handling
- Partial evaluation recovery
"""

from __future__ import annotations

import logging
import time
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from libs.database.models import (
    EvaluationSession,
    ProcessingJob,
    VoiceSubmission,
)
from libs.shared.config import get_settings
from libs.shared.redis import get_redis

logger = logging.getLogger(__name__)
settings = get_settings()


# ─── Duplicate Detection ─────────────────────────────────────────────────────


class DuplicateDetector:
    """Detects and prevents duplicate processing using Redis idempotency keys."""

    WEBHOOK_TTL = 300  # 5 minutes
    SUBMISSION_TTL = 86400  # 24 hours

    async def is_duplicate_webhook(self, update_id: int) -> bool:
        """Check if a Telegram webhook update has already been processed."""
        try:
            redis = await get_redis()
            key = f"webhook:processed:{update_id}"
            exists = await redis.exists(key)
            if exists:
                return True
            # Mark as processed
            await redis.setex(key, self.WEBHOOK_TTL, "1")
            return False
        except Exception:
            # If Redis is down, allow through (fail open)
            logger.warning("Duplicate check failed (Redis down), allowing webhook")
            return False

    async def is_duplicate_submission(
        self,
        evaluation_id: str,
        telegram_file_id: str,
    ) -> bool:
        """Check if a voice submission has already been processed."""
        try:
            redis = await get_redis()
            key = f"submission:seen:{evaluation_id}:{telegram_file_id}"
            exists = await redis.exists(key)
            if exists:
                return True
            await redis.setex(key, self.SUBMISSION_TTL, "1")
            return False
        except Exception:
            logger.warning("Submission dedup check failed (Redis down)")
            return False


# ─── Session Recovery ────────────────────────────────────────────────────────


class SessionRecovery:
    """Handles recovery of interrupted evaluations and stuck jobs."""

    STALE_JOB_TIMEOUT_SECONDS = 300  # 5 minutes
    STALE_EVALUATION_TIMEOUT_SECONDS = 3600  # 1 hour

    async def recover_stale_jobs(self, db: AsyncSession) -> int:
        """Find and requeue jobs that have been stuck in 'processing' too long.

        Returns the number of jobs recovered.
        """
        cutoff = datetime.now(UTC) - timedelta(seconds=self.STALE_JOB_TIMEOUT_SECONDS)

        stmt = select(ProcessingJob).where(
            ProcessingJob.status == "processing",
            ProcessingJob.started_at < cutoff,
        )
        result = await db.execute(stmt)
        stale_jobs = result.scalars().all()

        recovered = 0
        for job in stale_jobs:
            if job.retry_count < settings.PROCESSING_RETRY_MAX_ATTEMPTS:
                # Requeue the job
                stmt = (
                    update(ProcessingJob)
                    .where(ProcessingJob.job_id == job.job_id)
                    .values(
                        status="queued",
                        retry_count=ProcessingJob.retry_count + 1,
                        error_message=f"Recovered from stale state (attempt {job.retry_count + 1})",
                    )
                )
                await db.execute(stmt)
                recovered += 1
                logger.warning(
                    "Recovered stale job: %s (service=%s, attempt=%d)",
                    job.job_id,
                    job.service_name,
                    job.retry_count + 1,
                )
            else:
                # Mark as failed after max retries
                stmt = (
                    update(ProcessingJob)
                    .where(ProcessingJob.job_id == job.job_id)
                    .values(
                        status="failed",
                        error_message="Max retries exceeded (stale job recovery)",
                    )
                )
                await db.execute(stmt)
                logger.error(
                    "Stale job exceeded max retries: %s (service=%s)",
                    job.job_id,
                    job.service_name,
                )

        if recovered:
            await db.commit()
        return recovered

    async def recover_stale_evaluations(self, db: AsyncSession) -> int:
        """Find evaluations stuck in 'in_progress' and either requeue or fail them.

        Returns the number of evaluations recovered.
        """
        cutoff = datetime.now(UTC) - timedelta(seconds=self.STALE_EVALUATION_TIMEOUT_SECONDS)

        stmt = select(EvaluationSession).where(
            EvaluationSession.status == "in_progress",
            EvaluationSession.started_at < cutoff,
        )
        result = await db.execute(stmt)
        stale_evals = result.scalars().all()

        recovered = 0
        for eval_session in stale_evals:
            # Check if there are any queued/processing jobs still running
            job_stmt = select(ProcessingJob).where(
                ProcessingJob.evaluation_id == eval_session.evaluation_id,
                ProcessingJob.status.in_(["queued", "processing"]),
            )
            job_result = await db.execute(job_stmt)
            active_jobs = job_result.scalars().all()

            if not active_jobs:
                # No active jobs — mark evaluation as failed
                stmt = (
                    update(EvaluationSession)
                    .where(EvaluationSession.evaluation_id == eval_session.evaluation_id)
                    .values(
                        status="failed",
                        completed_at=datetime.now(UTC),
                        abort_reason="Timed out — no active processing jobs",
                    )
                )
                await db.execute(stmt)
                recovered += 1
                logger.warning(
                    "Marked stale evaluation as failed: %s",
                    eval_session.evaluation_id,
                )

        if recovered:
            await db.commit()
        return recovered

    async def get_partial_results(
        self, db: AsyncSession, evaluation_id: UUID
    ) -> dict[str, Any]:
        """Retrieve whatever partial results exist for an incomplete evaluation.

        Used for recovery — returns what we have even if processing didn't complete.
        """
        from libs.database.models import DimensionScore

        # Get completed dimension scores
        stmt = select(DimensionScore).where(
            DimensionScore.evaluation_id == evaluation_id
        )
        result = await db.execute(stmt)
        scores = result.scalars().all()

        # Get completed jobs
        job_stmt = select(ProcessingJob).where(
            ProcessingJob.evaluation_id == evaluation_id,
            ProcessingJob.status == "completed",
        )
        job_result = await db.execute(job_stmt)
        completed_jobs = job_result.scalars().all()

        return {
            "evaluation_id": str(evaluation_id),
            "completed_dimensions": [
                {
                    "dimension": s.dimension,
                    "score": s.score,
                    "confidence": s.confidence,
                }
                for s in scores
            ],
            "completed_services": [j.service_name for j in completed_jobs],
            "partial": True,
        }


# ─── Webhook Idempotency ────────────────────────────────────────────────────


class WebhookIdempotency:
    """Ensures webhook processing is idempotent."""

    def __init__(self) -> None:
        self._duplicate_detector = DuplicateDetector()

    async def should_process(self, update: dict[str, Any]) -> bool:
        """Determine if a webhook update should be processed.

        Returns True if this is a new update that should be handled.
        Returns False if it's a duplicate that should be skipped.
        """
        update_id = update.get("update_id")
        if update_id is None:
            return True

        return not await self._duplicate_detector.is_duplicate_webhook(update_id)

    async def should_process_submission(
        self, evaluation_id: str, telegram_file_id: str
    ) -> bool:
        """Determine if a voice submission should be processed."""
        return not await self._duplicate_detector.is_duplicate_submission(
            evaluation_id, telegram_file_id
        )


# ─── Database Reconnection ───────────────────────────────────────────────────


class DatabaseRecovery:
    """Handles database connection recovery with retry logic."""

    async def with_retry(
        self,
        operation: Any,
        max_retries: int = 3,
        base_delay: float = 1.0,
    ) -> Any:
        """Execute a database operation with retry on connection errors."""
        import asyncio

        last_error: Exception | None = None
        for attempt in range(max_retries):
            try:
                return await operation()
            except Exception as e:
                last_error = e
                if attempt < max_retries - 1:
                    delay = base_delay * (2 ** attempt)
                    logger.warning(
                        "Database operation failed (attempt %d/%d): %s. Retrying in %.1fs",
                        attempt + 1,
                        max_retries,
                        str(e),
                        delay,
                    )
                    await asyncio.sleep(delay)

        logger.error("Database operation failed after %d retries", max_retries)
        raise last_error  # type: ignore[misc]


# ─── Redis Recovery ──────────────────────────────────────────────────────────


class RedisRecovery:
    """Handles Redis connection recovery."""

    async def health_check_with_reconnect(self) -> bool:
        """Check Redis health, attempting reconnect if needed."""
        try:
            from libs.shared.redis import check_redis_health
            return await check_redis_health()
        except Exception:
            logger.warning("Redis health check failed, attempting reconnect")
            try:
                from libs.shared.redis import close_redis, get_redis
                await close_redis()
                redis = await get_redis()
                return await redis.ping()
            except Exception:
                logger.error("Redis reconnect failed")
                return False


# ─── Unified Recovery Manager ────────────────────────────────────────────────


class RecoveryManager:
    """Unified entry point for all recovery operations."""

    def __init__(self) -> None:
        self.duplicates = DuplicateDetector()
        self.session_recovery = SessionRecovery()
        self.webhook_idempotency = WebhookIdempotency()
        self.db_recovery = DatabaseRecovery()
        self.redis_recovery = RedisRecovery()

    async def run_recovery_cycle(self, db: AsyncSession) -> dict[str, int]:
        """Run a full recovery cycle (typically on startup or periodically).

        Returns counts of recovered items.
        """
        logger.info("Starting recovery cycle")

        stale_jobs = await self.session_recovery.recover_stale_jobs(db)
        stale_evals = await self.session_recovery.recover_stale_evaluations(db)
        redis_ok = await self.redis_recovery.health_check_with_reconnect()

        result = {
            "stale_jobs_recovered": stale_jobs,
            "stale_evaluations_recovered": stale_evals,
            "redis_healthy": int(redis_ok),
        }

        logger.info("Recovery cycle complete: %s", result)
        return result
