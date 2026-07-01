"""Distributed safety layer for production hardening.

Provides:
- Per-user rate limiting (Redis-based)
- OpenAI cost protection per user/day
- Max concurrent evaluations per user
- Input sanitization and validation
"""

from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field
from typing import Any

from libs.shared.config import get_settings
from libs.shared.redis import get_redis

logger = logging.getLogger(__name__)
settings = get_settings()


# ─── User Rate Limiting ─────────────────────────────────────────────────────


@dataclass
class UserRateLimitConfig:
    """Rate limit configuration for a user tier."""
    evaluations_per_day: int = 5
    evaluations_per_hour: int = 10
    max_concurrent: int = 2
    daily_cost_limit_usd: float = 1.0


TIER_LIMITS: dict[str, UserRateLimitConfig] = {
    "free": UserRateLimitConfig(
        evaluations_per_day=5,
        evaluations_per_hour=10,
        max_concurrent=2,
        daily_cost_limit_usd=0.50,
    ),
    "pro": UserRateLimitConfig(
        evaluations_per_day=50,
        evaluations_per_hour=30,
        max_concurrent=5,
        daily_cost_limit_usd=5.00,
    ),
    "admin": UserRateLimitConfig(
        evaluations_per_day=9999,
        evaluations_per_hour=100,
        max_concurrent=10,
        daily_cost_limit_usd=50.00,
    ),
}


class UserRateLimiter:
    """Redis-based per-user rate limiting."""

    def __init__(self) -> None:
        self._config = TIER_LIMITS

    def get_config(self, tier: str = "free") -> UserRateLimitConfig:
        return self._config.get(tier, self._config["free"])

    async def check_daily_limit(
        self, user_id: str, tier: str = "free"
    ) -> tuple[bool, int]:
        """Check if user has exceeded daily evaluation limit.

        Returns:
            (allowed, remaining_count)
        """
        try:
            redis = await get_redis()
            config = self.get_config(tier)
            key = f"rate:user:{user_id}:daily"
            today = time.strftime("%Y%m%d")
            full_key = f"{key}:{today}"

            current = await redis.incr(full_key)
            if current == 1:
                await redis.expire(full_key, 86400)

            remaining = max(0, config.evaluations_per_day - current)
            if current > config.evaluations_per_day:
                logger.warning(
                    "User %s exceeded daily limit: %d/%d",
                    user_id, current, config.evaluations_per_day,
                )
                return False, 0

            return True, remaining
        except Exception:
            logger.warning("Rate limit check failed, allowing request")
            return True, 999

    async def check_hourly_limit(
        self, user_id: str, tier: str = "free"
    ) -> tuple[bool, int]:
        """Check if user has exceeded hourly evaluation limit.

        Returns:
            (allowed, remaining_count)
        """
        try:
            redis = await get_redis()
            config = self.get_config(tier)
            now = int(time.time())
            window_start = now - 3600
            key = f"rate:user:{user_id}:hourly"

            pipe = redis.pipeline()
            pipe.zremrangebyscore(key, 0, window_start)
            pipe.zcard(key)
            pipe.zadd(key, {str(now): now})
            pipe.expire(key, 3600)
            results = await pipe.execute()

            count = results[1]
            remaining = max(0, config.evaluations_per_hour - count - 1)
            if count >= config.evaluations_per_hour:
                await redis.zrem(key, str(now))
                return False, 0

            return True, remaining
        except Exception:
            logger.warning("Hourly rate limit check failed, allowing request")
            return True, 999

    async def check_concurrent(
        self, user_id: str, tier: str = "free"
    ) -> tuple[bool, int]:
        """Check if user has too many concurrent evaluations.

        Returns:
            (allowed, active_count)
        """
        try:
            redis = await get_redis()
            config = self.get_config(tier)
            key = f"concurrent:user:{user_id}"

            active = await redis.scard(key)
            if active and active >= config.max_concurrent:
                return False, active

            return True, active or 0
        except Exception:
            logger.warning("Concurrent check failed, allowing request")
            return True, 0

    async def register_concurrent(self, user_id: str, eval_id: str) -> None:
        """Register an active evaluation for concurrency tracking."""
        try:
            redis = await get_redis()
            key = f"concurrent:user:{user_id}"
            await redis.sadd(key, eval_id)
            await redis.expire(key, 600)
        except Exception:
            pass

    async def unregister_concurrent(self, user_id: str, eval_id: str) -> None:
        """Remove an evaluation from concurrency tracking."""
        try:
            redis = await get_redis()
            key = f"concurrent:user:{user_id}"
            await redis.srem(key, eval_id)
        except Exception:
            pass


# ─── Cost Protection ────────────────────────────────────────────────────────


