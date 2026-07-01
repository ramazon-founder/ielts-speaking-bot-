"""
AI Feedback Generation Service.

Uses OpenAI GPT-4 to generate personalized, actionable feedback
based on all dimension scores, user history, and performance patterns.
"""

import json
import logging
from dataclasses import dataclass
from datetime import datetime

from services.pipeline.ai_client import get_openai_client

logger = logging.getLogger(__name__)


@dataclass
class FeedbackConfig:
    """Configuration for feedback generation."""
    model: str = "gpt-4o"
    temperature: float = 0.7  # Slightly higher for creative feedback
    max_retries: int = 3


@dataclass
class DimensionFeedback:
    """Feedback for a single dimension."""
    dimension: str
    score: float
    band: str
    feedback: str
    strengths: list[str]
    weaknesses: list[str]
    tips: list[str]


@dataclass
class ExerciseRecommendation:
    """Recommended practice exercise."""
    title: str
    description: str
    dimension: str
    difficulty: str  # "easy", "medium", "hard"
    estimated_time: str


@dataclass
class FeedbackResult:
    """Complete feedback generation result."""
    overall_feedback: str
    band_description: str
    dimension_feedback: list[DimensionFeedback]
    top_strengths: list[str]
    top_weaknesses: list[str]
    improvement_roadmap: list[str]
    exercises: list[ExerciseRecommendation]
    estimated_improvement: str
    next_step: str
    reasoning: str
    processing_time: float
    model: str


