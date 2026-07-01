"""
AI Vocabulary Analysis Service.

Uses OpenAI GPT-4 to analyze lexical resource and vocabulary range,
providing metrics on word variety, sophistication, and collocations.
"""

import json
import logging
from dataclasses import dataclass
from datetime import datetime

from services.pipeline.ai_client import get_openai_client

logger = logging.getLogger(__name__)


@dataclass
class VocabularyConfig:
    """Configuration for vocabulary analysis."""
    model: str = "gpt-4o"
    temperature: float = 0.3
    max_retries: int = 3


@dataclass
class VocabularyResult:
    """Complete vocabulary analysis result."""
    score: float  # 0.0-9.0 IELTS band
    confidence: float
    lexical_diversity: float  # Type-Token Ratio (0.0-1.0)
    advanced_word_pct: float  # Percentage of advanced vocabulary (0.0-1.0)
    repeated_words: list[str]
    word_count: int
    unique_words: int
    collocations_used: list[str]
    weak_words: list[str]  # Words that could be upgraded
    feedback: str
    suggestions: list[str]
    reasoning: str
    processing_time: float
    model: str


class VocabularyService:
    """Real vocabulary analysis using GPT-4."""

    def __init__(self, config: VocabularyConfig | None = None):
        self.config = config or VocabularyConfig()
        self._ai = get_openai_client()

    async def analyze(
        self,
        transcript: str,
        audio_duration: float,
    ) -> VocabularyResult:
        """
        Analyze vocabulary range and sophistication.

        Args:
            transcript: The transcribed text
            audio_duration: Duration of audio in seconds

        Returns:
            VocabularyResult with scores and analysis
        """
        start_time = datetime.now()

        try:
            prompt = self._build_prompt(transcript, audio_duration)

            response_data, metadata = await self._ai.chat_completion(
                messages=[
                    {"role": "system", "content": VOCABULARY_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=self.config.temperature,
                response_format={"type": "json_object"},
                service_name="vocabulary",
            )

            parsed = json.loads(response_data["content"])

            processing_time = (datetime.now() - start_time).total_seconds()

            return VocabularyResult(
                score=parsed.get("score", 6.0),
                confidence=parsed.get("confidence", 0.8),
                lexical_diversity=parsed.get("lexical_diversity", 0.5),
                advanced_word_pct=parsed.get("advanced_word_pct", 0.2),
                repeated_words=parsed.get("repeated_words", []),
                word_count=parsed.get("word_count", 0),
                unique_words=parsed.get("unique_words", 0),
                collocations_used=parsed.get("collocations_used", []),
                weak_words=parsed.get("weak_words", []),
                feedback=parsed.get("feedback", ""),
                suggestions=parsed.get("suggestions", []),
                reasoning=parsed.get("reasoning", ""),
                processing_time=processing_time,
                model=self.config.model,
            )

        except Exception as e:
            logger.error(f"Vocabulary analysis failed: {e}")
            raise

    def _build_prompt(self, transcript: str, audio_duration: float) -> str:
        """Build analysis prompt."""
        words = transcript.split()
        unique_words = set(w.lower() for w in words)
        ttr = len(unique_words) / len(words) if words else 0

        return f"""Analyze the vocabulary range and sophistication of this IELTS Speaking response.

Transcript: "{transcript}"
Audio Duration: {audio_duration:.1f} seconds
Word Count: {len(words)}
Unique Words: {len(unique_words)}
Basic Type-Token Ratio: {ttr:.2f}

Provide your analysis in JSON format with:
- score: IELTS band score for vocabulary (0.0-9.0)
- confidence: Your confidence in this assessment (0.0-1.0)
- lexical_diversity: Type-Token Ratio (0.0-1.0)
- advanced_word_pct: Percentage of advanced/sophisticated vocabulary (0.0-1.0)
- repeated_words: List of words that are repeated excessively
- word_count: Total word count
- unique_words: Count of unique words
- collocations_used: List of natural collocations detected
- weak_words: List of basic words that could be upgraded
- feedback: Detailed vocabulary feedback
- suggestions: List of specific vocabulary upgrades
- reasoning: Your reasoning for the scores"""


# System prompt for vocabulary analysis
VOCABULARY_SYSTEM_PROMPT = """You are an expert IELTS examiner specializing in lexical resource assessment.

Your role is to evaluate vocabulary based on the IELTS Speaking assessment criteria.

## Scoring Guide
- Band 9: Sophisticated use of lexical items with precision and flexibility
- Band 8: Wide range of vocabulary with rare minor inaccuracies
- Band 7: Good range of vocabulary for topics
- Band 6: Sufficient vocabulary for familiar topics
- Band 5: Limited range; basic vocabulary only
- Band 4: Limited vocabulary range; frequent repetition
- Band 3: Very limited vocabulary
- Band 2: Minimal vocabulary
- Band 1: Almost no vocabulary
- Band 0: Did not attempt

## Assessment Areas
1. **Range**: Breadth of vocabulary used
2. **Sophistication**: Level of vocabulary (basic vs. advanced)
3. **Collocations**: Natural word combinations
4. **Paraphrasing**: Ability to express ideas in different ways
5. **Precision**: Appropriate word choice for context

## Response Format
Always respond in valid JSON with the exact fields requested. Be honest and precise in your scoring."""

# Service instance
_service: VocabularyService | None = None


def get_service() -> VocabularyService:
    """Get or create vocabulary service instance."""
    global _service
    if _service is None:
        _service = VocabularyService()
    return _service


async def run_vocabulary_analysis(
    transcript: str,
    audio_duration: float,
) -> dict:
    """Run vocabulary analysis on transcript. Main entry point for pipeline."""
    service = get_service()
    result = await service.analyze(transcript, audio_duration)

    return {
        "score": result.score,
        "confidence": result.confidence,
        "lexical_diversity": result.lexical_diversity,
        "advanced_word_pct": result.advanced_word_pct,
        "repeated_words": result.repeated_words,
        "word_count": result.word_count,
        "unique_words": result.unique_words,
        "collocations_used": result.collocations_used,
        "weak_words": result.weak_words,
        "feedback": result.feedback,
        "suggestions": result.suggestions,
        "reasoning": result.reasoning,
        "processing_time": result.processing_time,
        "model": result.model,
    }