class CostTracker:
    """Track OpenAI API costs per user per day."""

    async def record_cost(self, user_id: str, cost_usd: float) -> None:
        """Record API cost for a user."""
        try:
            redis = await get_redis()
            today = time.strftime("%Y%m%d")
            key = f"cost:user:{user_id}:{today}"
            await redis.incrbyfloat(key, cost_usd)
            await redis.expire(key, 172800)
        except Exception:
            logger.warning("Cost tracking failed for user %s", user_id)

    async def get_daily_cost(self, user_id: str) -> float:
        """Get total API cost for user today."""
        try:
            redis = await get_redis()
            today = time.strftime("%Y%m%d")
            key = f"cost:user:{user_id}:{today}"
            cost = await redis.get(key)
            return float(cost) if cost else 0.0
        except Exception:
            return 0.0

    async def check_cost_limit(
        self, user_id: str, tier: str = "free"
    ) -> tuple[bool, float]:
        """Check if user has exceeded daily cost limit.

        Returns:
            (allowed, remaining_budget)
        """
        config = TIER_LIMITS.get(tier, TIER_LIMITS["free"])
        current_cost = await self.get_daily_cost(user_id)
        remaining = config.daily_cost_limit_usd - current_cost

        if current_cost >= config.daily_cost_limit_usd:
            logger.warning(
                "User %s exceeded cost limit: $%.2f/$%.2f",
                user_id, current_cost, config.daily_cost_limit_usd,
            )
            return False, 0.0

        return True, remaining


# ─── Input Sanitization ─────────────────────────────────────────────────────


class InputSanitizer:
    """Sanitize user inputs to prevent injection and abuse."""

    MAX_TRANSCRIPT_LENGTH = 10000
    MAX_EVIDENCE_LENGTH = 5000

    @staticmethod
    def sanitize_transcript(transcript: str) -> str:
        """Sanitize transcript text from ASR output."""
        if not transcript:
            return ""

        text = transcript.strip()

        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)

        text = re.sub(r'<[^>]+>', '', text)

        text = re.sub(r'javascript:', '', text, flags=re.IGNORECASE)
        text = re.sub(r'data:', '', text, flags=re.IGNORECASE)

        if len(text) > InputSanitizer.MAX_TRANSCRIPT_LENGTH:
            text = text[:InputSanitizer.MAX_TRANSCRIPT_LENGTH]

        return text

    @staticmethod
    def sanitize_evidence(text: str) -> str:
        """Sanitize evidence/feedback text."""
        if not text:
            return ""

        text = text.strip()

        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)

        if len(text) > InputSanitizer.MAX_EVIDENCE_LENGTH:
            text = text[:InputSanitizer.MAX_EVIDENCE_LENGTH] + "..."

        return text

    @staticmethod
    def validate_audio_metadata(
        duration_seconds: float,
        file_size_bytes: int,
    ) -> tuple[bool, str]:
        """Validate audio metadata before processing."""
        if duration_seconds < settings.MIN_AUDIO_DURATION_SECONDS:
            return False, f"Audio too short: {duration_seconds:.1f}s < {settings.MIN_AUDIO_DURATION_SECONDS}s"

        if duration_seconds > settings.MAX_AUDIO_DURATION_SECONDS:
            return False, f"Audio too long: {duration_seconds:.1f}s > {settings.MAX_AUDIO_DURATION_SECONDS}s"

        if file_size_bytes > 50 * 1024 * 1024:
            return False, f"File too large: {file_size_bytes / 1024 / 1024:.1f}MB > 50MB"

        if file_size_bytes < 1000:
            return False, f"File too small: {file_size_bytes} bytes"

        return True, ""

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Sanitize a filename to prevent path traversal."""
        filename = re.sub(r'[^\w\-_\. ]', '', filename)
        filename = re.sub(r'\.{2,}', '.', filename)
        filename = filename.strip('.')
        return filename or "unnamed"


# ─── Pipeline Step Timeout ──────────────────────────────────────────────────


class StepTimeout:
    """Enforce timeouts on individual pipeline steps."""

    DEFAULT_TIMEOUTS = {
        "audio_download": 30.0,
        "audio_preprocess": 60.0,
        "asr": 120.0,
        "pronunciation": 60.0,
        "fluency": 60.0,
        "grammar": 60.0,
        "vocabulary": 60.0,
        "coherence": 60.0,
        "confidence": 60.0,
        "feedback": 60.0,
    }

    @classmethod
    def get_timeout(cls, step: str) -> float:
        return cls.DEFAULT_TIMEOUTS.get(step, 60.0)


# ─── Singleton Instances ────────────────────────────────────────────────────

_rate_limiter: UserRateLimiter | None = None
_cost_tracker: CostTracker | None = None
_sanitizer: InputSanitizer | None = None


def get_rate_limiter() -> UserRateLimiter:
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = UserRateLimiter()
    return _rate_limiter


def get_cost_tracker() -> CostTracker:
    global _cost_tracker
    if _cost_tracker is None:
        _cost_tracker = CostTracker()
    return _cost_tracker


def get_sanitizer() -> InputSanitizer:
    global _sanitizer
    if _sanitizer is None:
        _sanitizer = InputSanitizer()
    return _sanitizer
