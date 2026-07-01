"""FastAPI dependency injection providers.

Centralizes dependency creation for database sessions, Redis clients,
health checkers, and other shared resources.
"""

from __future__ import annotations

from typing import Annotated

import redis.asyncio as aioredis
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from libs.database.engine import get_db
from libs.shared.config import Settings, get_settings
from libs.shared.health import HealthChecker
from libs.shared.redis import get_redis


async def get_redis_client() -> aioredis.Redis:
    """FastAPI dependency that yields a Redis client."""
    return await get_redis()


async def get_settings_dep() -> Settings:
    """FastAPI dependency that yields application settings."""
    return get_settings()


def get_health_checker() -> HealthChecker:
    """Create a health checker with registered component checks."""
    settings = get_settings()
    checker = HealthChecker(
        service_name="speaking-checker",
        version=settings.APP_VERSION,
    )

    # Register database health check
    async def check_database() -> bool:
        from libs.database.engine import check_database_health
        return await check_database_health()

    # Register Redis health check
    async def check_redis() -> bool:
        from libs.shared.redis import check_redis_health
        return await check_redis_health()

    checker.register("database", check_database)
    checker.register("redis", check_redis)

    return checker


# Type aliases for FastAPI Depends (renamed to avoid conflict with Settings class)
DBSession = Annotated[AsyncSession, Depends(get_db)]
RedisClient = Annotated[aioredis.Redis, Depends(get_redis_client)]
AppSettingsDep = Annotated[Settings, Depends(get_settings_dep)]
