"""Unit tests for handle_voice in apps/bot_service/main.py.

Focuses on the transcription-failure-during-evaluation flow:
- Transcription is best-effort; evaluation always runs regardless.
- No early returns on transcription failure or missing file_id.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from apps.bot_service.main import handle_voice, state


# ─── Mock Telegram Client ──────────────────────────────────────────────────


class MockTelegramClient:
    """Duck-typed mock for the Telegram client used in handle_voice.

    Tracks all sent messages so tests can assert on what was delivered.
    """

    def __init__(self) -> None:
        self.sent_messages: list[dict] = []
        self.typing_calls: int = 0

    async def send_typing(self, chat_id: int) -> None:
        self.typing_calls += 1

    async def send_message(
        self, chat_id: int, text: str, **kwargs: object
    ) -> dict:
        self.sent_messages.append(
            {"chat_id": chat_id, "text": text, "kwargs": kwargs}
        )
        return {"ok": True}

    async def answer_callback_query(
        self, query_id: str, **kwargs: object
    ) -> dict:
        return {"ok": True}


# ─── Fixtures ───────────────────────────────────────────────────────────────

FIXED_EVALUATION: dict = {
    "band_score": 6.5,
    "cefr_level": "B2",
    "feedback": (
        "📊 Your estimated band score: 6.5/9.0 (B2)\n\n"
        "✅ Strengths:\n• Good vocabulary range\n\n"
        "📈 Areas to improve:\n• Work on complex sentence structures\n\n"
        "💡 Tip: Practice speaking for 2 minutes on one topic daily."
    ),
    "dimensions": {
        "pronunciation": 6.5,
        "fluency": 7.0,
        "grammar": 6.0,
        "vocabulary": 6.5,
        "coherence": 6.0,
    },
}


def make_question(**overrides: object) -> MagicMock:
    """Create a mock question object with sensible defaults."""
    q = MagicMock()
    q.text = overrides.get("text", "What is your favorite hobby?")
    q.part = overrides.get("part", 1)
    q.topic = overrides.get("topic", "hobbies")
    q.question_id = overrides.get("question_id", "q_001")
    q.difficulty = overrides.get("difficulty", "medium")
    q.cue_card_points = overrides.get("cue_card_points", None)
    return q


def make_mock_bank(has_follow_ups: bool = True) -> MagicMock:
    """Create a mock question bank with predictable follow-up behavior."""
    bank = MagicMock()
    bank.has_follow_ups.return_value = has_follow_ups
    return bank


@pytest.fixture(autouse=True)
def reset_state() -> None:
    """Reset the module-level AppState between each test."""
    state.telegram_client = None
    state.active_sessions.clear()
    state.timer_tasks.clear()
    state.onboarding.clear()
    state.streaks.clear()


@pytest.fixture
def client() -> MockTelegramClient:
    """Provide a fresh mock Telegram client for each test."""
    return MockTelegramClient()


# ─── Tests ──────────────────────────────────────────────────────────────────


class TestHandleVoice:
    """Tests for handle_voice, focusing on the evaluation-always-runs invariant."""

    # ── Transcription succeeds ──────────────────────────────────────────

    @pytest.mark.asyncio
    async def test_transcription_success_evaluation_runs(
        self,
        client: MockTelegramClient,
    ) -> None:
        """When transcription returns a transcript, it is sent and evaluation runs."""
        with (
            patch(
                "apps.bot_service.main.download_and_transcribe",
                return_value="I enjoy reading books.",
            ),
            patch(
                "apps.bot_service.main.mock_ai_evaluation",
                return_value=FIXED_EVALUATION,
            ),
        ):
            voice_message = {
                "chat": {"id": 12345},
                "voice": {"duration": 15, "file_id": "abc123"},
            }
            await handle_voice(voice_message, 12345, client)

        texts = [m["text"] for m in client.sent_messages]

        # Transcript title + content
        assert any(
            "📝 <b>Transcript:</b>" in t for t in texts
        ), "Transcript title should be present"
        assert any(
            "I enjoy reading books." in t for t in texts
        ), "Transcript content should be present"

        # Status message
        assert any(
            "⏳ Transcribing your answer..." in t for t in texts
        ), "Transcription status message should be present"

        # Evaluation
        assert any("6.5" in t for t in texts), "Band score should be in response"
        assert any("B2" in t for t in texts), "CEFR level should be in response"

    # ── Transcription fails ─────────────────────────────────────────────

    @pytest.mark.asyncio
    async def test_transcription_failure_evaluation_still_runs(
        self,
        client: MockTelegramClient,
    ) -> None:
        """When transcription returns None, evaluation still runs with no transcript."""
        with (
            patch(
                "apps.bot_service.main.download_and_transcribe",
                return_value=None,
            ),
            patch(
                "apps.bot_service.main.mock_ai_evaluation",
                return_value=FIXED_EVALUATION,
            ),
        ):
            voice_message = {
                "chat": {"id": 12345},
                "voice": {"duration": 15, "file_id": "abc123"},
            }
            await handle_voice(voice_message, 12345, client)

        texts = [m["text"] for m in client.sent_messages]

        # No transcript should be sent on failure
        assert not any(
            "📝 <b>Transcript:</b>" in t for t in texts
        ), "Transcript should NOT be sent on failure"

        # No transcribing status message
        assert not any(
            "⏳ Transcribing your answer..." in t for t in texts
        ), "Transcription status should NOT be shown on failure"

        # Evaluation MUST still run
        assert any("6.5" in t for t in texts), (
            "Band score should be in response despite transcription failure"
        )
        assert any("B2" in t for t in texts), (
            "CEFR level should be in response despite transcription failure"
        )

    # ── No file_id ──────────────────────────────────────────────────────

    @pytest.mark.asyncio
    async def test_no_file_id_skips_transcription_runs_evaluation(
        self,
        client: MockTelegramClient,
    ) -> None:
        """When voice message has no file_id, transcription is skipped and evaluation runs."""
        with (
            patch(
                "apps.bot_service.main.download_and_transcribe",
            ) as mock_transcribe,
            patch(
                "apps.bot_service.main.mock_ai_evaluation",
                return_value=FIXED_EVALUATION,
            ),
        ):
            # Telegram voice messages always have a file_id, but we guard defensively
            voice_message = {
                "chat": {"id": 12345},
                "voice": {"duration": 15},  # No file_id
            }
            await handle_voice(voice_message, 12345, client)

        # download_and_transcribe should NOT have been called
        mock_transcribe.assert_not_called()

        texts = [m["text"] for m in client.sent_messages]

        # Evaluation must still run
        assert any("6.5" in t for t in texts), (
            "Band score should be in response despite missing file_id"
        )
        assert any("B2" in t for t in texts), (
            "CEFR level should be in response despite missing file_id"
        )

    # ── Short audio ─────────────────────────────────────────────────────

    @pytest.mark.asyncio
    async def test_short_audio_early_return(
        self,
        client: MockTelegramClient,
    ) -> None:
        """Audio shorter than 2 seconds should be rejected — no transcription, no evaluation."""
        with (
            patch(
                "apps.bot_service.main.download_and_transcribe",
            ) as mock_transcribe,
            patch(
                "apps.bot_service.main.mock_ai_evaluation",
            ) as mock_eval,
        ):
            voice_message = {
                "chat": {"id": 12345},
                "voice": {"duration": 1, "file_id": "abc123"},
            }
            await handle_voice(voice_message, 12345, client)

        mock_transcribe.assert_not_called()
        mock_eval.assert_not_called()

        texts = [m["text"] for m in client.sent_messages]
        assert any("too short" in t.lower() for t in texts), (
            "Short audio warning should be sent"
        )

    # ── Active question in session ──────────────────────────────────────

    @pytest.mark.asyncio
    async def test_with_active_question_context_in_response(
        self,
        client: MockTelegramClient,
    ) -> None:
        """When a question exists in session, the evaluation response references it."""
        question = make_question(
            text="Describe your hometown.",
            part=2,
            topic="hometown",
            question_id="q_hometown_001",
        )
        state.active_sessions[12345] = {
            "question": question,
            "part": 2,
            "topic": "hometown",
        }

        with (
            patch(
                "apps.bot_service.main.download_and_transcribe",
                return_value=None,  # Transcription fails — evaluation must still run
            ),
            patch(
                "apps.bot_service.main.mock_ai_evaluation",
                return_value=FIXED_EVALUATION,
            ),
            patch(
                "apps.bot_service.main.get_question_bank",
                return_value=make_mock_bank(has_follow_ups=False),
            ),
        ):
            voice_message = {
                "chat": {"id": 12345},
                "voice": {"duration": 30, "file_id": "voice_hometown"},
            }
            await handle_voice(voice_message, 12345, client)

        texts = [m["text"] for m in client.sent_messages]

        # Should reference the question from the session
        assert any(
            "Describe your hometown" in t for t in texts
        ), "Question text should be referenced"
        assert any(
            "hometown" in t for t in texts
        ), "Topic should be referenced in response"

        # Evaluation must still run
        assert any("6.5" in t for t in texts), (
            "Band score should be in response despite transcription failure"
        )
