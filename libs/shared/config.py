"""Application configuration — MVP defaults.

Only TELEGRAM_BOT_TOKEN is required.
Everything else has safe fallbacks.
"""

from __future__ import annotations

from enum import Enum
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(str, Enum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class LogLevel(str, Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── Required ─────────────────────────────────────────────────────────
    TELEGRAM_BOT_TOKEN: str = ""

    # ── Application ──────────────────────────────────────────────────────
    APP_NAME: str = "IELTS Speaking Coach"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: Environment = Environment.DEVELOPMENT
    DEBUG: bool = False
    LOG_LEVEL: LogLevel = LogLevel.INFO
    SECRET_KEY: str = "dev-secret-change-in-production"

    # ── Server ───────────────────────────────────────────────────────────
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # ── Telegram ─────────────────────────────────────────────────────────
    TELEGRAM_WEBHOOK_URL: str = ""
    TELEGRAM_WEBHOOK_SECRET: str = ""
    TELEGRAM_API_BASE_URL: str = "https://api.telegram.org/bot"

    # ── Database (optional) ──────────────────────────────────────────────
    DATABASE_URL: str = ""
    DATABASE_POOL_SIZE: int = 5
    DATABASE_MAX_OVERFLOW: int = 5
    DATABASE_ECHO: bool = False

    # ── Redis (optional) ─────────────────────────────────────────────────
    REDIS_URL: str = ""
    REDIS_SESSION_TTL_SECONDS: int = 1800
    REDIS_CACHE_TTL_SECONDS: int = 300

    # ── AI (optional) ────────────────────────────────────────────────────
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-5-sonnet-20241022"
    ASR_PROVIDER: str = "openai"

    # ── Processing ───────────────────────────────────────────────────────
    MAX_AUDIO_DURATION_SECONDS: int = 300
    MIN_AUDIO_DURATION_SECONDS: int = 2

    # ── Rate Limiting ────────────────────────────────────────────────────
    RATE_LIMIT_FREE_EVALUATIONS_PER_DAY: int = 5
    RATE_LIMIT_WINDOW_SECONDS: int = 3600
    RATE_LIMIT_MAX_REQUESTS_PER_WINDOW: int = 100

    # ── Storage ──────────────────────────────────────────────────────────
    STORAGE_LOCAL_PATH: str = "./data/audio"
    AUDIO_FILE_TTL_SECONDS: int = 86400

    # ── CORS ─────────────────────────────────────────────────────────────
    CORS_ORIGINS: list[str] = ["*"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
