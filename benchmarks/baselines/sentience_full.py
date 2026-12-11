"""Baseline 7: SENTIENCE Full Agent wrapper."""

from __future__ import annotations

from sentience.brain import NPCBrain
from sentience.types import BudgetConfig, NPCCommand, WorldObservation


class SentienceFullAgent:
    name = "sentience_full"

    def __init__(self, seed: int = 0, max_nodes: int = 200, max_energy: float = 100.0) -> None:
        self.brain = NPCBrain(
            seed=seed,
            max_energy=max_energy,
            budget=BudgetConfig(max_nodes_expanded_per_tick=max_nodes),
        )

    @property
    def nodes_expanded_total(self) -> int:
        return self.brain.navigator.total_nodes_expanded

    def reset_episode(self, max_energy: float = 100.0) -> None:
        self.brain.reset_episode(max_energy=max_energy)

    def step(self, obs: WorldObservation) -> NPCCommand:
        return self.brain.step(obs)
