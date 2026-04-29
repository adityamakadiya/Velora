"""Confidence Calibrator — ensures confidence scores match reality.

THE PROBLEM:
If your system says "90% confidence" but users edit the output 50% of the time,
your confidence scores are meaningless. Users will lose trust in the system
because "high confidence" outputs still require heavy editing.

THE SOLUTION:
Track the relationship between predicted confidence and actual user behavior.
Adjust scores based on historical accuracy.

This is what separates a production AI system from a demo.
"""

from collections import defaultdict
from typing import Optional


class ConfidenceCalibrator:
    """Calibrate confidence scores based on historical user feedback.

    Maintains a rolling window of predictions vs outcomes
    and adjusts future scores accordingly.

    Example:
        If the system predicts 0.85 confidence for blog posts
        but users edit 40% of them, the calibrator will learn
        to reduce blog post confidence scores by a factor.
    """

    def __init__(self):
        # Track predictions vs outcomes by (agent_type, task_type)
        # In production, this would be backed by PostgreSQL
        self._history: dict[str, list[dict]] = defaultdict(list)
        self._calibration_factors: dict[str, float] = {}

    def record_outcome(
        self,
        agent_type: str,
        task_type: str,
        predicted_confidence: float,
        was_approved: bool,
        was_edited: bool,
    ):
        """Record the outcome of a prediction for future calibration."""
        key = f"{agent_type}:{task_type}"

        # Determine actual "correctness"
        if was_approved and not was_edited:
            actual = 1.0  # Perfect output
        elif was_approved and was_edited:
            actual = 0.7  # Needed edits
        else:
            actual = 0.0  # Rejected

        self._history[key].append({
            "predicted": predicted_confidence,
            "actual": actual,
        })

        # Keep only last 100 records per key
        if len(self._history[key]) > 100:
            self._history[key] = self._history[key][-100:]

        # Recalculate calibration factor
        self._recalculate(key)

    def calibrate(
        self,
        raw_confidence: float,
        agent_type: str,
        task_type: str,
    ) -> float:
        """Adjust a raw confidence score based on historical calibration."""
        key = f"{agent_type}:{task_type}"
        factor = self._calibration_factors.get(key, 1.0)
        return min(1.0, max(0.0, raw_confidence * factor))

    def _recalculate(self, key: str):
        """Recalculate calibration factor from history."""
        history = self._history.get(key, [])
        if len(history) < 10:
            # Not enough data to calibrate
            self._calibration_factors[key] = 1.0
            return

        # Calculate average predicted vs average actual
        avg_predicted = sum(h["predicted"] for h in history) / len(history)
        avg_actual = sum(h["actual"] for h in history) / len(history)

        if avg_predicted > 0:
            # Factor: if we predict 0.85 but actual is 0.70,
            # factor = 0.70/0.85 = 0.82 → future scores reduced by 18%
            self._calibration_factors[key] = avg_actual / avg_predicted
        else:
            self._calibration_factors[key] = 1.0

    def get_stats(self) -> dict:
        """Get calibration stats for monitoring."""
        stats = {}
        for key, history in self._history.items():
            if not history:
                continue
            avg_predicted = sum(h["predicted"] for h in history) / len(history)
            avg_actual = sum(h["actual"] for h in history) / len(history)
            stats[key] = {
                "sample_size": len(history),
                "avg_predicted_confidence": round(avg_predicted, 3),
                "avg_actual_accuracy": round(avg_actual, 3),
                "calibration_factor": round(
                    self._calibration_factors.get(key, 1.0), 3
                ),
                "is_overconfident": avg_predicted > avg_actual + 0.1,
                "is_underconfident": avg_actual > avg_predicted + 0.1,
            }
        return stats
