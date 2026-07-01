"""
AI Pronunciation Analysis Service.

Uses OpenAI GPT-4 to analyze pronunciation quality based on transcript,
providing detailed feedback on phonemes, stress, intonation, and clarity.
"""

import json
import logging
from dataclasses import dataclass
from datetime import datetime

from services.pipeline.ai_client import get_openai_client

logger = logging.getLogger(__name__)


@dataclass
class PronunciationConfig:
    """Configuration for pronunciation analysis."""
    model: str = "gpt-4o"
    temperature: float = 0.3
    max_retries: int = 3


@dataclass
class ProblemPhoneme:
    """A phoneme that needs improvement."""
    phoneme: str
    example: str
    suggestion: str
    severity: str  # "low", "medium", "high"


@dataclass
class PronunciationResult:
    """Complete pronunciation analysis result."""
    score: float  # 0.0-9.0 IELTS band
    confidence: float
    clarity_score: float
    stress_accuracy: float
    intonation_score: float
    problem_phonemes: list[ProblemPhoneme]
    feedback: str
    suggestions: list[str]
    reasoning: str
    processing_time: float
    model: str


class PronunciationService:
    """Real pronunciation analysis using GPT-4."""

    def __init__(self, config: PronunciationConfig | None = None):
        self.config = config or PronunciationConfig()
        self._ai = get_openai_client()

    async def analyze(
        self,
        transcript: str,
        audio_duration: float,
        word_timestamps: list[dict] | None = None,
    ) -> PronunciationResult:
        """
        Analyze pronunciation quality from transcript.

        Args:
            transcript: The transcribed text
            audio_duration: Duration of audio in seconds
            word_timestamps: Optional word-level timestamps from ASR

        Returns:
            PronunciationResult with scores and feedback
        """
        start_time = datetime.now()

        try:
            # Build prompt with context
            prompt = self._build_prompt(transcript, audio_duration, word_timestamps)

            response_data, metadata = await self._ai.chat_completion(
                messages=[
                    {"role": "system", "content": PRONUNCIATION_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=self.config.temperature,
                response_format={"type": "json_object"},
                service_name="pronunciation",
            )

            parsed = json.loads(response_data["content"])

            processing_time = (datetime.now() - start_time).total_seconds()

            # Build result
            problem_phonemes = [
                ProblemPhoneme(
                    phoneme=p.get("phoneme", ""),
                    example=p.get("example", ""),
                    suggestion=p.get("suggestion", ""),
                    severity=p.get("severity", "low"),
                )
                for p in parsed.get("problem_phonemes", [])
            ]

            return PronunciationResult(
                score=parsed.get("score", 6.0),
                confidence=parsed.get("confidence", 0.8),
                clarity_score=parsed.get("clarity_score", 6.0),
                stress_accuracy=parsed.get("stress_accuracy", 6.0),
                intonation_score=parsed.get("intonation_score", 6.0),
                problem_phonemes=problem_phonemes,
                feedback=parsed.get("feedback", ""),
                suggestions=parsed.get("suggestions", []),
                reasoning=parsed.get("reasoning", ""),
                processing_time=processing_time,
                model=self.config.model,
            )

        except Exception as e:
            logger.error(f"Pronunciation analysis failed: {e}")
            raise

    def _build_prompt(
        self,
        transcript: str,
        audio_duration: float,
        word_timestamps: list[dict] | None,
    ) -> str:
        """Build analysis prompt."""
        prompt = f"""Analyze the pronunciation quality of this IELTS Speaking response.

Transcript: "{transcript}"
Audio Duration: {audio_duration:.1f} seconds
Word Count: {len(transcript.split())}

"""
        if word_timestamps:
            prompt += "Word Timestamps:\n"
            for wt in word_timestamps[:20]:  # Limit to first 20 words
                prompt += f"- {wt.get('word', '')} ({wt.get('start', 0):.2f}s - {wt.get('end', 0):.2f}s)\n"
            prompt += "\n"

        prompt += """Provide your analysis in JSON format with:
- score: IELTS band score (0.0-9.0)
- confidence: Your confidence in this assessment (0.0-1.0)
- clarity_score: How clearly the words are pronounced (0.0-9.0)
- stress_accuracy: Accuracy of word stress (0.0-9.0)
- intonation_score: Quality of intonation patterns (0.0-9.0)
- problem_phonemes: List of phonemes that need improvement
- feedback: Detailed pronunciation feedback
- suggestions: List of specific improvement suggestions
- reasoning: Your reasoning for the scores"""

        return prompt


# System prompt for pronunciation analysis
PRONUNCIATION_SYSTEM_PROMPT = """You are an expert IELTS examiner specializing in pronunciation assessment.

Your role is to evaluate pronunciation quality based on the IELTS Speaking assessment criteria.

## Scoring Guide
- Band 9: Wide range of phonological features; sustaining appropriate stress and intonation
- Band 8: Wide range of phonological features; flexibility and subtlety of expression
- Band 7: Shows good control of phonological features; some effective use of stress and intonation
- Band 6: Uses a range of phonological features with some flexibility; generally clear speech
- Band 5: Shows some ability to use phonological features; may have difficulty with certain sounds
- Band 4: Limited range of phonological features; frequent mispronunciation
- Band 3: Very limited control of phonological features; frequent errors
- Band 2: Persistent problems with pronunciation; very difficult to understand
- Band 1: Almost no pronunciation features recognizable
- Band 0: Did not attempt

## Assessment Areas
1. **Individual Sounds**: Consonants, vowels, diphthongs
2. **Word Stress**: Correct placement of stress in multi-syllable words
3. **Sentence Stress**: Emphasis on key words for meaning
4. **Intonation**: Rising/falling patterns for questions/statements
5. **Connected Speech**: Linking, elision, assimilation

## Response Format
Always respond in valid JSON with the exact fields requested. Be honest and precise in your scoring."""

# Service instance
_service: PronunciationService | None = None


def get_service() -> PronunciationService:
    """Get or create pronunciation service instance."""
    global _service
    if _service is None:
        _service = PronunciationService()
    return _service


async def run_pronunciation_analysis(
    transcript: str,
    audio_duration: float,
    word_timestamps: list[dict] | None = None,
) -> dict:
    """
    Run pronunciation analysis on transcript.

    This is the main entry point for the pipeline.
    """
    service = get_service()
    result = await service.analyze(transcript, audio_duration, word_timestamps)

    return {
        "score": result.score,
        "confidence": result.confidence,
        "clarity_score": result.clarity_score,
        "stress_accuracy": result.stress_accuracy,
        "intonation_score": result.intonation_score,
        "problem_phonemes": [
            {
                "phoneme": p.phoneme,
                "example": p.example,
                "suggestion": p.suggestion,
                "severity": p.severity,
            }
            for p in result.problem_phonemes
        ],
        "feedback": result.feedback,
        "suggestions": result.suggestions,
        "reasoning": result.reasoning,
        "processing_time": result.processing_time,
        "model": result.model,
    }