class FeedbackService:
    """Real feedback generation using GPT-4."""

    def __init__(self, config: FeedbackConfig | None = None):
        self.config = config or FeedbackConfig()
        self._ai = get_openai_client()

    async def generate(
        self,
        transcript: str,
        dimension_scores: dict[str, float],
        overall_band: float,
        cefr_level: str,
        question: str,
        part_number: int,
        user_history: dict | None = None,
    ) -> FeedbackResult:
        """
        Generate personalized feedback based on evaluation results.

        Args:
            transcript: The transcribed text
            dimension_scores: Scores for each dimension
            overall_band: Final IELTS band score
            cefr_level: CEFR level (A1-C2)
            question: The IELTS question
            part_number: IELTS part number (1, 2, or 3)
            user_history: Optional user performance history

        Returns:
            FeedbackResult with personalized feedback
        """
        start_time = datetime.now()

        try:
            prompt = self._build_prompt(
                transcript, dimension_scores, overall_band,
                cefr_level, question, part_number, user_history,
            )

            response_data, metadata = await self._ai.chat_completion(
                messages=[
                    {"role": "system", "content": FEEDBACK_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=self.config.temperature,
                response_format={"type": "json_object"},
                service_name="feedback",
            )

            parsed = json.loads(response_data["content"])

            processing_time = (datetime.now() - start_time).total_seconds()

            # Build dimension feedback
            dimension_feedback = []
            for dim_name, dim_data in parsed.get("dimension_feedback", {}).items():
                if isinstance(dim_data, dict):
                    dimension_feedback.append(DimensionFeedback(
                        dimension=dim_name,
                        score=dimension_scores.get(dim_name, 6.0),
                        band=dim_data.get("band", "6.0"),
                        feedback=dim_data.get("feedback", ""),
                        strengths=dim_data.get("strengths", []),
                        weaknesses=dim_data.get("weaknesses", []),
                        tips=dim_data.get("tips", []),
                    ))

            # Build exercise recommendations
            exercises = []
            for ex in parsed.get("exercises", []):
                exercises.append(ExerciseRecommendation(
                    title=ex.get("title", ""),
                    description=ex.get("description", ""),
                    dimension=ex.get("dimension", ""),
                    difficulty=ex.get("difficulty", "medium"),
                    estimated_time=ex.get("estimated_time", "10 min"),
                ))

            return FeedbackResult(
                overall_feedback=parsed.get("overall_feedback", ""),
                band_description=parsed.get("band_description", ""),
                dimension_feedback=dimension_feedback,
                top_strengths=parsed.get("top_strengths", []),
                top_weaknesses=parsed.get("top_weaknesses", []),
                improvement_roadmap=parsed.get("improvement_roadmap", []),
                exercises=exercises,
                estimated_improvement=parsed.get("estimated_improvement", ""),
                next_step=parsed.get("next_step", ""),
                reasoning=parsed.get("reasoning", ""),
                processing_time=processing_time,
                model=self.config.model,
            )

        except Exception as e:
            logger.error(f"Feedback generation failed: {e}")
            raise

    def _build_prompt(
        self,
        transcript: str,
        dimension_scores: dict[str, float],
        overall_band: float,
        cefr_level: str,
        question: str,
        part_number: int,
        user_history: dict | None,
    ) -> str:
        """Build feedback generation prompt."""
        scores_text = "\n".join(
            f"- {dim}: {score:.1f}" for dim, score in dimension_scores.items()
        )

        prompt = f"""Generate personalized IELTS Speaking feedback for this response.

Question (Part {part_number}): "{question}"
Transcript: "{transcript}"
Overall Band Score: {overall_band:.1f}
CEFR Level: {cefr_level}

Dimension Scores:
{scores_text}

"""
        if user_history:
            prompt += f"""User History:
- Previous Average Band: {user_history.get('avg_band', 'N/A')}
- Number of Practice Sessions: {user_history.get('session_count', 0)}
- Known Weaknesses: {', '.join(user_history.get('weaknesses', []))}
- Known Strengths: {', '.join(user_history.get('strengths', []))}

"""

        prompt += """Provide feedback in JSON format with:
- overall_feedback: 2-3 sentence overall assessment
- band_description: Brief description of what this band level means
- dimension_feedback: Object with keys for each dimension, each containing:
  - band: Band description for this dimension
  - feedback: Specific feedback for this dimension
  - strengths: List of strengths shown
  - weaknesses: Areas for improvement
  - tips: 2-3 specific improvement tips
- top_strengths: List of top 3 strengths across all dimensions
- top_weaknesses: List of top 3 areas for improvement
- improvement_roadmap: 3-5 step roadmap for improvement
- exercises: List of 2-3 recommended practice exercises with title, description, dimension, difficulty, estimated_time
- estimated_improvement: What band improvement to expect with practice
- next_step: The single most important thing to work on next
- reasoning: Your reasoning for the feedback"""

        return prompt


# System prompt for feedback generation
FEEDBACK_SYSTEM_PROMPT = """You are an expert IELTS speaking coach and examiner.

Your role is to provide constructive, personalized feedback that helps candidates improve their IELTS Speaking score.

## Feedback Principles
1. **Be Specific**: Reference exact phrases from the transcript
2. **Be Constructive**: Focus on improvement, not criticism
3. **Be Actionable**: Provide concrete steps for improvement
4. **Be Encouraging**: Acknowledge strengths before addressing weaknesses
5. **Be Personalized**: Consider the user's level and history

## Band Level Descriptions
- Band 9: Expert user with full command of the language
- Band 8: Very good user with occasional inaccuracies
- Band 7: Good user with operational command
- Band 6: Competent user with generally effective command
- Band 5: Modest user with partial command
- Band 4: Limited user with basic competence
- Band 3: Extremely limited user
- Band 2: Intermittent user
- Band 1: Non-user
- Band 0: Did not attempt

## Feedback Structure
1. **Overall Assessment**: Brief summary of performance
2. **Strengths**: What the candidate did well
3. **Areas for Improvement**: Specific weaknesses to address
4. **Actionable Tips**: Concrete steps for improvement
5. **Practice Exercises**: Targeted exercises for weak areas
6. **Next Steps**: Priority action item

## Response Format
Always respond in valid JSON with the exact fields requested. Be encouraging but honest."""

# Service instance
_service: FeedbackService | None = None


def get_service() -> FeedbackService:
    """Get or create feedback service instance."""
    global _service
    if _service is None:
        _service = FeedbackService()
    return _service


async def run_feedback_generation(
    transcript: str,
    dimension_scores: dict[str, float],
    overall_band: float,
    cefr_level: str,
    question: str,
    part_number: int,
    user_history: dict | None = None,
) -> dict:
    """
    Run feedback generation. Main entry point for pipeline.
    """
    service = get_service()
    result = await service.generate(
        transcript, dimension_scores, overall_band,
        cefr_level, question, part_number, user_history,
    )

    return {
        "overall_feedback": result.overall_feedback,
        "band_description": result.band_description,
        "dimension_feedback": {
            df.dimension: {
                "score": df.score,
                "band": df.band,
                "feedback": df.feedback,
                "strengths": df.strengths,
                "weaknesses": df.weaknesses,
                "tips": df.tips,
            }
            for df in result.dimension_feedback
        },
        "top_strengths": result.top_strengths,
        "top_weaknesses": result.top_weaknesses,
        "improvement_roadmap": result.improvement_roadmap,
        "exercises": [
            {
                "title": ex.title,
                "description": ex.description,
                "dimension": ex.dimension,
                "difficulty": ex.difficulty,
                "estimated_time": ex.estimated_time,
            }
            for ex in result.exercises
        ],
        "estimated_improvement": result.estimated_improvement,
        "next_step": result.next_step,
        "reasoning": result.reasoning,
        "processing_time": result.processing_time,
        "model": result.model,
    }
