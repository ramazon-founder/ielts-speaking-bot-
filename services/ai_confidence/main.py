"""
AI Confidence Analysis Service.

Uses OpenAI GPT-4 to analyze speaking confidence and delivery style,
providing metrics on assertiveness, hesitation, vocal dynamism, and presence.
"""

import json
import logging
from dataclasses import dataclass
from datetime import datetime

from services.pipeline.ai_client import get_openai_client

logger = logging.getLogger(__name__)


@dataclass
class ConfidenceConfig:
    """Configuration for confidence analysis."""
    model: str = "gpt-4o"
    temperature: float = 0.3
    max_retries: int = 3


@dataclass
class VocalDynamism:
    """Analysis of vocal delivery patterns."""
    pitch_variation: float  # 0.0-9.0
    volume_consistency: float  # 0.0-9.0
    pace_variation: float  # 0.0-9.0
    emphasis_patterns: list[str]


@dataclass
class ConfidenceResult:
    """Complete confidence analysis result."""
    score: float  # 0.0-9.0 IELTS band
    confidence: float  # AI confidence in assessment
    assertiveness_score: float  # 0.0-9.0
    hesitation_count: int
    hedge_ratio: float  # Percentage of hedging language (0.0-1.0)
    vocal_dynamism: VocalDynamism
    assertive_phrases: list[str]
    hedging_phrases: list[str]
    feedback: str
    suggestions: list[str]
    reasoning: str
    processing_time: float
    model: str


