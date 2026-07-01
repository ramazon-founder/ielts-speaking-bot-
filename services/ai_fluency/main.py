"""
AI Fluency Analysis Service.

Uses OpenAI GPT-4 to analyze speech fluency based on transcript,
providing metrics on speech rate, pause patterns, filler words, and flow.
"""

import json
import logging
from dataclasses import dataclass
from datetime import datetime

from services.pipeline.ai_client import get_openai_client

logger = logging.getLogger(__name__)


@dataclass
class FluencyConfig:
    """Configuration for fluency analysis."""
    model: str = "gpt-4o"
    temperature: float = 0.3
    max_retries: int = 3


@dataclass
class PauseAnalysis:
    """Analysis of pause patterns."""
    total_pauses: int
    avg_pause_duration: float
    long_pauses: int
    pause_ratio: float  # percentage of time spent pausing


@dataclass
class FluencyResult:
    """Complete fluency analysis result."""
    score: float  # 0.0-9.0 IELTS band
    confidence: float
    speech_rate: float  # words per minute
    words_per_second: float
    pause_analysis: PauseAnalysis
    filler_words: list[str]
    filler_count: int
    hesitation_patterns: list[str]
    flow_score: float  # 0.0-9.0
    naturalness_score: float  # 0.0-9.0
    feedback: str
    suggestions: list[str]
    reasoning: str
    processing_time: float
    model: str


