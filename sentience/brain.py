"""NPCBrain: Main unified cognitive interface for SENTIENCE SDK.

Execution loop:
RECEIVE -> UNDERSTAND -> BELIEVE -> PLAN -> EXECUTE -> OBSERVE -> DETECT ERROR -> REPAIR -> VERIFY -> LEARN
"""

from __future__ import annotations

import json
import random
import sys
import time
from collections import deque
from pathlib import Path
from typing import Deque, List, Optional, Set, Tuple

from sentience.anti_stuck import AntiStuckMonitor
from sentience.beliefs import BeliefStore
from sentience.homeostasis import HomeostasisController
from sentience.meta import MetaMonitor
from sentience.navigator import Navigator
from sentience.prediction import PredictionEngine
from sentience.self_model import SelfModel
from sentience.types import (
    ACTION_DELTAS,
    DELTA_TO_ACTION,
    ActionType,
    BudgetConfig,
    Coord,
    NPCCommand,
    TileType,
    WorldObservation,
)


class NPCBrain:
    """Zero-dependency behavioral brain for game NPCs."""

    def __init__(
        self,
        seed: int = 0,
        max_energy: float = 100.0,
        budget: Optional[BudgetConfig] = None,
        decision_log_path: Optional[str] = None,
        prediction_log_path: Optional[str] = None,
        persist_trust: bool = True,
    ) -> None:
        self.rng = random.Random(seed)
        self.seed = seed
        self.budget = budget or BudgetConfig()
        self.persist_trust = persist_trust

        self.beliefs = BeliefStore(self.budget)
        self.homeostasis = HomeostasisController(max_energy=max_energy)
        self.navigator = Navigator(self.budget)
        self.anti_stuck = AntiStuckMonitor()
        err_cap = 0 if (self.budget.unbounded or self.budget.max_error_history <= 0) else self.budget.max_error_history
        out_cap = 0 if (self.budget.unbounded or self.budget.max_prediction_outcomes <= 0) else self.budget.max_prediction_outcomes
        self.prediction = PredictionEngine(log_path=prediction_log_path, max_error_history=err_cap)
        self.self_model = SelfModel(max_prediction_outcomes=out_cap)
        self.meta = MetaMonitor()

        self.decision_log_path = Path(decision_log_path) if decision_log_path else None
        if self.decision_log_path is not None:
            self.decision_log_path.parent.mkdir(parents=True, exist_ok=True)

        self.demoted_goals: Set[Coord] = set()
        self.last_energy: float = max_energy
        self.last_target: Optional[Coord] = None
        self.last_tick_time_ms: float = 0.0
        tick_cap = None if (self.budget.unbounded or self.budget.max_tick_history <= 0) else self.budget.max_tick_history
        self.tick_times_ms: Deque[float] = deque(maxlen=tick_cap)
        self.total_ticks: int = 0
        self._episode_false_trust: int = 0

    def reset_episode(self, max_energy: float = 100.0, preserve_sources: Optional[bool] = None) -> None:
        """Reset episode-local state while optionally preserving learned source trust and long-term learning."""
        keep = self.persist_trust if preserve_sources is None else preserve_sources
        saved_sources = self.beliefs.evidence.sources if keep else {}

        self.beliefs = BeliefStore(self.budget)
        if keep and saved_sources:
            self.beliefs.evidence.sources = saved_sources

        self.homeostasis = HomeostasisController(max_energy=max_energy)
        self.navigator.reset_episode()
        self.anti_stuck = AntiStuckMonitor()
        self.prediction.reset_episode()
        self.meta.reset_episode()
        self.demoted_goals.clear()
        self.last_energy = max_energy
        self.last_target = None
        self._episode_false_trust = 0

    def compute_local_unknown_ratio(self, obs: WorldObservation) -> float:
        """Compute local uncertainty over the local neighborhood around obs.position,
        strictly separated from global historical memory."""
        r = max(1, self.budget.local_uncertainty_radius)
        local_total = (2 * r + 1) ** 2
        px, py = obs.position
        cells = self.beliefs.cells
        if not cells:
            return 1.0

        # Choose faster scan: iterate local window if smaller than total cells, else iterate cells
        if len(cells) >= local_total:
            local_known = 0
            for dx in range(-r, r + 1):
                nx = px + dx
                for dy in range(-r, r + 1):
                    if (nx, dy) in cells:
                        local_known += 1
        else:
            local_known = 0
            for cx, cy in cells:
                if abs(cx - px) <= r and abs(cy - py) <= r:
                    local_known += 1

        if not obs.visible_cells and local_known == 0:
            return 1.0
        return max(0.0, min(1.0, 1.0 - (local_known / float(local_total))))

    def step(self, obs: WorldObservation) -> NPCCommand:
        t0 = time.perf_counter()

        # 1. RECEIVE & OBSERVE: Evaluate previous prediction against current observation
        obs_cell = None
        px, py = obs.position
        for c in obs.visible_cells:
            if c.x == px and c.y == py:
                obs_cell = c
                break
        observed_tile = obs_cell.tile_type if obs_cell else None
        pred_err = self.prediction.evaluate_observation(
            step=obs.step,
            actual_pos=obs.position,
            last_action_event=obs.last_action_event,
            actual_damage=obs.last_damage,
            observed_tile=observed_tile,
        )

        # 2. DETECT ERROR & REPAIR / LEARN
        err_val = 0.0
        source_err_signal = False
        if pred_err is not None:
            err_val = pred_err.prediction_error
            self.self_model.record_prediction_outcome(
                predicted_prob=self.homeostasis.state.confidence,
                actual_success=(pred_err.cause == "none"),
            )
            if pred_err.cause == "belief_error":
                self.beliefs.lower_confidence(pred_err.expected_pos, factor=0.5)
            elif pred_err.cause == "source_error" and pred_err.source_id:
                self.beliefs.evidence.contradict_source(pred_err.source_id)
                self._episode_false_trust += 1
                source_err_signal = True

        # 3. BELIEVE: Update BeliefStore from visible_cells only (never hidden map)
        b_stats = self.beliefs.update_from_observation(obs.step, obs.visible_cells)
        has_contradiction = b_stats["contradictions"] > 0
        has_source_contradiction = source_err_signal or (b_stats.get("source_contradictions", 0) > 0)

        # 4. UNDERSTAND: Update Homeostasis (local uncertainty separated from global memory)
        energy_drop = max(0.0, self.last_energy - obs.energy)
        self.last_energy = obs.energy
        unknown_ratio = self.compute_local_unknown_ratio(obs)
        goal_progress = 1.0 if obs.goal_reached else (0.5 if obs.has_key else 0.1)

        self.homeostasis.update(
            energy=obs.energy,
            last_event=obs.last_action_event,
            last_damage=obs.last_damage,
            belief_ratio=self.beliefs.memory_pressure(),
            unknown_ratio=unknown_ratio,
            goal_progress=goal_progress,
            prediction_error=err_val,
        )

        # Consolidation if memory pressure > 0.8
        if self.homeostasis.needs_consolidation():
            self.beliefs.consolidate(goal=obs.active_goal, keep_ratio=0.7)

        # Update Anti-Stuck
        blocked = obs.last_action_event == "blocked"
        self.anti_stuck.record_step(
            step=obs.step,
            position=obs.position,
            blocked=blocked,
            path_failed=False,
        )

        # 5. Subgoal Selection: key -> cache -> goal -> frontier -> unknown (O(1) via special_coords)
        subgoal_name, target_coord = self._select_subgoal(obs)

        # Check documented hazard damage
        hazard_dmg = self.prediction.learned_hazard_cost
        if target_coord is not None and (tc := self.beliefs.get(target_coord)) is not None:
            if tc.observed_damage > 0:
                hazard_dmg = max(hazard_dmg, tc.observed_damage)
        hazard_mult = self.homeostasis.hazard_multiplier(
            documented_hazard_damage=hazard_dmg if self.homeostasis.state.energy <= hazard_dmg else 0.0
        )

        # 6. PLAN: Budgeted A* or BFS
        plan_res = None
        if target_coord is not None:
            if target_coord == obs.position:
                return self._build_command(
                    action=ActionType.INTERACT,
                    target=target_coord,
                    intent_reason=f"interact_{subgoal_name}",
                    is_escaping=False,
                    algorithm="INTERACT",
                    nodes_expanded=0,
                    subgoal=subgoal_name,
                    info_loss=False,
                    t0=t0,
                    obs=obs,
                )

            plan_res = self.navigator.plan(
                start=obs.position,
                goal=target_coord,
                belief_store=self.beliefs,
                step=obs.step,
                has_key=obs.has_key,
                hazard_cost=self.prediction.learned_hazard_cost,
                crack_cost=self.prediction.learned_crack_cost,
                hazard_multiplier=hazard_mult,
                anti_stuck=self.anti_stuck,
            )

        astar_failed = target_coord is not None and (plan_res is None or plan_res.path is None or len(plan_res.path) < 2)

        # 7. META-AWARENESS (mu_t)
        est_steps = (
            abs(px - target_coord[0]) + abs(py - target_coord[1])
            if target_coord
            else 10
        )
        meta_int = self.meta.evaluate(
            is_stuck=self.anti_stuck.is_stuck(),
            has_contradiction=has_contradiction,
            astar_failed=astar_failed,
            energy=obs.energy,
            max_energy=obs.max_energy,
            energy_drop_rate=max(1.0, energy_drop),
            estimated_steps_to_goal=est_steps,
            confidence=self.homeostasis.state.confidence,
            has_source_contradiction=has_source_contradiction,
        )

        if meta_int.should_demote_goal and target_coord is not None:
            self.demoted_goals.add(target_coord)
            self.navigator.cached_path = None

        is_escaping = False
        if meta_int.should_activate_escape:
            ttl = self.homeostasis.recommended_blacklist_ttl(base_ttl=5)
            failed_next = self.last_target
            self.anti_stuck.trigger_escape(
                current_pos=obs.position,
                failed_target=failed_next,
                step=obs.step,
                ttl=ttl,
            )
            is_escaping = True

            bfs_res = self.navigator.find_frontier_bfs(
                start=obs.position,
                belief_store=self.beliefs,
                has_key=obs.has_key,
                anti_stuck=self.anti_stuck,
                step=obs.step,
            )
            if bfs_res.path is not None and len(bfs_res.path) >= 2:
                next_pos = bfs_res.path[1]
                action = DELTA_TO_ACTION.get((next_pos[0] - px, next_pos[1] - py), ActionType.WAIT)
                return self._build_command(
                    action=action,
                    target=next_pos,
                    intent_reason="escape_stuck_bfs_frontier",
                    is_escaping=True,
                    algorithm="ESCAPE",
                    nodes_expanded=bfs_res.nodes_expanded + (plan_res.nodes_expanded if plan_res else 0),
                    subgoal="frontier",
                    info_loss=False,
                    t0=t0,
                    obs=obs,
                )
            else:
                safe_neighbors = self._safe_neighbors(obs.position, obs.has_key, obs.step)
                if safe_neighbors:
                    next_pos = self.rng.choice(safe_neighbors)
                    action = DELTA_TO_ACTION[(next_pos[0] - px, next_pos[1] - py)]
                    return self._build_command(
                        action=action,
                        target=next_pos,
                        intent_reason="escape_stuck_random_safe",
                        is_escaping=True,
                        algorithm="ESCAPE",
                        nodes_expanded=(plan_res.nodes_expanded if plan_res else 0),
                        subgoal="escape",
                        info_loss=False,
                        t0=t0,
                        obs=obs,
                    )

        # Normal execution from A* path
        if plan_res is not None and plan_res.path is not None and len(plan_res.path) >= 2:
            next_pos = plan_res.path[1]
            action = DELTA_TO_ACTION.get((next_pos[0] - px, next_pos[1] - py), ActionType.WAIT)
            self.beliefs.acknowledge_boundary_change()
            return self._build_command(
                action=action,
                target=next_pos,
                intent_reason=f"navigate_to_{subgoal_name}",
                is_escaping=is_escaping,
                algorithm=plan_res.algorithm,
                nodes_expanded=plan_res.nodes_expanded,
                subgoal=subgoal_name,
                info_loss=plan_res.info_loss,
                t0=t0,
                obs=obs,
            )

        # Fallback: BFS to unknown frontier
        bfs_res = self.navigator.find_frontier_bfs(
            start=obs.position,
            belief_store=self.beliefs,
            has_key=obs.has_key,
            anti_stuck=self.anti_stuck,
            step=obs.step,
        )
        if bfs_res.path is not None and len(bfs_res.path) >= 2:
            next_pos = bfs_res.path[1]
            action = DELTA_TO_ACTION.get((next_pos[0] - px, next_pos[1] - py), ActionType.WAIT)
            self.beliefs.acknowledge_boundary_change()
            return self._build_command(
                action=action,
                target=next_pos,
                intent_reason="explore_unknown_frontier",
                is_escaping=is_escaping,
                algorithm="BFS",
                nodes_expanded=bfs_res.nodes_expanded + (plan_res.nodes_expanded if plan_res else 0),
                subgoal="frontier",
                info_loss=False,
                t0=t0,
                obs=obs,
            )

        # Safe neighbor or WAIT
        safe_neighbors = self._safe_neighbors(obs.position, obs.has_key, obs.step)
        if safe_neighbors:
            next_pos = self.rng.choice(safe_neighbors)
            action = DELTA_TO_ACTION[(next_pos[0] - px, next_pos[1] - py)]
            return self._build_command(
                action=action,
                target=next_pos,
                intent_reason="fallback_safe_step",
                is_escaping=is_escaping,
                algorithm="BFS",
                nodes_expanded=(plan_res.nodes_expanded if plan_res else 0),
                subgoal="unknown",
                info_loss=False,
                t0=t0,
                obs=obs,
            )

        return self._build_command(
            action=ActionType.WAIT,
            target=obs.position,
            intent_reason="wait_no_valid_move",
            is_escaping=is_escaping,
            algorithm="WAIT",
            nodes_expanded=(plan_res.nodes_expanded if plan_res else 0),
            subgoal="wait",
            info_loss=False,
            t0=t0,
            obs=obs,
        )

    def _select_subgoal(self, obs: WorldObservation) -> Tuple[str, Optional[Coord]]:
        """Select subgoal in priority: key -> cache -> goal -> frontier -> unknown (O(1) indexed)."""
        special = self.beliefs.special_coords
        demoted = self.demoted_goals
        px, py = obs.position

        def nearest(coords_iter) -> Optional[Coord]:
            best = None
            best_d = 10**9
            for c in coords_iter:
                if c in demoted:
                    continue
                d = abs(c[0] - px) + abs(c[1] - py)
                if d < best_d:
                    best_d = d
                    best = c
            return best

        caches_set = special[TileType.CACHE.value]
        keys_set = special[TileType.KEY.value] if not obs.has_key else ()
        goals_set = special[TileType.GOAL.value]

        # If energy is low and cache is known, prioritize cache
        if self.homeostasis.state.energy_ratio < 0.45 and caches_set:
            c = nearest(caches_set)
            if c is not None:
                return "cache", c

        # If key needed and known
        if not obs.has_key and keys_set:
            k = nearest(keys_set)
            if k is not None:
                return "key", k

        has_known_goal = any(g not in demoted for g in goals_set) or (
            obs.active_goal is not None and obs.active_goal not in demoted
        )

        # If uncertainty > 0.7 and no direct goal seen, prefer exploration
        if self.homeostasis.should_prefer_explore() and not has_known_goal:
            return "frontier", None

        if caches_set and self.homeostasis.state.energy_ratio < 0.7:
            c = nearest(caches_set)
            if c is not None:
                return "cache", c

        if has_known_goal:
            candidates = [g for g in goals_set if g not in demoted]
            if obs.active_goal is not None and obs.active_goal not in demoted and obs.active_goal not in goals_set:
                candidates.append(obs.active_goal)
            g = nearest(candidates)
            if g is not None:
                return "goal", g

        relays_set = special[TileType.RELAY.value]
        if relays_set:
            inactive_relays = [
                r for r in relays_set
                if r not in demoted and (rc := self.beliefs.cells.get(r)) is not None and rc.relay_active is False
            ]
            if inactive_relays:
                return "relay", nearest(inactive_relays)

        # Check trusted sign claims (aging stale claims first)
        trusted = self.beliefs.get_trusted_claims(min_trust=0.45, current_step=obs.step)
        for pc in trusted:
            if pc.claimed_kind in ("goal", "key", "cache") and pc.coord not in demoted:
                return f"trusted_claim_{pc.claimed_kind}", pc.coord

        return "frontier", None

    def _safe_neighbors(self, pos: Coord, has_key: bool, step: int) -> List[Coord]:
        out: List[Coord] = []
        px, py = pos
        for dx, dy in ((0, -1), (0, 1), (1, 0), (-1, 0)):
            nxt = (px + dx, py + dy)
            if self.beliefs.is_passable(nxt, has_key=has_key) and not self.anti_stuck.is_blacklisted(nxt, step):
                out.append(nxt)
        return out

    def _build_command(
        self,
        action: ActionType,
        target: Optional[Coord],
        intent_reason: str,
        is_escaping: bool,
        algorithm: str,
        nodes_expanded: int,
        subgoal: str,
        info_loss: bool,
        t0: float,
        obs: WorldObservation,
    ) -> NPCCommand:
        dx, dy = ACTION_DELTAS[action]
        expected_pos = (obs.position[0] + dx, obs.position[1] + dy)
        expected_cell = self.beliefs.get(expected_pos)
        expected_dmg = expected_cell.observed_damage if expected_cell else 0.0
        used_source = expected_cell.sign_source if expected_cell else None

        self.prediction.record_prediction(
            step=obs.step,
            action=action,
            current_pos=obs.position,
            expected_pos=expected_pos,
            expected_passable=self.beliefs.is_passable(expected_pos, has_key=obs.has_key),
            expected_damage=expected_dmg,
            used_source=used_source,
            expected_confidence=self.homeostasis.state.confidence,
        )
        self.last_target = expected_pos

        dt_ms = (time.perf_counter() - t0) * 1000.0
        self.last_tick_time_ms = dt_ms
        self.tick_times_ms.append(dt_ms)
        self.total_ticks += 1

        cmd = NPCCommand(
            action=action,
            target=target,
            intent_reason=intent_reason,
            confidence=round(self.homeostasis.state.confidence, 4),
            stress=round(self.homeostasis.state.stress, 4),
            is_escaping_stuck=is_escaping,
            algorithm_used=algorithm,
            nodes_expanded=nodes_expanded,
            tick_time_ms=round(dt_ms, 4),
            subgoal=subgoal,
            info_loss=info_loss,
        )

        if self.decision_log_path is not None:
            with self.decision_log_path.open("a", encoding="utf-8") as f:
                f.write(
                    json.dumps(
                        {
                            "step": obs.step,
                            "pos": list(obs.position),
                            "action": cmd.action.value,
                            "target": list(cmd.target) if cmd.target else None,
                            "intent_reason": cmd.intent_reason,
                            "confidence": cmd.confidence,
                            "stress": cmd.stress,
                            "is_escaping_stuck": cmd.is_escaping_stuck,
                            "algorithm_used": cmd.algorithm_used,
                            "nodes_expanded": cmd.nodes_expanded,
                            "tick_time_ms": cmd.tick_time_ms,
                            "subgoal": cmd.subgoal,
                        }
                    )
                    + "\n"
                )

        return cmd

    def finalize_episode(self, scenario: str, success: bool, steps: int) -> None:
        self.self_model.record_episode(
            scenario=scenario,
            success=success,
            steps=steps,
            stuck_events=self.anti_stuck.stuck_events,
            escape_successes=self.anti_stuck.escape_successes,
            deceptions_detected=self.beliefs.evidence.deceptions_detected,
            deceptions_encountered=self.beliefs.evidence.deceptions_encountered,
            false_trust=self._episode_false_trust,
        )

    def memory_footprint_kb(self) -> float:
        pending_count = sum(len(v) for v in self.beliefs.evidence.pending_claims.values())
        cached_len = len(self.navigator.cached_path) if self.navigator.cached_path else 0
        total_bytes = (
            sys.getsizeof(self.beliefs.cells)
            + len(self.beliefs.cells) * 160
            + sys.getsizeof(self.beliefs.evidence.sources)
            + len(self.beliefs.evidence.sources) * 96
            + sys.getsizeof(self.beliefs.evidence.pending_claims)
            + pending_count * 72
            + sys.getsizeof(self.tick_times_ms)
            + len(self.tick_times_ms) * 8
            + sys.getsizeof(self.prediction.errors_history)
            + len(self.prediction.errors_history) * 128
            + sys.getsizeof(self.self_model.prediction_outcomes)
            + len(self.self_model.prediction_outcomes) * 56
            + sys.getsizeof(self.demoted_goals)
            + len(self.demoted_goals) * 48
            + sys.getsizeof(self.anti_stuck.blacklist)
            + len(self.anti_stuck.blacklist) * 48
            + sys.getsizeof(self.anti_stuck.history)
            + len(self.anti_stuck.history) * 32
            + cached_len * 32
        )
        return round(total_bytes / 1024.0, 3)
