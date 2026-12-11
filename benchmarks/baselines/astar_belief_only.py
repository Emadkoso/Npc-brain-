"""Baseline 6: A* + Belief Only — no deception detection, no homeostasis, no anti-stuck."""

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

    def reset_episode(self) -> None:
        self.beliefs = BeliefStore(self.budget)
        self.navigator.reset_episode()
        self.naive_claimed_goal = None
        self.nodes_expanded_total = 0

    def step(self, obs: WorldObservation) -> NPCCommand:
        self.beliefs.update_from_observation(obs.step, obs.visible_cells)

        # Naively trusts any sign claim without verification!
        for c in obs.visible_cells:
            if c.sign_claim is not None and c.sign_claim.kind == "goal":
                self.naive_claimed_goal = (c.sign_claim.x, c.sign_claim.y)

        # Find real goal if seen, else naive claimed goal
        goals = [coord for coord, b in self.beliefs.cells.items() if b.tile_type == TileType.GOAL.value]
        target = goals[0] if goals else self.naive_claimed_goal

        if target is not None:
            res = self.navigator.plan(
                start=obs.position,
                goal=target,
                belief_store=self.beliefs,
                step=obs.step,
                has_key=obs.has_key,
            )
            self.nodes_expanded_total += res.nodes_expanded
            if res.path and len(res.path) >= 2:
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
