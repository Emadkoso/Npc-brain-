"""Baseline 3: Rule-Based FSM Agent (seek_goal, avoid_wall, replan, energy_check, wait)."""

from __future__ import annotations

import random

from sentience.types import DELTA_TO_ACTION, ActionType, NPCCommand, TileType, WorldObservation


class FSMAgent:
    name = "fsm"

    def __init__(self, seed: int = 0) -> None:
        self.rng = random.Random(seed)
        self.state = "seek_goal"
        self.last_dir = (1, 0)
        self.nodes_expanded_total = 0

    def reset_episode(self) -> None:
        self.state = "seek_goal"
        self.last_dir = (1, 0)
        self.nodes_expanded_total = 0

    def step(self, obs: WorldObservation) -> NPCCommand:
        visible_map = {(c.x, c.y): c for c in obs.visible_cells}
        if obs.energy < 5.0:
            self.state = "wait"
        elif obs.last_action_event == "blocked":
            self.state = "replan"
        else:
            self.state = "seek_goal"

        if self.state == "wait":
            return NPCCommand(
                action=ActionType.WAIT,
                target=obs.position,
                intent_reason="fsm_wait_low_energy",
                confidence=0.2,
                stress=0.5,
                is_escaping_stuck=False,
                algorithm_used="FSM",
            )

        # Seek visible cache (when low energy), key, or goal
        priorities = [TileType.GOAL.value, TileType.KEY.value]
        if obs.energy < 40.0:
            priorities = [TileType.CACHE.value] + priorities

        for ttype in priorities:
            if ttype == TileType.KEY.value and obs.has_key:
                continue
            cands = [(c.x, c.y) for c in obs.visible_cells if c.tile_type == ttype]
            if cands:
                goal = min(cands, key=lambda c: abs(c[0] - obs.position[0]) + abs(c[1] - obs.position[1]))
                dx = 1 if goal[0] > obs.position[0] else (-1 if goal[0] < obs.position[0] else 0)
                dy = 1 if goal[1] > obs.position[1] else (-1 if goal[1] < obs.position[1] else 0)
                for d in ((dx, 0), (0, dy)):
                    if d != (0, 0):
                        nxt = (obs.position[0] + d[0], obs.position[1] + d[1])
                        c = visible_map.get(nxt)
                        if c and c.tile_type not in (TileType.WALL.value, TileType.HAZARD.value, TileType.PIT.value):
                            if c.tile_type == TileType.GATE.value and not c.gate_open:
                                continue
                            self.last_dir = d
                            return NPCCommand(
                                action=DELTA_TO_ACTION[d],
                                target=nxt,
                                intent_reason=f"fsm_seek_{ttype}",
                                confidence=0.6,
                                stress=0.1,
                                is_escaping_stuck=False,
                                algorithm_used="FSM",
                            )

        # Replan / fallback: try all 4 directions rotating away from blocked dir
        dirs = [(1, 0), (0, 1), (-1, 0), (0, -1)]
        if self.state == "replan":
            idx = dirs.index(self.last_dir) if self.last_dir in dirs else 0
            dirs = dirs[idx + 1 :] + dirs[: idx + 1]

        for d in dirs:
            nxt = (obs.position[0] + d[0], obs.position[1] + d[1])
            c = visible_map.get(nxt)
            if c and c.tile_type not in (TileType.WALL.value, TileType.PIT.value, TileType.HAZARD.value):
                if c.tile_type == TileType.GATE.value and not c.gate_open:
                    continue
                self.last_dir = d
                return NPCCommand(
                    action=DELTA_TO_ACTION[d],
                    target=nxt,
                    intent_reason=f"fsm_{self.state}",
                    confidence=0.4,
                    stress=0.2,
                    is_escaping_stuck=False,
                    algorithm_used="FSM",
                )

        return NPCCommand(
            action=ActionType.WAIT,
            target=obs.position,
            intent_reason="fsm_wait",
            confidence=0.2,
            stress=0.5,
            is_escaping_stuck=False,
            algorithm_used="FSM",
        )
