"""Database engine, session factory, and dependency injection.

Provides async SQLAlchemy engine and session management
following the connection strategy from the Database Design Specification
(Section 18.7).
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from libs.shared.config import get_settings

settings = get_settings()


# ─── Engine Creation ──────────────────────────────────────────────────────────

def create_engine(
    database_url: Optional[str] = None,
    pool_size: Optional[int] = None,
    max_overflow: Optional[int] = None,
    echo: Optional[bool] = None,
):
    """Create a new async SQLAlchemy engine with configured pool settings.

    Args:
        database_url: Database connection URL. Defaults to settings.DATABASE_URL.
        pool_size: Connection pool size. Defaults to settings.DATABASE_POOL_SIZE.
        max_overflow: Maximum overflow connections. Defaults to settings.DATABASE_MAX_OVERFLOW.
        echo: SQL echo setting. Defaults to settings.DATABASE_ECHO.

    Returns:
        Configured async SQLAlchemy engine.
    """
    url = database_url or settings.DATABASE_URL
    pool = pool_size or settings.DATABASE_POOL_SIZE
    overflow = max_overflow or settings.DATABASE_MAX_OVERFLOW
    echo_setting = echo if echo is not None else settings.DATABASE_ECHO

    return create_async_engine(
        url,
        pool_size=pool,
        max_overflow=overflow,
        echo=echo_setting,
        pool_pre_ping=True,  # Verify connections before use
        pool_recycle=3600,   # Recycle connections after 1 hour
    )


# ─── Session Factory ──────────────────────────────────────────────────────────

# Global engine instance (lazy initialized)
_engine = None


def get_engine():
    """Get or create the global database engine."""
    global _engine
    if _engine is None:
        _engine = create_engine()
    return _engine


def create_session_factory(engine=None):
    """Create an async session factory.

    Args:
        engine: SQLAlchemy engine. Defaults to the global engine.

    Returns:
        Async sessionmaker bound to the engine.
    """
    engine = engine or get_engine()
    return async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


# Default session factory
SessionFactory = create_session_factory()


# ─── Dependency Injection ─────────────────────────────────────────────────────

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency that yields a database session.

    Usage:
        @app.get("/users/{id}")
        async def get_user(id: str, db: AsyncSession = Depends(get_db)):
            ...

    The session is automatically closed when the request ends.
    """
    async with SessionFactory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ─── Health Check ─────────────────────────────────────────────────────────────

async def check_database_health() -> bool:
    """Check if the database is reachable and responsive.

    Returns:
        True if database is healthy, False otherwise.
    """
    try:
        async with SessionFactory() as session:
            await session.execute(text("SELECT 1"))
            return True
    except Exception:
        return False
