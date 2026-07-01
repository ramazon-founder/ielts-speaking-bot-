"""Custom exception hierarchy for the application.

Maps domain errors to appropriate HTTP status codes and error codes
as defined in the API Design Specification (Section 21: Standard Error Codes).
"""

from __future__ import annotations

from typing import Any


class AppError(Exception):
    """Base application exception. All custom exceptions inherit from this."""

    error_code: str = "INTERNAL_ERROR"
    status_code: int = 500
    message: str = "An unexpected error occurred"
    details: str | None = None
    recoverable: bool = True

    def __init__(
        self,
        message: str | None = None,
        details: str | None = None,
        **kwargs: Any,
    ) -> None:
        self.message = message or self.__class__.message
        self.details = details
        self.context = kwargs
        super().__init__(self.message)

    def to_dict(self) -> dict[str, Any]:
        """Convert exception to API error response dict."""
        error: dict[str, Any] = {
            "code": self.error_code,
            "message": self.message,
            "status": self.status_code,
            "recoverable": self.recoverable,
        }
        if self.details:
            error["details"] = self.details
        return error


# ── Validation Errors ─────────────────────────────────────────────────────


class ValidationError(AppError):
    """Request validation failed."""

    error_code = "VALIDATION_ERROR"
    status_code = 400
    message = "Request validation failed"
    recoverable = False

    def __init__(
        self,
        message: str | None = None,
        field_errors: list[dict[str, str]] | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(message, **kwargs)
        self.field_errors = field_errors or []

    def to_dict(self) -> dict[str, Any]:
        result = super().to_dict()
        if self.field_errors:
            result["errors"] = self.field_errors
        return result


class NotFoundError(AppError):
    """Requested resource not found."""

    error_code = "RESOURCE_NOT_FOUND"
    status_code = 404
    message = "Resource not found"
    recoverable = False


class ConflictError(AppError):
    """Resource state conflict."""

    error_code = "RESOURCE_CONFLICT"
    status_code = 409
    message = "Resource conflict"
    recoverable = False


class AlreadyExistsError(ConflictError):
    """Resource already exists."""

    error_code = "RESOURCE_ALREADY_EXISTS"
    message = "Resource already exists"


# ── Authentication & Authorization ────────────────────────────────────────


class AuthenticationError(AppError):
    """Authentication failed."""

    error_code = "INVALID_TOKEN"
    status_code = 401
    message = "Authentication required"
    recoverable = False


class AuthorizationError(AppError):
    """Not authorized for this action."""

    error_code = "FORBIDDEN"
    status_code = 403
    message = "Access denied"
    recoverable = False


# ── Business Logic Errors ─────────────────────────────────────────────────


class QuotaExceededError(AppError):
    """User has exceeded their usage quota."""

    error_code = "QUOTA_EXCEEDED"
    status_code = 429
    message = "Daily evaluation limit reached"
    recoverable = False


class EvaluationInProgressError(ConflictError):
    """User already has an evaluation in progress."""

    error_code = "EVALUATION_IN_PROGRESS"
    message = "You have an evaluation in progress"


class RateLimitExceededError(AppError):
    """Rate limit exceeded."""

    error_code = "RATE_LIMIT_EXCEEDED"
    status_code = 429
    message = "Too many requests"

    def __init__(
        self,
        retry_after: int = 60,
        message: str | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(message, **kwargs)
        self.retry_after = retry_after

    def to_dict(self) -> dict[str, Any]:
        result = super().to_dict()
        result["retryAfter"] = self.retry_after
        return result


# ── Processing Errors ─────────────────────────────────────────────────────


class ProcessingError(AppError):
    """Processing pipeline failure."""

    error_code = "PROCESSING_FAILURE"
    status_code = 500
    message = "Processing failed"
    recoverable = True


class AudioProcessingError(ProcessingError):
    """Audio processing or validation failure."""

    error_code = "VOICE_PROCESSING_FAILED"
    message = "Could not process the voice message"


class AudioQualityError(AudioProcessingError):
    """Audio quality is too low for analysis."""

    error_code = "AUDIO_QUALITY_TOO_LOW"
    message = "Audio quality too low"
    recoverable = False


class AudioTooShortError(AudioProcessingError):
    """Voice message is too short."""

    error_code = "RESPONSE_TOO_SHORT"
    message = "Response too short"
    recoverable = False


class AudioTooLongError(AudioProcessingError):
    """Voice message exceeds maximum duration."""

    error_code = "RESPONSE_TOO_LONG"
    message = "Response too long"
    recoverable = False


class LanguageNotSupportedError(AudioProcessingError):
    """Detected language is not English."""

    error_code = "LANGUAGE_NOT_SUPPORTED"
    message = "Only English responses are supported"
    recoverable = False


class ASRError(ProcessingError):
    """Automatic Speech Recognition failure."""

    error_code = "ASR_FAILURE"
    message = "Could not transcribe speech"


class AIServiceError(ProcessingError):
    """AI evaluation service failure."""

    error_code = "AI_SERVICE_ERROR"
    message = "AI service unavailable"

    def __init__(
        self,
        service_name: str = "unknown",
        message: str | None = None,
        **kwargs: Any,
    ) -> None:
        self.service_name = service_name
        super().__init__(message, **kwargs)


class AIServiceTimeoutError(AIServiceError):
    """AI service timed out."""

    error_code = "AI_SERVICE_TIMEOUT"
    message = "AI service timed out"
    recoverable = True


# ── Infrastructure Errors ─────────────────────────────────────────────────


class DatabaseError(AppError):
    """Database operation failed."""

    error_code = "DATABASE_ERROR"
    status_code = 500
    message = "Database operation failed"
    recoverable = True


class RedisError(AppError):
    """Redis operation failed."""

    error_code = "REDIS_ERROR"
    status_code = 500
    message = "Cache operation failed"
    recoverable = True


class ExternalServiceError(AppError):
    """External service (Telegram API, etc.) failure."""

    error_code = "EXTERNAL_SERVICE_ERROR"
    status_code = 502
    message = "External service unavailable"
    recoverable = True


class TelegramAPIError(ExternalServiceError):
    """Telegram Bot API error."""

    error_code = "TELEGRAM_API_ERROR"
    message = "Telegram API error"

    def __init__(
        self,
        telegram_error_code: int = 500,
        message: str | None = None,
        **kwargs: Any,
    ) -> None:
        self.telegram_error_code = telegram_error_code
        super().__init__(message, **kwargs)


class WebhookProcessingError(AppError):
    """Webhook processing failed."""

    error_code = "WEBHOOK_PROCESSING_ERROR"
    status_code = 500
    message = "Failed to process webhook"
    recoverable = True
