"""
Smart Aggregation Layer for IELTS Band Score Calculation.

This module handles:
- Weighted band score calculation from dimension scores
- Score calibration to IELTS-like distribution
- Dynamic weight adjustment based on confidence
- Consistency checks between dimensions
- Score inflation prevention
"""

import statistics
from dataclasses import dataclass, field


@dataclass
class DimensionWeight:
    """Weight configuration for a scoring dimension."""
    name: str
    base_weight: float  # 0.0-1.0, summed to 1.0
    min_score: float = 0.0
    max_score: float = 9.0
    confidence_threshold: float = 0.5
    ielts_multiplier: float = 1.0  # IELTS-specific adjustment


@dataclass
class AggregationConfig:
    """Configuration for the aggregation engine."""
    # Base weights (sum to 1.0)
    weights: dict[str, DimensionWeight] = field(default_factory=lambda: {
        "pronunciation": DimensionWeight(
            name="pronunciation",
            base_weight=0.20,
            ielts_multiplier=1.0,
        ),
        "fluency": DimensionWeight(
            name="fluency",
            base_weight=0.20,
            ielts_multiplier=1.0,
        ),
        "grammar": DimensionWeight(
            name="grammar",
            base_weight=0.20,
            ielts_multiplier=1.0,
        ),
        "vocabulary": DimensionWeight(
            name="vocabulary",
            base_weight=0.20,
            ielts_multiplier=1.0,
        ),
        "coherence": DimensionWeight(
            name="coherence",
            base_weight=0.15,
            ielts_multiplier=1.0,
        ),
        "confidence": DimensionWeight(
            name="confidence",
            base_weight=0.05,
            ielts_multiplier=0.8,  # Lower weight in official IELTS
        ),
    })
    # Calibration settings
    enable_calibration: bool = True
    target_mean: float = 6.0  # IELTS-like mean
    target_std: float = 1.2   # IELTS-like spread
    min_band: float = 0.0
    max_band: float = 9.0
    # Consistency settings
    max_dimension_gap: float = 2.5  # Max gap between any two dimensions
    consistency_penalty: float = 0.25
    # Inflation prevention
    max_boost: float = 0.5  # Max upward adjustment
    min_penalty: float = -0.3  # Max downward adjustment


@dataclass
class DimensionScore:
    """Score for a single dimension."""
    name: str
    raw_score: float
    confidence: float
    reasoning: str = ""


@dataclass
class AggregationResult:
    """Result of the aggregation process."""
    band_score: float
    dimensions: list[DimensionScore]
    effective_weights: dict[str, float]
    adjustments: list[str]
    consistency_score: float
    calibration_applied: bool
    raw_band: float
    final_band: float
    cefr_level: str
    warnings: list[str] = field(default_factory=list)


