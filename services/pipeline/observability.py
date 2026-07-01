"""Structured observability system for production monitoring.

Provides:
- Request tracing with correlation IDs
- Pipeline step timing logs
- AI token usage tracking per request
- Cost per evaluation tracking
- Per-dimension performance metrics
- Failure rate tracking per AI service
"""

from __future__ import annotations

import logging
import time
import uuid
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)


# ─── Trace Context ──────────────────────────────────────────────────────────


@dataclass
class TraceContext:
    """Correlation context for a single evaluation request."""

    correlation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    evaluation_id: str = ""
    user_id: str = ""
    started_at: float = field(default_factory=time.time)

    # Step timings
    step_timings: dict[str, float] = field(default_factory=dict)

    # AI costs
    total_cost_usd: float = 0.0
    token_usage: dict[str, dict[str, int]] = field(default_factory=dict)

    # Results
    final_band_score: float | None = None
    cefr_level: str | None = None
    total_duration_ms: float = 0.0
    success: bool = True
    error: str | None = None

    def start_step(self, step_name: str) -> float:
        """Mark the start of a pipeline step."""
        step_key = f"{step_name}_start"
        self.step_timings[step_key] = time.perf_counter()
        return self.step_timings[step_key]

    def end_step(self, step_name: str) -> float:
        """Mark the end of a pipeline step and return duration in ms."""
        start_key = f"{step_name}_start"
        start = self.step_timings.get(start_key, self.started_at)
        duration_ms = (time.perf_counter() - start) * 1000
        self.step_timings[step_name] = duration_ms
        return duration_ms

    def record_cost(self, service: str, cost_usd: float, tokens: dict[str, int] | None = None) -> None:
        """Record API cost for a service call."""
        self.total_cost_usd += cost_usd
        if tokens:
            self.token_usage[service] = tokens

    def complete(self, success: bool = True, error: str | None = None) -> None:
        """Mark the evaluation as complete."""
        self.total_duration_ms = (time.time() - self.started_at) * 1000
        self.success = success
        self.error = error

    def to_log_dict(self) -> dict[str, Any]:
        """Serialize to a structured log dict."""
        return {
            "correlation_id": self.correlation_id,
            "evaluation_id": self.evaluation_id,
            "user_id": self.user_id,
            "duration_ms": round(self.total_duration_ms, 1),
            "success": self.success,
            "final_band_score": self.final_band_score,
            "cefr_level": self.cefr_level,
            "total_cost_usd": round(self.total_cost_usd, 6),
            "token_usage": self.token_usage,
            "step_timings": {
                k: round(v, 1) for k, v in self.step_timings.items()
                if not k.endswith("_start")
            },
            "error": self.error,
        }


# ─── Step Logger ────────────────────────────────────────────────────────────


class PipelineStepLogger:
    """Structured logger for pipeline steps."""

    @staticmethod
    def log_step_start(trace: TraceContext, step: str, **kwargs: Any) -> None:
        trace.start_step(step)
        logger.info(
            "Pipeline step START: %s",
            step,
            extra={
                "trace": trace.to_log_dict(),
                "step": step,
                "phase": "start",
                **kwargs,
            },
        )

    @staticmethod
    def log_step_complete(
        trace: TraceContext, step: str, *, cost_usd: float = 0.0, **kwargs: Any
    ) -> None:
        duration_ms = trace.end_step(step)
        if cost_usd > 0:
            trace.record_cost(step, cost_usd)
        logger.info(
            "Pipeline step DONE: %s (%.0fms)",
            step,
            duration_ms,
            extra={
                "trace": trace.to_log_dict(),
                "step": step,
                "phase": "complete",
                "duration_ms": round(duration_ms, 1),
                **kwargs,
            },
        )

    @staticmethod
    def log_step_failed(trace: TraceContext, step: str, error: str, **kwargs: Any) -> None:
        duration_ms = trace.end_step(step)
        logger.warning(
            "Pipeline step FAILED: %s (%.0fms): %s",
            step,
            duration_ms,
            error,
            extra={
                "trace": trace.to_log_dict(),
                "step": step,
                "phase": "failed",
                "duration_ms": round(duration_ms, 1),
                "error": error,
                **kwargs,
            },
        )


# ─── Service Metrics ────────────────────────────────────────────────────────


@dataclass
class ServiceCallMetrics:
    """Metrics for a single AI service call."""

    service_name: str
    success: bool
    latency_ms: float
    cost_usd: float = 0.0
    tokens_used: int = 0
    error: str | None = None
    timestamp: float = field(default_factory=time.time)


class ServiceMetricsTracker:
    """Track performance metrics per AI service."""

    def __init__(self, window_size: int = 100) -> None:
        self._window_size = window_size
        self._calls: dict[str, list[ServiceCallMetrics]] = {}

    def record(self, metrics: ServiceCallMetrics) -> None:
        """Record a service call metric."""
        if metrics.service_name not in self._calls:
            self._calls[metrics.service_name] = []
        calls = self._calls[metrics.service_name]
        calls.append(metrics)
        if len(calls) > self._window_size:
            self._calls[metrics.service_name] = calls[-self._window_size:]

    def get_stats(self, service_name: str) -> dict[str, Any]:
        """Get aggregated stats for a service."""
        calls = self._calls.get(service_name, [])
        if not calls:
            return {"service": service_name, "total_calls": 0}

        successes = [c for c in calls if c.success]
        failures = [c for c in calls if not c.success]
        latencies = [c.latency_ms for c in calls]
        costs = [c.cost_usd for c in calls]

        return {
            "service": service_name,
            "total_calls": len(calls),
            "success_count": len(successes),
            "failure_count": len(failures),
            "failure_rate": len(failures) / len(calls) if calls else 0,
            "avg_latency_ms": sum(latencies) / len(latencies) if latencies else 0,
            "p95_latency_ms": sorted(latencies)[int(len(latencies) * 0.95)] if latencies else 0,
            "total_cost_usd": round(sum(costs), 6),
            "avg_cost_per_call": round(sum(costs) / len(costs), 6) if costs else 0,
        }

    def get_all_stats(self) -> dict[str, dict]:
        return {
            name: self.get_stats(name)
            for name in self._calls
        }

    def get_failure_rate(self, service_name: str) -> float:
        calls = self._calls.get(service_name, [])
        if not calls:
            return 0.0
        return sum(1 for c in calls if not c.success) / len(calls)


# ─── Evaluation Cost Summary ────────────────────────────────────────────────


@dataclass
class EvaluationCostSummary:
    """Cost summary for a single evaluation."""

    evaluation_id: str
    user_id: str
    services_called: list[str] = field(default_factory=list)
    total_cost_usd: float = 0.0
    per_service_cost: dict[str, float] = field(default_factory=dict)
    per_service_tokens: dict[str, dict[str, int]] = field(default_factory=dict)
    duration_ms: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "evaluation_id": self.evaluation_id,
            "user_id": self.user_id,
            "total_cost_usd": round(self.total_cost_usd, 6),
            "per_service_cost": {k: round(v, 6) for k, v in self.per_service_cost.items()},
            "duration_ms": round(self.duration_ms, 1),
            "services_called": self.services_called,
        }


# ─── Singleton ──────────────────────────────────────────────────────────────

_metrics_tracker: ServiceMetricsTracker | None = None


def get_metrics_tracker() -> ServiceMetricsTracker:
    global _metrics_tracker
    if _metrics_tracker is None:
        _metrics_tracker = ServiceMetricsTracker()
    return _metrics_tracker