class FluencyService:
    """Real fluency analysis using GPT-4."""

    def __init__(self, config: FluencyConfig | None = None):
        self.config = config or FluencyConfig()
        self._ai = get_openai_client()

    async def analyze(
        self,
        transcript: str,
        audio_duration: float,
        word_timestamps: list[dict] | None = None,
    ) -> FluencyResult:
        """
        Analyze fluency from transcript and timing data.

        Args:
            transcript: The transcribed text
            audio_duration: Duration of audio in seconds
            word_timestamps: Optional word-level timestamps from ASR

        Returns:
            FluencyResult with scores and analysis
        """
        start_time = datetime.now()

        try:
            # Build prompt
            prompt = self._build_prompt(transcript, audio_duration, word_timestamps)

            response_data, metadata = await self._ai.chat_completion(
                messages=[
                    {"role": "system", "content": FLUENCY_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=self.config.temperature,
                response_format={"type": "json_object"},
                service_name="fluency",
            )

            parsed = json.loads(response_data["content"])

            processing_time = (datetime.now() - start_time).total_seconds()

            # Build pause analysis
            pause_data = parsed.get("pause_analysis", {})
            pause_analysis = PauseAnalysis(
                total_pauses=pause_data.get("total_pauses", 0),
                avg_pause_duration=pause_data.get("avg_pause_duration", 0.0),
                long_pauses=pause_data.get("long_pauses", 0),
                pause_ratio=pause_data.get("pause_ratio", 0.0),
            )

            return FluencyResult(
                score=parsed.get("score", 6.0),
                confidence=parsed.get("confidence", 0.8),
                speech_rate=parsed.get("speech_rate", 0.0),
                words_per_second=parsed.get("words_per_second", 0.0),
                pause_analysis=pause_analysis,
                filler_words=parsed.get("filler_words", []),
                filler_count=parsed.get("filler_count", 0),
                hesitation_patterns=parsed.get("hesitation_patterns", []),
                flow_score=parsed.get("flow_score", 6.0),
                naturalness_score=parsed.get("naturalness_score", 6.0),
                feedback=parsed.get("feedback", ""),
                suggestions=parsed.get("suggestions", []),
                reasoning=parsed.get("reasoning", ""),
                processing_time=processing_time,
                model=self.config.model,
            )

        except Exception as e:
            logger.error(f"Fluency analysis failed: {e}")
            raise

    def _build_prompt(
        self,
        transcript: str,
        audio_duration: float,
        word_timestamps: list[dict] | None,
    ) -> str:
        """Build analysis prompt."""
        word_count = len(transcript.split())
        wps = word_count / audio_duration if audio_duration > 0 else 0

        prompt = f"""Analyze the fluency of this IELTS Speaking response.

Transcript: "{transcript}"
Audio Duration: {audio_duration:.1f} seconds
Word Count: {word_count}
Calculated Speech Rate: {wps:.2f} words/second ({wps * 60:.0f} WPM)

"""
        if word_timestamps:
            prompt += "Word Timestamps (first 30 words):\n"
            for wt in word_timestamps[:30]:
                prompt += f"- '{wt.get('word', '')}' [{wt.get('start', 0):.2f}s - {wt.get('end', 0):.2f}s]\n"
            prompt += "\n"

        prompt += """Provide your analysis in JSON format with:
- score: IELTS band score for fluency (0.0-9.0)
- confidence: Your confidence in this assessment (0.0-1.0)
- speech_rate: Words per minute
- words_per_second: Words per second
- pause_analysis: Object with total_pauses, avg_pause_duration, long_pauses, pause_ratio
- filler_words: List of filler words detected (um, uh, like, you know, etc.)
- filler_count: Total count of filler words
- hesitation_patterns: List of hesitation patterns detected
- flow_score: Score for speech flow (0.0-9.0)
- naturalness_score: Score for naturalness (0.0-9.0)
- feedback: Detailed fluency feedback
- suggestions: List of specific improvement suggestions
- reasoning: Your reasoning for the scores"""

        return prompt


# System prompt for fluency analysis
FLUENCY_SYSTEM_PROMPT = """You are an expert IELTS examiner specializing in fluency and coherence assessment.

Your role is to evaluate speech fluency based on the IELTS Speaking assessment criteria.

## Scoring Guide
- Band 9: Speaks fluently with only rare repetition or self-correction
- Band 8: Speaks fluently with only occasional repetition or self-correction
- Band 7: Speaks at length without noticeable effort or loss of coherence
- Band 6: Is willing to speak at length but may lose coherence at times
- Band 5: Usually maintains flow of speech but uses repetition and self-correction
- Band 4: Cannot respond without noticeable pauses and may speak slowly
- Band 3: Pauses before most ideas and speaks very slowly
- Band 2: Very slow and halting with long pauses
- Band 1: Cannot produce more than isolated words
- Band 0: Did not attempt

## Fluency Indicators
1. **Speech Rate**: Normal conversational rate is 120-160 WPM for IELTS
2. **Pause Patterns**: Frequency, duration, and placement of pauses
3. **Filler Words**: Use of um, uh, like, you know, etc.
4. **Self-Correction**: Frequency and handling of corrections
5. **Repetition**: Word or phrase repetition patterns
6. **Hesitation**: Pausing for word search or planning

## Response Format
Always respond in valid JSON with the exact fields requested. Be honest and precise in your scoring."""

# Service instance
_service: FluencyService | None = None


def get_service() -> FluencyService:
    """Get or create fluency service instance."""
    global _service
    if _service is None:
        _service = FluencyService()
    return _service


async def run_fluency_analysis(
    transcript: str,
    audio_duration: float,
    word_timestamps: list[dict] | None = None,
) -> dict:
    """
    Run fluency analysis on transcript.

    This is the main entry point for the pipeline.
    """
    service = get_service()
    result = await service.analyze(transcript, audio_duration, word_timestamps)

    return {
        "score": result.score,
        "confidence": result.confidence,
        "speech_rate": result.speech_rate,
        "words_per_second": result.words_per_second,
        "pause_analysis": {
            "total_pauses": result.pause_analysis.total_pauses,
            "avg_pause_duration": result.pause_analysis.avg_pause_duration,
            "long_pauses": result.pause_analysis.long_pauses,
            "pause_ratio": result.pause_analysis.pause_ratio,
        },
        "filler_words": result.filler_words,
        "filler_count": result.filler_count,
        "hesitation_patterns": result.hesitation_patterns,
        "flow_score": result.flow_score,
        "naturalness_score": result.naturalness_score,
        "feedback": result.feedback,
        "suggestions": result.suggestions,
        "reasoning": result.reasoning,
        "processing_time": result.processing_time,
        "model": result.model,
    }
