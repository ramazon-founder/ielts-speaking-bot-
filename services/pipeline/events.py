"""Pipeline event system for structured event publishing and logging.

Defines event types emitted throughout the evaluation pipeline and provides
publishing infrastructure for observability, auditing, and recovery.
"""

from __future__ import annotations

import logging
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

logger = logging.getLogger(__name__)


# ─── Event Types ─────────────────────────────────────────────────────────────


class PipelineEventType(str, Enum):
    """All events emitted by the processing pipeline."""

    # Evaluation lifecycle
    EVALUATION_STARTED = "evaluation_started"
    EVALUATION_COMPLETED = "evaluation_completed"
    EVALUATION_FAILED = "evaluation_failed"
    EVALUATION_ABANDONED = "evaluation_abandoned"
    EVALUATION_CANCELLED = "evaluation_cancelled"

    # Audio processing
    AUDIO_RECEIVED = "audio_received"
    AUDIO_VALIDATED = "audio_validated"
    AUDIO_VALIDATION_FAILED = "audio_validation_failed"
    AUDIO_PREPROCESSED = "audio_preprocessed"
    AUDIO_PREPROCESSING_FAILED = "audio_preprocessing_failed"
    AUDIO_CLEANED_UP = "audio_cleaned_up"

    # Submission lifecycle
    SUBMISSION_RECEIVED = "submission_received"
    SUBMISSION_PROCESSING_STARTED = "submission_processing_started"
    SUBMISSION_PROCESSING_COMPLETED = "submission_processing_completed"
    SUBMISSION_PROCESSING_FAILED = "submission_processing_failed"

    # ASR
    TRANSCRIPT_GENERATED = "transcript_generated"
    TRANSCRIPT_FAILED = "transcript_failed"

    # Dimension scoring
    DIMENSION_STARTED = "dimension_started"
    DIMENSION_COMPLETED = "dimension_completed"
    DIMENSION_FAILED = "dimension_failed"
    DIMENSION_TIMEOUT = "dimension_timeout"
    DIMENSION_RETRYING = "dimension_retrying"

    # Feedback
    FEEDBACK_GENERATED = "feedback_generated"
    FEEDBACK_FAILED = "feedback_failed"

    # Processing jobs
    JOB_QUEUED = "job_queued"
    JOB_STARTED = "job_started"
    JOB_COMPLETED = "job_completed"
    JOB_FAILED = "job_failed"
    JOB_RETRYING = "job_retrying"
    JOB_CANCELLED = "job_cancelled"

    # Infrastructure
    WORKER_STARTED = "worker_started"
    WORKER_STOPPED = "worker_stopped"
    WORKER_ERROR = "worker_error"
    RECOVERY_STARTED = "recovery_started"
    RECOVERY_COMPLETED = "recovery_completed"


# ─── Event Data ──────────────────────────────────────────────────────────────


@dataclass
class PipelineEvent:
    """A single event emitted by the processing pipeline."""

    event_type: PipelineEventType
    evaluation_id: str
    submission_id: str | None = None
    job_id: str | None = None
    service_name: str | None = None
    user_id: str | None = None

    # Timing
    timestamp: float = field(default_factory=time.time)
    duration_ms: float | None = None

    # Result data
    success: bool = True
    error_code: str | None = None
    error_message: str | None = None

    # Metadata
    metadata: dict[str, Any] = field(default_factory=dict)
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_dict(self) -> dict[str, Any]:
        """Serialize event to dictionary for structured logging."""
        d: dict[str, Any] = {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "evaluation_id": self.evaluation_id,
            "timestamp": self.timestamp,
            "success": self.success,
        }
        if self.submission_id:
            d["submission_id"] = self.submission_id
        if self.job_id:
            d["job_id"] = self.job_id
        if self.service_name:
            d["service_name"] = self.service_name
        if self.user_id:
            d["user_id"] = self.user_id
        if self.duration_ms is not None:
            d["duration_ms"] = round(self.duration_ms, 1)
        if self.error_code:
            d["error_code"] = self.error_code
        if self.error_message:
            d["error_message"] = self.error_message
        if self.metadata:
            d["metadata"] = self.metadata
        return d


