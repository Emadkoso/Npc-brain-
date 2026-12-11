"""Dynamic Self-Model (sigma_t) for tracking empirical NPC performance and calibration."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Deque, Dict, Tuple


@dataclass
class ScenarioStats:
    episodes: int = 0
    successes: int = 0
    total_steps_on_success: int = 0


class SelfModel:
    """Tracks scenario success rates, stuck/escape stats, deception recall, and Brier calibration."""

    def __init__(self, max_prediction_outcomes: int = 2000) -> None:
        self.scenarios: Dict[str, ScenarioStats] = {}
        self.stuck_events_count: int = 0
        self.escape_successes_count: int = 0
        self.deception_detected_count: int = 0
        self.deception_encountered_count: int = 0
        self.false_trust_count: int = 0
        self.max_prediction_outcomes = max_prediction_outcomes
        maxlen = max_prediction_outcomes if max_prediction_outcomes > 0 else None
        self.prediction_outcomes: Deque[Tuple[float, bool]] = deque(maxlen=maxlen)
        # Exact cumulative counters preserved across ring-buffer evictions
        self.total_prediction_count: int = 0
        self.total_prediction_correct: int = 0
        self.total_brier_sum: float = 0.0

    def record_prediction_outcome(self, predicted_prob: float, actual_success: bool) -> None:
        p = max(0.0, min(1.0, predicted_prob))
        self.prediction_outcomes.append((p, actual_success))
        self.total_prediction_count += 1
        if (p >= 0.5) == actual_success:
            self.total_prediction_correct += 1
        y = 1.0 if actual_success else 0.0
        self.total_brier_sum += (p - y) ** 2

    def record_episode(
        self,
        scenario: str,
        success: bool,
        steps: int,
        stuck_events: int,
        escape_successes: int,
        deceptions_detected: int,
        deceptions_encountered: int,
        false_trust: int,
    ) -> None:
        st = self.scenarios.setdefault(scenario, ScenarioStats())
        st.episodes += 1
        if success:
            st.successes += 1
            st.total_steps_on_success += steps

        self.stuck_events_count += stuck_events
        self.escape_successes_count += escape_successes
        self.deception_detected_count += deceptions_detected
        self.deception_encountered_count += deceptions_encountered
        self.false_trust_count += false_trust

    def brier_score(self) -> float:
        if self.total_prediction_count == 0:
            return 0.0
        return self.total_brier_sum / self.total_prediction_count

    def prediction_accuracy(self) -> float:
        if self.total_prediction_count == 0:
            return 1.0
        return self.total_prediction_correct / self.total_prediction_count

    def summary(self) -> Dict[str, object]:
        sr_per_scenario = {
            k: (v.successes / v.episodes if v.episodes > 0 else 0.0)
            for k, v in self.scenarios.items()
        }
        avg_steps = {
            k: (v.total_steps_on_success / v.successes if v.successes > 0 else 0.0)
            for k, v in self.scenarios.items()
        }
        escape_rate = (
            self.escape_successes_count / self.stuck_events_count
            if self.stuck_events_count > 0
            else 1.0
        )
        deception_recall = (
            self.deception_detected_count / self.deception_encountered_count
            if self.deception_encountered_count > 0
            else 1.0
        )
        return {
            "success_rate_per_scenario": sr_per_scenario,
            "avg_steps_per_goal": avg_steps,
            "stuck_events_count": self.stuck_events_count,
            "escape_success_rate": escape_rate,
            "deception_detected_count": self.deception_detected_count,
            "deception_encountered_count": self.deception_encountered_count,
            "deception_recall": deception_recall,
            "false_trust_count": self.false_trust_count,
            "prediction_accuracy": self.prediction_accuracy(),
            "confidence_calibration": self.brier_score(),
            "total_prediction_count": self.total_prediction_count,
            "retained_prediction_outcomes": len(self.prediction_outcomes),
        }
