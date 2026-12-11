"""Baseline 5: A* Oracle — full hidden map knowledge (unfair upper bound)."""

from __future__ import annotations

import heapq
from typing import Dict, List, Optional, Tuple

from sentience.types import DELTA_TO_ACTION, ActionType, Coord, NPCCommand, TileType, WorldObservation


class AStarOracleAgent:
    name = "astar_oracle"

    def __init__(self, seed: int = 0, max_nodes: int = 200) -> None:
        self.env = None
        self.max_nodes = max_nodes
        self.nodes_expanded_total = 0

    def set_oracle_env(self, env) -> None:
        self.env = env

    def reset_episode(self) -> None:
        self.nodes_expanded_total = 0

    def step(self, obs: WorldObservation) -> NPCCommand:
        if self.env is None or not self.env.goals:
            return NPCCommand(
                action=ActionType.WAIT,
                target=obs.position,
                intent_reason="oracle_no_goal",
                confidence=1.0,
                stress=0.0,
                is_escaping_stuck=False,
                algorithm_used="ORACLE_A*",
            )

        target = min(self.env.goals, key=lambda g: abs(g[0] - obs.position[0]) + abs(g[1] - obs.position[1]))
        if not obs.has_key and self.env.keys and self.env.doors:
            target = min(self.env.keys, key=lambda k: abs(k[0] - obs.position[0]) + abs(k[1] - obs.position[1]))

        path, nodes = self._astar(obs.position, target, obs.has_key)
        self.nodes_expanded_total += nodes
        if path and len(path) >= 2:
            nxt = path[1]
            d = (nxt[0] - obs.position[0], nxt[1] - obs.position[1])
            return NPCCommand(
                action=DELTA_TO_ACTION[d],
                target=nxt,
                intent_reason="oracle_optimal_path",
                confidence=1.0,
                stress=0.0,
                is_escaping_stuck=False,
                algorithm_used="ORACLE_A*",
                nodes_expanded=nodes,
            )

        return NPCCommand(
            action=ActionType.WAIT,
            target=obs.position,
            intent_reason="oracle_wait",
            confidence=0.5,
            stress=0.0,
            is_escaping_stuck=False,
            algorithm_used="ORACLE_A*",
            nodes_expanded=nodes,
        )

    def _astar(self, start: Coord, goal: Coord, has_key: bool) -> Tuple[Optional[List[Coord]], int]:
        def h(c: Coord) -> float:
            return float(abs(c[0] - goal[0]) + abs(c[1] - goal[1]))

        heap = [(h(start), 0.0, start)]
        came_from: Dict[Coord, Coord] = {}
        g_score: Dict[Coord, float] = {start: 0.0}
        closed = set()
        nodes = 0

        while heap and nodes < self.max_nodes:
            _, cg, curr = heapq.heappop(heap)
            if curr in closed:
                continue
            closed.add(curr)
            nodes += 1
            if curr == goal:
                path = [curr]
                while curr in came_from:
                    curr = came_from[curr]
                    path.append(curr)
                path.reverse()
                return path, nodes

            for dx, dy in ((0, -1), (0, 1), (1, 0), (-1, 0)):
                nxt = (curr[0] + dx, curr[1] + dy)
                if nxt in closed:
                    continue
                tt = self.env.grid.get(nxt, TileType.WALL.value)
                if tt in (TileType.WALL.value, TileType.PIT.value):
                    continue
                if tt == TileType.DOOR.value and not has_key:
                    continue
                if tt == TileType.GATE.value and not self.env.gates_open.get(nxt, False):
                    continue
                cost = 1.0 + (self.env.hazard_damage.get(nxt, 5.0) if tt == TileType.HAZARD.value else 0.0)
                tg = cg + cost
                if tg < g_score.get(nxt, float("inf")):
                    came_from[nxt] = curr
                    g_score[nxt] = tg
                    heapq.heappush(heap, (tg + h(nxt), tg, nxt))
        return None, nodes
