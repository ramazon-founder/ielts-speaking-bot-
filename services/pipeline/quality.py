"""Quality control layer for AI outputs.

Validates LLM responses against expected schemas, detects hallucinations,
checks consistency, and provides repair capabilities.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)


# ─── Validation Results ─────────────────────────────────────────────────────


@dataclass
class ValidationResult:
    """Result of output validation."""

    is_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    confidence_penalty: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "confidence_penalty": round(self.confidence_penalty, 3),
        }


# ─── JSON Validation ─────────────────────────────────────────────────────────


def validate_json_response(
    content: str,
    expected_fields: list[str] | None = None,
) -> tuple[dict[str, Any] | None, ValidationResult]:
    """Validate and parse a JSON response from the LLM.

    Returns:
        Tuple of (parsed_dict or None, validation_result)
    """
    result = ValidationResult(is_valid=True)

    # Try to extract JSON from the response (may have markdown code fences)
    cleaned = content.strip()
    if cleaned.startswith("```"):
        # Remove code fences
        lines = cleaned.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        cleaned = "\n".join(lines)

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as e:
        result.is_valid = False
        result.errors.append(f"Invalid JSON: {e}")
        return None, result

    if not isinstance(data, dict):
        result.is_valid = False
        result.errors.append(f"Expected JSON object, got {type(data).__name__}")
        return None, result

    # Check required fields
    if expected_fields:
        for field_name in expected_fields:
            if field_name not in data:
                result.is_valid = False
                result.errors.append(f"Missing required field: {field_name}")

    return data, result


# ─── Score Validation ────────────────────────────────────────────────────────


def validate_score(
    score: Any,
    field_name: str,
    min_val: float = 0.0,
    max_val: float = 9.0,
) -> tuple[float, ValidationResult]:
    """Validate a numeric score is within expected range."""
    result = ValidationResult(is_valid=True)

    if score is None:
        result.is_valid = False
        result.errors.append(f"{field_name} is None")
        return 0.0, result

    try:
        val = float(score)
    except (ValueError, TypeError):
        result.is_valid = False
        result.errors.append(f"{field_name} is not numeric: {score}")
        return 0.0, result

    if val < min_val or val > max_val:
        result.is_valid = False
        result.errors.append(f"{field_name} out of range: {val} (expected {min_val}-{max_val})")
        val = max(min_val, min(max_val, val))

    return round(val, 1), result


def validate_confidence(confidence: Any, field_name: str = "confidence") -> tuple[float, ValidationResult]:
    """Validate a confidence score is between 0.0 and 1.0."""
    return validate_score(confidence, field_name, 0.0, 1.0)


# ─── Hallucination Detection ─────────────────────────────────────────────────


def detect_hallucinated_scores(
    data: dict[str, Any],
    transcript: str,
) -> ValidationResult:
    """Detect scores that seem hallucinated or inconsistent with the transcript.

    Checks for:
    - Scores without evidence
    - Suspiciously uniform scores across dimensions
    - High scores for very short transcripts
    - Evidence that doesn't reference the transcript
    """
    result = ValidationResult(is_valid=True)

    word_count = len(transcript.split()) if transcript else 0

    # Check for very short transcript with high scores
    if word_count < 20:
        for field_name in ["score", "grammar_score", "vocabulary_score", "fluency_score"]:
            val = data.get(field_name)
            if val is not None and float(val) > 7.0:
                result.warnings.append(
                    f"High score ({val}) for very short transcript ({word_count} words)"
                )
                result.confidence_penalty += 0.15

    # Check for suspiciously uniform scores
    scores = []
    for key in ["score", "grammar_score", "vocabulary_score", "fluency_score",
                 "pronunciation_score", "coherence_score", "confidence_score"]:
        val = data.get(key)
        if val is not None:
            scores.append(float(val))

    if len(scores) >= 3:
        score_range = max(scores) - min(scores)
        if score_range < 0.3 and len(scores) >= 4:
            result.warnings.append(
                f"Scores are suspiciously uniform (range={score_range:.1f})"
            )
            result.confidence_penalty += 0.1

    # Check evidence references transcript
    evidence_summary = data.get("evidence_summary", "")
    if evidence_summary and word_count > 10:
        # Simple check: evidence should reference some words from transcript
        transcript_words = set(transcript.lower().split())
        evidence_words = set(evidence_summary.lower().split())
        overlap = transcript_words & evidence_words
        if len(overlap) < 3 and word_count > 20:
            result.warnings.append(
                f"Evidence summary has low overlap with transcript ({len(overlap)} shared words)"
            )
            result.confidence_penalty += 0.05

    return result


# ─── Consistency Checks ──────────────────────────────────────────────────────


def check_dimension_consistency(
    scores: dict[str, float],
) -> ValidationResult:
    """Check that dimension scores are internally consistent.

    Detects anomalies like:
    - Very high grammar but very low vocabulary (unusual)
    - Very high fluency but very low coherence (unusual)
    - Score patterns that don't match IELTS expectations
    """
    result = ValidationResult(is_valid=True)

    if len(scores) < 3:
        return result

    all_scores = list(scores.values())
    max_score = max(all_scores)
    min_score = min(all_scores)
    spread = max_score - min_score

    # Check for extreme spread
    if spread > 4.0:
        result.warnings.append(
            f"Very large score spread: {spread:.1f} (max={max_score:.1f}, min={min_score:.1f})"
        )
        result.confidence_penalty += 0.1

    # Check specific known patterns
    grammar = scores.get("grammar", scores.get("grammar_score", 0))
    vocabulary = scores.get("vocabulary", scores.get("vocabulary_score", 0))
    fluency = scores.get("fluency", scores.get("fluency_score", 0))
    coherence = scores.get("coherence", scores.get("coherence_score", 0))

    # High grammar but very low vocabulary is unusual
    if grammar > 7.0 and vocabulary < 4.0:
        result.warnings.append("Unusual: high grammar but low vocabulary")
        result.confidence_penalty += 0.05

    # High fluency but very low coherence is unusual
    if fluency > 7.0 and coherence < 4.0:
        result.warnings.append("Unusual: high fluency but low coherence")
        result.confidence_penalty += 0.05

    return result


# ─── Repair Logic ────────────────────────────────────────────────────────────


def repair_output(
    data: dict[str, Any],
    dimension: str,
    transcript: str,
) -> dict[str, Any]:
    """Attempt to repair common output issues.

    Fixes:
    - Missing optional fields with defaults
    - Score clamping to valid range
    - Missing evidence_summary
    """
    repaired = dict(data)

    # Ensure required fields exist with defaults
    defaults = {
        "score": 5.0,
        "confidence": 0.5,
        "evidence_summary": "Analysis completed with limited evidence.",
        "strongest_aspect": "N/A",
        "weakest_aspect": "N/A",
        "suggestions": ["Practice speaking regularly to improve"],
    }

    for key, default_val in defaults.items():
        if key not in repaired or repaired[key] is None:
            repaired[key] = default_val

    # Clamp scores
    if "score" in repaired:
        repaired["score"] = max(0.0, min(9.0, float(repaired["score"])))
    if "confidence" in repaired:
        repaired["confidence"] = max(0.0, min(1.0, float(repaired["confidence"])))

    # Ensure suggestions is a list
    if "suggestions" in repaired and not isinstance(repaired["suggestions"], list):
        repaired["suggestions"] = [str(repaired["suggestions"])]

    # Dimension-specific repairs
    if dimension == "fluency":
        for key in ["wpm", "articulation_rate", "pause_count", "filler_count", "false_starts"]:
            if key not in repaired:
                repaired[key] = 0
        if "speech_rate_variance" not in repaired:
            repaired["speech_rate_variance"] = 0.2

    elif dimension == "grammar":
        for key in ["error_types", "error_count", "complex_sentence_ratio", "tense_accuracy"]:
            if key not in repaired:
                repaired[key] = [] if key == "error_types" else 0.0

    elif dimension == "vocabulary":
        for key in ["ttr", "hapax_ratio", "advanced_word_pct", "unique_word_count", "repeated_words"]:
            if key not in repaired:
                repaired[key] = [] if key == "repeated_words" else 0.0

    elif dimension == "pronunciation":
        for key in ["stress_score", "intonation_score", "problem_phonemes"]:
            if key not in repaired:
                repaired[key] = [] if key == "problem_phonemes" else 0.0

    elif dimension == "coherence":
        for key in ["relevance_score", "cohesion_devices_used", "topic_development", "logical_flow"]:
            if key not in repaired:
                repaired[key] = [] if "devices" in key else "" if isinstance(defaults.get(key), str) else 0.0

    elif dimension == "confidence_delivery":
        for key in ["vocal_dynamism", "assertiveness", "hedge_ratio", "hesitation_count", "breakdown"]:
            if key not in repaired:
                repaired[key] = {} if key == "breakdown" else (0 if "count" in key else 0.0)

    return repaired
