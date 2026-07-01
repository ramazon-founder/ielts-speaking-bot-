"""
AI Coherence Analysis Service.

Uses OpenAI GPT-4 to analyze logical flow and coherence of speech,
providing metrics on relevance, cohesion, topic development, and organization.
"""

import json
import logging
from dataclasses import dataclass
from datetime import datetime

from services.pipeline.ai_client import get_openai_client

logger = logging.getLogger(__name__)


@dataclass
class CoherenceConfig:
    """Configuration for coherence analysis."""
    model: str = "gpt-4o"
    temperature: float = 0.3
    max_retries: int = 3


@dataclass
class CoherenceResult:
    """Complete coherence analysis result."""
    score: float  # 0.0-9.0 IELTS band
    confidence: float
    relevance_score: float  # 0.0-9.0
    cohesion_score: float  # 0.0-9.0
    topic_development: float  # 0.0-9.0
    logical_flow: float  # 0.0-9.0
    cohesion_devices: list[str]  # Linking words used
    topic_coverage: list[str]  # Sub-topics covered
    feedback: str
    suggestions: list[str]
    reasoning: str
    processing_time: float
    model: str


class CoherenceService:
    """Real coherence analysis using GPT-4."""

    def __init__(self, config: CoherenceConfig | None = None):
        self.config = config or CoherenceConfig()
        self._ai = get_openai_client()

    async def analyze(
        self,
        transcript: str,
        question: str,
        part_number: int,
        audio_duration: float,
    ) -> CoherenceResult:
        """
        Analyze coherence and logical flow.

        Args:
            transcript: The transcribed text
            question: The IELTS question being answered
            part_number: IELTS part number (1, 2, or 3)
            audio_duration: Duration of audio in seconds

        Returns:
            CoherenceResult with scores and analysis
        """
        start_time = datetime.now()

        try:
            prompt = self._build_prompt(transcript, question, part_number, audio_duration)

            response_data, metadata = await self._ai.chat_completion(
                messages=[
                    {"role": "system", "content": COHERENCE_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=self.config.temperature,
                response_format={"type": "json_object"},
                service_name="coherence",
            )

            parsed = json.loads(response_data["content"])

            processing_time = (datetime.now() - start_time).total_seconds()

            return CoherenceResult(
                score=parsed.get("score", 6.0),
                confidence=parsed.get("confidence", 0.8),
                relevance_score=parsed.get("relevance_score", 6.0),
                cohesion_score=parsed.get("cohesion_score", 6.0),
                topic_development=parsed.get("topic_development", 6.0),
                logical_flow=parsed.get("logical_flow", 6.0),
                cohesion_devices=parsed.get("cohesion_devices", []),
                topic_coverage=parsed.get("topic_coverage", []),
                feedback=parsed.get("feedback", ""),
                suggestions=parsed.get("suggestions", []),
                reasoning=parsed.get("reasoning", ""),
                processing_time=processing_time,
                model=self.config.model,
            )

        except Exception as e:
            logger.error(f"Coherence analysis failed: {e}")
            raise

    def _build_prompt(
        self,
        transcript: str,
        question: str,
        part_number: int,
        audio_duration: float,
    ) -> str:
        """Build analysis prompt."""
        return f"""Analyze the coherence and logical flow of this IELTS Speaking response.

Question (Part {part_number}): "{question}"
Transcript: "{transcript}"
Audio Duration: {audio_duration:.1f} seconds
Word Count: {len(transcript.split())}

Provide your analysis in JSON format with:
- score: IELTS band score for coherence (0.0-9.0)
- confidence: Your confidence in this assessment (0.0-1.0)
- relevance_score: How well the response addresses the question (0.0-9.0)
- cohesion_score: Quality of linking and transitions (0.0-9.0)
- topic_development: Depth of topic exploration (0.0-9.0)
- logical_flow: Logical organization of ideas (0.0-9.0)
- cohesion_devices: List of linking words/phrases used (e.g., "however", "for instance")
- topic_coverage: List of sub-topics or ideas covered
- feedback: Detailed coherence feedback
- suggestions: List of specific improvement suggestions
- reasoning: Your reasoning for the scores"""


# System prompt for coherence analysis
COHERENCE_SYSTEM_PROMPT = """You are an expert IELTS examiner specializing in coherence and cohesion assessment.

Your role is to evaluate how well a candidate organizes and connects their ideas.

## Scoring Guide
- Band 9: Skillfully manages all aspects of cohesion; uses cohesive devices naturally
- Band 8: Sequences information logically; manages all aspects of cohesion well
- Band 7: Logically sequenced; uses a range of cohesive devices appropriately
- Band 6: Uses cohesive devices effectively but cohesion may be faulty
- Band 5: Uses some basic cohesive devices but may be repetitive
- Band 4: Basic organization but lacks clear progression
- Band 3: Lacks organization; ideas are disconnected
- Band 2: Very limited organization
- Band 1: Cannot organize ideas
- Band 0: Did not attempt

## Cohesion Devices
1. **Addition**: moreover, furthermore, in addition, also
2. **Contrast**: however, on the other hand, nevertheless, although
3. **Cause/Effect**: therefore, as a result, consequently, due to
4. **Example**: for instance, for example, such as, like
5. **Sequence**: firstly, then, finally, subsequently
6. **Summary**: in conclusion, overall, to sum up

## Response Format
Always respond in valid JSON with the exact fields requested. Be honest and precise in your scoring."""

# Service instance
_service: CoherenceService | None = None


def get_service() -> CoherenceService:
    """Get or create coherence service instance."""
    global _service
    if _service is None:
        _service = CoherenceService()
    return _service


async def run_coherence_analysis(
    transcript: str,
    question: str,
    part_number: int,
    audio_duration: float,
) -> dict:
    """Run coherence analysis on transcript. Main entry point for pipeline."""
    service = get_service()
    result = await service.analyze(transcript, question, part_number, audio_duration)

    return {
        "score": result.score,
        "confidence": result.confidence,
        "relevance_score": result.relevance_score,
        "cohesion_score": result.cohesion_score,
        "topic_development": result.topic_development,
        "logical_flow": result.logical_flow,
        "cohesion_devices": result.cohesion_devices,
        "topic_coverage": result.topic_coverage,
        "feedback": result.feedback,
        "suggestions": result.suggestions,
        "reasoning": result.reasoning,
        "processing_time": result.processing_time,
        "model": result.model,
    }
