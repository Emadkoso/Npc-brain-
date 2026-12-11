"""Baseline 4: Behavior Tree Agent (Sequence/Selector)."""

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

        # Selector 1: Collect cache if energy < 50
        if obs.energy < 50.0:
            caches = [(c.x, c.y) for c in obs.visible_cells if c.tile_type == TileType.CACHE.value]
            if caches:
                cmd = self._move_toward(obs.position, caches[0], visible_map, "bt_seek_cache")
                if cmd is not None:
                    return cmd

        # Selector 2: Seek visible goal or key
        for ttype in (TileType.KEY.value, TileType.GOAL.value):
            if ttype == TileType.KEY.value and obs.has_key:
                continue
            cands = [(c.x, c.y) for c in obs.visible_cells if c.tile_type == ttype]
            if cands:
                cmd = self._move_toward(obs.position, cands[0], visible_map, f"bt_seek_{ttype}")
                if cmd is not None:
                    return cmd

        # Selector 3: Explore unvisited safe neighbor
        unvisited = []
        fallback = []
        for d in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            nxt = (obs.position[0] + d[0], obs.position[1] + d[1])
            c = visible_map.get(nxt)
            if c and c.tile_type not in (TileType.WALL.value, TileType.PIT.value, TileType.HAZARD.value):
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
                intent_reason="bt_backtrack",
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

    def _move_toward(self, pos, target, visible_map, reason):
        dx = 1 if target[0] > pos[0] else (-1 if target[0] < pos[0] else 0)
        dy = 1 if target[1] > pos[1] else (-1 if target[1] < pos[1] else 0)
        for d in ((dx, 0), (0, dy)):
            if d == (0, 0):
                continue
            nxt = (pos[0] + d[0], pos[1] + d[1])
            c = visible_map.get(nxt)
            if c and c.tile_type not in (TileType.WALL.value, TileType.PIT.value, TileType.HAZARD.value):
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
