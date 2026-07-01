"""Shared OpenAI client with retry, cost tracking, observability, and model selection.

Provides a production-grade wrapper around the OpenAI API for all AI services.
Handles rate limiting, token counting, cost estimation, and structured logging.
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

from libs.shared.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


# ─── Cost Tracking ──────────────────────────────────────────────────────────


@dataclass
class TokenUsage:
    """Tracks token usage for a single API call."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "estimated_cost_usd": round(self.estimated_cost_usd, 6),
        }


# Pricing per 1K tokens (USD) — update as needed
MODEL_PRICING = {
    "gpt-4o": {"input": 0.0025, "output": 0.01},
    "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
    "gpt-4-turbo": {"input": 0.01, "output": 0.03},
    "whisper-1": {"input": 0.006, "output": 0},  # per minute
}


def estimate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    """Estimate the cost of an API call in USD."""
    pricing = MODEL_PRICING.get(model, MODEL_PRICING["gpt-4o-mini"])
    input_cost = (prompt_tokens / 1000) * pricing["input"]
    output_cost = (completion_tokens / 1000) * pricing["output"]
    return input_cost + output_cost


# ─── Observability ──────────────────────────────────────────────────────────


@dataclass
class AICallMetadata:
    """Metadata for a single AI API call."""

    service_name: str
    model: str
    prompt_version: str = "1.0"
    latency_ms: float = 0.0
    token_usage: TokenUsage = field(default_factory=TokenUsage)
    success: bool = True
    error: str | None = None
    retry_count: int = 0
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return {
            "service": self.service_name,
            "model": self.model,
            "prompt_version": self.prompt_version,
            "latency_ms": round(self.latency_ms, 1),
            "tokens": self.token_usage.to_dict(),
            "success": self.success,
            "error": self.error,
            "retry_count": self.retry_count,
        }


# ─── OpenAI Client ──────────────────────────────────────────────────────────


