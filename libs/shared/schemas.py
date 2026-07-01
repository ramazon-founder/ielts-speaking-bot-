"""Pydantic schemas for API contracts and data validation.

These schemas correspond to the entities defined in the
Production Database Design Specification (Section 3: Entity Catalog).
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field, model_validator

# ─── Enums ───────────────────────────────────────────────────────────────────

class AccountStatus(str, Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    DELETED = "deleted"


class EvaluationMode(str, Enum):
    QUICK = "quick"
    FULL = "full"
    FOCUSED = "focused"


class EvaluationStatus(str, Enum):
    STARTED = "started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ABANDONED = "abandoned"
    FAILED = "failed"


class Dimension(str, Enum):
    PRONUNCIATION = "pronunciation"
    FLUENCY = "fluency"
    GRAMMAR = "grammar"
    VOCABULARY = "vocabulary"
    COHERENCE = "coherence"
    CONFIDENCE_DELIVERY = "confidence_delivery"


class CEFRLevel(str, Enum):
    A1 = "A1"
    A2 = "A2"
    B1 = "B1"
    B2 = "B2"
    C1 = "C1"
    C2 = "C2"
    BELOW_A1 = "Below A1"


class IELTSPart(int, Enum):
    PART_1 = 1
    PART_2 = 2
    PART_3 = 3


class ProcessingStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class SubscriptionStatus(str, Enum):
    ACTIVE = "active"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    TRIAL = "trial"


class BillingCycle(str, Enum):
    MONTHLY = "monthly"
    ANNUAL = "annual"
    ONE_TIME = "one_time"


class UserGoal(str, Enum):
    IELTS = "ielts"
    GENERAL = "general"
    WORK = "work"
    STUDY = "study"


class UserFrequency(str, Enum):
    DAILY = "daily"
    WEEKLY = "weekly"
    RARELY = "rarely"
    NEVER = "never"


class UserLevel(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    UNSURE = "unsure"


# ─── User Domain ──────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    """Schema for creating/registering a new user."""
    telegram_user_id: int = Field(..., description="Telegram's internal user ID")
    telegram_username: str | None = Field(None, max_length=255)
    first_name: str = Field(..., min_length=1, max_length=255)
    language_preference: str = Field("en", max_length=10)


class UserOnboarding(BaseModel):
    """Schema for onboarding answers."""
    goal: UserGoal | None = None
    frequency: UserFrequency | None = None
    self_level: UserLevel | None = None


class UserUpdate(BaseModel):
    """Schema for updating user profile fields."""
    language_preference: str | None = None
    estimated_cefr_level: CEFRLevel | None = None


class UserResponse(BaseModel):
    """Schema for user API responses."""
    id: uuid.UUID
    telegram_user_id: int
    telegram_username: str | None = None
    first_name: str
    language_preference: str = "en"
    account_status: AccountStatus = AccountStatus.ACTIVE
    evaluation_count: int = 0
    last_band_score: float | None = None
    estimated_cefr_level: CEFRLevel | None = None
    created_at: datetime
    last_evaluation_at: datetime | None = None

    model_config = {"from_attributes": True}


class UserPreferenceResponse(BaseModel):
    """Schema for user preferences."""
    preferred_difficulty: str | None = None
    focus_dimensions: list[str] = Field(default_factory=list)
    notification_enabled: bool = True
    daily_reminder_time: str | None = None

    model_config = {"from_attributes": True}


# ─── Evaluation Domain ────────────────────────────────────────────────────────

class EvaluationSessionCreate(BaseModel):
    """Schema for creating a new evaluation session."""
    user_id: uuid.UUID
    mode: EvaluationMode
    focused_dimension: Dimension | None = None

    @model_validator(mode="after")
    def validate_focused_dimension(self):
        if self.mode == EvaluationMode.FOCUSED and self.focused_dimension is None:
            raise ValueError("focused_dimension is required when mode is 'focused'")
        return self


class VoiceSubmissionCreate(BaseModel):
    """Schema for submitting a voice message."""
    evaluation_id: uuid.UUID
    question_number: int = Field(..., ge=1, le=15)
    ielts_part: IELTSPart
    duration_seconds: float = Field(..., ge=2.0, le=300.0)
    telegram_file_id: str = Field(..., min_length=1)
    file_size_bytes: int = Field(..., gt=0)


class DimensionScoreResponse(BaseModel):
    """Schema for dimension score API responses."""
    dimension: Dimension
    score: float = Field(..., ge=0.0, le=9.0)
    confidence: float = Field(..., ge=0.0, le=1.0)
    strongest_aspect: str | None = None
    weakest_aspect: str | None = None

    model_config = {"from_attributes": True}


class EvaluationSessionResponse(BaseModel):
    """Schema for evaluation session API responses."""
    id: uuid.UUID
    user_id: uuid.UUID
    mode: EvaluationMode
    focused_dimension: Dimension | None = None
    status: EvaluationStatus
    band_score: float | None = None
    band_score_confidence: float | None = None
    cefr_level: CEFRLevel | None = None
    total_speech_duration_seconds: float | None = None
    total_word_count: int | None = None
    started_at: datetime
    completed_at: datetime | None = None
    processing_latency_ms: int | None = None
    dimension_scores: list[DimensionScoreResponse] = Field(default_factory=list)

    model_config = {"from_attributes": True}


# ─── Feedback Domain ──────────────────────────────────────────────────────────

class ExerciseRecommendation(BaseModel):
    """Schema for a recommended exercise."""
    focus_area: Dimension
    title: str = Field(..., min_length=3, max_length=100)
    instructions: str = Field(..., min_length=20, max_length=500)
    difficulty: str = Field("intermediate", pattern="^(beginner|intermediate|advanced)$")
    estimated_minutes: int = Field(5, ge=1, le=30)


class FeedbackReportResponse(BaseModel):
    """Schema for feedback report API responses."""
    evaluation_id: uuid.UUID
    messages: list[dict] = Field(default_factory=list)
    exercises: list[ExerciseRecommendation] = Field(default_factory=list)
    generated_at: datetime

    model_config = {"from_attributes": True}


# ─── Assessment Domain ────────────────────────────────────────────────────────

class QuestionResponse(BaseModel):
    """Schema for question API responses."""
    id: uuid.UUID
    question_text: str
    part: IELTSPart
    category: str
    difficulty: str
    cue_card_points: list[str] | None = None
    follow_up_topics: list[str] | None = None
    is_active: bool = True

    model_config = {"from_attributes": True}


# ─── Subscription Domain ──────────────────────────────────────────────────────

class SubscriptionPlanResponse(BaseModel):
    """Schema for subscription plan API responses."""
    id: uuid.UUID
    plan_name: str
    tier_order: int
    billing_cycle: BillingCycle
    price_cents: int = Field(..., ge=0)
    currency: str = "USD"
    max_evaluations_per_day: int = Field(..., ge=0)
    features: list[str] = Field(default_factory=list)
    is_active: bool = True

    model_config = {"from_attributes": True}


class UserSubscriptionResponse(BaseModel):
    """Schema for user subscription API responses."""
    id: uuid.UUID
    user_id: uuid.UUID
    plan: SubscriptionPlanResponse
    status: SubscriptionStatus
    start_date: datetime
    end_date: datetime | None = None
    auto_renew: bool = True
    trial_end_date: datetime | None = None

    model_config = {"from_attributes": True}


# ─── Analytics Domain ─────────────────────────────────────────────────────────

class ProgressSummary(BaseModel):
    """Schema for user progress summary."""
    total_evaluations: int
    current_band_score: float | None = None
    best_band_score: float | None = None
    trend_direction: str = "stable"  # improving | declining | stable
    dimension_trends: dict[str, dict] = Field(default_factory=dict)
    current_streak_days: int = 0
    evaluations_this_week: int = 0


# ─── Pagination ───────────────────────────────────────────────────────────────

class PaginationParams(BaseModel):
    """Schema for pagination query parameters."""
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class PaginatedResponse(BaseModel):
    """Generic paginated response wrapper."""
    data: list
    pagination: dict


# ─── Standard API Envelope ────────────────────────────────────────────────────

class APIResponse(BaseModel):
    """Standard API response envelope."""
    data: dict | list | None = None
    meta: dict | None = None


class APIError(BaseModel):
    """Standard API error response."""
    error: dict


# ─── Webhook Schemas ──────────────────────────────────────────────────────────

class TelegramUpdate(BaseModel):
    """Schema for incoming Telegram webhook updates."""
    update_id: int
    message: dict | None = None
    callback_query: dict | None = None
    inline_query: dict | None = None
