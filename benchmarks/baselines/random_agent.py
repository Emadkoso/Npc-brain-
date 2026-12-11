"""Baseline 1: Random Agent."""

from __future__ import annotations

import random

from sentience.types import ActionType, NPCCommand, WorldObservation


class RandomAgent:
    name = "random"

    def __init__(self, seed: int = 0) -> None:
        self.rng = random.Random(seed)
        self.actions = [ActionType.MOVE_N, ActionType.MOVE_S, ActionType.MOVE_E, ActionType.MOVE_W]
        self.nodes_expanded_total = 0

    def reset_episode(self) -> None:
        self.nodes_expanded_total = 0

    def step(self, obs: WorldObservation) -> NPCCommand:
        act = self.rng.choice(self.actions)
        return NPCCommand(
            action=act,
            target=None,
            intent_reason="random",
            confidence=0.25,
            stress=0.0,
            is_escaping_stuck=False,
            algorithm_used="RANDOM",
            nodes_expanded=0,
        )
