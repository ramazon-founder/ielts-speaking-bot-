"""Repository for Evaluation aggregate (sessions, submissions, scores)."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from datetime import UTC
from uuid import UUID

from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from libs.database.models import (
    DimensionScore,
    EvaluationSession,
    ProcessingJob,
    VoiceSubmission,
)
from libs.database.repositories.base import BaseRepository

logger = logging.getLogger(__name__)


class EvaluationRepository(BaseRepository[EvaluationSession]):
    """Repository for EvaluationSession entity operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(EvaluationSession, session)

    async def get_with_relations(self, evaluation_id: UUID) -> EvaluationSession | None:
        """Get an evaluation with all related entities eagerly loaded."""
        stmt = (
            select(EvaluationSession)
            .options(
                selectinload(EvaluationSession.submissions),
                selectinload(EvaluationSession.dimension_scores),
                selectinload(EvaluationSession.feedback),
            )
            .where(EvaluationSession.evaluation_id == evaluation_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_evaluations(
        self,
        user_id: UUID,
        *,
        offset: int = 0,
        limit: int = 20,
    ) -> Sequence[EvaluationSession]:
        """Get a user's evaluation history, ordered by most recent first."""
        stmt = (
            select(EvaluationSession)
            .where(EvaluationSession.user_id == user_id)
            .order_by(EvaluationSession.started_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_active_for_user(self, user_id: UUID) -> EvaluationSession | None:
        """Get the user's currently in-progress evaluation (if any)."""
        stmt = (
            select(EvaluationSession)
            .where(EvaluationSession.user_id == user_id)
            .where(EvaluationSession.status.in_(["started", "in_progress"]))
            .order_by(EvaluationSession.started_at.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_completed_count(self, user_id: UUID) -> int:
        """Count completed evaluations for a user."""
        stmt = (
            select(func.count())
            .select_from(EvaluationSession)
            .where(EvaluationSession.user_id == user_id)
            .where(EvaluationSession.status == "completed")
        )
        result = await self.session.execute(stmt)
        return result.scalar_one()

    async def get_best_band_score(self, user_id: UUID) -> float | None:
        """Get the user's best band score across all evaluations."""
        stmt = (
            select(func.max(EvaluationSession.band_score))
            .where(EvaluationSession.user_id == user_id)
            .where(EvaluationSession.band_score.isnot(None))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_latest_band_score(self, user_id: UUID) -> float | None:
        """Get the user's most recent band score."""
        stmt = (
            select(EvaluationSession.band_score)
            .where(EvaluationSession.user_id == user_id)
            .where(EvaluationSession.band_score.isnot(None))
            .order_by(EvaluationSession.completed_at.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_evaluations_today(self) -> int:
        """Count evaluations started today (system-wide metric)."""
        from datetime import datetime

        today_start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        stmt = (
            select(func.count())
            .select_from(EvaluationSession)
            .where(EvaluationSession.started_at >= today_start)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one()

    async def complete_evaluation(
        self,
        evaluation_id: UUID,
        *,
        band_score: float | None = None,
        band_score_confidence: float | None = None,
        cefr_level: str | None = None,
        total_speech_duration_seconds: float | None = None,
        total_word_count: int | None = None,
        processing_latency_ms: int | None = None,
    ) -> None:
        """Mark an evaluation as completed with final scores."""
        from datetime import datetime

        stmt = (
            update(EvaluationSession)
            .where(EvaluationSession.evaluation_id == evaluation_id)
            .values(
                status="completed",
                completed_at=datetime.now(UTC),
                band_score=band_score,
                band_score_confidence=band_score_confidence,
                cefr_level=cefr_level,
                total_speech_duration_seconds=total_speech_duration_seconds,
                total_word_count=total_word_count,
                processing_latency_ms=processing_latency_ms,
            )
        )
        await self.session.execute(stmt)

    async def abandon_evaluation(self, evaluation_id: UUID, reason: str | None = None) -> None:
        """Mark an evaluation as abandoned."""
        from datetime import datetime

        stmt = (
            update(EvaluationSession)
            .where(EvaluationSession.evaluation_id == evaluation_id)
            .values(
                status="abandoned",
                completed_at=datetime.now(UTC),
                abort_reason=reason,
            )
        )
        await self.session.execute(stmt)

    async def get_pending_submissions(self, evaluation_id: UUID) -> Sequence[VoiceSubmission]:
        """Get voice submissions that haven't been processed yet."""
        stmt = (
            select(VoiceSubmission)
            .where(VoiceSubmission.evaluation_id == evaluation_id)
            .where(VoiceSubmission.processing_status == "pending")
            .order_by(VoiceSubmission.question_number)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()


class VoiceSubmissionRepository(BaseRepository[VoiceSubmission]):
    """Repository for VoiceSubmission entity operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(VoiceSubmission, session)

    async def get_with_segments(self, submission_id: UUID) -> VoiceSubmission | None:
        """Get a submission with its transcript segments."""

        stmt = (
            select(VoiceSubmission)
            .options(selectinload(VoiceSubmission.transcript_segments))
            .where(VoiceSubmission.submission_id == submission_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_evaluation(self, evaluation_id: UUID) -> Sequence[VoiceSubmission]:
        """Get all submissions for an evaluation, ordered by question number."""
        stmt = (
            select(VoiceSubmission)
            .where(VoiceSubmission.evaluation_id == evaluation_id)
            .order_by(VoiceSubmission.question_number)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def update_processing_status(
        self,
        submission_id: UUID,
        status: str,
        *,
        asr_confidence: float | None = None,
        word_count: int | None = None,
        language_detected: str | None = None,
    ) -> None:
        """Update the processing status of a submission."""
        kwargs: dict[str, Any] = {"processing_status": status}
        if asr_confidence is not None:
            kwargs["asr_confidence"] = asr_confidence
        if word_count is not None:
            kwargs["word_count"] = word_count
        if language_detected is not None:
            kwargs["language_detected"] = language_detected

        stmt = (
            update(VoiceSubmission)
            .where(VoiceSubmission.submission_id == submission_id)
            .values(**kwargs)
        )
        await self.session.execute(stmt)


class ProcessingJobRepository(BaseRepository[ProcessingJob]):
    """Repository for ProcessingJob tracking."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(ProcessingJob, session)

    async def get_jobs_for_evaluation(self, evaluation_id: UUID) -> Sequence[ProcessingJob]:
        """Get all processing jobs for an evaluation."""
        stmt = (
            select(ProcessingJob)
            .where(ProcessingJob.evaluation_id == evaluation_id)
            .order_by(ProcessingJob.created_at)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_stale_jobs(self, timeout_seconds: int = 300) -> Sequence[ProcessingJob]:
        """Find jobs that have been running longer than the timeout."""
        from datetime import datetime, timedelta

        cutoff = datetime.now(UTC) - timedelta(seconds=timeout_seconds)
        stmt = (
            select(ProcessingJob)
            .where(ProcessingJob.status == "processing")
            .where(ProcessingJob.started_at < cutoff)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()


class DimensionScoreRepository(BaseRepository[DimensionScore]):
    """Repository for DimensionScore operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(DimensionScore, session)

    async def get_for_evaluation(self, evaluation_id: UUID) -> Sequence[DimensionScore]:
        """Get all dimension scores for an evaluation."""
        stmt = (
            select(DimensionScore)
            .where(DimensionScore.evaluation_id == evaluation_id)
            .order_by(DimensionScore.dimension)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_user_dimension_averages(self, user_id: UUID) -> dict[str, float]:
        """Get average score per dimension across all completed evaluations for a user."""
        stmt = (
            select(
                DimensionScore.dimension,
                func.avg(DimensionScore.score).label("avg_score"),
            )
            .join(EvaluationSession, DimensionScore.evaluation_id == EvaluationSession.evaluation_id)
            .where(EvaluationSession.user_id == user_id)
            .where(EvaluationSession.status == "completed")
            .group_by(DimensionScore.dimension)
        )
        result = await self.session.execute(stmt)
        return {row.dimension: round(row.avg_score, 2) for row in result.all()}
