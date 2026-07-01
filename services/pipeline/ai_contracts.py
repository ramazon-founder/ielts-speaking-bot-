"""AI service client contracts.

Defines production-ready interfaces for all AI microservices.
Supports both HTTP-based (microservice) and direct OpenAI API calls.
When OPENAI_API_KEY is set, uses direct calls; otherwise falls back to HTTP.
"""

from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

import httpx

from libs.shared.config import get_settings
from libs.shared.retry import RETRY_AI_SERVICE, retry_async

logger = logging.getLogger(__name__)
settings = get_settings()

# Flag to determine mode: direct OpenAI or HTTP microservices
USE_DIRECT_OPENAI = bool(settings.OPENAI_API_KEY)


# ─── Base Contract ───────────────────────────────────────────────────────────


@dataclass
class ServiceMetadata:
    """Metadata returned by every AI service call."""

    service_name: str
    model_version: str = "0.1.0"
    processing_time_ms: float = 0.0
    confidence: float = 0.0
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return {
            "service": self.service_name,
            "model_version": self.model_version,
            "processing_time_ms": round(self.processing_time_ms, 1),
            "confidence": round(self.confidence, 3),
        }


@dataclass
class ServiceError:
    """Standardized error from an AI service."""

    error_code: str
    message: str
    recoverable: bool = True
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "error_code": self.error_code,
            "message": self.message,
            "recoverable": self.recoverable,
        }


