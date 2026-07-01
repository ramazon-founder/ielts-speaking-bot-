"""Base repository with common CRUD operations.

Provides a reusable async SQLAlchemy repository pattern following
clean architecture principles.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import Any, Generic, TypeVar

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

ModelType = TypeVar("ModelType")


class BaseRepository(Generic[ModelType]):
    """Base repository providing common CRUD operations for SQLAlchemy models.

    Subclass this for each aggregate root to provide domain-specific queries.
    """

    def __init__(self, model: type[ModelType], session: AsyncSession) -> None:
        self.model = model
        self.session = session

    async def get_by_id(self, id: Any) -> ModelType | None:
        """Get a single record by primary key."""
        return await self.session.get(self.model, id)

    async def get_all(
        self,
        *,
        offset: int = 0,
        limit: int = 100,
        order_by: Any | None = None,
    ) -> Sequence[ModelType]:
        """Get all records with pagination."""
        stmt = select(self.model)
        if order_by is not None:
            stmt = stmt.order_by(order_by)
        stmt = stmt.offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def count(self, **filters: Any) -> int:
        """Count records matching optional filters."""
        stmt = select(func.count()).select_from(self.model)
        stmt = self._apply_filters(stmt, **filters)
        result = await self.session.execute(stmt)
        return result.scalar_one()

    async def create(self, instance: ModelType) -> ModelType:
        """Add a new record and flush to generate defaults."""
        self.session.add(instance)
        await self.session.flush()
        return instance

    async def create_many(self, instances: Sequence[ModelType]) -> Sequence[ModelType]:
        """Add multiple records."""
        self.session.add_all(list(instances))
        await self.session.flush()
        return instances

    async def update(self, instance: ModelType, **kwargs: Any) -> ModelType:
        """Update a record's attributes (optimistic update via version)."""
        for key, value in kwargs.items():
            if hasattr(instance, key):
                setattr(instance, key, value)
        await self.session.flush()
        return instance

    async def delete(self, instance: ModelType) -> None:
        """Soft or hard delete a record."""
        await self.session.delete(instance)
        await self.session.flush()

    async def exists(self, **filters: Any) -> bool:
        """Check if a record exists matching the given filters."""
        stmt = select(func.count()).select_from(self.model)
        stmt = self._apply_filters(stmt, **filters)
        result = await self.session.execute(stmt)
        return result.scalar_one() > 0

    def _apply_filters(self, stmt: Select, **filters: Any) -> Select:
        """Apply equality filters to a query statement."""
        for key, value in filters.items():
            if hasattr(self.model, key) and value is not None:
                stmt = stmt.where(getattr(self.model, key) == value)
        return stmt
