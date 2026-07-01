"""Initial database schema.

Revision ID: 001_initial
Revises:
Create Date: 2026-06-29

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── User Domain ────────────────────────────────────────────────────

    op.create_table(
        "users",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("telegram_user_id", sa.Integer(), unique=True, nullable=False),
        sa.Column("telegram_username", sa.String(255), nullable=True),
        sa.Column("first_name", sa.String(255), nullable=False),
        sa.Column("language_preference", sa.String(10), nullable=False, server_default="en"),
        sa.Column("onboarding_goal", sa.String(50), nullable=True),
        sa.Column("onboarding_frequency", sa.String(50), nullable=True),
        sa.Column("onboarding_self_level", sa.String(50), nullable=True),
        sa.Column("account_status", sa.String(50), nullable=False, server_default="active"),
        sa.Column("estimated_cefr_level", sa.String(10), nullable=True),
        sa.Column("last_evaluation_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("evaluation_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )
    op.create_index("ix_users_telegram_user_id", "users", ["telegram_user_id"], unique=True)
    op.create_index("ix_users_account_status", "users", ["account_status"])
    op.create_index("ix_users_created_at", "users", ["created_at"])

    op.create_table(
        "user_preferences",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.user_id"), primary_key=True),
        sa.Column("preferred_difficulty", sa.String(20), nullable=True),
        sa.Column("focus_dimensions", postgresql.JSONB(), nullable=True),
        sa.Column("notification_enabled", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("daily_reminder_time", sa.String(10), nullable=True),
        sa.Column("audio_quality_threshold", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )

    op.create_table(
        "user_consents",
        sa.Column("consent_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.user_id"), nullable=False),
        sa.Column("consent_type", sa.String(50), nullable=False),
        sa.Column("consent_granted", sa.Boolean(), nullable=False),
        sa.Column("consent_version", sa.String(20), nullable=False),
        sa.Column("granted_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.UniqueConstraint("user_id", "consent_type", name="uq_user_consent_type"),
    )

    # ── Telegram Domain ────────────────────────────────────────────────

    op.create_table(
        "telegram_sessions",
        sa.Column("session_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.user_id"), nullable=False),
        sa.Column("telegram_chat_id", sa.Integer(), nullable=False),
        sa.Column("session_state", sa.String(50), nullable=False, server_default="idle"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("metadata_json", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )
    op.create_index("ix_telegram_sessions_chat_id_active", "telegram_sessions", ["telegram_chat_id", "is_active"])

    op.create_table(
        "conversation_turns",
        sa.Column("turn_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("telegram_sessions.session_id"), nullable=False),
        sa.Column("turn_number", sa.Integer(), nullable=False),
        sa.Column("message_type", sa.String(20), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("is_bot", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("metadata_json", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )
    op.create_index("ix_conversation_turns_session", "conversation_turns", ["session_id", "turn_number"])

    # ── Evaluation Domain ──────────────────────────────────────────────

    op.create_table(
        "evaluation_sessions",
        sa.Column("evaluation_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.user_id"), nullable=False),
        sa.Column("mode", sa.String(20), nullable=False),
        sa.Column("focused_dimension", sa.String(20), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="started"),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("band_score", sa.Float(), nullable=True),
        sa.Column("band_score_confidence", sa.Float(), nullable=True),
        sa.Column("cefr_level", sa.String(10), nullable=True),
        sa.Column("total_speech_duration_seconds", sa.Float(), nullable=True),
        sa.Column("total_word_count", sa.Integer(), nullable=True),
        sa.Column("processing_latency_ms", sa.Integer(), nullable=True),
        sa.Column("abort_reason", sa.String(100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.CheckConstraint("band_score >= 0.0 AND band_score <= 9.0", name="ck_eval_band_score"),
    )
    op.create_index("ix_evaluations_user_started", "evaluation_sessions", ["user_id", "started_at"])
    op.create_index("ix_evaluations_status", "evaluation_sessions", ["status", "started_at"])
    op.create_index("ix_evaluations_band_score", "evaluation_sessions", ["band_score"])
    op.create_index("ix_evaluations_started_at", "evaluation_sessions", ["started_at"])

    op.create_table(
        "voice_submissions",
        sa.Column("submission_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("evaluation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("evaluation_sessions.evaluation_id"), nullable=False),
        sa.Column("question_number", sa.Integer(), nullable=False),
        sa.Column("ielts_part", sa.Integer(), nullable=False),
        sa.Column("duration_seconds", sa.Float(), nullable=False),
        sa.Column("audio_quality_score", sa.Float(), nullable=True),
        sa.Column("language_detected", sa.String(10), nullable=False, server_default="en"),
        sa.Column("asr_confidence", sa.Float(), nullable=True),
        sa.Column("word_count", sa.Integer(), nullable=True),
        sa.Column("is_scripted", sa.Boolean(), nullable=True),
        sa.Column("processing_status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("telegram_file_id", sa.String(255), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.CheckConstraint("duration_seconds >= 2.0 AND duration_seconds <= 300.0", name="ck_voice_duration"),
    )
    op.create_index("ix_voice_submissions_eval_question", "voice_submissions", ["evaluation_id", "question_number"])
    op.create_index("ix_voice_submissions_processing_status", "voice_submissions", ["processing_status"])

    op.create_table(
        "transcript_segments",
        sa.Column("segment_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("submission_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("voice_submissions.submission_id"), nullable=False),
        sa.Column("sequence", sa.Integer(), nullable=False),
        sa.Column("word", sa.String(255), nullable=False),
        sa.Column("start_time_ms", sa.Integer(), nullable=False),
        sa.Column("end_time_ms", sa.Integer(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("is_filler", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.CheckConstraint("start_time_ms >= 0", name="ck_ts_start_time"),
        sa.CheckConstraint("end_time_ms > start_time_ms", name="ck_ts_end_time"),
    )
    op.create_index("ix_transcript_segments_submission_seq", "transcript_segments", ["submission_id", "sequence"])

    op.create_table(
        "dimension_scores",
        sa.Column("score_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("evaluation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("evaluation_sessions.evaluation_id"), nullable=False),
        sa.Column("dimension", sa.String(20), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("evidence_summary", sa.Text(), nullable=True),
        sa.Column("strongest_aspect", sa.String(500), nullable=True),
        sa.Column("weakest_aspect", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.UniqueConstraint("evaluation_id", "dimension", name="uq_eval_dimension"),
        sa.CheckConstraint("score >= 0.0 AND score <= 9.0", name="ck_dim_score"),
        sa.CheckConstraint("confidence >= 0.0 AND confidence <= 1.0", name="ck_dim_confidence"),
    )

    op.create_table(
        "audio_file_references",
        sa.Column("audio_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("submission_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("voice_submissions.submission_id"), nullable=False),
        sa.Column("storage_url", sa.String(1024), nullable=False),
        sa.Column("original_format", sa.String(20), nullable=False),
        sa.Column("converted_format", sa.String(20), nullable=False, server_default="wav"),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("storage_class", sa.String(20), nullable=False, server_default="hot"),
        sa.Column("ttl_seconds", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )

    op.create_table(
        "processing_jobs",
        sa.Column("job_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("evaluation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("evaluation_sessions.evaluation_id"), nullable=False),
        sa.Column("service_name", sa.String(50), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="queued"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )
    op.create_index("ix_processing_jobs_status", "processing_jobs", ["status"])

    # ── Feedback Domain ────────────────────────────────────────────────

    op.create_table(
        "feedback_reports",
        sa.Column("feedback_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("evaluation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("evaluation_sessions.evaluation_id"), nullable=False, unique=True),
        sa.Column("report_data", postgresql.JSONB(), nullable=True),
        sa.Column("user_rating", sa.Integer(), nullable=True),
        sa.Column("user_comment", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )

    op.create_table(
        "exercise_recommendations",
        sa.Column("exercise_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("feedback_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("feedback_reports.feedback_id"), nullable=False),
        sa.Column("focus_area", sa.String(20), nullable=False),
        sa.Column("title", sa.String(100), nullable=False),
        sa.Column("instructions", sa.Text(), nullable=False),
        sa.Column("difficulty", sa.String(20), nullable=False, server_default="intermediate"),
        sa.Column("estimated_minutes", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )

    # ── Assessment Domain ──────────────────────────────────────────────

    op.create_table(
        "question_categories",
        sa.Column("category_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("category_name", sa.String(100), unique=True, nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )

    op.create_table(
        "questions",
        sa.Column("question_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("category_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("question_categories.category_id"), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("part", sa.Integer(), nullable=False),
        sa.Column("difficulty", sa.String(20), nullable=False, server_default="intermediate"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("cue_card_points", postgresql.JSONB(), nullable=True),
        sa.Column("follow_up_topics", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )
    op.create_index("ix_questions_category_difficulty_part", "questions", ["category_id", "difficulty", "part"])

    op.create_table(
        "question_usages",
        sa.Column("usage_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("question_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("questions.question_id"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.user_id"), nullable=False),
        sa.Column("evaluation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("evaluation_sessions.evaluation_id"), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )
    op.create_index("ix_question_usages_user", "question_usages", ["user_id", "used_at"])

    # ── Subscription Domain ────────────────────────────────────────────

    op.create_table(
        "subscription_plans",
        sa.Column("plan_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("plan_name", sa.String(100), unique=True, nullable=False),
        sa.Column("tier_order", sa.Integer(), unique=True, nullable=False),
        sa.Column("billing_cycle", sa.String(20), nullable=False),
        sa.Column("price_cents", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(10), nullable=False, server_default="USD"),
        sa.Column("max_evaluations_per_day", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("features", postgresql.JSONB(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )

    op.create_table(
        "user_subscriptions",
        sa.Column("subscription_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.user_id"), nullable=False),
        sa.Column("plan_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("subscription_plans.plan_id"), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("start_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("trial_end_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("auto_renew", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )
    op.create_index("ix_user_subscriptions_user", "user_subscriptions", ["user_id"])
    op.create_index("ix_user_subscriptions_end_date", "user_subscriptions", ["end_date"])

    op.create_table(
        "usage_quotas",
        sa.Column("quota_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.user_id"), nullable=False),
        sa.Column("quota_period_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("quota_period_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("evaluations_used", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("evaluations_limit", sa.Integer(), nullable=False),
        sa.Column("bonus_credits", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )
    op.create_index("ix_usage_quotas_user_period", "usage_quotas", ["user_id", "quota_period_start"])

    # ── Administration Domain ──────────────────────────────────────────

    op.create_table(
        "admin_users",
        sa.Column("admin_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("admin_username", sa.String(100), unique=True, nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )

    op.create_table(
        "feature_flags",
        sa.Column("flag_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("flag_name", sa.String(100), unique=True, nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("rollout_percentage", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("target_user_ids", postgresql.JSONB(), nullable=True),
        sa.Column("target_groups", postgresql.JSONB(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )

    op.create_table(
        "system_config",
        sa.Column("config_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("config_key", sa.String(100), unique=True, nullable=False),
        sa.Column("config_value", postgresql.JSONB(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_encrypted", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )

    # ── Audit Domain ───────────────────────────────────────────────────

    op.create_table(
        "audit_logs",
        sa.Column("audit_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("entity_type", sa.String(50), nullable=False),
        sa.Column("entity_id", sa.String(100), nullable=False),
        sa.Column("action", sa.String(50), nullable=False),
        sa.Column("actor_type", sa.String(20), nullable=False),
        sa.Column("actor_id", sa.String(100), nullable=False),
        sa.Column("changes", postgresql.JSONB(), nullable=True),
        sa.Column("metadata_json", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )
    op.create_index("ix_audit_logs_entity", "audit_logs", ["entity_type", "entity_id"])
    op.create_index("ix_audit_logs_actor", "audit_logs", ["actor_type", "actor_id"])
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])

    # ── Seed subscription plans ────────────────────────────────────────

    op.execute("""
        INSERT INTO subscription_plans (plan_id, plan_name, tier_order, billing_cycle, price_cents, currency, max_evaluations_per_day, features, is_active)
        VALUES
            (gen_random_uuid(), 'Free', 0, 'monthly', 0, 'USD', 5, '["basic_evaluation", "progress_tracking"]', true),
            (gen_random_uuid(), 'Pro Monthly', 1, 'monthly', 999, 'USD', 50, '["unlimited_evaluation", "advanced_analytics", "priority_processing"]', true),
            (gen_random_uuid(), 'Pro Annual', 2, 'annual', 7999, 'USD', 50, '["unlimited_evaluation", "advanced_analytics", "priority_processing", "annual_discount"]', true)
    """)


def downgrade() -> None:
    # Drop tables in reverse dependency order
    op.drop_table("audit_logs")
    op.drop_table("system_config")
    op.drop_table("feature_flags")
    op.drop_table("admin_users")
    op.drop_table("usage_quotas")
    op.drop_table("user_subscriptions")
    op.drop_table("subscription_plans")
    op.drop_table("question_usages")
    op.drop_table("questions")
    op.drop_table("question_categories")
    op.drop_table("exercise_recommendations")
    op.drop_table("feedback_reports")
    op.drop_table("processing_jobs")
    op.drop_table("audio_file_references")
    op.drop_table("dimension_scores")
    op.drop_table("transcript_segments")
    op.drop_table("voice_submissions")
    op.drop_table("evaluation_sessions")
    op.drop_table("conversation_turns")
    op.drop_table("telegram_sessions")
    op.drop_table("user_consents")
    op.drop_table("user_preferences")
    op.drop_table("users")
