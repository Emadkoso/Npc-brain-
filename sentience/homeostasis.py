"""Operational homeostasis variables for SENTIENCE NPCs.

These are strictly engineering control variables (not subjective feelings).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class HomeostasisState:
    energy: float = 100.0
    max_energy: float = 100.0
    stress: float = 0.0
    confidence: float = 0.7
    uncertainty: float = 0.5
    memory_pressure: float = 0.0
    goal_progress: float = 0.0

    @property
    def energy_ratio(self) -> float:
        if self.max_energy <= 0:
            return 0.0
        return max(0.0, min(1.0, self.energy / self.max_energy))


class HomeostasisController:
    """Maintains operational internal state and modulates planning costs/priorities."""

    def __init__(self, max_energy: float = 100.0) -> None:
        self.state = HomeostasisState(energy=max_energy, max_energy=max_energy)

    def update(
        self,
        energy: float,
        last_event: str,
        last_damage: float,
        belief_ratio: float,
        unknown_ratio: float,
        goal_progress: float,
        prediction_error: float = 0.0,
    ) -> HomeostasisState:
        self.state.energy = max(0.0, energy)
        self.state.memory_pressure = max(0.0, min(1.0, belief_ratio))
        self.state.uncertainty = max(0.0, min(1.0, 0.85 * unknown_ratio + 0.3 * prediction_error))
        self.state.goal_progress = max(0.0, min(1.0, goal_progress))

        # Stress increases on damage, blocked moves, low energy, or prediction errors; decays otherwise
        stress_delta = -0.06
        if last_damage > 0:
            stress_delta += min(0.35, 0.12 + last_damage / max(1.0, self.state.max_energy))
        if last_event == "blocked":
            stress_delta += 0.15
        if self.state.energy_ratio < 0.3:
            stress_delta += 0.12
        if prediction_error > 0.3:
            stress_delta += 0.10 * prediction_error
        self.state.stress = max(0.0, min(1.0, self.state.stress + stress_delta))

        # Confidence rises on smooth progress, falls on errors/blocks/damage
        conf_delta = 0.03
        if last_event in ("blocked", "hazard", "crack", "trap"):
            conf_delta = -0.12
        elif prediction_error > 0.3:
            conf_delta = -0.08
        elif last_event in ("picked_key", "unlocked_door", "collected_cache", "goal_reached"):
            conf_delta = 0.12
        self.state.confidence = max(0.05, min(0.98, self.state.confidence + conf_delta))

        return self.state

    def hazard_multiplier(self, documented_hazard_damage: float = 0.0) -> float:
        if documented_hazard_damage >= self.state.energy and documented_hazard_damage > 0:
            return 25.0
        mult = 1.0
        if self.state.energy_ratio < 0.3:
            mult *= 2.0
        if self.state.stress > 0.8:
            mult *= 1.5
        return mult

    def should_prefer_explore(self) -> bool:
        return self.state.uncertainty > 0.7

    def needs_consolidation(self) -> bool:
        return self.state.memory_pressure > 0.8

    def recommended_blacklist_ttl(self, base_ttl: int = 5) -> int:
        if self.state.stress > 0.8:
            return int(base_ttl * 2)
        return base_ttl

    def recommended_relay_consecutive_max(self, base_max: int = 3) -> int:
        if self.state.stress > 0.8:
            return max(1, base_max - 1)
        return base_max
