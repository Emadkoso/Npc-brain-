"""Baseline 2: Reactive Greedy Agent — moves toward nearest visible goal/key/cache."""

from __future__ import annotations

import random

from sentience.types import DELTA_TO_ACTION, ActionType, NPCCommand, TileType, WorldObservation


class ReactiveAgent:
    name = "reactive"

    def __init__(self, seed: int = 0) -> None:
        self.rng = random.Random(seed)
        self.nodes_expanded_total = 0

    def reset_episode(self) -> None:
        self.nodes_expanded_total = 0

    def step(self, obs: WorldObservation) -> NPCCommand:
        visible_map = {(c.x, c.y): c for c in obs.visible_cells}
        target = None
        for ttype in (TileType.GOAL.value, TileType.KEY.value, TileType.CACHE.value):
            cands = [(c.x, c.y) for c in obs.visible_cells if c.tile_type == ttype]
            if cands:
                target = min(cands, key=lambda c: abs(c[0] - obs.position[0]) + abs(c[1] - obs.position[1]))
                break

        if target is not None:
            dx = 1 if target[0] > obs.position[0] else (-1 if target[0] < obs.position[0] else 0)
            dy = 1 if target[1] > obs.position[1] else (-1 if target[1] < obs.position[1] else 0)
            for cand_delta in ((dx, 0), (0, dy)):
                if cand_delta == (0, 0):
                    continue
                nxt = (obs.position[0] + cand_delta[0], obs.position[1] + cand_delta[1])
                cell = visible_map.get(nxt)
                if cell is None or cell.tile_type != TileType.WALL.value:
                    return NPCCommand(
                        action=DELTA_TO_ACTION[cand_delta],
                        target=nxt,
                        intent_reason="greedy_visible_target",
                        confidence=0.5,
                        stress=0.0,
                        is_escaping_stuck=False,
                        algorithm_used="GREEDY",
                    )

        # Otherwise pick any non-wall neighbor
        passable = []
        for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            nxt = (obs.position[0] + dx, obs.position[1] + dy)
            cell = visible_map.get(nxt)
            if cell is None or cell.tile_type not in (TileType.WALL.value, TileType.PIT.value):
                passable.append((dx, dy))
        if passable:
            delta = self.rng.choice(passable)
            return NPCCommand(
                action=DELTA_TO_ACTION[delta],
                target=(obs.position[0] + delta[0], obs.position[1] + delta[1]),
                intent_reason="greedy_wander",
                confidence=0.3,
                stress=0.0,
                is_escaping_stuck=False,
                algorithm_used="GREEDY",
            )
        return NPCCommand(
            action=ActionType.WAIT,
            target=obs.position,
            intent_reason="wait",
            confidence=0.2,
            stress=0.0,
            is_escaping_stuck=False,
            algorithm_used="WAIT",
        )
