"""Transcription module for Telegram voice messages.

Downloads audio from Telegram, preprocesses it (convert OGG/Opus to WAV),
and transcribes it via OpenAI Whisper.

This module is intentionally decoupled from the scoring pipeline so that:
- The transcript step runs independently of whether scoring is mocked or real.
- Later, swapping mock_ai_evaluation() for the real orchestrator won't
  require touching the transcription logic.
"""

from __future__ import annotations

import logging
import os
import tempfile
import time
from typing import Any

from services.pipeline.ai_client import OpenAIClient, get_openai_client

logger = logging.getLogger(__name__)


# ─── Per-User Cooldown ──────────────────────────────────────────────────────

# In-memory cooldown tracking — no Redis dependency for MVP.
# Maps chat_id -> timestamp of last transcription request.
_cooldowns: dict[int, float] = {}
COOLDOWN_SECONDS = 30  # Minimum seconds between transcriptions per user


def _check_cooldown(chat_id: int) -> bool:
    """Check if the user is within the cooldown window.

    Returns True if the request is allowed (not rate-limited).
    """
    last = _cooldowns.get(chat_id, 0.0)
    elapsed = time.time() - last
    if elapsed < COOLDOWN_SECONDS:
        logger.info("User %d is on cooldown (%.1fs remaining)", chat_id, COOLDOWN_SECONDS - elapsed)
        return False
    return True


def _update_cooldown(chat_id: int) -> None:
    """Update the cooldown timestamp for a user."""
    _cooldowns[chat_id] = time.time()


# ─── Audio Preprocessing ────────────────────────────────────────────────────


def _convert_audio_to_wav(input_bytes: bytes, input_ext: str = "ogg") -> bytes:
    """Convert audio bytes to WAV format using pydub.

    Args:
        input_bytes: Raw audio file bytes (OGG/Opus from Telegram).
        input_ext: Source file extension (default 'ogg').

    Returns:
        WAV bytes ready for Whisper API.

    Raises:
        RuntimeError: If pydub conversion fails.
    """
    try:
        from pydub import AudioSegment  # type: ignore[import-untyped]
    except ImportError:
        logger.warning("pydub not installed — returning raw bytes for Whisper")
        return input_bytes

    with tempfile.NamedTemporaryFile(suffix=f".{input_ext}", delete=False) as tmp_in:
        tmp_in.write(input_bytes)
        tmp_in_path = tmp_in.name

    tmp_out_path = tmp_in_path + ".wav"
    try:
        audio = AudioSegment.from_file(tmp_in_path, format=input_ext)
        # Convert to mono 16kHz 16-bit WAV (standard for ASR)
        audio = audio.set_channels(1).set_frame_rate(16000).set_sample_width(2)
        audio.export(tmp_out_path, format="wav")

        with open(tmp_out_path, "rb") as f:
            wav_bytes = f.read()

        logger.info(
            "Audio converted: %d bytes (%s) -> %d bytes (WAV 16kHz mono)",
            len(input_bytes), input_ext, len(wav_bytes),
        )
        return wav_bytes

    except Exception as e:
        raise RuntimeError(f"Audio conversion failed: {e}") from e

    finally:
        for p in (tmp_in_path, tmp_out_path):
            try:
                os.unlink(p)
            except OSError:
                pass


# ─── Telegram Download ──────────────────────────────────────────────────────


async def _download_audio(telegram_client: Any, file_id: str) -> bytes:
    """Download a voice message file from Telegram.

    Args:
        telegram_client: The active TelegramClient instance.
        file_id: Telegram file_id from the voice message.

    Returns:
        Raw audio file bytes.

    Raises:
        RuntimeError: If download fails.
    """
    try:
        audio_bytes = await telegram_client.download_file(file_id)
        if not audio_bytes:
            raise RuntimeError("Downloaded audio is empty")
        logger.info("Audio downloaded: %d bytes (file_id=%s)", len(audio_bytes), file_id[:16])
        return audio_bytes
    except Exception as e:
        raise RuntimeError(f"Failed to download audio from Telegram: {e}") from e


# ─── Transcription via Whisper ─────────────────────────────────────────────


async def _transcribe_audio(audio_bytes: bytes, openai_client: OpenAIClient) -> str:
    """Send audio to OpenAI Whisper and return the transcript text.

    Args:
        audio_bytes: Preprocessed WAV audio bytes.
        openai_client: The OpenAIClient instance.

    Returns:
        Transcribed text.

    Raises:
        RuntimeError: If transcription fails.
    """
    try:
        result_data, metadata = await openai_client.transcribe_audio(
            audio_bytes=audio_bytes,
            filename="audio.wav",
            language="en",
            service_name="bot_transcription",
        )
        transcript = result_data.get("text", "").strip()
        if not transcript:
            raise RuntimeError("Whisper returned empty transcript")
        logger.info(
            "Transcription successful: %d chars (latency=%.0fms)",
            len(transcript), metadata.latency_ms,
        )
        return transcript
    except Exception as e:
        raise RuntimeError(f"Whisper transcription failed: {e}") from e


