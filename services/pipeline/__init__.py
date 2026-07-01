"""Processing pipeline package.

Provides the complete background execution pipeline from voice upload
to final evaluation result.
"""

from services.pipeline.ai_contracts import (
    ASRClient,
    ASRRequest,
    ASRResult,
    ConfidenceClient,
    ConfidenceResult,
    CoherenceClient,
    CoherenceResult,
    DimensionRequest,
    DimensionResult,
    FeedbackClient,
    FeedbackRequest,
    FeedbackResult,
    FluencyClient,
    FluencyResult,
    GrammarClient,
    GrammarResult,
    PronunciationClient,
    PronunciationResult,
    ServiceMetadata,
    VocabularyClient,
    VocabularyResult,
    get_ai_clients,
)
from services.pipeline.aggregation import (
    AggregationConfig,
    AggregationResult,
    BandScoreCalculator,
    DimensionScore,
    InflationDetector,
    ScoreNormalizer,
)
from services.pipeline.ai_client import AICallMetadata, OpenAIClient, TokenUsage, get_openai_client
from services.pipeline.audio import AudioMetadata, AudioProcessor, AudioValidationError, ValidationResult
from services.pipeline.background import (
    BackgroundJob,
    BackgroundJobStatus,
    BackgroundWorker,
    InMemoryJobQueue,
    JobDispatcher,
    JobQueue,
    get_dispatcher,
    get_queue,
    get_worker,
    register_task,
)
from services.pipeline.circuit_breaker import (
    CircuitBreaker,
    CircuitBreakerRegistry,
    CircuitState,
    get_circuit_breaker_registry,
)
from services.pipeline.events import (
    PipelineEvent,
    PipelineEventHandler,
    PipelineEventPublisher,
    PipelineEventType,
    build_event,
    build_failure_event,
    build_success_event,
    get_publisher,
)
from services.pipeline.observability import (
    EvaluationCostSummary,
    PipelineStepLogger,
    ServiceCallMetrics,
    ServiceMetricsTracker,
    TraceContext,
    get_metrics_tracker,
)
from services.pipeline.prompts import PROMPTS, PromptTemplate, get_prompt
from services.pipeline.quality import (
    ValidationResult as QualityValidationResult,
    check_dimension_consistency,
    detect_hallucinated_scores,
    repair_output,
    validate_confidence,
    validate_json_response,
    validate_score,
)
from services.pipeline.recovery import (
    DatabaseRecovery,
    DuplicateDetector,
    RedisRecovery,
    RecoveryManager,
    SessionRecovery,
    WebhookIdempotency,
)
from services.pipeline.safety import (
    CostTracker,
    InputSanitizer,
    StepTimeout,
    UserRateLimiter,
    get_cost_tracker,
    get_rate_limiter,
    get_sanitizer,
)

__all__ = [
    # Events
    "PipelineEvent",
    "PipelineEventHandler",
    "PipelineEventPublisher",
    "PipelineEventType",
    "build_event",
    "build_failure_event",
    "build_success_event",
    "get_publisher",
    # Background
    "BackgroundJob",
    "BackgroundJobStatus",
    "BackgroundWorker",
    "InMemoryJobQueue",
    "JobDispatcher",
    "JobQueue",
    "get_dispatcher",
    "get_queue",
    "get_worker",
    "register_task",
    # Audio
    "AudioMetadata",
    "AudioProcessor",
    "AudioValidationError",
    "ValidationResult",
    # AI Contracts
    "ASRClient",
    "ASRRequest",
    "ASRResult",
    "ConfidenceClient",
    "ConfidenceResult",
    "CoherenceClient",
    "CoherenceResult",
    "DimensionRequest",
    "DimensionResult",
    "FeedbackClient",
    "FeedbackRequest",
    "FeedbackResult",
    "FluencyClient",
    "FluencyResult",
    "GrammarClient",
    "GrammarResult",
    "PronunciationClient",
    "PronunciationResult",
    "ServiceMetadata",
    "VocabularyClient",
    "VocabularyResult",
    "get_ai_clients",
    # Aggregation
    "AggregationConfig",
    "AggregationResult",
    "BandScoreCalculator",
    "DimensionScore",
    "InflationDetector",
    "ScoreNormalizer",
    # AI Client
    "AICallMetadata",
    "OpenAIClient",
    "TokenUsage",
    "get_openai_client",
    # Circuit Breaker
    "CircuitBreaker",
    "CircuitBreakerRegistry",
    "CircuitState",
    "get_circuit_breaker_registry",
    # Observability
    "EvaluationCostSummary",
    "PipelineStepLogger",
    "ServiceCallMetrics",
    "ServiceMetricsTracker",
    "TraceContext",
    "get_metrics_tracker",
    # Prompts
    "PROMPTS",
    "PromptTemplate",
    "get_prompt",
    # Quality
    "QualityValidationResult",
    "check_dimension_consistency",
    "detect_hallucinated_scores",
    "repair_output",
    "validate_confidence",
    "validate_json_response",
    "validate_score",
    # Recovery
    "DatabaseRecovery",
    "DuplicateDetector",
    "RedisRecovery",
    "RecoveryManager",
    "SessionRecovery",
    "WebhookIdempotency",
    # Safety
    "CostTracker",
    "InputSanitizer",
    "StepTimeout",
    "UserRateLimiter",
    "get_cost_tracker",
    "get_rate_limiter",
    "get_sanitizer",
]
