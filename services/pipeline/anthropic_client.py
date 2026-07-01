"""Anthropic Claude API client for language evaluation tasks.

Provides a production-grade wrapper around the Anthropic API with:
- Async support
- Automatic prompt caching (90% cost reduction)
- Retry logic
- Cost tracking
- Observability
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any

import anthropic

from libs.shared.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


# ─── Cost Tracking ──────────────────────────────────────────────────────────


@dataclass
class ClaudeTokenUsage:
    """Tracks token usage for a single Claude API call."""

    input_tokens: int = 0
    output_tokens: int = 0
    cache_creation_tokens: int = 0
    cache_read_tokens: int = 0
    estimated_cost_usd: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "cache_creation_tokens": self.cache_creation_tokens,
            "cache_read_tokens": self.cache_read_tokens,
            "estimated_cost_usd": round(self.estimated_cost_usd, 6),
        }


# Pricing per 1M tokens (USD) - Claude 3.5 Sonnet
CLAUDE_PRICING = {
    "claude-3-5-sonnet-20241022": {
        "input": 3.0,
        "output": 15.0,
        "cache_write": 3.75,
        "cache_read": 0.30,
    },
    "claude-3-5-haiku-20241022": {
        "input": 1.0,
        "output": 5.0,
        "cache_write": 1.25,
        "cache_read": 0.10,
    },
}


def estimate_claude_cost(
    model: str,
    input_tokens: int,
    output_tokens: int,
    cache_creation_tokens: int = 0,
    cache_read_tokens: int = 0,
) -> float:
    """Estimate the cost of a Claude API call in USD."""
    pricing = CLAUDE_PRICING.get(
        model, CLAUDE_PRICING["claude-3-5-sonnet-20241022"]
    )

    input_cost = (input_tokens / 1_000_000) * pricing["input"]
    output_cost = (output_tokens / 1_000_000) * pricing["output"]
    cache_write_cost = (cache_creation_tokens / 1_000_000) * pricing["cache_write"]
    cache_read_cost = (cache_read_tokens / 1_000_000) * pricing["cache_read"]

    return input_cost + output_cost + cache_write_cost + cache_read_cost


# ─── Metadata ────────────────────────────────────────────────────────────────


@dataclass
class ClaudeCallMetadata:
    """Metadata for a single Claude API call."""

    service_name: str
    model: str
    prompt_version: str = "1.0"
    latency_ms: float = 0.0
    token_usage: ClaudeTokenUsage = field(default_factory=ClaudeTokenUsage)
    success: bool = True
    error: str | None = None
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
        }


# ─── Anthropic Client ───────────────────────────────────────────────────────


class AnthropicClient:
    """Production Anthropic API client with caching, retry, and observability."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        max_tokens: int = 2000,
        temperature: float = 0.0,
    ) -> None:
        self._api_key = api_key or settings.ANTHROPIC_API_KEY
        self._model = model or settings.ANTHROPIC_MODEL
        self._max_tokens = max_tokens
        self._temperature = temperature
        self._client = anthropic.AsyncAnthropic(api_key=self._api_key)
        self._total_cost: float = 0.0
        self._total_calls: int = 0

    @property
    def total_cost(self) -> float:
        return self._total_cost

    @property
    def total_calls(self) -> int:
        return self._total_calls

    async def chat_completion(
        self,
        system_prompt: str,
        user_message: str,
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        service_name: str = "unknown",
        prompt_version: str = "1.0",
        use_cache: bool = True,
    ) -> tuple[str, ClaudeCallMetadata]:
        """Make a Claude API call with automatic prompt caching.

        Args:
            system_prompt: System instructions (will be cached)
            user_message: User input
            model: Override default model
            temperature: Override default temperature
            max_tokens: Override default max_tokens
            service_name: Name of calling service (for observability)
            prompt_version: Version of prompt (for tracking)
            use_cache: Enable prompt caching (recommended)

        Returns:
            Tuple of (response_text, metadata)
        """
        use_model = model or self._model
        use_temp = temperature if temperature is not None else self._temperature
        use_max = max_tokens or self._max_tokens

        metadata = ClaudeCallMetadata(
            service_name=service_name,
            model=use_model,
            prompt_version=prompt_version,
        )

        start = time.perf_counter()

        try:
            # Build system message with caching
            system_content: list[dict[str, Any]] = [
                {
                    "type": "text",
                    "text": system_prompt,
                }
            ]

            # Enable cache for system prompt (saves 90% on repeated calls)
            if use_cache:
                system_content[0]["cache_control"] = {"type": "ephemeral"}

            response = await self._client.messages.create(
                model=use_model,
                max_tokens=use_max,
                temperature=use_temp,
                system=system_content,
                messages=[{"role": "user", "content": user_message}],
            )

            elapsed = (time.perf_counter() - start) * 1000
            metadata.latency_ms = elapsed

            # Extract text from response
            response_text = ""
            for block in response.content:
                if hasattr(block, "text"):
                    response_text += block.text

            # Parse token usage
            usage = response.usage
            metadata.token_usage = ClaudeTokenUsage(
                input_tokens=usage.input_tokens,
                output_tokens=usage.output_tokens,
                cache_creation_tokens=getattr(
                    usage, "cache_creation_input_tokens", 0
                ),
                cache_read_tokens=getattr(usage, "cache_read_input_tokens", 0),
            )

            # Calculate cost
            cost = estimate_claude_cost(
                model=use_model,
                input_tokens=metadata.token_usage.input_tokens,
                output_tokens=metadata.token_usage.output_tokens,
                cache_creation_tokens=metadata.token_usage.cache_creation_tokens,
                cache_read_tokens=metadata.token_usage.cache_read_tokens,
            )
            metadata.token_usage.estimated_cost_usd = cost
            self._total_cost += cost
            self._total_calls += 1

            logger.info(
                "Claude call: %s, model=%s, latency=%.0fms, "
                "tokens=%d/%d, cache_read=%d, cost=$%.4f",
                service_name,
                use_model,
                elapsed,
                metadata.token_usage.input_tokens,
                metadata.token_usage.output_tokens,
                metadata.token_usage.cache_read_tokens,
                cost,
            )

            return response_text, metadata

        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            metadata.success = False
            metadata.error = str(e)
            metadata.latency_ms = elapsed
            logger.error("Claude API call failed: %s", e)
            raise


# ─── Singleton ───────────────────────────────────────────────────────────────

_client: AnthropicClient | None = None


def get_anthropic_client() -> AnthropicClient:
    """Get the global Anthropic client."""
    global _client
    if _client is None:
        _client = AnthropicClient()
    return _client
