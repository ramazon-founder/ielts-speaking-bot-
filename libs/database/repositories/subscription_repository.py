"""Repository for Subscription aggregate (plans, user subscriptions, quotas)."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from datetime import UTC
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from libs.database.models import SubscriptionPlan, UsageQuota, UserSubscription
from libs.database.repositories.base import BaseRepository

logger = logging.getLogger(__name__)


class SubscriptionPlanRepository(BaseRepository[SubscriptionPlan]):
    """Repository for SubscriptionPlan operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(SubscriptionPlan, session)

    async def get_active_plans(self) -> Sequence[SubscriptionPlan]:
        """Get all active subscription plans, ordered by tier."""
        stmt = (
            select(SubscriptionPlan)
            .where(SubscriptionPlan.is_active.is_(True))
            .order_by(SubscriptionPlan.tier_order)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_name(self, plan_name: str) -> SubscriptionPlan | None:
        """Look up a plan by name."""
        stmt = select(SubscriptionPlan).where(SubscriptionPlan.plan_name == plan_name)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_free_plan(self) -> SubscriptionPlan | None:
        """Get the free tier plan."""
        return await self.get_by_name("free")


class UserSubscriptionRepository(BaseRepository[UserSubscription]):
    """Repository for UserSubscription operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(UserSubscription, session)

    async def get_active_for_user(self, user_id: UUID) -> UserSubscription | None:
        """Get the user's currently active subscription."""
        stmt = (
            select(UserSubscription)
            .options(selectinload(UserSubscription.plan))
            .where(UserSubscription.user_id == user_id)
            .where(UserSubscription.status == "active")
            .order_by(UserSubscription.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_subscription_history(
        self,
        user_id: UUID,
        *,
        offset: int = 0,
        limit: int = 20,
    ) -> Sequence[UserSubscription]:
        """Get a user's subscription history."""
        stmt = (
            select(UserSubscription)
            .options(selectinload(UserSubscription.plan))
            .where(UserSubscription.user_id == user_id)
            .order_by(UserSubscription.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def cancel_subscription(self, subscription_id: UUID) -> None:
        """Cancel a subscription."""
        from datetime import datetime

        stmt = (
            update(UserSubscription)
            .where(UserSubscription.subscription_id == subscription_id)
            .values(status="cancelled", cancelled_at=datetime.now(UTC))
        )
        await self.session.execute(stmt)

    async def get_expiring_subscriptions(self, within_days: int = 7) -> Sequence[UserSubscription]:
        """Find subscriptions expiring within N days."""
        from datetime import datetime, timedelta

        cutoff = datetime.now(UTC) + timedelta(days=within_days)
        stmt = (
            select(UserSubscription)
            .where(UserSubscription.status == "active")
            .where(UserSubscription.end_date <= cutoff)
            .where(UserSubscription.end_date > datetime.now(UTC))
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()


class UsageQuotaRepository(BaseRepository[UsageQuota]):
    """Repository for UsageQuota tracking."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(UsageQuota, session)

    async def get_current_quota(self, user_id: UUID) -> UsageQuota | None:
        """Get the user's current usage quota (for today's period)."""
        from datetime import datetime

        now = datetime.now(UTC)
        stmt = (
            select(UsageQuota)
            .where(UsageQuota.user_id == user_id)
            .where(UsageQuota.quota_period_start <= now)
            .where(UsageQuota.quota_period_end >= now)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def increment_usage(self, user_id: UUID) -> None:
        """Increment evaluations_used for the current quota period."""
        quota = await self.get_current_quota(user_id)
        if quota:
            stmt = (
                update(UsageQuota)
                .where(UsageQuota.quota_id == quota.quota_id)
                .values(evaluations_used=UsageQuota.evaluations_used + 1)
            )
            await self.session.execute(stmt)

    async def has_remaining_quota(self, user_id: UUID) -> bool:
        """Check if the user has remaining evaluation quota."""
        quota = await self.get_current_quota(user_id)
        if quota is None:
            return False
        total = quota.evaluations_limit + quota.bonus_credits
        return quota.evaluations_used < total
