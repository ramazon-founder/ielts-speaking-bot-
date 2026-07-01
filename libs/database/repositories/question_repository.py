"""Repository for Question aggregate and usage tracking."""

from __future__ import annotations

import logging
import random
from collections.abc import Sequence
from datetime import UTC
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from libs.database.models import Question, QuestionCategory, QuestionUsage
from libs.database.repositories.base import BaseRepository

logger = logging.getLogger(__name__)


class QuestionCategoryRepository(BaseRepository[QuestionCategory]):
    """Repository for QuestionCategory operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(QuestionCategory, session)

    async def get_by_name(self, category_name: str) -> QuestionCategory | None:
        """Look up a category by name."""
        stmt = select(QuestionCategory).where(QuestionCategory.category_name == category_name)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_or_create(self, category_name: str, description: str | None = None) -> QuestionCategory:
        """Get an existing category or create a new one."""
        existing = await self.get_by_name(category_name)
        if existing:
            return existing

        category = QuestionCategory(
            category_name=category_name,
            description=description,
        )
        await self.create(category)
        return category


class QuestionRepository(BaseRepository[Question]):
    """Repository for Question entity operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Question, session)

    async def get_random_for_user(
        self,
        user_id: UUID,
        *,
        part: int | None = None,
        difficulty: str | None = None,
        category_id: UUID | None = None,
        exclude_used: bool = True,
        limit: int = 1,
    ) -> Sequence[Question]:
        """Get random questions for a user, avoiding recently used ones.

        Args:
            user_id: The user requesting questions.
            part: Filter by IELTS part (1, 2, or 3).
            difficulty: Filter by difficulty level.
            category_id: Filter by category.
            exclude_used: If True, avoid questions used in last 7 days.
            limit: Number of questions to return.

        Returns:
            List of matching questions.
        """
        stmt = select(Question).where(Question.is_active.is_(True))

        # Apply filters
        if part is not None:
            stmt = stmt.where(Question.part == part)
        if difficulty is not None:
            stmt = stmt.where(Question.difficulty == difficulty)
        if category_id is not None:
            stmt = stmt.where(Question.category_id == category_id)

        # Exclude recently used questions
        if exclude_used:
            from datetime import datetime, timedelta

            seven_days_ago = datetime.now(UTC) - timedelta(days=7)
            used_question_ids = (
                select(QuestionUsage.question_id)
                .where(QuestionUsage.user_id == user_id)
                .where(QuestionUsage.used_at >= seven_days_ago)
            )
            stmt = stmt.where(Question.question_id.notin_(used_question_ids.subquery()))

        result = await self.session.execute(stmt)
        questions = list(result.scalars().all())

        # Randomize selection in Python for true randomness
        random.shuffle(questions)
        return questions[:limit]

    async def get_by_part(self, part: int, limit: int = 50) -> Sequence[Question]:
        """Get all active questions for a given IELTS part."""
        stmt = (
            select(Question)
            .where(Question.part == part)
            .where(Question.is_active.is_(True))
            .order_by(Question.created_at)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_with_category(self, question_id: UUID) -> Question | None:
        """Get a question with its category eagerly loaded."""
        from sqlalchemy.orm import selectinload

        stmt = (
            select(Question)
            .options(selectinload(Question.category))
            .where(Question.question_id == question_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_question_count(self) -> dict[str, int]:
        """Get question counts by part and difficulty."""
        stmt = (
            select(Question.part, Question.difficulty, func.count().label("count"))
            .where(Question.is_active.is_(True))
            .group_by(Question.part, Question.difficulty)
        )
        result = await self.session.execute(stmt)
        counts: dict[str, int] = {}
        for row in result.all():
            counts[f"part{row.part}_{row.difficulty}"] = row.count
        return counts


class QuestionUsageRepository(BaseRepository[QuestionUsage]):
    """Repository for QuestionUsage tracking."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(QuestionUsage, session)

    async def record_usage(
        self,
        question_id: UUID,
        user_id: UUID,
        evaluation_id: UUID,
    ) -> QuestionUsage:
        """Record that a question was used in an evaluation."""
        usage = QuestionUsage(
            question_id=question_id,
            user_id=user_id,
            evaluation_id=evaluation_id,
        )
        return await self.create(usage)

    async def get_user_usage_count(
        self,
        user_id: UUID,
        days: int = 30,
    ) -> int:
        """Count how many unique questions a user has seen in the given period."""
        from datetime import datetime, timedelta

        cutoff = datetime.now(UTC) - timedelta(days=days)
        stmt = (
            select(func.count(func.distinct(QuestionUsage.question_id)))
            .where(QuestionUsage.user_id == user_id)
            .where(QuestionUsage.used_at >= cutoff)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one()

    async def get_user_usage_by_part(self, user_id: UUID) -> dict[int, int]:
        """Count question usage per IELTS part for a user."""
        stmt = (
            select(Question.part, func.count().label("count"))
            .join(QuestionUsage, QuestionUsage.question_id == Question.question_id)
            .where(QuestionUsage.user_id == user_id)
            .group_by(Question.part)
        )
        result = await self.session.execute(stmt)
        return {row.part: row.count for row in result.all()}
