"""Baseline 6: A* + Belief Only — energy-aware & replans on rule changes, but NO deception detection, homeostasis, or anti-stuck."""

from __future__ import annotations

import random

from sentience.beliefs import BeliefStore
from sentience.navigator import Navigator
from sentience.types import DELTA_TO_ACTION, ActionType, BudgetConfig, Coord, NPCCommand, TileType, WorldObservation


class AStarBeliefOnlyAgent:
    name = "astar_belief_only"

    def __init__(self, seed: int = 0, max_nodes: int = 200) -> None:
        self.rng = random.Random(seed)
        self.budget = BudgetConfig(max_nodes_expanded_per_tick=max_nodes)
        self.beliefs = BeliefStore(self.budget)
        self.navigator = Navigator(self.budget)
        self.naive_claimed_goal: Coord | None = None
        self.nodes_expanded_total = 0
        self.consecutive_failures = 0
        self._relay_activated_seen = False

    def reset_episode(self) -> None:
        self.beliefs = BeliefStore(self.budget)
        self.navigator.reset_episode()
        self.naive_claimed_goal = None
        self.nodes_expanded_total = 0
        self.consecutive_failures = 0
        self._relay_activated_seen = False

    def _rules_changed(self) -> bool:
        return self.beliefs.boundary_changed

    def step(self, obs: WorldObservation) -> NPCCommand:
        self.beliefs.update_from_observation(obs.step, obs.visible_cells)

        # If a relay is now active, re-open belief on gates so agent re-verifies them
        any_relay_active = any(b.tile_type == TileType.RELAY.value and b.relay_active for b in self.beliefs.cells.values())
        if any_relay_active and not self._relay_activated_seen:
            self._relay_activated_seen = True
            for b in self.beliefs.cells.values():
                if b.tile_type == TileType.GATE.value:
                    b.gate_open = True
            self.navigator.cached_path = None

        # Rule-change replanning: invalidate cached path on boundary/gate change
        if self._rules_changed():
            self.navigator.cached_path = None
            self.beliefs.acknowledge_boundary_change()

        # Naively trusts any sign claim without verification (core difference vs SENTIENCE)
        for c in obs.visible_cells:
            if c.sign_claim is not None and c.sign_claim.kind == "goal":
                self.naive_claimed_goal = (c.sign_claim.x, c.sign_claim.y)

        # Energy-aware target selection
        caches = [coord for coord, b in self.beliefs.cells.items() if b.tile_type == TileType.CACHE.value]
        keys = [coord for coord, b in self.beliefs.cells.items() if b.tile_type == TileType.KEY.value]
        goals = [coord for coord, b in self.beliefs.cells.items() if b.tile_type == TileType.GOAL.value]
        closed_gates = [coord for coord, b in self.beliefs.cells.items() if b.tile_type == TileType.GATE.value and not b.gate_open]
        relays = [coord for coord, b in self.beliefs.cells.items() if b.tile_type == TileType.RELAY.value and not b.relay_active]

        target = None
        if obs.energy < 35.0 and caches:
            target = min(caches, key=lambda c: abs(c[0] - obs.position[0]) + abs(c[1] - obs.position[1]))
        elif not obs.has_key and keys:
            target = min(keys, key=lambda c: abs(c[0] - obs.position[0]) + abs(c[1] - obs.position[1]))
        elif goals:
            target = goals[0]
        elif closed_gates and relays:
            target = relays[0]
        else:
            target = self.naive_claimed_goal

        # Energy-aware hazard multiplier (naive fixed cost + emergency avoidance)
        hazard_mult = 5.0 if obs.energy < 15.0 else 1.5

        if target is not None:
            res = self.navigator.plan(
                start=obs.position,
                goal=target,
                belief_store=self.beliefs,
                step=obs.step,
                has_key=obs.has_key,
                hazard_cost=5.0,
                crack_cost=3.0,
                hazard_multiplier=hazard_mult,
                force_replan=(self.consecutive_failures >= 2),
            )
            self.nodes_expanded_total += res.nodes_expanded
            if res.path and len(res.path) >= 2:
                self.consecutive_failures = 0
                nxt = res.path[1]
                d = (nxt[0] - obs.position[0], nxt[1] - obs.position[1])
                return NPCCommand(
                    action=DELTA_TO_ACTION[d],
                    target=nxt,
                    intent_reason="belief_only_astar",
                    confidence=0.6,
                    stress=0.0,
                    is_escaping_stuck=False,
                    algorithm_used="A*",
                    nodes_expanded=res.nodes_expanded,
                )
            else:
                self.consecutive_failures += 1

        bfs = self.navigator.find_frontier_bfs(obs.position, self.beliefs, has_key=obs.has_key, step=obs.step)
        self.nodes_expanded_total += bfs.nodes_expanded
        if bfs.path and len(bfs.path) >= 2:
            nxt = bfs.path[1]
            d = (nxt[0] - obs.position[0], nxt[1] - obs.position[1])
            return NPCCommand(
                action=DELTA_TO_ACTION[d],
                target=nxt,
                intent_reason="belief_only_frontier",
                confidence=0.4,
                stress=0.0,
                is_escaping_stuck=False,
                algorithm_used="BFS",
                nodes_expanded=bfs.nodes_expanded,
            )

        return NPCCommand(
            action=ActionType.WAIT,
            target=obs.position,
            intent_reason="belief_only_wait",
            confidence=0.2,
            stress=0.0,
            is_escaping_stuck=False,
            algorithm_used="WAIT",
        )
