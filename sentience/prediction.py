"""Prediction error calculation, cause attribution, and bounded adaptive learning."""

from __future__ import annotations

import json
from collections import deque
from pathlib import Path
from typing import Deque, Dict, Optional, Set

from sentience.types import (
    ActionType,
    Coord,
    PredictionErrorResult,
    PredictionRecord,
    TileType,
)


class PredictionEngine:
    """Tracks per-tick action predictions, evaluates outcomes, and adapts costs safely."""

    MAX_HAZARD_COST = 50.0
    MAX_CRACK_COST = 30.0

    def __init__(
        self,
        log_path: Optional[str] = None,
        max_error_history: int = 500,
        max_adjustments_per_cause_per_episode: int = 1,
    ) -> None:
        self.pending: Optional[PredictionRecord] = None
        self.learned_hazard_cost: float = 5.0
        self.learned_crack_cost: float = 3.0
        self.max_error_history = max_error_history
        self.max_adjustments_per_cause_per_episode = max_adjustments_per_cause_per_episode
        self.adjustments_this_episode: Dict[str, int] = {}
        maxlen = max_error_history if max_error_history > 0 else None
        self.errors_history: Deque[PredictionErrorResult] = deque(maxlen=maxlen)
        self.total_errors_recorded: int = 0
        self.total_nonzero_errors: int = 0
        self.log_path = Path(log_path) if log_path else None
        if self.log_path is not None:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)

    @property
    def adjusted_causes_this_episode(self) -> Set[str]:
        """Backward-compatible view of causes adjusted in the current episode."""
        return set(self.adjustments_this_episode.keys())

    def reset_episode(self) -> None:
        self.pending = None
        self.adjustments_this_episode.clear()

    def record_prediction(
        self,
        step: int,
        action: ActionType,
        current_pos: Coord,
        expected_pos: Coord,
        expected_passable: bool,
        expected_damage: float = 0.0,
        used_source: Optional[str] = None,
        expected_confidence: float = 0.8,
    ) -> None:
        self.pending = PredictionRecord(
            step=step,
            action=action,
            current_pos=current_pos,
            expected_pos=expected_pos,
            expected_passable=expected_passable,
            expected_damage=expected_damage,
            used_source=used_source,
            expected_confidence=expected_confidence,
        )

    def evaluate_observation(
        self,
        step: int,
        actual_pos: Coord,
        last_action_event: str,
        actual_damage: float,
        observed_tile: Optional[str] = None,
    ) -> Optional[PredictionErrorResult]:
        if self.pending is None:
            return None

        pred = self.pending
        self.pending = None

        pos_mismatch = actual_pos != pred.expected_pos
        dmg_diff = max(0.0, actual_damage - pred.expected_damage)

        cause = "none"
        error_val = 0.0

        if pos_mismatch and (last_action_event == "blocked" or observed_tile in (TileType.WALL.value, TileType.GATE.value, TileType.DOOR.value)):
            if pred.used_source is not None:
                cause = "source_error"
            else:
                cause = "belief_error"
            error_val = 1.0
        elif dmg_diff > 0.5:
            cause = "cost_error"
            error_val = min(1.0, dmg_diff / 10.0)
        elif pos_mismatch and pred.action not in (ActionType.WAIT, ActionType.INTERACT):
            cause = "belief_error"
            error_val = 0.8

        repaired_param: Optional[str] = None
        adj_count = self.adjustments_this_episode.get(cause, 0)
        if cause != "none" and adj_count < self.max_adjustments_per_cause_per_episode:
            if cause == "belief_error":
                repaired_param = "cell_confidence"
                self.adjustments_this_episode[cause] = adj_count + 1
            elif cause == "cost_error":
                if last_action_event == "crack":
                    new_cost = min(self.MAX_CRACK_COST, max(self.learned_crack_cost, actual_damage + 1.0))
                    if new_cost > self.learned_crack_cost:
                        self.learned_crack_cost = new_cost
                        repaired_param = "learned_crack_cost"
                        self.adjustments_this_episode[cause] = adj_count + 1
                else:
                    new_cost = min(self.MAX_HAZARD_COST, max(self.learned_hazard_cost, actual_damage + 1.0))
                    if new_cost > self.learned_hazard_cost:
                        self.learned_hazard_cost = new_cost
                        repaired_param = "learned_hazard_cost"
                        self.adjustments_this_episode[cause] = adj_count + 1
            elif cause == "source_error":
                repaired_param = "source_trust"
                self.adjustments_this_episode[cause] = adj_count + 1

        result = PredictionErrorResult(
            step=step,
            prediction_error=error_val,
            cause=cause,
            expected_pos=pred.expected_pos,
            actual_pos=actual_pos,
            expected_damage=pred.expected_damage,
            actual_damage=actual_damage,
            source_id=pred.used_source,
            repaired_param=repaired_param,
        )
        self.errors_history.append(result)
        self.total_errors_recorded += 1
        if cause != "none":
            self.total_nonzero_errors += 1

        if self.log_path is not None:
            with self.log_path.open("a", encoding="utf-8") as f:
                f.write(
                    json.dumps(
                        {
                            "step": result.step,
                            "prediction_error": result.prediction_error,
                            "cause": result.cause,
                            "expected_pos": list(result.expected_pos),
                            "actual_pos": list(result.actual_pos),
                            "expected_damage": result.expected_damage,
                            "actual_damage": result.actual_damage,
                            "source_id": result.source_id,
                            "repaired_param": result.repaired_param,
                        }
                    )
                    + "\n"
                )

        return result
