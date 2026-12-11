"""Budgeted A* and BFS frontier navigator for SENTIENCE."""

from __future__ import annotations

import heapq
from collections import deque
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

from sentience.anti_stuck import AntiStuckMonitor
from sentience.beliefs import BeliefStore
from sentience.types import BudgetConfig, Coord, TileType


@dataclass
class PlanResult:
    path: Optional[List[Coord]]
    nodes_expanded: int
    replanned: bool
    info_loss: bool
    algorithm: str = "A*"


class Navigator:
    """A* pathfinder with node/replan budgets, cache invalidation, and BFS frontier exploration."""

    DIRS: Tuple[Coord, ...] = ((0, -1), (0, 1), (1, 0), (-1, 0))

    def __init__(self, budget: Optional[BudgetConfig] = None) -> None:
        self.budget = budget or BudgetConfig()
        self.cached_path: Optional[List[Coord]] = None
        self.cached_goal: Optional[Coord] = None
        self.last_plan_step: int = -999
        self.replans_per_episode: int = 0
        self.info_loss_decisions: int = 0
        self.total_nodes_expanded: int = 0

    def reset_episode(self) -> None:
        self.cached_path = None
        self.cached_goal = None
        self.last_plan_step = -999
        self.replans_per_episode = 0
        self.info_loss_decisions = 0
        self.total_nodes_expanded = 0

    def _cell_cost(
        self,
        coord: Coord,
        belief_store: BeliefStore,
        hazard_cost: float,
        crack_cost: float,
        hazard_multiplier: float,
        anti_stuck: Optional[AntiStuckMonitor],
        step: int,
    ) -> float:
        if anti_stuck is not None and anti_stuck.is_blacklisted(coord, step):
            return 100.0
        cell = belief_store.get(coord)
        if cell is None:
            return 1.25  # Slight preference for known safe cells over unknown unless exploring
        cost = 1.0
        if cell.tile_type == TileType.HAZARD.value or cell.overlay == "fire":
            dmg = cell.observed_damage if cell.observed_damage > 0 else hazard_cost
            cost += dmg * hazard_multiplier
        elif cell.overlay == "crack":
            cost += crack_cost * min(3.0, hazard_multiplier)
        elif cell.overlay == "trap":
            cost += 12.0 * hazard_multiplier
        return cost

    def plan(
        self,
        start: Coord,
        goal: Coord,
        belief_store: BeliefStore,
        step: int,
        has_key: bool = False,
        hazard_cost: float = 5.0,
        crack_cost: float = 3.0,
        hazard_multiplier: float = 1.0,
        anti_stuck: Optional[AntiStuckMonitor] = None,
        force_replan: bool = False,
    ) -> PlanResult:
        # Check cache validity
        if (
            not force_replan
            and not belief_store.boundary_changed
            and self.cached_path is not None
            and self.cached_goal == goal
            and (step - self.last_plan_step) < self.budget.re_plan_interval
            and start in self.cached_path
        ):
            idx = self.cached_path.index(start)
            sub = self.cached_path[idx:]
            if len(sub) >= 2 and belief_store.is_passable(sub[1], has_key=has_key):
                if anti_stuck is None or not anti_stuck.is_blacklisted(sub[1], step):
                    return PlanResult(path=sub, nodes_expanded=0, replanned=False, info_loss=False, algorithm="A*")

        # Run budgeted A*
        self.replans_per_episode += 1
        self.last_plan_step = step
        self.cached_goal = goal

        max_nodes = 10_000_000 if self.budget.unbounded else self.budget.max_nodes_expanded_per_tick

        def h(c: Coord) -> float:
            return float(abs(c[0] - goal[0]) + abs(c[1] - goal[1]))

        open_heap: List[Tuple[float, float, Coord]] = []
        heapq.heappush(open_heap, (h(start), 0.0, start))
        came_from: Dict[Coord, Coord] = {}
        g_score: Dict[Coord, float] = {start: 0.0}
        closed: Set[Coord] = set()

        nodes_expanded = 0
        best_partial: Coord = start
        best_h: float = h(start)
        info_loss = False

        while open_heap:
            if nodes_expanded >= max_nodes:
                info_loss = True
                self.info_loss_decisions += 1
                break

            _, curr_g, curr = heapq.heappop(open_heap)
            if curr in closed:
                continue
            closed.add(curr)
            nodes_expanded += 1

            curr_h = h(curr)
            if curr_h < best_h and curr != start:
                best_h = curr_h
                best_partial = curr

            if curr == goal:
                path = self._reconstruct(came_from, curr)
                self.cached_path = path
                self.total_nodes_expanded += nodes_expanded
                return PlanResult(path=path, nodes_expanded=nodes_expanded, replanned=True, info_loss=False, algorithm="A*")

            for dx, dy in self.DIRS:
                nxt = (curr[0] + dx, curr[1] + dy)
                if nxt in closed:
                    continue
                if nxt != goal and not belief_store.is_passable(nxt, has_key=has_key):
                    continue
                if nxt == goal and not belief_store.is_passable(nxt, has_key=has_key):
                    # Goal itself might be a door if key not held, or wall
                    continue

                step_cost = self._cell_cost(
                    nxt, belief_store, hazard_cost, crack_cost, hazard_multiplier, anti_stuck, step
                )
                tentative_g = curr_g + step_cost
                if tentative_g < g_score.get(nxt, float("inf")):
                    came_from[nxt] = curr
                    g_score[nxt] = tentative_g
                    f_val = tentative_g + h(nxt)
                    heapq.heappush(open_heap, (f_val, tentative_g, nxt))

        self.total_nodes_expanded += nodes_expanded
        if info_loss and best_partial != start:
            partial_path = self._reconstruct(came_from, best_partial)
            self.cached_path = partial_path
            return PlanResult(path=partial_path, nodes_expanded=nodes_expanded, replanned=True, info_loss=True, algorithm="A*")

        self.cached_path = None
        return PlanResult(path=None, nodes_expanded=nodes_expanded, replanned=True, info_loss=info_loss, algorithm="A*")

    def find_frontier_bfs(
        self,
        start: Coord,
        belief_store: BeliefStore,
        has_key: bool = False,
        anti_stuck: Optional[AntiStuckMonitor] = None,
        step: int = 0,
        max_nodes: int = 120,
    ) -> PlanResult:
        """BFS to nearest unvisited/unknown frontier cell."""
        q: Deque[Coord] = deque([start])
        came_from: Dict[Coord, Coord] = {}
        visited: Set[Coord] = {start}
        nodes = 0

        while q and nodes < max_nodes:
            curr = q.popleft()
            nodes += 1
            for dx, dy in self.DIRS:
                nxt = (curr[0] + dx, curr[1] + dy)
                if nxt in visited:
                    continue
                if anti_stuck is not None and anti_stuck.is_blacklisted(nxt, step):
                    continue
                cell = belief_store.get(nxt)
                if cell is None:
                    # Found unknown frontier!
                    came_from[nxt] = curr
                    path = self._reconstruct(came_from, nxt)
                    self.total_nodes_expanded += nodes
                    return PlanResult(path=path, nodes_expanded=nodes, replanned=True, info_loss=False, algorithm="BFS")
                if belief_store.is_passable(nxt, has_key=has_key):
                    visited.add(nxt)
                    came_from[nxt] = curr
                    q.append(nxt)

        self.total_nodes_expanded += nodes
        return PlanResult(path=None, nodes_expanded=nodes, replanned=True, info_loss=False, algorithm="BFS")

    @staticmethod
    def _reconstruct(came_from: Dict[Coord, Coord], current: Coord) -> List[Coord]:
        path = [current]
        while current in came_from:
            current = came_from[current]
            path.append(current)
        path.reverse()
        return path
