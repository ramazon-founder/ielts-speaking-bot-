"""Health check utilities for service dependency verification.

Implements liveness and readiness probes as defined in the
Architecture Design Specification (Section 7: Observability).
"""

from __future__ import annotations

import logging
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

logger = logging.getLogger(__name__)


class HealthStatus(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class ComponentStatus(str, Enum):
    UP = "up"
    DOWN = "down"
    DEGRADED = "degraded"


@dataclass
class ComponentHealth:
    """Health status of a single dependency component."""

    name: str
    status: ComponentStatus
    latency_ms: float = 0.0
    message: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class HealthCheckResult:
    """Aggregated health check result."""

    status: HealthStatus
    service: str
    version: str
    uptime_seconds: float = 0.0
    components: list[ComponentHealth] = field(default_factory=list)
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status.value,
            "service": self.service,
            "version": self.version,
            "uptime_seconds": round(self.uptime_seconds, 1),
            "timestamp": self.timestamp,
            "components": [
                {
                    "name": c.name,
                    "status": c.status.value,
                    "latency_ms": round(c.latency_ms, 1),
                    "message": c.message,
                    **(c.metadata if c.metadata else {}),
                }
                for c in self.components
            ],
        }


# Type for async health check functions
HealthCheckFn = Callable[[], Awaitable[bool]]


class HealthChecker:
    """Manages health check functions and produces aggregated results."""

    def __init__(self, service_name: str, version: str) -> None:
        self.service_name = service_name
        self.version = version
        self._checks: list[tuple[str, HealthCheckFn]] = []
        self._start_time = time.time()

    def register(self, name: str, check_fn: HealthCheckFn) -> None:
        """Register a health check function.

        Args:
            name: Component name (e.g., 'database', 'redis').
            check_fn: Async function returning True if healthy.
        """
        self._checks.append((name, check_fn))

    async def check_liveness(self) -> HealthCheckResult:
        """Liveness probe: is the process alive? Checks nothing external."""
        return HealthCheckResult(
            status=HealthStatus.HEALTHY,
            service=self.service_name,
            version=self.version,
            uptime_seconds=time.time() - self._start_time,
        )

    async def check_readiness(self) -> HealthCheckResult:
        """Readiness probe: can the service handle requests?

        Runs all registered health checks and aggregates results.
        """
        components: list[ComponentHealth] = []
        overall = HealthStatus.HEALTHY

        for name, check_fn in self._checks:
            start = time.perf_counter()
            try:
                healthy = await check_fn()
                latency = (time.perf_counter() - start) * 1000
                status = ComponentStatus.UP if healthy else ComponentStatus.DOWN
                message = "" if healthy else f"{name} check failed"
            except Exception as e:
                latency = (time.perf_counter() - start) * 1000
                status = ComponentStatus.DOWN
                message = str(e)
                logger.error("Health check failed for %s: %s", name, e)

            components.append(ComponentHealth(
                name=name,
                status=status,
                latency_ms=latency,
                message=message,
            ))

            if status == ComponentStatus.DOWN:
                overall = HealthStatus.UNHEALTHY
            elif status == ComponentStatus.DEGRADED and overall != HealthStatus.UNHEALTHY:
                overall = HealthStatus.DEGRADED

        return HealthCheckResult(
            status=overall,
            service=self.service_name,
            version=self.version,
            uptime_seconds=time.time() - self._start_time,
            components=components,
        )
