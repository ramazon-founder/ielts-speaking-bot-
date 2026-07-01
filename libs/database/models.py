"""SQLAlchemy ORM models for the AI IELTS Speaking Telegram Bot.

These models implement the entity catalog defined in the
Production Database Design Specification (Section 3).
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.sql import func


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""
    pass


# ─── Mixins ───────────────────────────────────────────────────────────────────

class TimestampMixin:
    """Mixin adding created_at, updated_at, and version fields."""
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)


# ─── User Domain ──────────────────────────────────────────────────────────────

class User(TimestampMixin, Base):
    """User profile (USR-01). Stores Telegram user data and preferences."""
    __tablename__ = "users"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    telegram_user_id: Mapped[int] = mapped_column(
        Integer, unique=True, nullable=False, index=True
    )
    telegram_username: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True
    )
    first_name: Mapped[str] = mapped_column(String(255), nullable=False)
    language_preference: Mapped[str] = mapped_column(
        String(10), nullable=False, default="en"
    )
    onboarding_goal: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True
    )
    onboarding_frequency: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True
    )
    onboarding_self_level: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True
    )
    account_status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="active"
    )
    estimated_cefr_level: Mapped[Optional[str]] = mapped_column(
        String(10), nullable=True
    )
    last_evaluation_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    evaluation_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    preferences: Mapped[Optional["UserPreference"]] = relationship(
        "UserPreference", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    evaluations: Mapped[list["EvaluationSession"]] = relationship(
        "EvaluationSession", back_populates="user", cascade="all, delete-orphan"
    )
    subscriptions: Mapped[list["UserSubscription"]] = relationship(
        "UserSubscription", back_populates="user", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_users_account_status", "account_status"),
        Index("ix_users_created_at", "created_at"),
    )


class UserPreference(TimestampMixin, Base):
    """User preferences (USR-02). 1:1 with User."""
    __tablename__ = "user_preferences"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), primary_key=True
    )
    preferred_difficulty: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True
    )
    focus_dimensions: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True, default=list
    )
    notification_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    daily_reminder_time: Mapped[Optional[str]] = mapped_column(
        String(10), nullable=True  # HH:MM format
    )
    audio_quality_threshold: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True, default=0.5
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="preferences")


class UserConsent(TimestampMixin, Base):
    """User consent records (USR-04). Tracks GDPR consent."""
    __tablename__ = "user_consents"

    consent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False
    )
    consent_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )
    consent_granted: Mapped[bool] = mapped_column(
        Boolean, nullable=False
    )
    consent_version: Mapped[str] = mapped_column(
        String(20), nullable=False
    )
    granted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    revoked_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    __table_args__ = (
        UniqueConstraint("user_id", "consent_type", name="uq_user_consent_type"),
    )


# ─── Telegram Domain ──────────────────────────────────────────────────────────

class TelegramSession(TimestampMixin, Base):
    """Telegram interaction session (TEL-01). Tracks user sessions."""
    __tablename__ = "telegram_sessions"

    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False
    )
    telegram_chat_id: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    session_state: Mapped[str] = mapped_column(
        String(50), nullable=False, default="idle"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    metadata_json: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True
    )

    __table_args__ = (
        Index("ix_telegram_sessions_chat_id_active", "telegram_chat_id", "is_active"),
    )


class ConversationTurn(TimestampMixin, Base):
    """Individual turn in a conversation (TEL-03)."""
    __tablename__ = "conversation_turns"

    turn_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("telegram_sessions.session_id"), nullable=False
    )
    turn_number: Mapped[int] = mapped_column(Integer, nullable=False)
    message_type: Mapped[str] = mapped_column(
        String(20), nullable=False  # text, voice, command, callback
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_bot: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    metadata_json: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True
    )

    __table_args__ = (
        Index("ix_conversation_turns_session", "session_id", "turn_number"),
    )


# ─── Evaluation Domain ────────────────────────────────────────────────────────

class EvaluationSession(TimestampMixin, Base):
    """Core evaluation session (EVL-01). Anchors the entire evaluation pipeline."""
    __tablename__ = "evaluation_sessions"

    evaluation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, index=True
    )
    mode: Mapped[str] = mapped_column(
        String(20), nullable=False  # quick, full, focused
    )
    focused_dimension: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="started"
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    band_score: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    band_score_confidence: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    cefr_level: Mapped[Optional[str]] = mapped_column(
        String(10), nullable=True
    )
    total_speech_duration_seconds: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    total_word_count: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )
    processing_latency_ms: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )
    abort_reason: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="evaluations")
    submissions: Mapped[list["VoiceSubmission"]] = relationship(
        "VoiceSubmission", back_populates="evaluation", cascade="all, delete-orphan"
    )
    dimension_scores: Mapped[list["DimensionScore"]] = relationship(
        "DimensionScore", back_populates="evaluation", cascade="all, delete-orphan"
    )
    feedback: Mapped[Optional["FeedbackReport"]] = relationship(
        "FeedbackReport", back_populates="evaluation", uselist=False, cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_evaluations_user_started", "user_id", "started_at"),
        Index("ix_evaluations_status", "status", "started_at"),
        Index("ix_evaluations_band_score", "band_score"),
        Index("ix_evaluations_started_at", "started_at"),
        CheckConstraint("band_score >= 0.0 AND band_score <= 9.0", name="ck_eval_band_score"),
    )


class VoiceSubmission(TimestampMixin, Base):
    """A single voice message submission within an evaluation (EVL-02)."""
    __tablename__ = "voice_submissions"

    submission_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    evaluation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("evaluation_sessions.evaluation_id"), nullable=False
    )
    question_number: Mapped[int] = mapped_column(Integer, nullable=False)
    ielts_part: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    duration_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    audio_quality_score: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    language_detected: Mapped[str] = mapped_column(
        String(10), nullable=False, default="en"
    )
    asr_confidence: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    word_count: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )
    is_scripted: Mapped[Optional[bool]] = mapped_column(
        Boolean, nullable=True
    )
    processing_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending"
    )
    telegram_file_id: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    file_size_bytes: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    # Relationships
    evaluation: Mapped["EvaluationSession"] = relationship(
        "EvaluationSession", back_populates="submissions"
    )
    transcript_segments: Mapped[list["TranscriptSegment"]] = relationship(
        "TranscriptSegment", back_populates="submission", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_voice_submissions_eval_question", "evaluation_id", "question_number"),
        Index("ix_voice_submissions_processing_status", "processing_status"),
        CheckConstraint("duration_seconds >= 2.0 AND duration_seconds <= 300.0", name="ck_voice_duration"),
    )


class TranscriptSegment(TimestampMixin, Base):
    """Word-level transcription segment (EVL-03)."""
    __tablename__ = "transcript_segments"

    segment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    submission_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("voice_submissions.submission_id"), nullable=False
    )
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    word: Mapped[str] = mapped_column(String(255), nullable=False)
    start_time_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    end_time_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    is_filler: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )

    # Relationships
    submission: Mapped["VoiceSubmission"] = relationship(
        "VoiceSubmission", back_populates="transcript_segments"
    )

    __table_args__ = (
        Index("ix_transcript_segments_submission_seq", "submission_id", "sequence"),
        CheckConstraint("start_time_ms >= 0", name="ck_ts_start_time"),
        CheckConstraint("end_time_ms > start_time_ms", name="ck_ts_end_time"),
    )


class DimensionScore(TimestampMixin, Base):
    """Score for a single evaluation dimension (EVL-04)."""
    __tablename__ = "dimension_scores"

    score_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    evaluation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("evaluation_sessions.evaluation_id"), nullable=False
    )
    dimension: Mapped[str] = mapped_column(
        String(20), nullable=False
    )
    score: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    evidence_summary: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )
    strongest_aspect: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True
    )
    weakest_aspect: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True
    )

    # Relationships
    evaluation: Mapped["EvaluationSession"] = relationship(
        "EvaluationSession", back_populates="dimension_scores"
    )

    __table_args__ = (
        UniqueConstraint("evaluation_id", "dimension", name="uq_eval_dimension"),
        CheckConstraint("score >= 0.0 AND score <= 9.0", name="ck_dim_score"),
        CheckConstraint("confidence >= 0.0 AND confidence <= 1.0", name="ck_dim_confidence"),
    )


class AudioFileReference(TimestampMixin, Base):
    """Reference to stored audio file (EVL-05)."""
    __tablename__ = "audio_file_references"

    audio_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    submission_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("voice_submissions.submission_id"), nullable=False
    )
    storage_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    original_format: Mapped[str] = mapped_column(
        String(20), nullable=False
    )
    converted_format: Mapped[str] = mapped_column(
        String(20), nullable=False, default="wav"
    )
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    storage_class: Mapped[str] = mapped_column(
        String(20), nullable=False, default="hot"
    )
    ttl_seconds: Mapped[int] = mapped_column(
        Integer, nullable=False
    )


class ProcessingJob(TimestampMixin, Base):
    """Processing pipeline job tracking (EVL-06)."""
    __tablename__ = "processing_jobs"

    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    evaluation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("evaluation_sessions.evaluation_id"), nullable=False
    )
    service_name: Mapped[str] = mapped_column(
        String(50), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="queued"
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    retry_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    error_message: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )
    latency_ms: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )

    __table_args__ = (
        Index("ix_processing_jobs_status", "status"),
    )


# ─── Feedback Domain ──────────────────────────────────────────────────────────

class FeedbackReport(TimestampMixin, Base):
    """Generated feedback report for an evaluation (FDB-01)."""
    __tablename__ = "feedback_reports"

    feedback_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    evaluation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("evaluation_sessions.evaluation_id"),
        nullable=False, unique=True
    )
    report_data: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True
    )
    user_rating: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )
    user_comment: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )

    # Relationships
    evaluation: Mapped["EvaluationSession"] = relationship(
        "EvaluationSession", back_populates="feedback"
    )
    exercises: Mapped[list["ExerciseRecommendation"]] = relationship(
        "ExerciseRecommendation", back_populates="feedback", cascade="all, delete-orphan"
    )


class ExerciseRecommendation(TimestampMixin, Base):
    """Personalized exercise recommendation (FDB-02)."""
    __tablename__ = "exercise_recommendations"

    exercise_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    feedback_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("feedback_reports.feedback_id"), nullable=False
    )
    focus_area: Mapped[str] = mapped_column(
        String(20), nullable=False  # vocabulary, grammar, fluency, pronunciation, coherence
    )
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    instructions: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty: Mapped[str] = mapped_column(
        String(20), nullable=False, default="intermediate"
    )
    estimated_minutes: Mapped[int] = mapped_column(
        Integer, nullable=False, default=5
    )

    # Relationships
    feedback: Mapped["FeedbackReport"] = relationship(
        "FeedbackReport", back_populates="exercises"
    )


# ─── Assessment Domain ────────────────────────────────────────────────────────

class QuestionCategory(TimestampMixin, Base):
    """Question category/ topic (ASM-02)."""
    __tablename__ = "question_categories"

    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    category_name: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )

    questions: Mapped[list["Question"]] = relationship(
        "Question", back_populates="category"
    )


class Question(TimestampMixin, Base):
    """IELTS speaking question (ASM-01)."""
    __tablename__ = "questions"

    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("question_categories.category_id"), nullable=False
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    part: Mapped[int] = mapped_column(
        Integer, nullable=False  # 1, 2, or 3
    )
    difficulty: Mapped[str] = mapped_column(
        String(20), nullable=False, default="intermediate"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    cue_card_points: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True  # For Part 2 cue cards
    )
    follow_up_topics: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True  # Links to Part 3 questions
    )

    # Relationships
    category: Mapped["QuestionCategory"] = relationship(
        "QuestionCategory", back_populates="questions"
    )

    __table_args__ = (
        Index("ix_questions_category_difficulty_part", "category_id", "difficulty", "part"),
    )


class QuestionUsage(TimestampMixin, Base):
    """Tracks when a question was used for a user (ASM-04)."""
    __tablename__ = "question_usages"

    usage_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("questions.question_id"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False
    )
    evaluation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("evaluation_sessions.evaluation_id"), nullable=False
    )
    used_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        Index("ix_question_usages_user", "user_id", "used_at"),
    )


# ─── Subscription Domain ──────────────────────────────────────────────────────

class SubscriptionPlan(TimestampMixin, Base):
    """Subscription plan definition (SUB-01)."""
    __tablename__ = "subscription_plans"

    plan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    plan_name: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False
    )
    tier_order: Mapped[int] = mapped_column(
        Integer, unique=True, nullable=False
    )
    billing_cycle: Mapped[str] = mapped_column(
        String(20), nullable=False  # monthly, annual, one_time
    )
    price_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(
        String(10), nullable=False, default="USD"
    )
    max_evaluations_per_day: Mapped[int] = mapped_column(
        Integer, nullable=False, default=5
    )
    features: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True, default=list
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )

    subscriptions: Mapped[list["UserSubscription"]] = relationship(
        "UserSubscription", back_populates="plan"
    )


class UserSubscription(TimestampMixin, Base):
    """User's subscription record (SUB-02)."""
    __tablename__ = "user_subscriptions"

    subscription_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False
    )
    plan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("subscription_plans.plan_id"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="active"
    )
    start_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    end_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    trial_end_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    auto_renew: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="subscriptions")
    plan: Mapped["SubscriptionPlan"] = relationship("SubscriptionPlan", back_populates="subscriptions")

    __table_args__ = (
        Index("ix_user_subscriptions_user", "user_id"),
        Index("ix_user_subscriptions_end_date", "end_date"),
    )