class ConfidenceService:
    """Real confidence analysis using GPT-4."""

    def __init__(self, config: ConfidenceConfig | None = None):
        self.config = config or ConfidenceConfig()
        self._ai = get_openai_client()

    async def analyze(
        self,
        transcript: str,
        audio_duration: float,
        word_timestamps: list[dict] | None = None,
    ) -> ConfidenceResult:
        """
        Analyze speaking confidence and delivery.

        Args:
            transcript: The transcribed text
            audio_duration: Duration of audio in seconds
            word_timestamps: Optional word-level timestamps from ASR

        Returns:
            ConfidenceResult with scores and analysis
        """
        start_time = datetime.now()

        try:
            prompt = self._build_prompt(transcript, audio_duration, word_timestamps)

            response_data, metadata = await self._ai.chat_completion(
                messages=[
                    {"role": "system", "content": CONFIDENCE_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=self.config.temperature,
                response_format={"type": "json_object"},
                service_name="confidence",
            )

            parsed = json.loads(response_data["content"])

            processing_time = (datetime.now() - start_time).total_seconds()

            # Build vocal dynamism
            vd_data = parsed.get("vocal_dynamism", {})
            vocal_dynamism = VocalDynamism(
                pitch_variation=vd_data.get("pitch_variation", 5.0),
                volume_consistency=vd_data.get("volume_consistency", 5.0),
                pace_variation=vd_data.get("pace_variation", 5.0),
                emphasis_patterns=vd_data.get("emphasis_patterns", []),
            )

            return ConfidenceResult(
                score=parsed.get("score", 6.0),
                confidence=parsed.get("confidence", 0.8),
                assertiveness_score=parsed.get("assertiveness_score", 6.0),
                hesitation_count=parsed.get("hesitation_count", 0),
                hedge_ratio=parsed.get("hedge_ratio", 0.2),
                vocal_dynamism=vocal_dynamism,
                assertive_phrases=parsed.get("assertive_phrases", []),
                hedging_phrases=parsed.get("hedging_phrases", []),
                feedback=parsed.get("feedback", ""),
                suggestions=parsed.get("suggestions", []),
                reasoning=parsed.get("reasoning", ""),
                processing_time=processing_time,
                model=self.config.model,
            )

        except Exception as e:
            logger.error(f"Confidence analysis failed: {e}")
            raise

    def _build_prompt(
        self,
        transcript: str,
        audio_duration: float,
        word_timestamps: list[dict] | None,
    ) -> str:
        """Build analysis prompt."""
        prompt = f"""Analyze the speaking confidence and delivery style of this IELTS Speaking response.

Transcript: "{transcript}"
Audio Duration: {audio_duration:.1f} seconds
Word Count: {len(transcript.split())}

"""
        if word_timestamps:
            prompt += "Word Timestamps (first 20 words):\n"
            for wt in word_timestamps[:20]:
                prompt += f"- '{wt.get('word', '')}' [{wt.get('start', 0):.2f}s - {wt.get('end', 0):.2f}s]\n"
            prompt += "\n"

        prompt += """Provide your analysis in JSON format with:
- score: IELTS band score for confidence/delivery (0.0-9.0)
- confidence: Your confidence in this assessment (0.0-1.0)
- assertiveness_score: How assertive and direct the speech is (0.0-9.0)
- hesitation_count: Number of hesitations detected
- hedge_ratio: Ratio of hedging language (0.0-1.0)
- vocal_dynamism: Object with pitch_variation, volume_consistency, pace_variation, emphasis_patterns
- assertive_phrases: List of assertive phrases detected
- hedging_phrases: List of hedging phrases detected (e.g., "I think", "maybe", "sort of")
- feedback: Detailed confidence feedback
- suggestions: List of specific improvement suggestions
- reasoning: Your reasoning for the scores"""

        return prompt


# System prompt for confidence analysis
CONFIDENCE_SYSTEM_PROMPT = """You are an expert IELTS examiner and speech coach specializing in delivery assessment.

Your role is to evaluate speaking confidence and delivery style, which impacts overall IELTS performance.

## Scoring Guide
- Band 9: Command of the language; confident delivery with natural prosody
- Band 8: Very confident delivery; speaks with authority on topics
- Band 7: Generally confident with some hesitation on complex ideas
- Band 6: Adequate confidence but may hesitate or self-correct
- Band 5: Some confidence but often hesitant
- Band 4: Lacks confidence; frequent hesitation and hedging
- Band 3: Very hesitant; lacks confidence in expression
- Band 2: Extremely hesitant; minimal confidence
- Band 1: No confidence in delivery
- Band 0: Did not attempt

## Confidence Indicators
1. **Assertive Language**: "I believe", "definitely", "certainly", "absolutely"
2. **Hedging Language**: "I think", "maybe", "perhaps", "sort of", "kind of"
3. **Hesitation Patterns**: Pauses, fillers, self-corrections
4. **Sentence Completeness**: Full thoughts vs. fragments
5. **Directness**: Direct answers vs. circular responses

## Response Format
Always respond in valid JSON with the exact fields requested. Be honest and precise in your scoring."""

# Service instance
_service: ConfidenceService | None = None


def get_service() -> ConfidenceService:
    """Get or create confidence service instance."""
    global _service
    if _service is None:
        _service = ConfidenceService()
    return _service


async def run_confidence_analysis(
    transcript: str,
    audio_duration: float,
    word_timestamps: list[dict] | None = None,
) -> dict:
    """Run confidence analysis on transcript. Main entry point for pipeline."""
    service = get_service()
    result = await service.analyze(transcript, audio_duration, word_timestamps)

    return {
        "score": result.score,
        "confidence": result.confidence,
        "assertiveness_score": result.assertiveness_score,
        "hesitation_count": result.hesitation_count,
        "hedge_ratio": result.hedge_ratio,
        "vocal_dynamism": {
            "pitch_variation": result.vocal_dynamism.pitch_variation,
            "volume_consistency": result.vocal_dynamism.volume_consistency,
            "pace_variation": result.vocal_dynamism.pace_variation,
            "emphasis_patterns": result.vocal_dynamism.emphasis_patterns,
        },
        "assertive_phrases": result.assertive_phrases,
        "hedging_phrases": result.hedging_phrases,
        "feedback": result.feedback,
        "suggestions": result.suggestions,
        "reasoning": result.reasoning,
        "processing_time": result.processing_time,
        "model": result.model,
    }
