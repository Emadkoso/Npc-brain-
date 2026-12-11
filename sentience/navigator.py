"""Budgeted A* and BFS frontier navigator for SENTIENCE."""

from __future__ import annotations

import heapq
from collections import deque
from dataclasses import dataclass
from typing import Deque, Dict, List, Optional, Set, Tuple

from sentience.anti_stuck import AntiStuckMonitor
from sentience.beliefs import BeliefStore
from sentience.types import BudgetConfig, Coord, TileType

_WALL_VAL = TileType.WALL.value
_PIT_VAL = TileType.PIT.value
_DOOR_VAL = TileType.DOOR.value
_GATE_VAL = TileType.GATE.value
_HAZARD_VAL = TileType.HAZARD.value


@dataclass
class PlanResult:
    path: Optional[List[Coord]]
    nodes_expanded: int
    replanned: bool
    info_loss: bool
    algorithm: str = "A*"


class Navigator:
    """A* pathfinder with node/replan budgets, O(1) cache lookup, and BFS frontier exploration."""

    DIRS: Tuple[Coord, ...] = ((0, -1), (0, 1), (1, 0), (-1, 0))

    def __init__(self, budget: Optional[BudgetConfig] = None) -> None:
        self.budget = budget or BudgetConfig()
        self.cached_path: Optional[List[Coord]] = None
        self._cached_index: Dict[Coord, int] = {}
        self.cached_goal: Optional[Coord] = None
        self.last_plan_step: int = -999
        self.replans_per_episode: int = 0
        self.info_loss_decisions: int = 0
        self.total_nodes_expanded: int = 0

    def reset_episode(self) -> None:
        self.cached_path = None
        self._cached_index.clear()
        self.cached_goal = None
        self.last_plan_step = -999
        self.replans_per_episode = 0
        self.info_loss_decisions = 0
        self.total_nodes_expanded = 0

    def _set_cached_path(self, path: Optional[List[Coord]]) -> None:
        self.cached_path = path
        if path is not None:
            self._cached_index = {c: i for i, c in enumerate(path)}
        else:
            self._cached_index.clear()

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
        if anti_stuck is not None and anti_stuck.blacklist and anti_stuck.is_blacklisted(coord, step):
            return 100.0
        cell = belief_store.cells.get(coord)
        if cell is None:
            return 1.25  # Slight preference for known safe cells over unknown unless exploring
        cost = 1.0
        if cell.tile_type == _HAZARD_VAL or cell.overlay == "fire":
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
        # Check cache validity in O(1)
        if (
            not force_replan
            and not belief_store.boundary_changed
            and self.cached_path is not None
            and self.cached_goal == goal
            and (step - self.last_plan_step) < self.budget.re_plan_interval
        ):
            idx = self._cached_index.get(start)
            if idx is not None and idx + 1 < len(self.cached_path):
                nxt = self.cached_path[idx + 1]
                if belief_store.is_passable(nxt, has_key=has_key):
                    if anti_stuck is None or not anti_stuck.is_blacklisted(nxt, step):
                        return PlanResult(
                            path=self.cached_path[idx:],
                            nodes_expanded=0,
                            replanned=False,
                            info_loss=False,
                            algorithm="A*",
                        )

        # Run budgeted A*
        self.replans_per_episode += 1
        self.last_plan_step = step
        self.cached_goal = goal

        max_nodes = 10_000_000 if self.budget.unbounded else self.budget.max_nodes_expanded_per_tick
        gx, gy = goal
        sx, sy = start
        start_h = float(abs(sx - gx) + abs(sy - gy))

        open_heap: List[Tuple[float, float, Coord]] = [(start_h, 0.0, start)]
        heappush = heapq.heappush
        heappop = heapq.heappop
        came_from: Dict[Coord, Coord] = {}
        g_score: Dict[Coord, float] = {start: 0.0}
        closed: Set[Coord] = set()
        cells = belief_store.cells
        has_blacklist = anti_stuck is not None and bool(anti_stuck.blacklist)
        dirs = self.DIRS
        crack_mult = min(3.0, hazard_multiplier)

        nodes_expanded = 0
        best_partial: Coord = start
        best_h: float = start_h
        info_loss = False

        while open_heap:
            if nodes_expanded >= max_nodes:
                info_loss = True
                self.info_loss_decisions += 1
                break

            _, curr_g, curr = heappop(open_heap)
            if curr in closed:
                continue
            closed.add(curr)
            nodes_expanded += 1

            cx, cy = curr
            curr_h = float(abs(cx - gx) + abs(cy - gy))
            if curr_h < best_h and curr != start:
                best_h = curr_h
                best_partial = curr

            if curr == goal:
                path = self._reconstruct(came_from, curr)
                self._set_cached_path(path)
                self.total_nodes_expanded += nodes_expanded
                return PlanResult(path=path, nodes_expanded=nodes_expanded, replanned=True, info_loss=False, algorithm="A*")

            for dx, dy in dirs:
                nxt = (cx + dx, cy + dy)
                if nxt in closed:
                    continue

                cell = cells.get(nxt)
                if cell is not None:
                    t = cell.tile_type
                    if t == _WALL_VAL or t == _PIT_VAL:
                        continue
                    if t == _DOOR_VAL and not has_key:
                        continue
                    if t == _GATE_VAL and not cell.gate_open:
                        continue
                    step_cost = 1.0
                    if t == _HAZARD_VAL or cell.overlay == "fire":
                        dmg = cell.observed_damage if cell.observed_damage > 0 else hazard_cost
                        step_cost += dmg * hazard_multiplier
                    elif cell.overlay == "crack":
                        step_cost += crack_cost * crack_mult
                    elif cell.overlay == "trap":
                        step_cost += 12.0 * hazard_multiplier
                else:
                    step_cost = 1.25

                if has_blacklist and anti_stuck.is_blacklisted(nxt, step):  # type: ignore[union-attr]
                    step_cost = 100.0

                tentative_g = curr_g + step_cost
                if tentative_g < g_score.get(nxt, float("inf")):
                    came_from[nxt] = curr
                    g_score[nxt] = tentative_g
                    f_val = tentative_g + abs(nxt[0] - gx) + abs(nxt[1] - gy)
                    heappush(open_heap, (f_val, tentative_g, nxt))

        self.total_nodes_expanded += nodes_expanded
        if info_loss and best_partial != start:
            partial_path = self._reconstruct(came_from, best_partial)
            self._set_cached_path(partial_path)
            return PlanResult(path=partial_path, nodes_expanded=nodes_expanded, replanned=True, info_loss=True, algorithm="A*")

        self._set_cached_path(None)
        return PlanResult(path=None, nodes_expanded=nodes_expanded, replanned=True, info_loss=info_loss, algorithm="A*")

    def find_frontier_bfs(
        self,
        start: Coord,
        belief_store: BeliefStore,
        has_key: bool = False,
        anti_stuck: Optional[AntiStuckMonitor] = None,
        step: int = 0,
        max_nodes: Optional[int] = None,
    ) -> PlanResult:
        """BFS to nearest unvisited/unknown frontier cell within node budget."""
        if max_nodes is None:
            max_nodes = 10_000_000 if self.budget.unbounded else self.budget.max_nodes_expanded_per_tick
        q: Deque[Coord] = deque([start])
        came_from: Dict[Coord, Coord] = {}
        visited: Set[Coord] = {start}
        nodes = 0
        cells = belief_store.cells
        has_blacklist = anti_stuck is not None and bool(anti_stuck.blacklist)
        dirs = self.DIRS

        while q and nodes < max_nodes:
            curr = q.popleft()
            cx, cy = curr
            nodes += 1
            for dx, dy in dirs:
                nxt = (cx + dx, cy + dy)
                if nxt in visited:
                    continue
                if has_blacklist and anti_stuck.is_blacklisted(nxt, step):  # type: ignore[union-attr]
                    continue
                cell = cells.get(nxt)
                if cell is None:
                    came_from[nxt] = curr
                    path = self._reconstruct(came_from, nxt)
                    self.total_nodes_expanded += nodes
                    return PlanResult(path=path, nodes_expanded=nodes, replanned=True, info_loss=False, algorithm="BFS")
                t = cell.tile_type
                passable = True
                if t == _WALL_VAL or t == _PIT_VAL:
                    passable = False
                elif t == _DOOR_VAL:
                    passable = has_key
                elif t == _GATE_VAL:
                    passable = bool(cell.gate_open) if cell.gate_open is not None else False
                if passable:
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
