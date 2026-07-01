"""
AI ASR (Automatic Speech Recognition) Service.

Uses OpenAI Whisper API for speech-to-text with word-level timestamps,
confidence estimation, and sentence segmentation.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime

from services.pipeline.ai_client import get_openai_client

logger = logging.getLogger(__name__)


@dataclass
class ASRConfig:
    """Configuration for ASR service."""
    model: str = "whisper-1"
    language: str = "en"
    response_format: str = "verbose_json"
    temperature: float = 0.0
    prompt: str | None = None
    max_retries: int = 3


@dataclass
class WordTimestamp:
    """Word with timing information."""
    word: str
    start: float
    end: float
    confidence: float = 0.95


@dataclass
class TranscriptSegment:
    """A segment of transcript with metadata."""
    text: str
    start: float
    end: float
    words: list[WordTimestamp] = field(default_factory=list)


@dataclass
class ASRResult:
    """Complete ASR result."""
    transcript: str
    segments: list[TranscriptSegment]
    language: str
    duration: float
    confidence: float
    word_count: int
    processing_time: float
    model: str


class ASRService:
    """Real ASR service using OpenAI Whisper API."""

    def __init__(self, config: ASRConfig | None = None):
        self.config = config or ASRConfig()
        self._ai = get_openai_client()

    async def transcribe(
        self,
        audio_path: str,
        language: str | None = None,
        prompt: str | None = None,
    ) -> ASRResult:
        """
        Transcribe audio file to text with word-level timestamps.

        Args:
            audio_path: Path to audio file
            language: Optional language override
            prompt: Optional prompt for context

        Returns:
            ASRResult with transcript and metadata
        """
        start_time = datetime.now()

        try:
            with open(audio_path, "rb") as audio_file:
                audio_bytes = audio_file.read()

            result_data, metadata = await self._ai.transcribe_audio(
                audio_bytes=audio_bytes,
                filename=audio_path.split("/")[-1],
                language=language or self.config.language,
            )

            transcript = result_data.get("text", "")
            duration = result_data.get("duration", 0.0)

            # Parse segments from Whisper verbose_json response
            segments = self._parse_segments_from_data(result_data)

            # Calculate confidence
            confidence = self._calculate_confidence(segments)
            processing_time = (datetime.now() - start_time).total_seconds()

            return ASRResult(
                transcript=transcript,
                segments=segments,
                language=result_data.get("language", self.config.language),
                duration=duration,
                confidence=confidence,
                word_count=len(transcript.split()),
                processing_time=processing_time,
                model=self.config.model,
            )

        except Exception as e:
            logger.error(f"ASR transcription failed: {e}")
            raise

    def _parse_segments_from_data(self, data: dict) -> list[TranscriptSegment]:
        """Parse Whisper verbose_json response dict into structured segments."""
        segments = []
        for seg in data.get("segments", []):
            words = []
            for w in seg.get("words", []):
                words.append(WordTimestamp(
                    word=w.get("word", ""),
                    start=w.get("start", 0.0),
                    end=w.get("end", 0.0),
                    confidence=w.get("probability", 0.95),
                ))
            segments.append(TranscriptSegment(
                text=seg.get("text", ""),
                start=seg.get("start", 0.0),
                end=seg.get("end", 0.0),
                words=words,
            ))

        if not segments:
            segments.append(TranscriptSegment(
                text=data.get("text", ""),
                start=0.0,
                end=data.get("duration", 0.0),
            ))

        return segments

    def _calculate_confidence(self, segments: list[TranscriptSegment]) -> float:
        """Calculate overall confidence from segments."""
        if not segments:
            return 0.0

        confidences = []
        for seg in segments:
            if seg.words:
                for w in seg.words:
                    confidences.append(w.confidence)
            else:
                confidences.append(0.9)  # Default for segments without word timestamps

        return sum(confidences) / len(confidences) if confidences else 0.0


# Service instance
_service: ASRService | None = None


def get_service() -> ASRService:
    """Get or create ASR service instance."""
    global _service
    if _service is None:
        _service = ASRService()
    return _service


async def run_asr(
    audio_path: str,
    language: str | None = None,
) -> dict:
    """
    Run ASR on audio file and return structured result.

    This is the main entry point for the pipeline.
    """
    service = get_service()
    result = await service.transcribe(audio_path, language)

    return {
        "transcript": result.transcript,
        "segments": [
            {
                "text": seg.text,
                "start": seg.start,
                "end": seg.end,
                "words": [
                    {"word": w.word, "start": w.start, "end": w.end, "confidence": w.confidence}
                    for w in seg.words
                ],
            }
            for seg in result.segments
        ],
        "language": result.language,
        "duration": result.duration,
        "confidence": result.confidence,
        "word_count": result.word_count,
        "processing_time": result.processing_time,
        "model": result.model,
    }