class AIServiceClient(ABC):
    """Base class for AI service clients."""

    def __init__(self, base_url: str = "", timeout: float = 30.0) -> None:
        self._base_url = base_url
        self._timeout = timeout
        self._http_client: httpx.AsyncClient | None = None

    async def _get_http_client(self) -> httpx.AsyncClient:
        if self._http_client is None or self._http_client.is_closed:
            self._http_client = httpx.AsyncClient(
                base_url=self._base_url,
                timeout=httpx.Timeout(self._timeout, connect=5.0),
            )
        return self._http_client

    async def close(self) -> None:
        if self._http_client and not self._http_client.is_closed:
            await self._http_client.aclose()

    @abstractmethod
    def service_name(self) -> str:
        """Unique service identifier."""
        ...

    async def call(
        self, endpoint: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        """Make an HTTP call to the AI service with retry."""
        client = await self._get_http_client()

        async def _do_call() -> dict[str, Any]:
            resp = await client.post(endpoint, json=payload)
            resp.raise_for_status()
            return resp.json()

        return await retry_async(_do_call, config=RETRY_AI_SERVICE)


# ─── ASR Contract ────────────────────────────────────────────────────────────


@dataclass
class ASRRequest:
    job_id: str
    evaluation_id: str
    submission_id: str
    audio_url: str
    language_hint: str = "en"


@dataclass
class WordTimestamp:
    word: str
    start_time_ms: int
    end_time_ms: int
    confidence: float
    is_filler: bool = False


@dataclass
class ASRResult:
    transcript: str
    word_timestamps: list[WordTimestamp]
    overall_confidence: float
    language_detected: str = "en"
    language_confidence: float = 1.0
    metadata: ServiceMetadata = field(default_factory=lambda: ServiceMetadata("asr"))

    @property
    def word_count(self) -> int:
        return len(self.transcript.split()) if self.transcript else 0

    @property
    def filler_count(self) -> int:
        return sum(1 for w in self.word_timestamps if w.is_filler)


class ASRClient(AIServiceClient):
    """ASR (Automatic Speech Recognition) service client."""

    def service_name(self) -> str:
        return "asr"

    async def evaluate(self, request: ASRRequest) -> ASRResult:
        """Transcribe audio to text with word-level timestamps."""
        if USE_DIRECT_OPENAI:
            return await self._evaluate_direct(request)
        return await self._evaluate_http(request)

    async def _evaluate_direct(self, request: ASRRequest) -> ASRResult:
        """Direct OpenAI Whisper API call."""

        from services.ai_asr.main import run_asr

        start = time.perf_counter()
        try:
            # For direct mode, the audio_url is a local file path
            result = await run_asr(request.audio_url, request.language_hint)
            elapsed = (time.perf_counter() - start) * 1000

            word_timestamps = []
            for seg in result.get("segments", []):
                for w in seg.get("words", []):
                    word_timestamps.append(WordTimestamp(
                        word=w.get("word", ""),
                        start_time_ms=int(w.get("start", 0) * 1000),
                        end_time_ms=int(w.get("end", 0) * 1000),
                        confidence=w.get("confidence", 0.9),
                    ))

            return ASRResult(
                transcript=result.get("transcript", ""),
                word_timestamps=word_timestamps,
                overall_confidence=result.get("confidence", 0.0),
                language_detected=result.get("language", request.language_hint),
                metadata=ServiceMetadata(
                    service_name="asr",
                    model_version=result.get("model", "whisper-1"),
                    processing_time_ms=elapsed,
                    confidence=result.get("confidence", 0.0),
                ),
            )
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            logger.error("ASR direct call failed: %s", e)
            return ASRResult(
                transcript="[ASR failed]",
                word_timestamps=[],
                overall_confidence=0.0,
                metadata=ServiceMetadata("asr", processing_time_ms=elapsed),
            )

    async def _evaluate_http(self, request: ASRRequest) -> ASRResult:
        """HTTP microservice call."""
        start = time.perf_counter()
        try:
            data = await self.call("/internal/asr/evaluate", {
                "job_id": request.job_id,
                "evaluation_id": request.evaluation_id,
                "submission_id": request.submission_id,
                "audio_url": request.audio_url,
                "language_hint": request.language_hint,
            })
            elapsed = (time.perf_counter() - start) * 1000
            return ASRResult(
                transcript=data["transcript"],
                word_timestamps=[WordTimestamp(**w) for w in data.get("word_timestamps", [])],
                overall_confidence=data.get("overall_confidence", 0.0),
                language_detected=data.get("language_detected", request.language_hint),
                language_confidence=data.get("language_confidence", 1.0),
                metadata=ServiceMetadata("asr", elapsed, data.get("overall_confidence", 0.0)),
            )
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            logger.error("ASR HTTP call failed: %s", e)
            return ASRResult(
                transcript="[ASR failed]",
                word_timestamps=[],
                overall_confidence=0.0,
                metadata=ServiceMetadata("asr", processing_time_ms=elapsed),
            )


# ─── Dimension Analysis Contracts ────────────────────────────────────────────


@dataclass
class DimensionRequest:
    """Base request for dimension analysis services."""
    job_id: str
    evaluation_id: str
    submission_id: str
    transcript: str
    word_timestamps: list[dict[str, Any]] = field(default_factory=list)
    question_text: str = ""
    ielts_part: int = 1


@dataclass
class DimensionResult:
    """Base result for dimension analysis services."""
    score: float
    confidence: float
    evidence_summary: str = ""
    strongest_aspect: str = ""
    weakest_aspect: str = ""
    suggestions: list[str] = field(default_factory=list)
    metadata: ServiceMetadata = field(default_factory=lambda: ServiceMetadata("unknown"))

    def to_dict(self) -> dict[str, Any]:
        return {
            "score": round(self.score, 2),
            "confidence": round(self.confidence, 3),
            "evidence_summary": self.evidence_summary,
            "strongest_aspect": self.strongest_aspect,
            "weakest_aspect": self.weakest_aspect,
            "suggestions": self.suggestions,
            "metadata": self.metadata.to_dict(),
        }


# ─── Pronunciation ───────────────────────────────────────────────────────────


@dataclass
class PronunciationResult(DimensionResult):
    stress_score: float = 0.0
    intonation_score: float = 0.0
    problem_phonemes: list[str] = field(default_factory=list)
    articulation_rate_wpm: float = 0.0

    def __post_init__(self) -> None:
        self.metadata.service_name = "pronunciation"


class PronunciationClient(AIServiceClient):
    def service_name(self) -> str:
        return "pronunciation"

    async def evaluate(self, request: DimensionRequest) -> PronunciationResult:
        if USE_DIRECT_OPENAI:
            return await self._evaluate_direct(request)
        return await self._evaluate_http(request)

    async def _evaluate_direct(self, request: DimensionRequest) -> PronunciationResult:
        from services.ai_pronunciation.main import run_pronunciation_analysis

        start = time.perf_counter()
        try:
            result = await run_pronunciation_analysis(
                request.transcript, audio_duration=30.0,
                word_timestamps=request.word_timestamps,
            )
            elapsed = (time.perf_counter() - start) * 1000
            return PronunciationResult(
                score=result.get("score", 0.0),
                confidence=result.get("confidence", 0.8),
                stress_score=result.get("stress_accuracy", 0.0),
                intonation_score=result.get("intonation_score", 0.0),
                problem_phonemes=[p.get("phoneme", "") for p in result.get("problem_phonemes", [])],
                evidence_summary=result.get("feedback", ""),
                suggestions=result.get("suggestions", []),
                metadata=ServiceMetadata("pronunciation", elapsed, result.get("confidence", 0.8)),
            )
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            logger.error("Pronunciation direct call failed: %s", e)
            return PronunciationResult(score=0.0, confidence=0.0, metadata=ServiceMetadata("pronunciation", elapsed))

    async def _evaluate_http(self, request: DimensionRequest) -> PronunciationResult:
        start = time.perf_counter()
        try:
            data = await self.call("/internal/pronunciation/evaluate", {
                "job_id": request.job_id,
                "evaluation_id": request.evaluation_id,
                "submission_id": request.submission_id,
                "transcript": request.transcript,
                "question_text": request.question_text,
            })
            elapsed = (time.perf_counter() - start) * 1000
            return PronunciationResult(
                score=data.get("pronunciation_score", 0.0),
                confidence=data.get("confidence", 0.85),
                stress_score=data.get("stress_score", 0.0),
                intonation_score=data.get("intonation_score", 0.0),
                problem_phonemes=data.get("problem_phonemes", []),
                evidence_summary=data.get("evidence_summary", ""),
                metadata=ServiceMetadata("pronunciation", elapsed, data.get("confidence", 0.85)),
            )
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            logger.error("Pronunciation HTTP call failed: %s", e)
            return PronunciationResult(score=0.0, confidence=0.0, metadata=ServiceMetadata("pronunciation", elapsed))


# ─── Fluency ─────────────────────────────────────────────────────────────────


@dataclass
class FluencyResult(DimensionResult):
    wpm: float = 0.0
    articulation_rate: float = 0.0
    pause_count: int = 0
    pause_duration: float = 0.0
    filler_count: int = 0
    false_starts: int = 0
    speech_rate_variance: float = 0.0

    def __post_init__(self) -> None:
        self.metadata.service_name = "fluency"


class FluencyClient(AIServiceClient):
    def service_name(self) -> str:
        return "fluency"

    async def evaluate(self, request: DimensionRequest) -> FluencyResult:
        if USE_DIRECT_OPENAI:
            return await self._evaluate_direct(request)
        return await self._evaluate_http(request)

    async def _evaluate_direct(self, request: DimensionRequest) -> FluencyResult:
        from services.ai_fluency.main import run_fluency_analysis

        start = time.perf_counter()
        try:
            result = await run_fluency_analysis(
                request.transcript, audio_duration=30.0,
                word_timestamps=request.word_timestamps,
            )
            elapsed = (time.perf_counter() - start) * 1000
            pause_data = result.get("pause_analysis", {})
            return FluencyResult(
                score=result.get("score", 0.0),
                confidence=result.get("confidence", 0.8),
                wpm=result.get("speech_rate", 0.0),
                pause_count=pause_data.get("total_pauses", 0),
                pause_duration=pause_data.get("avg_pause_duration", 0.0) * pause_data.get("total_pauses", 0),
                filler_count=result.get("filler_count", 0),
                evidence_summary=result.get("feedback", ""),
                suggestions=result.get("suggestions", []),
                metadata=ServiceMetadata("fluency", elapsed, result.get("confidence", 0.8)),
            )
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            logger.error("Fluency direct call failed: %s", e)
            return FluencyResult(score=0.0, confidence=0.0, metadata=ServiceMetadata("fluency", elapsed))

    async def _evaluate_http(self, request: DimensionRequest) -> FluencyResult:
        start = time.perf_counter()
        try:
            data = await self.call("/internal/fluency/evaluate", {
                "job_id": request.job_id,
                "evaluation_id": request.evaluation_id,
                "submission_id": request.submission_id,
                "transcript": request.transcript,
                "word_timestamps": request.word_timestamps,
            })
            elapsed = (time.perf_counter() - start) * 1000
            return FluencyResult(
                score=data.get("fluency_score", 0.0),
                confidence=data.get("confidence", 0.80),
                wpm=data.get("wpm", 0.0),
                pause_count=data.get("pause_count", 0),
                filler_count=data.get("filler_count", 0),
                evidence_summary=data.get("evidence_summary", ""),
                metadata=ServiceMetadata("fluency", elapsed, data.get("confidence", 0.80)),
            )
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            logger.error("Fluency HTTP call failed: %s", e)
            return FluencyResult(score=0.0, confidence=0.0, metadata=ServiceMetadata("fluency", elapsed))


# ─── Grammar ─────────────────────────────────────────────────────────────────


@dataclass
class GrammarResult(DimensionResult):
    error_types: list[str] = field(default_factory=list)
    error_count: int = 0
    complex_sentence_ratio: float = 0.0
    tense_accuracy: float = 0.0

    def __post_init__(self) -> None:
        self.metadata.service_name = "grammar"


class GrammarClient(AIServiceClient):
    def service_name(self) -> str:
        return "grammar"

    async def evaluate(self, request: DimensionRequest) -> GrammarResult:
        if USE_DIRECT_OPENAI:
            return await self._evaluate_direct(request)
        return await self._evaluate_http(request)

    async def _evaluate_direct(self, request: DimensionRequest) -> GrammarResult:
        from services.ai_grammar.main import run_grammar_analysis

        start = time.perf_counter()
        try:
            result = await run_grammar_analysis(request.transcript, audio_duration=30.0)
            elapsed = (time.perf_counter() - start) * 1000
            return GrammarResult(
                score=result.get("score", 0.0),
                confidence=result.get("confidence", 0.8),
                error_count=result.get("error_count", 0),
                complex_sentence_ratio=result.get("complex_sentences", 0) / max(1, result.get("complex_sentences", 0) + result.get("simple_sentences", 1)),
                tense_accuracy=result.get("tense_accuracy", 0.8),
                evidence_summary=result.get("feedback", ""),
                suggestions=result.get("suggestions", []),
                metadata=ServiceMetadata("grammar", elapsed, result.get("confidence", 0.8)),
            )
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            logger.error("Grammar direct call failed: %s", e)
            return GrammarResult(score=0.0, confidence=0.0, metadata=ServiceMetadata("grammar", elapsed))

    async def _evaluate_http(self, request: DimensionRequest) -> GrammarResult:
        start = time.perf_counter()
        try:
            data = await self.call("/internal/grammar/evaluate", {
                "job_id": request.job_id,
                "evaluation_id": request.evaluation_id,
                "submission_id": request.submission_id,
                "transcript": request.transcript,
                "question_text": request.question_text,
            })
            elapsed = (time.perf_counter() - start) * 1000
            return GrammarResult(
                score=data.get("grammar_score", 0.0),
                confidence=data.get("confidence", 0.82),
                error_types=data.get("error_types", []),
                error_count=data.get("error_count", 0),
                complex_sentence_ratio=data.get("complex_sentence_ratio", 0.0),
                evidence_summary=data.get("evidence_summary", ""),
                metadata=ServiceMetadata("grammar", elapsed, data.get("confidence", 0.82)),
            )
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            logger.error("Grammar HTTP call failed: %s", e)
            return GrammarResult(score=0.0, confidence=0.0, metadata=ServiceMetadata("grammar", elapsed))


# ─── Vocabulary ──────────────────────────────────────────────────────────────


@dataclass
class VocabularyResult(DimensionResult):
    ttr: float = 0.0
    hapax_ratio: float = 0.0
    advanced_word_pct: float = 0.0
    repeated_words: list[str] = field(default_factory=list)
    unique_word_count: int = 0

    def __post_init__(self) -> None:
        self.metadata.service_name = "vocabulary"


class VocabularyClient(AIServiceClient):
    def service_name(self) -> str:
        return "vocabulary"

    async def evaluate(self, request: DimensionRequest) -> VocabularyResult:
        if USE_DIRECT_OPENAI:
            return await self._evaluate_direct(request)
        return await self._evaluate_http(request)

    async def _evaluate_direct(self, request: DimensionRequest) -> VocabularyResult:
        from services.ai_vocabulary.main import run_vocabulary_analysis

        start = time.perf_counter()
        try:
            result = await run_vocabulary_analysis(request.transcript, audio_duration=30.0)
            elapsed = (time.perf_counter() - start) * 1000
            return VocabularyResult(
                score=result.get("score", 0.0),
                confidence=result.get("confidence", 0.8),
                ttr=result.get("lexical_diversity", 0.0),
                advanced_word_pct=result.get("advanced_word_pct", 0.0),
                repeated_words=result.get("repeated_words", []),
                unique_word_count=result.get("unique_words", 0),
                evidence_summary=result.get("feedback", ""),
                suggestions=result.get("suggestions", []),
                metadata=ServiceMetadata("vocabulary", elapsed, result.get("confidence", 0.8)),
            )
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            logger.error("Vocabulary direct call failed: %s", e)
            return VocabularyResult(score=0.0, confidence=0.0, metadata=ServiceMetadata("vocabulary", elapsed))

    async def _evaluate_http(self, request: DimensionRequest) -> VocabularyResult:
        start = time.perf_counter()
        try:
            data = await self.call("/internal/vocabulary/evaluate", {
                "job_id": request.job_id,
                "evaluation_id": request.evaluation_id,
                "submission_id": request.submission_id,
                "transcript": request.transcript,
            })
            elapsed = (time.perf_counter() - start) * 1000
            return VocabularyResult(
                score=data.get("vocabulary_score", 0.0),
                confidence=data.get("confidence", 0.78),
                ttr=data.get("ttr", 0.0),
                advanced_word_pct=data.get("advanced_word_pct", 0.0),
                repeated_words=data.get("repeated_words", []),
                evidence_summary=data.get("evidence_summary", ""),
                metadata=ServiceMetadata("vocabulary", elapsed, data.get("confidence", 0.78)),
            )
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            logger.error("Vocabulary HTTP call failed: %s", e)
            return VocabularyResult(score=0.0, confidence=0.0, metadata=ServiceMetadata("vocabulary", elapsed))


# ─── Coherence ───────────────────────────────────────────────────────────────


@dataclass
class CoherenceResult(DimensionResult):
    relevance_score: float = 0.0
    cohesion_devices_used: list[str] = field(default_factory=list)
    topic_development: str = ""
    logical_flow: str = ""

    def __post_init__(self) -> None:
        self.metadata.service_name = "coherence"


class CoherenceClient(AIServiceClient):
    def service_name(self) -> str:
        return "coherence"

    async def evaluate(self, request: DimensionRequest) -> CoherenceResult:
        if USE_DIRECT_OPENAI:
            return await self._evaluate_direct(request)
        return await self._evaluate_http(request)

    async def _evaluate_direct(self, request: DimensionRequest) -> CoherenceResult:
        from services.ai_coherence.main import run_coherence_analysis

        start = time.perf_counter()
        try:
            result = await run_coherence_analysis(
                request.transcript,
                question=request.question_text or "General response",
                part_number=request.ielts_part,
                audio_duration=30.0,
            )
            elapsed = (time.perf_counter() - start) * 1000
            return CoherenceResult(
                score=result.get("score", 0.0),
                confidence=result.get("confidence", 0.8),
                relevance_score=result.get("relevance_score", 0.0),
                cohesion_devices_used=result.get("cohesion_devices", []),
                topic_development="; ".join(result.get("topic_coverage", [])),
                evidence_summary=result.get("feedback", ""),
                suggestions=result.get("suggestions", []),
                metadata=ServiceMetadata("coherence", elapsed, result.get("confidence", 0.8)),
            )
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            logger.error("Coherence direct call failed: %s", e)
            return CoherenceResult(score=0.0, confidence=0.0, metadata=ServiceMetadata("coherence", elapsed))

    async def _evaluate_http(self, request: DimensionRequest) -> CoherenceResult:
        start = time.perf_counter()
        try:
            data = await self.call("/internal/coherence/evaluate", {
                "job_id": request.job_id,
                "evaluation_id": request.evaluation_id,
                "submission_id": request.submission_id,
                "transcript": request.transcript,
                "question_text": request.question_text,
                "ielts_part": request.ielts_part,
            })
            elapsed = (time.perf_counter() - start) * 1000
            return CoherenceResult(
                score=data.get("coherence_score", 0.0),
                confidence=data.get("confidence", 0.75),
                relevance_score=data.get("relevance_score", 0.0),
                cohesion_devices_used=data.get("cohesion_devices_used", []),
                evidence_summary=data.get("evidence_summary", ""),
                metadata=ServiceMetadata("coherence", elapsed, data.get("confidence", 0.75)),
            )
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            logger.error("Coherence HTTP call failed: %s", e)
            return CoherenceResult(score=0.0, confidence=0.0, metadata=ServiceMetadata("coherence", elapsed))


# ─── Confidence ──────────────────────────────────────────────────────────────


@dataclass
class ConfidenceResult(DimensionResult):
    vocal_dynamism: float = 0.0
    assertiveness: float = 0.0
    hedge_ratio: float = 0.0
    hesitation_count: int = 0
    breakdown: dict[str, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.metadata.service_name = "confidence"


class ConfidenceClient(AIServiceClient):
    def service_name(self) -> str:
        return "confidence"

    async def evaluate(self, request: DimensionRequest) -> ConfidenceResult:
        if USE_DIRECT_OPENAI:
            return await self._evaluate_direct(request)
        return await self._evaluate_http(request)

    async def _evaluate_direct(self, request: DimensionRequest) -> ConfidenceResult:
        from services.ai_confidence.main import run_confidence_analysis

        start = time.perf_counter()
        try:
            result = await run_confidence_analysis(
                request.transcript, audio_duration=30.0,
                word_timestamps=request.word_timestamps,
            )
            elapsed = (time.perf_counter() - start) * 1000
            vd = result.get("vocal_dynamism", {})
            return ConfidenceResult(
                score=result.get("score", 0.0),
                confidence=result.get("confidence", 0.8),
                assertiveness=result.get("assertiveness_score", 0.0),
                hedge_ratio=result.get("hedge_ratio", 0.0),
                hesitation_count=result.get("hesitation_count", 0),
                breakdown={
                    "pitch_variation": vd.get("pitch_variation", 5.0),
                    "volume_consistency": vd.get("volume_consistency", 5.0),
                    "pace_variation": vd.get("pace_variation", 5.0),
                },
                evidence_summary=result.get("feedback", ""),
                suggestions=result.get("suggestions", []),
                metadata=ServiceMetadata("confidence", elapsed, result.get("confidence", 0.8)),
            )
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            logger.error("Confidence direct call failed: %s", e)
            return ConfidenceResult(score=0.0, confidence=0.0, metadata=ServiceMetadata("confidence", elapsed))

    async def _evaluate_http(self, request: DimensionRequest) -> ConfidenceResult:
        start = time.perf_counter()
        try:
            data = await self.call("/internal/confidence/evaluate", {
                "job_id": request.job_id,
                "evaluation_id": request.evaluation_id,
                "submission_id": request.submission_id,
                "transcript": request.transcript,
                "word_timestamps": request.word_timestamps,
            })
            elapsed = (time.perf_counter() - start) * 1000
            return ConfidenceResult(
                score=data.get("confidence_score", 0.0),
                confidence=data.get("confidence", 0.77),
                vocal_dynamism=data.get("vocal_dynamism", 0.0),
                assertiveness=data.get("assertiveness", 0.0),
                breakdown=data.get("breakdown", {}),
                evidence_summary=data.get("evidence_summary", ""),
                metadata=ServiceMetadata("confidence", elapsed, data.get("confidence", 0.77)),
            )
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            logger.error("Confidence HTTP call failed: %s", e)
            return ConfidenceResult(score=0.0, confidence=0.0, metadata=ServiceMetadata("confidence", elapsed))


# ─── Feedback ────────────────────────────────────────────────────────────────


@dataclass
class FeedbackRequest:
    job_id: str
    evaluation_id: str
    band_score: float
    dimension_scores: dict[str, dict[str, Any]]
    transcript: str = ""
    question_text: str = ""
    ielts_part: int = 1
    user_id: str = ""


@dataclass
class FeedbackMessage:
    message_type: str  # summary, dimension_feedback, tip, warning
    content: str
    dimension: str | None = None
    priority: int = 0


@dataclass
class ExerciseRec:
    focus_area: str
    title: str
    instructions: str
    difficulty: str = "intermediate"
    estimated_minutes: int = 5


@dataclass
class FeedbackResult:
    messages: list[FeedbackMessage]
    exercises: list[ExerciseRec]
    follow_up_actions: list[str]
    metadata: ServiceMetadata = field(default_factory=lambda: ServiceMetadata("feedback"))


class FeedbackClient(AIServiceClient):
    def service_name(self) -> str:
        return "feedback"

    async def generate(self, request: FeedbackRequest) -> FeedbackResult:
        if USE_DIRECT_OPENAI:
            return await self._generate_direct(request)
        return await self._generate_http(request)

    async def _generate_direct(self, request: FeedbackRequest) -> FeedbackResult:
        from services.ai_feedback.main import run_feedback_generation

        start = time.perf_counter()
        try:
            # Flatten dimension scores
            dim_scores = {
                k: v.get("score", 6.0) for k, v in request.dimension_scores.items()
            }

            result = await run_feedback_generation(
                transcript=request.transcript,
                dimension_scores=dim_scores,
                overall_band=request.band_score,
                cefr_level="",  # Will be calculated
                question=request.question_text or "General response",
                part_number=request.ielts_part,
            )
            elapsed = (time.perf_counter() - start) * 1000

            messages = [
                FeedbackMessage(
                    message_type="summary",
                    content=result.get("overall_feedback", ""),
                )
            ]

            # Add dimension feedback
            for dim_name, dim_data in result.get("dimension_feedback", {}).items():
                if isinstance(dim_data, dict):
                    messages.append(FeedbackMessage(
                        message_type="dimension_feedback",
                        content=dim_data.get("feedback", ""),
                        dimension=dim_name,
                    ))

            exercises = [
                ExerciseRec(
                    focus_area=ex.get("dimension", ""),
                    title=ex.get("title", ""),
                    instructions=ex.get("description", ""),
                    difficulty=ex.get("difficulty", "medium"),
                )
                for ex in result.get("exercises", [])
            ]

            return FeedbackResult(
                messages=messages,
                exercises=exercises,
                follow_up_actions=result.get("improvement_roadmap", []),
                metadata=ServiceMetadata("feedback", elapsed, 0.9),
            )
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            logger.error("Feedback direct call failed: %s", e)
            return FeedbackResult(
                messages=[], exercises=[], follow_up_actions=[],
                metadata=ServiceMetadata("feedback", elapsed, 0.0),
            )

    async def _generate_http(self, request: FeedbackRequest) -> FeedbackResult:
        start = time.perf_counter()
        try:
            data = await self.call("/internal/feedback/generate", {
                "job_id": request.job_id,
                "evaluation_id": request.evaluation_id,
                "band_score": request.band_score,
                "dimension_scores": request.dimension_scores,
            })
            elapsed = (time.perf_counter() - start) * 1000
            messages = [FeedbackMessage(**m) for m in data.get("messages", [])]
            exercises = [ExerciseRec(**e) for e in data.get("exercises", [])]
            return FeedbackResult(
                messages=messages,
                exercises=exercises,
                follow_up_actions=data.get("follow_up_actions", []),
                metadata=ServiceMetadata("feedback", elapsed, 0.9),
            )
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            logger.error("Feedback HTTP call failed: %s", e)
            return FeedbackResult(
                messages=[], exercises=[], follow_up_actions=[],
                metadata=ServiceMetadata("feedback", elapsed, 0.0),
            )


# ─── Client Factory ──────────────────────────────────────────────────────────


def get_ai_clients() -> dict[str, AIServiceClient]:
    """Create all AI service clients.

    When OPENAI_API_KEY is set, clients use direct OpenAI API calls.
    Otherwise, they fall back to HTTP microservice calls.
    """
    return {
        "asr": ASRClient(),
        "pronunciation": PronunciationClient(),
        "fluency": FluencyClient(),
        "grammar": GrammarClient(),
        "vocabulary": VocabularyClient(),
        "coherence": CoherenceClient(),
        "confidence": ConfidenceClient(),
        "feedback": FeedbackClient(),
    }
