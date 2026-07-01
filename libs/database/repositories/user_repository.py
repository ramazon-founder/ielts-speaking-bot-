"""Repository for User aggregate and related entities."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from datetime import UTC

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from libs.database.models import User
from libs.database.repositories.base import BaseRepository

logger = logging.getLogger(__name__)


class UserRepository(BaseRepository[User]):
    """Repository for User entity operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(User, session)

    async def get_by_telegram_id(self, telegram_user_id: int) -> User | None:
        """Look up a user by their Telegram user ID."""
        stmt = select(User).where(User.telegram_user_id == telegram_user_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_with_preferences(self, user_id: str) -> User | None:
        """Get a user with their preferences eagerly loaded."""
        stmt = (
            select(User)
            .options(selectinload(User.preferences))
            .where(User.user_id == user_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_or_create_by_telegram_id(
        self,
        telegram_user_id: int,
        **defaults: str,
    ) -> tuple[User, bool]:
        """Get an existing user or create a new one.

        Returns:
            Tuple of (user, is_new).
        """
        user = await self.get_by_telegram_id(telegram_user_id)
        if user:
            return user, False

        user = User(
            telegram_user_id=telegram_user_id,
            first_name=defaults.get("first_name", "User"),
            telegram_username=defaults.get("telegram_username"),
            language_preference=defaults.get("language_preference", "en"),
        )
        await self.create(user)
        return user, True

    async def increment_evaluation_count(self, user_id: str) -> None:
        """Increment the user's evaluation count atomically."""
        from sqlalchemy import update

        stmt = (
            update(User)
            .where(User.user_id == user_id)
            .values(evaluation_count=User.evaluation_count + 1)
        )
        await self.session.execute(stmt)

    async def get_active_users(self, limit: int = 100) -> Sequence[User]:
        """Get all active (non-suspended, non-deleted) users."""
        stmt = (
            select(User)
            .where(User.account_status == "active")
            .where(User.deleted_at.is_(None))
            .order_by(User.created_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def suspend_user(self, user_id: str) -> None:
        """Suspend a user account."""

        from sqlalchemy import update

        stmt = (
            update(User)
            .where(User.user_id == user_id)
            .values(account_status="suspended")
        )
        await self.session.execute(stmt)

    async def soft_delete_user(self, user_id: str) -> None:
        """Soft delete a user by setting deleted_at timestamp."""
        from datetime import datetime

        from sqlalchemy import update

        stmt = (
            update(User)
            .where(User.user_id == user_id)
            .values(deleted_at=datetime.now(UTC), account_status="deleted")
        )
        await self.session.execute(stmt)