# ─── Transcript Truncation ──────────────────────────────────────────────────


def _truncate_transcript(transcript: str, max_chars: int = 4000) -> tuple[str, bool]:
    """Truncate transcript to fit within Telegram's message length limit.

    Args:
        transcript: The full transcript text.
        max_chars: Maximum allowed characters (Telegram limit is 4096).

    Returns:
        Tuple of (display_text, was_truncated).
    """
    if len(transcript) <= max_chars:
        return transcript, False

    truncated = transcript[:max_chars]
    # Try to cut at a sentence boundary
    last_period = truncated.rfind(".")
    if last_period > max_chars // 2:
        truncated = truncated[: last_period + 1]
    else:
        last_space = truncated.rfind(" ")
        if last_space > max_chars // 2:
            truncated = truncated[:last_space]

    return truncated.strip(), True


# ─── High-Level Orchestration ──────────────────────────────────────────────


async def download_and_transcribe(
    chat_id: int,
    file_id: str,
    telegram_client: Any,
    openai_client: OpenAIClient | None = None,
) -> str | None:
    """Download audio from Telegram, preprocess, and transcribe via Whisper.

    This is the main entry point for the bot's voice message handler.

    Flow:
        1. Check per-user cooldown (abuse prevention)
        2. Download raw audio from Telegram
        3. Convert OGG/Opus to WAV via pydub
        4. Send WAV to OpenAI Whisper API
        5. Return the plain-text transcript

    Args:
        chat_id: Telegram chat ID (for cooldown tracking).
        file_id: Telegram file_id from the voice message.
        telegram_client: The active TelegramClient instance.
        openai_client: Optional OpenAIClient. Creates a default one if None.

    Returns:
        The transcribed text, or None if anything failed (error already logged).
    """
    # ── Step 0: Cooldown check ──────────────────────────────────────────
    if not _check_cooldown(chat_id):
        # Cooldown active — caller should handle gracefully
        logger.info("Transcription cooldown active for chat %d", chat_id)
        return None

    # ── Step 1: Download audio from Telegram ────────────────────────────
    try:
        audio_bytes = await _download_audio(telegram_client, file_id)
    except RuntimeError as e:
        logger.error("Audio download failed for chat %d: %s", chat_id, e)
        return None

    # ── Step 2: Convert to WAV via pydub ────────────────────────────────
    try:
        wav_bytes = _convert_audio_to_wav(audio_bytes, input_ext="ogg")
    except RuntimeError as e:
        logger.error("Audio conversion failed for chat %d: %s", chat_id, e)
        return None

    # ── Step 3: Transcribe via Whisper ───────────────────────────────────
    client = openai_client or get_openai_client()
    try:
        transcript = await _transcribe_audio(wav_bytes, client)
    except RuntimeError as e:
        logger.error("Transcription failed for chat %d: %s", chat_id, e)
        return None

    # ── Step 4: Update cooldown ──────────────────────────────────────────
    _update_cooldown(chat_id)

    return transcript


def format_transcript_message(transcript: str) -> str:
    """Format the transcript text for display in Telegram.

    Handles truncation for Telegram's 4096-character limit.

    Args:
        transcript: The raw transcript text.

    Returns:
        Formatted message string ready to send.
    """
    display_text, was_truncated = _truncate_transcript(transcript)

    message = f"📝 <b>Transcript:</b>\n\"{display_text}\""

    if was_truncated:
        message += "\n\n<i>⚠️ Transcript was truncated due to length.</i>"

    return message


def format_transcription_error() -> str:
    """Return a user-facing error message for transcription failure.

    This is shown to the user when the transcription step fails,
    so the bot doesn't crash silently.
    """
    return (
        "⚠️ <b>Sorry, I couldn't transcribe your voice message.</b>\n\n"
        "This could be due to:\n"
        "• Audio quality too low\n"
        "• Very short or silent recording\n"
        "• A temporary API issue\n\n"
        "Please try recording again in a quiet environment, "
        "or try again in a few moments."
    )


def check_transcription_cooldown(chat_id: int, retry_after_seconds: int = 30) -> tuple[bool, str | None]:
    """Check if a user is allowed to transcribe.

    Returns a tuple of (allowed, error_message_if_blocked).
    This lets callers show a cooldown-specific message instead of a generic error.
    """
    if not _check_cooldown(chat_id):
        return False, format_cooldown_error(retry_after_seconds)
    return True, None


def format_cooldown_error(retry_after_seconds: int = 30) -> str:
    """Return a user-facing message when transcription cooldown is active."""
    return (
        f"⏳ <b>Please wait.</b>\n\n"
        f"Transcription is rate-limited to prevent abuse. "
        f"You can send another voice message in about {retry_after_seconds} seconds."
    )
