"""Baseline 4: Behavior Tree Agent (Sequence/Selector with Energy-Aware & Fallback nodes)."""

from __future__ import annotations

import random

from sentience.types import DELTA_TO_ACTION, ActionType, NPCCommand, TileType, WorldObservation


class BehaviorTreeAgent:
    name = "behavior_tree"

    def __init__(self, seed: int = 0) -> None:
        self.rng = random.Random(seed)
        self.visited: set[tuple[int, int]] = set()
        self.nodes_expanded_total = 0

    def reset_episode(self) -> None:
        self.visited.clear()
        self.nodes_expanded_total = 0

    def step(self, obs: WorldObservation) -> NPCCommand:
        self.visited.add(obs.position)
        visible_map = {(c.x, c.y): c for c in obs.visible_cells}
        energy_ratio = obs.energy / max(1.0, obs.max_energy)

        # Selector 1: Energy-aware selector — collect cache if energy < 50% or energy_ratio < 0.2
        if obs.energy < 50.0 or energy_ratio < 0.2:
            caches = [(c.x, c.y) for c in obs.visible_cells if c.tile_type == TileType.CACHE.value]
            if caches:
                target = min(caches, key=lambda c: abs(c[0] - obs.position[0]) + abs(c[1] - obs.position[1]))
                cmd = self._move_toward(obs.position, target, visible_map, "bt_seek_cache", avoid_hazards=True)
                if cmd is not None:
                    return cmd

        # Selector 2: Seek visible key or goal
        for ttype in (TileType.KEY.value, TileType.GOAL.value):
            if ttype == TileType.KEY.value and obs.has_key:
                continue
            cands = [(c.x, c.y) for c in obs.visible_cells if c.tile_type == ttype]
            if cands:
                target = min(cands, key=lambda c: abs(c[0] - obs.position[0]) + abs(c[1] - obs.position[1]))
                cmd = self._move_toward(obs.position, target, visible_map, f"bt_seek_{ttype}", avoid_hazards=(energy_ratio < 0.2))
                if cmd is not None:
                    return cmd

        # Selector 3: Explore unvisited safe neighbor, else fallback to any safe neighbor
        unvisited = []
        fallback = []
        for d in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            nxt = (obs.position[0] + d[0], obs.position[1] + d[1])
            c = visible_map.get(nxt)
            if c and c.tile_type not in (TileType.WALL.value, TileType.PIT.value, TileType.HAZARD.value):
                if c.tile_type == TileType.GATE.value and not c.gate_open:
                    continue
                if nxt not in self.visited:
                    unvisited.append((d, nxt))
                else:
                    fallback.append((d, nxt))

        if unvisited:
            d, nxt = self.rng.choice(unvisited)
            return NPCCommand(
                action=DELTA_TO_ACTION[d],
                target=nxt,
                intent_reason="bt_explore_unvisited",
                confidence=0.5,
                stress=0.1,
                is_escaping_stuck=False,
                algorithm_used="BT",
            )
        if fallback:
            d, nxt = self.rng.choice(fallback)
            return NPCCommand(
                action=DELTA_TO_ACTION[d],
                target=nxt,
                intent_reason="bt_fallback_explore",
                confidence=0.3,
                stress=0.2,
                is_escaping_stuck=False,
                algorithm_used="BT",
            )
        return NPCCommand(
            action=ActionType.WAIT,
            target=obs.position,
            intent_reason="bt_wait",
            confidence=0.1,
            stress=0.4,
            is_escaping_stuck=False,
            algorithm_used="BT",
        )

    def _move_toward(self, pos, target, visible_map, reason, avoid_hazards: bool = True):
        dx = 1 if target[0] > pos[0] else (-1 if target[0] < pos[0] else 0)
        dy = 1 if target[1] > pos[1] else (-1 if target[1] < pos[1] else 0)
        for d in ((dx, 0), (0, dy)):
            if d == (0, 0):
                continue
            nxt = (pos[0] + d[0], pos[1] + d[1])
            c = visible_map.get(nxt)
            if c and c.tile_type not in (TileType.WALL.value, TileType.PIT.value):
                if avoid_hazards and c.tile_type == TileType.HAZARD.value:
                    continue
                if c.tile_type == TileType.GATE.value and not c.gate_open:
                    continue
                return NPCCommand(
                    action=DELTA_TO_ACTION[d],
                    target=nxt,
                    intent_reason=reason,
                    confidence=0.6,
                    stress=0.1,
                    is_escaping_stuck=False,
                    algorithm_used="BT",
                )
        return None