class BandScoreCalculator:
    """Calculate IELTS band scores with calibration and consistency checks."""

    def __init__(self, config: AggregationConfig | None = None):
        self.config = config or AggregationConfig()

    def calculate(
        self,
        dimension_scores: list[DimensionScore],
        user_history_mean: float | None = None,
    ) -> AggregationResult:
        """
        Calculate the final IELTS band score from dimension scores.

        Args:
            dimension_scores: List of DimensionScore for each dimension
            user_history_mean: Optional user's historical mean score for calibration

        Returns:
            AggregationResult with band score and metadata
        """
        adjustments: list[str] = []
        warnings: list[str] = []

        # Step 1: Calculate effective weights based on confidence
        effective_weights = self._calculate_effective_weights(dimension_scores)
        adjustments.append("Adjusted weights based on confidence")

        # Step 2: Calculate raw weighted score
        raw_band = self._weighted_average(dimension_scores, effective_weights)

        # Step 3: Apply consistency penalty if dimensions are inconsistent
        consistency_score = self._check_consistency(dimension_scores)
        consistency_penalty = 0.0
        if consistency_score < 0.7:
            consistency_penalty = self.config.consistency_penalty * (1.0 - consistency_score)
            adjustments.append(
                f"Consistency penalty: -{consistency_penalty:.2f} "
                f"(gap: {self._get_max_gap(dimension_scores):.2f})"
            )

        # Step 4: Apply calibration
        calibrated_band = raw_band - consistency_penalty
        calibration_applied = False
        if self.config.enable_calibration:
            calibrated_band = self._calibrate_score(
                calibrated_band, user_history_mean
            )
            calibration_applied = True
            adjustments.append("Applied IELTS-like distribution calibration")

        # Step 5: Clamp to valid range
        final_band = max(
            self.config.min_band,
            min(self.config.max_band, calibrated_band),
        )

        # Step 6: Round to nearest 0.5 (IELTS convention)
        final_band = self._round_to_ielts_band(final_band)

        # Step 7: Validate
        if abs(final_band - raw_band) > self.config.max_boost + abs(self.config.min_penalty):
            warnings.append(
                f"Large score adjustment: {raw_band:.2f} → {final_band:.2f}"
            )

        # Step 8: Convert to CEFR level
        cefr_level = self._band_to_cefr(final_band)

        return AggregationResult(
            band_score=final_band,
            dimensions=dimension_scores,
            effective_weights=effective_weights,
            adjustments=adjustments,
            consistency_score=consistency_score,
            calibration_applied=calibration_applied,
            raw_band=raw_band,
            final_band=final_band,
            cefr_level=cefr_level,
            warnings=warnings,
        )

    def _calculate_effective_weights(
        self, dimension_scores: list[DimensionScore]
    ) -> dict[str, float]:
        """Adjust weights based on confidence in each dimension."""
        weights = {}
        total = 0.0

        for ds in dimension_scores:
            dw = self.config.weights.get(ds.name)
            if dw is None:
                continue

            # Reduce weight for low-confidence dimensions
            confidence_factor = max(0.3, ds.confidence)
            effective = dw.base_weight * confidence_factor
            weights[ds.name] = effective
            total += effective

        # Normalize weights to sum to 1.0
        if total > 0:
            for k in weights:
                weights[k] /= total

        return weights

    def _weighted_average(
        self,
        dimension_scores: list[DimensionScore],
        weights: dict[str, float],
    ) -> float:
        """Calculate weighted average of dimension scores."""
        total = 0.0
        weight_sum = 0.0

        for ds in dimension_scores:
            w = weights.get(ds.name, 0.0)
            total += ds.raw_score * w
            weight_sum += w

        return total / weight_sum if weight_sum > 0 else 0.0

    def _check_consistency(self, dimension_scores: list[DimensionScore]) -> float:
        """
        Check consistency between dimension scores.
        Returns 0.0-1.0 (1.0 = perfectly consistent).
        """
        if len(dimension_scores) < 2:
            return 1.0

        scores = [ds.raw_score for ds in dimension_scores]
        max_gap = max(scores) - min(scores)

        # Map gap to consistency score
        # gap of 0 = 1.0, gap of max_dimension_gap = 0.0
        if max_gap >= self.config.max_dimension_gap:
            return 0.0

        consistency = 1.0 - (max_gap / self.config.max_dimension_gap)
        return max(0.0, min(1.0, consistency))

    def _get_max_gap(self, dimension_scores: list[DimensionScore]) -> float:
        """Get the maximum gap between any two dimension scores."""
        if len(dimension_scores) < 2:
            return 0.0
        scores = [ds.raw_score for ds in dimension_scores]
        return max(scores) - min(scores)

    def _calibrate_score(
        self,
        raw_score: float,
        user_history_mean: float | None = None,
    ) -> float:
        """
        Calibrate score to follow IELTS-like distribution.
        Uses a sigmoid-like transformation centered on the target mean.
        """
        target = user_history_mean or self.config.target_mean

        # Apply gentle calibration (soft cap towards extremes)
        if raw_score > 8.0:
            # Reduce scores near the top
            excess = raw_score - 8.0
            reduction = excess * 0.3
            raw_score -= reduction
        elif raw_score < 4.0:
            # Boost scores near the bottom
            deficit = 4.0 - raw_score
            boost = deficit * 0.2
            raw_score += boost

        # Apply max boost/penalty limits
        adjustment = raw_score - target
        if adjustment > self.config.max_boost:
            raw_score = target + self.config.max_boost
        elif adjustment < self.config.min_penalty:
            raw_score = target + self.config.min_penalty

        return raw_score

    def _round_to_ielts_band(self, score: float) -> float:
        """Round to nearest 0.5 (IELTS convention)."""
        return round(score * 2) / 2

    def _band_to_cefr(self, band: float) -> str:
        """Convert IELTS band to CEFR level."""
        if band < 2.0:
            return "A1"
        elif band < 3.5:
            return "A2"
        elif band < 4.5:
            return "B1"
        elif band < 6.0:
            return "B2"
        elif band < 7.0:
            return "C1"
        else:
            return "C2"


class ScoreNormalizer:
    """Normalize scores across different evaluation sessions for consistency."""

    def __init__(self):
        self.session_scores: list[float] = []

    def add_session(self, band_score: float) -> None:
        """Add a session score to the normalization pool."""
        self.session_scores.append(band_score)

    def normalize(self, raw_score: float) -> float:
        """Normalize a score based on historical distribution."""
        if len(self.session_scores) < 10:
            return raw_score

        mean = statistics.mean(self.session_scores)
        std = statistics.stdev(self.session_scores)

        if std < 0.1:
            return raw_score

        # Z-score normalization
        z = (raw_score - mean) / std

        # Clamp z-score to reasonable range
        z = max(-3.0, min(3.0, z))

        # Convert back to IELTS scale
        normalized = mean + (z * std)
        return max(0.0, min(9.0, normalized))


class InflationDetector:
    """Detect and prevent score inflation patterns."""

    def __init__(self, max_consecutive_high: int = 3, high_threshold: float = 8.0):
        self.max_consecutive_high = max_consecutive_high
        self.high_threshold = high_threshold
        self.recent_scores: list[float] = []

    def check(self, score: float) -> tuple[float, list[str]]:
        """
        Check if a score is potentially inflated.
        Returns (adjusted_score, warnings).
        """
        warnings = []
        self.recent_scores.append(score)

        # Keep only recent scores
        if len(self.recent_scores) > 10:
            self.recent_scores = self.recent_scores[-10:]

        # Check for consecutive high scores
        consecutive = 0
        for s in reversed(self.recent_scores):
            if s >= self.high_threshold:
                consecutive += 1
            else:
                break

        if consecutive >= self.max_consecutive_high:
            # Apply deflation
            deflation = 0.25 * (consecutive - self.max_consecutive_high + 1)
            adjusted = max(0.0, score - deflation)
            warnings.append(
                f"Score deflated by {deflation:.2f} due to {consecutive} "
                f"consecutive high scores"
            )
            return adjusted, warnings

        return score, warnings