# ─── Event Publisher ─────────────────────────────────────────────────────────


class PipelineEventPublisher:
    """Publishes pipeline events with structured logging.

    All events are logged with consistent structure for observability.
    Critical events can be persisted to the database for recovery.
    """

    # Events that should be persisted to the database
    PERSISTENT_EVENTS = frozenset({
        PipelineEventType.EVALUATION_STARTED,
        PipelineEventType.EVALUATION_COMPLETED,
        PipelineEventType.EVALUATION_FAILED,
        PipelineEventType.SUBMISSION_RECEIVED,
        PipelineEventType.SUBMISSION_PROCESSING_COMPLETED,
        PipelineEventType.SUBMISSION_PROCESSING_FAILED,
        PipelineEventType.TRANSCRIPT_GENERATED,
        PipelineEventType.DIMENSION_COMPLETED,
        PipelineEventType.DIMENSION_FAILED,
        PipelineEventType.FEEDBACK_GENERATED,
        PipelineEventType.JOB_FAILED,
    })

    def __init__(self) -> None:
        self._handlers: list[PipelineEventHandler] = []

    def add_handler(self, handler: PipelineEventHandler) -> None:
        """Register an event handler."""
        self._handlers.append(handler)

    async def publish(self, event: PipelineEvent) -> None:
        """Publish an event to all registered handlers and log it."""
        # Structured log
        log_level = logging.INFO if event.success else logging.WARNING
        logger.log(
            log_level,
            "[%s] %s (eval=%s)",
            event.event_type.value,
            "OK" if event.success else "FAILED",
            event.evaluation_id,
            extra={"pipeline_event": event.to_dict()},
        )

        # Notify handlers (e.g., for persistence)
        for handler in self._handlers:
            try:
                await handler.handle(event)
            except Exception:
                logger.error(
                    "Event handler failed for %s",
                    event.event_type.value,
                    exc_info=True,
                )


class PipelineEventHandler:
    """Base class for pipeline event handlers."""

    async def handle(self, event: PipelineEvent) -> None:
        """Handle a pipeline event."""
        raise NotImplementedError


# ─── Event Builder Helpers ───────────────────────────────────────────────────


def build_event(
    event_type: PipelineEventType,
    evaluation_id: str,
    **kwargs: Any,
) -> PipelineEvent:
    """Convenience factory for creating pipeline events."""
    return PipelineEvent(event_type=event_type, evaluation_id=evaluation_id, **kwargs)


def build_success_event(
    event_type: PipelineEventType,
    evaluation_id: str,
    duration_ms: float | None = None,
    **kwargs: Any,
) -> PipelineEvent:
    """Build a success event."""
    return PipelineEvent(
        event_type=event_type,
        evaluation_id=evaluation_id,
        success=True,
        duration_ms=duration_ms,
        **kwargs,
    )


def build_failure_event(
    event_type: PipelineEventType,
    evaluation_id: str,
    error_code: str,
    error_message: str,
    **kwargs: Any,
) -> PipelineEvent:
    """Build a failure event."""
    return PipelineEvent(
        event_type=event_type,
        evaluation_id=evaluation_id,
        success=False,
        error_code=error_code,
        error_message=error_message,
        **kwargs,
    )


# ─── Singleton Publisher ─────────────────────────────────────────────────────

_publisher: PipelineEventPublisher | None = None


def get_publisher() -> PipelineEventPublisher:
    """Get the global event publisher."""
    global _publisher
    if _publisher is None:
        _publisher = PipelineEventPublisher()
    return _publisher


def set_publisher(publisher: PipelineEventPublisher) -> None:
    """Set the global event publisher (for testing or custom setups)."""
    global _publisher
    _publisher = publisher