class OpenAIClient:
    """Production OpenAI API client with retry, observability, and cost tracking."""

    BASE_URL = "https://api.openai.com/v1"
    MAX_RETRIES = 3
    BASE_DELAY = 1.0

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        temperature: float = 0.0,
        max_tokens: int = 2000,
        timeout: float = 60.0,
    ) -> None:
        self._api_key = api_key or settings.OPENAI_API_KEY
        self._model = model or settings.OPENAI_MODEL
        self._temperature = temperature
        self._max_tokens = max_tokens
        self._timeout = timeout
        self._client: httpx.AsyncClient | None = None
        self._total_cost: float = 0.0
        self._total_calls: int = 0

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.BASE_URL,
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
                timeout=httpx.Timeout(self._timeout, connect=10.0),
            )
        return self._client

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    @property
    def total_cost(self) -> float:
        return self._total_cost

    @property
    def total_calls(self) -> int:
        return self._total_calls

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        response_format: dict[str, str] | None = None,
        service_name: str = "unknown",
        prompt_version: str = "1.0",
    ) -> tuple[dict[str, Any], AICallMetadata]:
        """Make a chat completion API call with retry and observability.

        Returns:
            Tuple of (response_data, metadata)
        """
        use_model = model or self._model
        use_temp = temperature if temperature is not None else self._temperature
        use_max = max_tokens or self._max_tokens

        metadata = AICallMetadata(
            service_name=service_name,
            model=use_model,
            prompt_version=prompt_version,
        )

        payload: dict[str, Any] = {
            "model": use_model,
            "messages": messages,
            "temperature": use_temp,
            "max_tokens": use_max,
        }
        if response_format:
            payload["response_format"] = response_format

        last_error: Exception | None = None
        for attempt in range(self.MAX_RETRIES):
            start = time.perf_counter()
            try:
                client = await self._get_client()
                resp = await client.post("/chat/completions", json=payload)

                if resp.status_code == 429:
                    # Rate limited — extract retry-after
                    retry_after = float(resp.headers.get("Retry-After", 2 ** attempt))
                    logger.warning(
                        "OpenAI rate limited (attempt %d/%d). Retry in %.1fs",
                        attempt + 1, self.MAX_RETRIES, retry_after,
                    )
                    metadata.retry_count += 1
                    await asyncio.sleep(retry_after)
                    continue

                resp.raise_for_status()
                data = resp.json()

                elapsed = (time.perf_counter() - start) * 1000
                metadata.latency_ms = elapsed

                # Extract token usage
                usage = data.get("usage", {})
                prompt_tokens = usage.get("prompt_tokens", 0)
                completion_tokens = usage.get("completion_tokens", 0)
                total_tokens = usage.get("total_tokens", 0)

                metadata.token_usage = TokenUsage(
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    total_tokens=total_tokens,
                    estimated_cost_usd=estimate_cost(use_model, prompt_tokens, completion_tokens),
                )
                self._total_cost += metadata.token_usage.estimated_cost_usd
                self._total_calls += 1

                # Extract content
                choice = data.get("choices", [{}])[0]
                content = choice.get("message", {}).get("content", "")

                logger.info(
                    "OpenAI call: %s model=%s tokens=%d cost=$%.4f latency=%.0fms",
                    service_name, use_model, total_tokens,
                    metadata.token_usage.estimated_cost_usd, elapsed,
                )

                return {"content": content, "raw": data}, metadata

            except httpx.TimeoutException:
                elapsed = (time.perf_counter() - start) * 1000
                last_error = httpx.TimeoutException(f"Timeout after {elapsed:.0f}ms")
                metadata.retry_count += 1
                logger.warning(
                    "OpenAI timeout (attempt %d/%d): %s",
                    attempt + 1, self.MAX_RETRIES, service_name,
                )
                if attempt < self.MAX_RETRIES - 1:
                    await asyncio.sleep(self.BASE_DELAY * (2 ** attempt))

            except httpx.HTTPStatusError as e:
                elapsed = (time.perf_counter() - start) * 1000
                last_error = e
                metadata.retry_count += 1
                logger.warning(
                    "OpenAI HTTP error %d (attempt %d/%d): %s",
                    e.response.status_code, attempt + 1, self.MAX_RETRIES, service_name,
                )
                if attempt < self.MAX_RETRIES - 1:
                    await asyncio.sleep(self.BASE_DELAY * (2 ** attempt))

            except Exception as e:
                elapsed = (time.perf_counter() - start) * 1000
                last_error = e
                metadata.retry_count += 1
                logger.error(
                    "OpenAI unexpected error (attempt %d/%d): %s: %s",
                    attempt + 1, self.MAX_RETRIES, service_name, str(e),
                )
                if attempt < self.MAX_RETRIES - 1:
                    await asyncio.sleep(self.BASE_DELAY * (2 ** attempt))

        # All retries failed
        metadata.success = False
        metadata.error = str(last_error)
        raise last_error  # type: ignore[misc]

    async def transcribe_audio(
        self,
        audio_bytes: bytes,
        filename: str,
        language: str = "en",
        service_name: str = "asr",
    ) -> tuple[dict[str, Any], AICallMetadata]:
        """Transcribe audio using the Whisper API.

        Returns:
            Tuple of (transcription_data, metadata)
        """
        metadata = AICallMetadata(
            service_name=service_name,
            model="whisper-1",
            prompt_version="1.0",
        )

        start = time.perf_counter()
        try:
            client = await self._get_client()
            files = {"file": (filename, audio_bytes, "audio/ogg")}
            data = {"language": language, "response_format": "verbose_json"}

            resp = await client.post(
                "/audio/transcriptions",
                files=files,
                data=data,
            )
            resp.raise_for_status()
            result = resp.json()

            elapsed = (time.perf_counter() - start) * 1000
            metadata.latency_ms = elapsed

            # Whisper pricing: $0.006/minute
            duration_minutes = result.get("duration", 0) / 60
            metadata.token_usage = TokenUsage(
                prompt_tokens=0,
                completion_tokens=0,
                total_tokens=0,
                estimated_cost_usd=duration_minutes * 0.006,
            )
            self._total_cost += metadata.token_usage.estimated_cost_usd
            self._total_calls += 1

            logger.info(
                "Whisper transcription: %.1fs audio, latency=%.0fms, cost=$%.4f",
                result.get("duration", 0), elapsed, metadata.token_usage.estimated_cost_usd,
            )

            return result, metadata

        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            metadata.success = False
            metadata.error = str(e)
            metadata.latency_ms = elapsed
            logger.error("Whisper transcription failed: %s", e)
            raise


# ─── Singleton ───────────────────────────────────────────────────────────────

_client: OpenAIClient | None = None


def get_openai_client() -> OpenAIClient:
    """Get the global OpenAI client."""
    global _client
    if _client is None:
        _client = OpenAIClient()
    return _client
