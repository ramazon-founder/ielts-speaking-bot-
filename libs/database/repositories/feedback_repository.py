"""Repository for Feedback aggregate (reports, exercise recommendations)."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from libs.database.models import ExerciseRecommendation, FeedbackReport
from libs.database.repositories.base import BaseRepository

logger = logging.getLogger(__name__)


class FeedbackRepository(BaseRepository[FeedbackReport]):
    """Repository for FeedbackReport entity operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(FeedbackReport, session)

    async def get_for_evaluation(self, evaluation_id: UUID) -> FeedbackReport | None:
        """Get the feedback report for a specific evaluation."""
        stmt = (
            select(FeedbackReport)
            .where(FeedbackReport.evaluation_id == evaluation_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_with_exercises(self, feedback_id: UUID) -> FeedbackReport | None:
        """Get a feedback report with its exercise recommendations."""
        stmt = (
            select(FeedbackReport)
            .options(selectinload(FeedbackReport.exercises))
            .where(FeedbackReport.feedback_id == feedback_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_feedback_history(
        self,
        user_id: UUID,
        *,
        offset: int = 0,
        limit: int = 10,
    ) -> Sequence[FeedbackReport]:
        """Get a user's recent feedback reports."""
        stmt = (
            select(FeedbackReport)
            .join(FeedbackReport.evaluation)
            .where(FeedbackReport.evaluation.has(user_id=user_id))
            .order_by(FeedbackReport.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def submit_rating(
        self,
        feedback_id: UUID,
        rating: int,
        comment: str | None = None,
    ) -> None:
        """Submit user rating for a feedback report."""
        from sqlalchemy import update

        stmt = (
            update(FeedbackReport)
            .where(FeedbackReport.feedback_id == feedback_id)
            .values(user_rating=rating, user_comment=comment)
        )
        await self.session.execute(stmt)


class ExerciseRecommendationRepository(BaseRepository[ExerciseRecommendation]):
    """Repository for ExerciseRecommendation operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(ExerciseRecommendation, session)

    async def get_for_feedback(self, feedback_id: UUID) -> Sequence[ExerciseRecommendation]:
        """Get exercise recommendations for a feedback report."""
        stmt = (
            select(ExerciseRecommendation)
            .where(ExerciseRecommendation.feedback_id == feedback_id)
            .order_by(ExerciseRecommendation.focus_area)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_focus_area(
        self,
        feedback_id: UUID,
        focus_area: str,
    ) -> Sequence[ExerciseRecommendation]:
        """Get exercises for a specific focus area."""
        stmt = (
            select(ExerciseRecommendation)
            .where(ExerciseRecommendation.feedback_id == feedback_id)
            .where(ExerciseRecommendation.focus_area == focus_area)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