class UsageQuota(TimestampMixin, Base):
    """Per-period usage tracking (SUB-04)."""
    __tablename__ = "usage_quotas"

    quota_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False
    )
    quota_period_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    quota_period_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    evaluations_used: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    evaluations_limit: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    bonus_credits: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )

    __table_args__ = (
        Index("ix_usage_quotas_user_period", "user_id", "quota_period_start"),
    )


# ─── Administration Domain ────────────────────────────────────────────────────

class AdminUser(TimestampMixin, Base):
    """Administrative user (ADM-01)."""
    __tablename__ = "admin_users"

    admin_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    admin_username: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False
    )
    email: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )


class FeatureFlag(TimestampMixin, Base):
    """Feature flag for gradual rollout (ADM-04)."""
    __tablename__ = "feature_flags"

    flag_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    flag_name: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )
    enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    rollout_percentage: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    target_user_ids: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True
    )
    target_groups: Mapped[Optional[dict]] = mapped_column(
        JSONB, nullable=True
    )
    expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class SystemConfig(TimestampMixin, Base):
    """System configuration key-value store (ADM-05)."""
    __tablename__ = "system_config"

    config_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    config_key: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False
    )
    config_value: Mapped[dict] = mapped_column(
        JSONB, nullable=False
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )
    is_encrypted: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )


# ─── Audit Domain ─────────────────────────────────────────────────────────────

class AuditLog(TimestampMixin, Base):
    """Immutable audit log for data mutations (AUD-01)."""
    __tablename__ = "audit_logs"

    audit_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(100), nullable=False)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    actor_type: Mapped[str] = mapped_column(String(20), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(100), nullable=False)
    changes: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    metadata_json: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    __table_args__ = (
        Index("ix_audit_logs_entity", "entity_type", "entity_id"),
        Index("ix_audit_logs_actor", "actor_type", "actor_id"),
        Index("ix_audit_logs_created_at", "created_at"),
    )
