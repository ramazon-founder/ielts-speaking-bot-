"""Redis client wrapper with connection management.

Provides async Redis operations for caching, session management,
rate limiting, and idempotency key storage as specified in the
Architecture Design Specification (Section 6: Data Storage Layer).
"""

from __future__ import annotations

import json
import logging
import time
from typing import Any

import redis.asyncio as aioredis

from libs.shared.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Global connection pool (lazy initialized)
_pool: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    """Get or create the global Redis connection."""
    global _pool
    if _pool is None:
        _pool = aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
            max_connections=20,
            socket_connect_timeout=5,
            socket_timeout=5,
        )
    return _pool


async def close_redis() -> None:
    """Close the global Redis connection pool."""
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


async def check_redis_health() -> bool:
    """Check if Redis is reachable and responsive.

    Returns:
        True if Redis is healthy, False otherwise.
    """
    try:
        redis = await get_redis()
        return await redis.ping()
    except Exception:
        return False


# ─── Cache Operations ──────────────────────────────────────────────────────


async def cache_get(key: str) -> Any | None:
    """Get a value from cache.

    Args:
        key: Cache key.

    Returns:
        Deserialized value or None if not found.
    """
    try:
        redis = await get_redis()
        raw = await redis.get(key)
        if raw is None:
            return None
        return json.loads(raw)
    except Exception:
        logger.warning("Cache get failed for key: %s", key, exc_info=True)
        return None


async def cache_set(
    key: str,
    value: Any,
    ttl_seconds: int | None = None,
) -> bool:
    """Set a value in cache with optional TTL.

    Args:
        key: Cache key.
        value: Value to cache (will be JSON serialized).
        ttl_seconds: Time-to-live in seconds. Uses default if None.

    Returns:
        True if successful, False otherwise.
    """
    try:
        redis = await get_redis()
        serialized = json.dumps(value, default=str)
        if ttl_seconds is None:
            ttl_seconds = settings.REDIS_CACHE_TTL_SECONDS
        await redis.setex(key, ttl_seconds, serialized)
        return True
    except Exception:
        logger.warning("Cache set failed for key: %s", key, exc_info=True)
        return False


async def cache_delete(key: str) -> bool:
    """Delete a value from cache.

    Args:
        key: Cache key.

    Returns:
        True if key existed, False otherwise.
    """
    try:
        redis = await get_redis()
        return bool(await redis.delete(key))
    except Exception:
        logger.warning("Cache delete failed for key: %s", key, exc_info=True)
        return False


async def cache_invalidate_pattern(pattern: str) -> int:
    """Delete all keys matching a pattern.

    Args:
        pattern: Redis key pattern (e.g., 'user:*').

    Returns:
        Number of keys deleted.
    """
    try:
        redis = await get_redis()
        cursor = 0
        deleted = 0
        while True:
            cursor, keys = await redis.scan(cursor=cursor, match=pattern, count=100)
            if keys:
                deleted += await redis.delete(*keys)
            if cursor == 0:
                break
        return deleted
    except Exception:
        logger.warning("Cache invalidate failed for pattern: %s", pattern, exc_info=True)
        return 0


# ─── Rate Limiting ─────────────────────────────────────────────────────────


async def check_rate_limit(
    key: str,
    max_requests: int,
    window_seconds: int,
) -> tuple[bool, int, int]:
    """Check and increment a rate limit counter.

    Uses a sliding window counter with Redis for distributed rate limiting.

    Args:
        key: Rate limit key (e.g., 'rate:user:12345').
        max_requests: Maximum allowed requests in the window.
        window_seconds: Time window in seconds.

    Returns:
        Tuple of (allowed, remaining, retry_after_seconds).
        allowed: True if request is within limit.
        remaining: Number of requests remaining in the window.
        retry_after_seconds: Seconds until the limit resets (0 if allowed).
    """
    try:
        redis = await get_redis()
        now = int(time.time())
        window_start = now - window_seconds

        # Use a sorted set for sliding window
        pipe = redis.pipeline()
        pipe.zremrangebyscore(key, 0, window_start)  # type: ignore[union-attr]
        pipe.zcard(key)  # type: ignore[union-attr]
        pipe.zadd(key, {str(now): now})  # type: ignore[union-attr]
        pipe.expire(key, window_seconds)  # type: ignore[union-attr]
        results = await pipe.execute()  # type: ignore[union-attr]

        count = results[1]
        if count >= max_requests:
            # Remove the entry we just added since we're over limit
            await redis.zrem(key, str(now))
            # Find the oldest entry's score to calculate retry_after
            oldest_entries = await redis.zrange(
                key, 0, 0, withscores=True
            )
            if oldest_entries:
                oldest_score = int(oldest_entries[0][1])
                retry_after = window_seconds - (now - oldest_score)
            else:
                retry_after = window_seconds
            return False, 0, max(retry_after, 1)

        return True, max_requests - count - 1, 0
    except Exception:
        logger.warning("Rate limit check failed for key: %s", key, exc_info=True)
        # Fail open — allow the request if Redis is down
        return True, max_requests, 0


# ─── Idempotency ───────────────────────────────────────────────────────────


async def check_idempotency(
    key: str,
    ttl_seconds: int = 86400,
) -> tuple[bool, str | None]:
    """Check if an idempotency key has been used.

    Args:
        key: Idempotency key.
        ttl_seconds: How long to remember the key (default 24h).

    Returns:
        Tuple of (is_new, stored_response_json).
        is_new: True if the key is new, False if already used.
        stored_response_json: The stored response if key was reused, else None.
    """
    try:
        redis = await get_redis()
        stored = await redis.get(f"idempotency:{key}")
        if stored:
            return False, stored
        # Set a placeholder to claim the key
        await redis.setex(f"idempotency:{key}", ttl_seconds, "processing")
        return True, None
    except Exception:
        logger.warning("Idempotency check failed for key: %s", key, exc_info=True)
        return True, None


async def store_idempotency_response(
    key: str,
    response: dict[str, Any],
    ttl_seconds: int = 86400,
) -> None:
    """Store the response for an idempotency key.

    Args:
        key: Idempotency key.
        response: The response to store.
        ttl_seconds: TTL for the stored response.
    """
    try:
        redis = await get_redis()
        await redis.setex(
            f"idempotency:{key}",
            ttl_seconds,
            json.dumps(response, default=str),
        )
    except Exception:
        logger.warning("Idempotency store failed for key: %s", key, exc_info=True)


# ─── Session State ─────────────────────────────────────────────────────────


async def get_session_state(user_id: int) -> dict[str, Any] | None:
    """Get user session state from Redis.

    Args:
        user_id: Telegram user ID.

    Returns:
        Session state dict or None.
    """
    return await cache_get(f"session:{user_id}")


async def set_session_state(
    user_id: int,
    state: dict[str, Any],
    ttl_seconds: int | None = None,
) -> bool:
    """Store user session state in Redis.

    Args:
        user_id: Telegram user ID.
        state: Session state dict.
        ttl_seconds: TTL in seconds.

    Returns:
        True if successful.
    """
    ttl = ttl_seconds or settings.REDIS_SESSION_TTL_SECONDS
    return await cache_set(f"session:{user_id}", state, ttl)


async def delete_session_state(user_id: int) -> bool:
    """Delete user session state from Redis.

    Args:
        user_id: Telegram user ID.

    Returns:
        True if the key existed.
    """
    return await cache_delete(f"session:{user_id}")
