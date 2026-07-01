"""Retry and timeout utilities for external service calls.

Implements exponential backoff with jitter and configurable timeouts
as specified in the Architecture Design Specification (Section 6: Retries).
"""

from __future__ import annotations

import asyncio
import logging
import random
import time
from collections.abc import Awaitable, Callable
from typing import ParamSpec, TypeVar

logger = logging.getLogger(__name__)

P = ParamSpec("P")
T = TypeVar("T")


class RetryConfig:
    """Configuration for retry behavior."""

    def __init__(
        self,
        max_attempts: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 30.0,
        backoff_factor: float = 2.0,
        jitter: bool = True,
    ) -> None:
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.backoff_factor = backoff_factor
        self.jitter = jitter

    def get_delay(self, attempt: int) -> float:
        """Calculate delay for the given attempt number (0-indexed)."""
        delay = min(self.base_delay * (self.backoff_factor ** attempt), self.max_delay)
        if self.jitter:
            delay *= random.uniform(0.5, 1.0)
        return delay


# Pre-configured retry configs for common scenarios
RETRY_DEFAULT = RetryConfig(max_attempts=3, base_delay=1.0, backoff_factor=2.0)
RETRY_AGGRESSIVE = RetryConfig(max_attempts=5, base_delay=0.5, backoff_factor=1.5)
RETRY_CONSERVATIVE = RetryConfig(max_attempts=2, base_delay=2.0, backoff_factor=3.0)
RETRY_TELEGRAM = RetryConfig(max_attempts=3, base_delay=1.0, backoff_factor=2.0)
RETRY_AI_SERVICE = RetryConfig(max_attempts=2, base_delay=2.0, backoff_factor=4.0, max_delay=30.0)


async def retry_async(
    func: Callable[P, Awaitable[T]],
    *args: P.args,
    config: RetryConfig | None = None,
    retryable_exceptions: tuple[type[Exception], ...] = (Exception,),
    on_retry: Callable[[int, Exception], Awaitable[None]] | None = None,
    **kwargs: P.kwargs,
) -> T:
    """Execute an async function with retry logic.

    Args:
        func: Async function to execute.
        *args: Positional arguments for the function.
        config: Retry configuration. Uses RETRY_DEFAULT if None.
        retryable_exceptions: Tuple of exception types that trigger retry.
        on_retry: Optional callback invoked on each retry.
        **kwargs: Keyword arguments for the function.

    Returns:
        The function's return value.

    Raises:
        The last exception if all retries fail.
    """
    cfg = config or RETRY_DEFAULT
    last_exception: Exception | None = None

    for attempt in range(cfg.max_attempts):
        try:
            return await func(*args, **kwargs)
        except retryable_exceptions as e:
            last_exception = e
            if attempt < cfg.max_attempts - 1:
                delay = cfg.get_delay(attempt)
                logger.warning(
                    "Attempt %d/%d failed: %s. Retrying in %.1fs...",
                    attempt + 1,
                    cfg.max_attempts,
                    str(e),
                    delay,
                )
                if on_retry:
                    await on_retry(attempt, e)
                await asyncio.sleep(delay)
            else:
                logger.error(
                    "All %d attempts failed. Last error: %s",
                    cfg.max_attempts,
                    str(e),
                )

    raise last_exception  # type: ignore[misc]


class CircuitBreaker:
    """Circuit breaker pattern for external service calls.

    States:
        CLOSED: Normal operation. Requests pass through.
        OPEN: Failing. All requests are rejected immediately.
        HALF_OPEN: Testing. A limited number of requests pass through.
    """

    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 30.0,
        half_open_max_calls: int = 1,
    ) -> None:
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max_calls = half_open_max_calls
        self._state: str = self.CLOSED
        self._failure_count: int = 0
        self._success_count: int = 0
        self._last_failure_time: float = 0.0
        self._half_open_calls: int = 0

    @property
    def state(self) -> str:
        if self._state == self.OPEN:
            if time.time() - self._last_failure_time >= self.recovery_timeout:
                self._state = self.HALF_OPEN
                self._half_open_calls = 0
                self._success_count = 0
        return self._state

    def can_execute(self) -> bool:
        """Check if a request can pass through the circuit breaker."""
        current = self.state
        if current == self.CLOSED:
            return True
        if current == self.HALF_OPEN:
            if self._half_open_calls < self.half_open_max_calls:
                self._half_open_calls += 1
                return True
            return False
        return False  # OPEN

    def record_success(self) -> None:
        """Record a successful call."""
        if self._state == self.HALF_OPEN:
            self._success_count += 1
            if self._success_count >= self.half_open_max_calls:
                self._state = self.CLOSED
                self._failure_count = 0
                logger.info("Circuit breaker closed — service recovered")
        elif self._state == self.CLOSED:
            self._failure_count = 0

    def record_failure(self) -> None:
        """Record a failed call."""
        self._failure_count += 1
        self._last_failure_time = time.time()
        if self._failure_count >= self.failure_threshold:
            self._state = self.OPEN
            logger.warning(
                "Circuit breaker opened after %d failures",
                self._failure_count,
            )

    def reset(self) -> None:
        """Manually reset the circuit breaker to closed."""
        self._state = self.CLOSED
        self._failure_count = 0
        self._success_count = 0
