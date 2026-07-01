"""
AI Grammar Analysis Service.

Uses OpenAI GPT-4 to analyze grammatical accuracy and range,
providing detailed feedback on errors, complexity, and tense usage.
"""

import json
import logging
from dataclasses import dataclass
from datetime import datetime

from services.pipeline.ai_client import get_openai_client

logger = logging.getLogger(__name__)


@dataclass
class GrammarConfig:
    """Configuration for grammar analysis."""
    model: str = "gpt-4o"
    temperature: float = 0.3
    max_retries: int = 3


@dataclass
class GrammarError:
    """A grammatical error detected."""
    error_type: str
    original: str
    corrected: str
    explanation: str
    severity: str  # "low", "medium", "high"


@dataclass
class GrammarResult:
    """Complete grammar analysis result."""
    score: float  # 0.0-9.0 IELTS band
    confidence: float
    accuracy_score: float  # 0.0-9.0
    range_score: float  # 0.0-9.0
    errors: list[GrammarError]
    error_count: int
    complex_sentences: int
    simple_sentences: int
    tense_accuracy: float  # 0.0-1.0
    feedback: str
    suggestions: list[str]
    reasoning: str
    processing_time: float
    model: str


class GrammarService:
    """Real grammar analysis using GPT-4."""

    def __init__(self, config: GrammarConfig | None = None):
        self.config = config or GrammarConfig()
        self._ai = get_openai_client()

    async def analyze(
        self,
        transcript: str,
        audio_duration: float,
    ) -> GrammarResult:
        """
        Analyze grammatical accuracy and range.

        Args:
            transcript: The transcribed text
            audio_duration: Duration of audio in seconds

        Returns:
            GrammarResult with scores and error analysis
        """
        start_time = datetime.now()

        try:
            prompt = self._build_prompt(transcript, audio_duration)

            response_data, metadata = await self._ai.chat_completion(
                messages=[
                    {"role": "system", "content": GRAMMAR_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=self.config.temperature,
                response_format={"type": "json_object"},
                service_name="grammar",
            )

            parsed = json.loads(response_data["content"])

            processing_time = (datetime.now() - start_time).total_seconds()

            # Build errors list
            errors = [
                GrammarError(
                    error_type=e.get("error_type", ""),
                    original=e.get("original", ""),
                    corrected=e.get("corrected", ""),
                    explanation=e.get("explanation", ""),
                    severity=e.get("severity", "low"),
                )
                for e in parsed.get("errors", [])
            ]

            return GrammarResult(
                score=parsed.get("score", 6.0),
                confidence=parsed.get("confidence", 0.8),
                accuracy_score=parsed.get("accuracy_score", 6.0),
                range_score=parsed.get("range_score", 6.0),
                errors=errors,
                error_count=len(errors),
                complex_sentences=parsed.get("complex_sentences", 0),
                simple_sentences=parsed.get("simple_sentences", 0),
                tense_accuracy=parsed.get("tense_accuracy", 0.8),
                feedback=parsed.get("feedback", ""),
                suggestions=parsed.get("suggestions", []),
                reasoning=parsed.get("reasoning", ""),
                processing_time=processing_time,
                model=self.config.model,
            )

        except Exception as e:
            logger.error(f"Grammar analysis failed: {e}")
            raise

    def _build_prompt(self, transcript: str, audio_duration: float) -> str:
        """Build analysis prompt."""
        return f"""Analyze the grammatical accuracy of this IELTS Speaking response.

Transcript: "{transcript}"
Audio Duration: {audio_duration:.1f} seconds
Word Count: {len(transcript.split())}

Provide your analysis in JSON format with:
- score: IELTS band score for grammar (0.0-9.0)
- confidence: Your confidence in this assessment (0.0-1.0)
- accuracy_score: Grammatical accuracy score (0.0-9.0)
- range_score: Grammatical range score (0.0-9.0)
- errors: List of grammatical errors with error_type, original, corrected, explanation, severity
- complex_sentences: Count of complex sentences
- simple_sentences: Count of simple sentences
- tense_accuracy: Accuracy of tense usage (0.0-1.0)
- feedback: Detailed grammar feedback
- suggestions: List of specific improvement suggestions
- reasoning: Your reasoning for the scores"""


# System prompt for grammar analysis
GRAMMAR_SYSTEM_PROMPT = """You are an expert IELTS examiner specializing in grammatical range and accuracy assessment.

Your role is to evaluate grammar based on the IELTS Speaking assessment criteria.

## Scoring Guide
- Band 9: Wide range of structures with full flexibility and accuracy
- Band 8: Wide range of structures with frequent error-free sentences
- Band 7: Complex structures with good control
- Band 6: Mix of simple and complex structures
- Band 5: Limited range of structures with frequent errors
- Band 4: Limited accuracy in complex structures
- Band 3: Very limited accuracy
- Band 2: Errors impede communication
- Band 1: Minimal grammatical control
- Band 0: Did not attempt

## Grammar Areas
1. **Tense Usage**: Past, present, future, conditionals
2. **Subject-Verb Agreement**: Singular/plural agreement
3. **Article Usage**: a, an, the, zero article
4. **Prepositions**: Correct preposition usage
5. **Sentence Structure**: Complex sentences, relative clauses
6. **Word Formation**: Adjective/adverb forms, word order

## Response Format
Always respond in valid JSON with the exact fields requested. Be honest and precise in your scoring."""

# Service instance
_service: GrammarService | None = None


def get_service() -> GrammarService:
    """Get or create grammar service instance."""
    global _service
    if _service is None:
        _service = GrammarService()
    return _service


async def run_grammar_analysis(
    transcript: str,
    audio_duration: float,
) -> dict:
    """Run grammar analysis on transcript. Main entry point for pipeline."""
    service = get_service()
    result = await service.analyze(transcript, audio_duration)

    return {
        "score": result.score,
        "confidence": result.confidence,
        "accuracy_score": result.accuracy_score,
        "range_score": result.range_score,
        "errors": [
            {
                "error_type": e.error_type,
                "original": e.original,
                "corrected": e.corrected,
                "explanation": e.explanation,
                "severity": e.severity,
            }
            for e in result.errors
        ],
        "error_count": result.error_count,
        "complex_sentences": result.complex_sentences,
        "simple_sentences": result.simple_sentences,
        "tense_accuracy": result.tense_accuracy,
        "feedback": result.feedback,
        "suggestions": result.suggestions,
        "reasoning": result.reasoning,
        "processing_time": result.processing_time,
        "model": result.model,
    }
