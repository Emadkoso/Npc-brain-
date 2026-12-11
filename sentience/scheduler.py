"""Configurable staggered tick scheduler for multi-NPC performance scaling.

This scheduler does NOT silently degrade cognitive fidelity: developers opt in
explicitly to stagger heavy full-replan / belief-update ticks across N frames
while keeping every NPC's fast local execution and safety checks responsive.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

from sentience.brain import NPCBrain
from sentience.types import NPCCommand, WorldObservation


@dataclass
class ScheduledStepStats:
    total_npcs: int
    full_cognitive_updates: int
    cached_executions: int


class StaggeredScheduler:
    """Distributes full cognitive updates across `stagger_groups` buckets.

    - When `stagger_groups <= 1`: every NPC runs a full `brain.step(obs)` every tick.
    - When `stagger_groups > 1`: on tick `t`, NPCs in bucket `(idx % stagger_groups) == (t % stagger_groups)`
      run a full `brain.step(obs)`. Non-scheduled NPCs reuse their navigator's cached path if valid
      and safe, falling back to a full `brain.step(obs)` automatically whenever an event
      (`blocked`, `hazard`, `trap`, `crack`, `goal_reached`) or damage occurs.
    """

    CRITICAL_EVENTS = {"blocked", "hazard", "trap", "crack", "picked_key", "unlocked_door", "goal_reached"}

    def __init__(self, stagger_groups: int = 1) -> None:
        self.stagger_groups = max(1, int(stagger_groups))
        self._npcs: Dict[str, NPCBrain] = {}
        self._order: List[str] = []

    def register(self, npc_id: str, brain: NPCBrain) -> None:
        if npc_id not in self._npcs:
            self._order.append(npc_id)
        self._npcs[npc_id] = brain

    def unregister(self, npc_id: str) -> None:
        if npc_id in self._npcs:
            del self._npcs[npc_id]
            self._order = [nid for nid in self._order if nid != npc_id]

    def get(self, npc_id: str) -> NPCBrain:
        return self._npcs[npc_id]

    def step_all(
        self,
        observations: Dict[str, WorldObservation],
        tick: int,
    ) -> Tuple[Dict[str, NPCCommand], ScheduledStepStats]:
        commands: Dict[str, NPCCommand] = {}
        full_count = 0
        cached_count = 0
        active_bucket = tick % self.stagger_groups

        for idx, npc_id in enumerate(self._order):
            obs = observations.get(npc_id)
            if obs is None:
                continue
            brain = self._npcs[npc_id]
            must_run_full = (
                self.stagger_groups == 1
                or (idx % self.stagger_groups) == active_bucket
                or obs.last_damage > 0.0
                or obs.last_action_event in self.CRITICAL_EVENTS
                or brain.navigator.cached_path is None
            )
            if must_run_full:
                commands[npc_id] = brain.step(obs)
                full_count += 1
            else:
                # Fast-path cached continuation via navigator without dropping safety
                commands[npc_id] = brain.step_cached_fast(obs)
                cached_count += 1

        return commands, ScheduledStepStats(
            total_npcs=len(commands),
            full_cognitive_updates=full_count,
            cached_executions=cached_count,
        )
