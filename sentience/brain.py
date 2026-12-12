"""NPCBrain: Main unified cognitive interface for SENTIENCE SDK.

Execution loop:
RECEIVE -> UNDERSTAND -> BELIEVE -> PLAN -> EXECUTE -> OBSERVE -> DETECT ERROR -> REPAIR -> VERIFY -> LEARN
"""

from __future__ import annotations

import json
import math
import random
import re
import sys
import threading
import time
from collections import deque
from contextlib import nullcontext
from copy import deepcopy
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional, Set, Tuple

from sentience.anti_stuck import AntiStuckMonitor
from sentience.audit import AuditTrail
from sentience.beliefs import BeliefStore, PendingClaim
from sentience.homeostasis import HomeostasisController
from sentience.meta import MetaMonitor
from sentience.navigator import Navigator
from sentience.prediction import PredictionEngine
from sentience.self_model import ScenarioStats, SelfModel
from sentience.tii import TIIEngine
from sentience.types import (
    ACTION_DELTAS,
    DELTA_TO_ACTION,
    ActionType,
    BeliefCell,
    BudgetConfig,
    Coord,
    NPCCommand,
    SignClaim,
    SourceTrust,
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
        thread_safe: bool = False,
    ) -> None:
        self.rng = random.Random(seed)
        self.seed = seed
        self.budget = budget or BudgetConfig()
        self.persist_trust = persist_trust
        self.thread_safe = thread_safe
        self._lock = threading.RLock() if thread_safe else nullcontext()

        self.beliefs = BeliefStore(self.budget)
        self.homeostasis = HomeostasisController(max_energy=max_energy)
        self.navigator = Navigator(self.budget)
        self.anti_stuck = AntiStuckMonitor()
        err_cap = 0 if (self.budget.unbounded or self.budget.max_error_history <= 0) else self.budget.max_error_history
        out_cap = 0 if (self.budget.unbounded or self.budget.max_prediction_outcomes <= 0) else self.budget.max_prediction_outcomes
        self.prediction = PredictionEngine(log_path=prediction_log_path, max_error_history=err_cap)
        self.self_model = SelfModel(max_prediction_outcomes=out_cap)
        self.meta = MetaMonitor()
        self.tii = TIIEngine(seed=seed)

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
        self.tii.reset_episode()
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

    def _sanitize_observation(self, obs: WorldObservation) -> WorldObservation:
        energy = obs.energy if (isinstance(obs.energy, (int, float)) and math.isfinite(obs.energy)) else 0.0
        max_e = obs.max_energy if (isinstance(obs.max_energy, (int, float)) and math.isfinite(obs.max_energy) and obs.max_energy > 0.0) else 100.0
        dmg = obs.last_damage if (isinstance(obs.last_damage, (int, float)) and math.isfinite(obs.last_damage) and obs.last_damage >= 0.0) else 0.0
        pos = (int(obs.position[0]), int(obs.position[1]))
        vis = obs.visible_cells if obs.visible_cells is not None else []
        goal = (int(obs.active_goal[0]), int(obs.active_goal[1])) if obs.active_goal is not None else None
        return WorldObservation(
            step=int(obs.step),
            position=pos,
            energy=max(0.0, energy),
            max_energy=max_e,
            visible_cells=vis,
            last_action_event=str(obs.last_action_event or "none"),
            last_damage=dmg,
            active_goal=goal,
            has_key=bool(obs.has_key),
            goal_reached=bool(obs.goal_reached),
            scenario_name=str(obs.scenario_name or "default"),
        )

    def step(self, obs: WorldObservation) -> NPCCommand:
        with self._lock:
            return self._step_unlocked(self._sanitize_observation(obs))

    def step_cached_fast(self, obs: WorldObservation) -> NPCCommand:
        """Fast-path continuation for StaggeredScheduler when cached path is valid."""
        with self._lock:
            obs = self._sanitize_observation(obs)
            t0 = time.perf_counter()
            critical_event = (
                obs.goal_reached
                or obs.last_action_event not in ("none", "moved")
                or obs.active_goal != self.navigator.cached_goal
            )
            observed_cache = False
            for cell in obs.visible_cells:
                coord = (cell.x, cell.y)
                known = self.beliefs.get(coord)
                if cell.tile_type == TileType.CACHE.value:
                    observed_cache = True
                if known is None:
                    if (
                        cell.tile_type
                        in (
                            TileType.WALL.value,
                            TileType.HAZARD.value,
                            TileType.DOOR.value,
                            TileType.GATE.value,
                            TileType.PIT.value,
                            TileType.CACHE.value,
                        )
                        or cell.overlay is not None
                    ):
                        critical_event = True
                elif (
                    known.tile_type != cell.tile_type
                    or known.overlay != cell.overlay
                    or known.gate_open != cell.gate_open
                    or known.relay_active != cell.relay_active
                    or (
                        cell.hazard_damage is not None
                        and cell.hazard_damage != known.observed_damage
                    )
                ):
                    critical_event = True

            max_hazard_damage = self.prediction.learned_hazard_cost
            for coord in self.beliefs.special_coords[TileType.HAZARD.value]:
                cell = self.beliefs.cells.get(coord)
                if cell is not None:
                    max_hazard_damage = max(max_hazard_damage, cell.observed_damage)
            low_energy = self.homeostasis.state.max_energy > 0.0 and (
                obs.energy / self.homeostasis.state.max_energy < 0.7
            )
            known_cache = bool(self.beliefs.special_coords[TileType.CACHE.value])
            if (
                critical_event
                or obs.energy <= max_hazard_damage
                or (low_energy and (observed_cache or known_cache))
            ):
                return self._step_unlocked(obs)

            idx = self.navigator._cached_index.get(obs.position)
            path = self.navigator.cached_path
            if (
                path is not None
                and idx is not None
                and idx + 1 < len(path)
                and not self.beliefs.boundary_changed
                and self.beliefs.is_passable(path[idx + 1], has_key=obs.has_key)
                and not self.anti_stuck.is_blacklisted(path[idx + 1], obs.step)
            ):
                next_pos = path[idx + 1]
                action = DELTA_TO_ACTION.get((next_pos[0] - obs.position[0], next_pos[1] - obs.position[1]), ActionType.WAIT)
                return self._build_command(
                    action=action,
                    target=next_pos,
                    intent_reason="cached_staggered_step",
                    is_escaping=False,
                    algorithm="A*_CACHED",
                    nodes_expanded=0,
                    subgoal="cached",
                    info_loss=False,
                    t0=t0,
                    obs=obs,
                )
            return self._step_unlocked(obs)

    def _step_unlocked(self, obs: WorldObservation) -> NPCCommand:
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
        for coord in self.beliefs.special_coords[TileType.HAZARD.value]:
            cell = self.beliefs.cells.get(coord)
            if cell is not None:
                hazard_dmg = max(hazard_dmg, cell.observed_damage)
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

        if obs.active_goal is not None:
            self.tii.set_goal(
                str(obs.active_goal),
                {
                    "position": list(obs.position),
                    "energy": obs.energy,
                    "step": obs.step,
                    "scenario": obs.scenario_name,
                },
            )
        self.tii.observe(
            "npc-current-position",
            {
                "position": list(obs.position),
                "energy": obs.energy,
                "action": cmd.action.value,
                "intent_reason": cmd.intent_reason,
                "confidence": cmd.confidence,
            },
            source="world_observation",
            evidence_level="verified_fact" if obs.visible_cells else "source_reported",
            confidence=cmd.confidence,
            node_type="Observation",
            event_time=float(obs.step),
        )
        self.tii.make_decision(
            goal=str(obs.active_goal) if obs.active_goal is not None else "maintain state",
            alternatives=[{"action": cmd.action.value}],
            chosen_option=cmd.action.value,
            reasons=[cmd.intent_reason, cmd.subgoal],
            constraints={"energy": obs.energy, "max_energy": obs.max_energy},
            reversible=True,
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
        self.tii.observe(
            f"episode-{scenario}",
            {"success": success, "steps": steps},
            source="episode_result",
            evidence_level="verified_fact",
            confidence=1.0,
            node_type="Event",
            event_time=float(steps),
        )
        self.tii.consolidate()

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

    def get_debug_snapshot(self) -> Dict[str, Any]:
        """Return a developer-friendly snapshot of the NPC's cognitive state."""
        with self._lock:
            trusted = [s.source_id for s in self.beliefs.evidence.sources.values() if s.trust_score >= 0.45]
            untrusted = [s.source_id for s in self.beliefs.evidence.sources.values() if s.trust_score < 0.25]
            return {
                "total_ticks": self.total_ticks,
                "belief_count": len(self.beliefs.cells),
                "pending_claims": sum(len(v) for v in self.beliefs.evidence.pending_claims.values()),
                "demoted_goals": [list(c) for c in sorted(self.demoted_goals)],
                "energy": round(self.homeostasis.state.energy, 3),
                "stress": round(self.homeostasis.state.stress, 4),
                "confidence": round(self.homeostasis.state.confidence, 4),
                "uncertainty": round(self.homeostasis.state.uncertainty, 4),
                "learned_hazard_cost": self.prediction.learned_hazard_cost,
                "learned_crack_cost": self.prediction.learned_crack_cost,
                "trusted_sources": sorted(trusted),
                "untrusted_sources": sorted(untrusted),
                "last_tick_time_ms": round(self.last_tick_time_ms, 4),
                "memory_footprint_kb": self.memory_footprint_kb(),
                "tii": self.tii.self_evaluate(),
            }

    def to_dict(self) -> Dict[str, Any]:
        """Serialize full cognitive state to a JSON-compatible dictionary."""
        with self._lock:
            return {
                "version": "1.5.0",
                "seed": self.seed,
                "persist_trust": self.persist_trust,
                "thread_safe": self.thread_safe,
                "budget": {
                    "max_nodes_expanded_per_tick": self.budget.max_nodes_expanded_per_tick,
                    "max_belief_updates_per_tick": self.budget.max_belief_updates_per_tick,
                    "max_belief_size": self.budget.max_belief_size,
                    "re_plan_interval": self.budget.re_plan_interval,
                    "unbounded": self.budget.unbounded,
                    "max_tick_history": self.budget.max_tick_history,
                    "max_error_history": self.budget.max_error_history,
                    "max_prediction_outcomes": self.budget.max_prediction_outcomes,
                    "max_pending_claims": self.budget.max_pending_claims,
                    "claim_max_age_steps": self.budget.claim_max_age_steps,
                    "local_uncertainty_radius": self.budget.local_uncertainty_radius,
                },
                "homeostasis": {
                    "energy": self.homeostasis.state.energy,
                    "max_energy": self.homeostasis.state.max_energy,
                    "stress": self.homeostasis.state.stress,
                    "confidence": self.homeostasis.state.confidence,
                    "uncertainty": self.homeostasis.state.uncertainty,
                    "memory_pressure": self.homeostasis.state.memory_pressure,
                    "goal_progress": self.homeostasis.state.goal_progress,
                },
                "cells": [
                    {
                        "coord": [c[0], c[1]],
                        "tile_type": b.tile_type,
                        "overlay": b.overlay,
                        "sign_claim": {"kind": b.sign_claim.kind, "x": b.sign_claim.x, "y": b.sign_claim.y} if b.sign_claim else None,
                        "sign_source": b.sign_source,
                        "first_seen_step": b.first_seen_step,
                        "last_seen_step": b.last_seen_step,
                        "confidence": b.confidence,
                        "source_type": b.source_type,
                        "observed_damage": b.observed_damage,
                        "gate_open": b.gate_open,
                        "relay_active": b.relay_active,
                    }
                    for c, b in self.beliefs.cells.items()
                ],
                "sources": {
                    sid: {
                        "trust_score": st.trust_score,
                        "claims_made": st.claims_made,
                        "claims_supported": st.claims_supported,
                        "claims_contradicted": st.claims_contradicted,
                    }
                    for sid, st in self.beliefs.evidence.sources.items()
                },
                "pending_claims": [
                    {
                        "coord": [pc.coord[0], pc.coord[1]],
                        "claimed_kind": pc.claimed_kind,
                        "source_id": pc.source_id,
                        "step_received": pc.step_received,
                    }
                    for clist in self.beliefs.evidence.pending_claims.values()
                    for pc in clist
                ],
                "prediction": {
                    "learned_hazard_cost": self.prediction.learned_hazard_cost,
                    "learned_crack_cost": self.prediction.learned_crack_cost,
                    "total_errors_recorded": self.prediction.total_errors_recorded,
                    "total_nonzero_errors": self.prediction.total_nonzero_errors,
                },
                "self_model": {
                    "total_prediction_count": self.self_model.total_prediction_count,
                    "total_prediction_correct": self.self_model.total_prediction_correct,
                    "total_brier_sum": self.self_model.total_brier_sum,
                    "stuck_events_count": self.self_model.stuck_events_count,
                    "escape_successes_count": self.self_model.escape_successes_count,
                    "deception_detected_count": self.self_model.deception_detected_count,
                    "deception_encountered_count": self.self_model.deception_encountered_count,
                    "false_trust_count": self.self_model.false_trust_count,
                    "scenarios": {
                        k: {
                            "episodes": v.episodes,
                            "successes": v.successes,
                            "total_steps_on_success": v.total_steps_on_success,
                        }
                        for k, v in self.self_model.scenarios.items()
                    },
                },
                "demoted_goals": [list(g) for g in self.demoted_goals],
                "last_energy": self.last_energy,
                "last_target": list(self.last_target) if self.last_target else None,
                "total_ticks": self.total_ticks,
                "tii": self.tii.to_dict(),
            }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NPCBrain":
        """Restore an NPCBrain instance from a dictionary produced by `to_dict()`."""
        b_raw = data.get("budget", {})
        budget = BudgetConfig(**b_raw) if b_raw else BudgetConfig()
        h_raw = data.get("homeostasis", {})
        brain = cls(
            seed=int(data.get("seed", 0)),
            max_energy=float(h_raw.get("max_energy", 100.0)),
            budget=budget,
            persist_trust=bool(data.get("persist_trust", True)),
            thread_safe=bool(data.get("thread_safe", False)),
        )
        hs = brain.homeostasis.state
        hs.energy = float(h_raw.get("energy", hs.max_energy))
        hs.stress = float(h_raw.get("stress", 0.0))
        hs.confidence = float(h_raw.get("confidence", 0.7))
        hs.uncertainty = float(h_raw.get("uncertainty", 0.5))
        hs.memory_pressure = float(h_raw.get("memory_pressure", 0.0))
        hs.goal_progress = float(h_raw.get("goal_progress", 0.0))
        tii_raw = data.get("tii")
        if tii_raw:
            brain.tii = TIIEngine.from_dict(tii_raw)

        for c_raw in data.get("cells", []):
            coord = (int(c_raw["coord"][0]), int(c_raw["coord"][1]))
            sc_raw = c_raw.get("sign_claim")
            sc = SignClaim(kind=sc_raw["kind"], x=int(sc_raw["x"]), y=int(sc_raw["y"])) if sc_raw else None
            bc = BeliefCell(
                coord=coord,
                tile_type=str(c_raw["tile_type"]),
                overlay=c_raw.get("overlay"),
                sign_claim=sc,
                sign_source=c_raw.get("sign_source"),
                first_seen_step=int(c_raw.get("first_seen_step", 0)),
                last_seen_step=int(c_raw.get("last_seen_step", 0)),
                confidence=float(c_raw.get("confidence", 1.0)),
                source_type=str(c_raw.get("source_type", "direct")),
                observed_damage=float(c_raw.get("observed_damage", 0.0)),
                gate_open=c_raw.get("gate_open"),
                relay_active=c_raw.get("relay_active"),
            )
            brain.beliefs.cells[coord] = bc
            brain.beliefs._update_special_index(coord, None, bc.tile_type)

        for sid, s_raw in data.get("sources", {}).items():
            brain.beliefs.evidence.sources[sid] = SourceTrust(
                source_id=sid,
                trust_score=float(s_raw["trust_score"]),
                claims_made=int(s_raw.get("claims_made", 0)),
                claims_supported=int(s_raw.get("claims_supported", 0)),
                claims_contradicted=int(s_raw.get("claims_contradicted", 0)),
            )

        for pc_raw in data.get("pending_claims", []):
            coord = (int(pc_raw["coord"][0]), int(pc_raw["coord"][1]))
            pc = PendingClaim(
                coord=coord,
                claimed_kind=str(pc_raw["claimed_kind"]),
                source_id=str(pc_raw["source_id"]),
                step_received=int(pc_raw["step_received"]),
            )
            brain.beliefs.evidence.pending_claims.setdefault(coord, []).append(pc)
            brain.beliefs.evidence._total_pending_count += 1

        p_raw = data.get("prediction", {})
        brain.prediction.learned_hazard_cost = float(p_raw.get("learned_hazard_cost", 5.0))
        brain.prediction.learned_crack_cost = float(p_raw.get("learned_crack_cost", 3.0))
        brain.prediction.total_errors_recorded = int(p_raw.get("total_errors_recorded", 0))
        brain.prediction.total_nonzero_errors = int(p_raw.get("total_nonzero_errors", 0))

        sm_raw = data.get("self_model", {})
        sm = brain.self_model
        sm.total_prediction_count = int(sm_raw.get("total_prediction_count", 0))
        sm.total_prediction_correct = int(sm_raw.get("total_prediction_correct", 0))
        sm.total_brier_sum = float(sm_raw.get("total_brier_sum", 0.0))
        sm.stuck_events_count = int(sm_raw.get("stuck_events_count", 0))
        sm.escape_successes_count = int(sm_raw.get("escape_successes_count", 0))
        sm.deception_detected_count = int(sm_raw.get("deception_detected_count", 0))
        sm.deception_encountered_count = int(sm_raw.get("deception_encountered_count", 0))
        sm.false_trust_count = int(sm_raw.get("false_trust_count", 0))
        for k, v in sm_raw.get("scenarios", {}).items():
            sm.scenarios[k] = ScenarioStats(
                episodes=int(v["episodes"]),
                successes=int(v["successes"]),
                total_steps_on_success=int(v["total_steps_on_success"]),
            )

        brain.demoted_goals = {(int(g[0]), int(g[1])) for g in data.get("demoted_goals", [])}
        brain.last_energy = float(data.get("last_energy", hs.max_energy))
        lt = data.get("last_target")
        brain.last_target = (int(lt[0]), int(lt[1])) if lt else None
        brain.total_ticks = int(data.get("total_ticks", 0))
        return brain


class Brain:
    """Small deterministic text-event interface for quick NPC prototypes."""

    _THREAT_CUES = frozenset(
        {
            "attack",
            "attacked",
            "attacks",
            "danger",
            "dangerous",
            "drawn",
            "fight",
            "fighting",
            "gun",
            "threat",
            "threatening",
            "weapon",
            "sword",
        }
    )
    _THEFT_CUES = frozenset(
        {"rob", "robbed", "robbing", "steal", "stealing", "steals", "stole", "stolen", "theft"}
    )
    _APPROACH_CUES = frozenset({"approach", "approaches", "arrives", "hello", "waves"})
    _ACTIONS = {
        "guard": {"threat": "warn", "theft": "warn"},
        "merchant": {"threat": "call_for_help", "theft": "confront"},
        "child": {"threat": "flee", "theft": "tell_adult"},
        "scholar": {"threat": "investigate", "theft": "investigate"},
        "neutral": {"threat": "warn", "theft": "investigate"},
    }

    def __init__(self, personality: str = "neutral") -> None:
        if not isinstance(personality, str):
            raise TypeError("personality must be a string.")
        if not personality.strip():
            raise ValueError("personality must not be empty.")
        self.personality = personality.strip()
        self._personality_tokens = set(re.findall(r"[a-z0-9]+", personality.casefold()))
        self._event: Optional[str] = None
        self._pending_decision: Optional[Dict[str, Any]] = None
        self._pending_record_id: Optional[int] = None
        self._audit = AuditTrail()

    def observe(self, event: str) -> None:
        if not isinstance(event, str):
            raise TypeError("event must be a string.")
        if not event.strip():
            raise ValueError("event must not be empty.")
        self._event = event
        self._pending_decision = None
        self._pending_record_id = None

    def think(self) -> Dict[str, Any]:
        if self._event is None:
            raise RuntimeError("Observe an event before asking the Brain to think.")

        tokens = set(re.findall(r"[a-z0-9]+", self._event.casefold()))
        threat_cues = sorted(tokens & self._THREAT_CUES)
        theft_cues = sorted(tokens & self._THEFT_CUES)
        approach_cues = sorted(tokens & self._APPROACH_CUES)
        role = next(
            (candidate for candidate in ("guard", "merchant", "child", "scholar") if candidate in self._personality_tokens),
            "neutral",
        )

        if threat_cues:
            category = "threat"
            matched_cues = threat_cues
            confidence = 0.87
            reasoning = f"Threat cues ({', '.join(threat_cues)}) activate the {role} response."
            action = self._ACTIONS[role]["threat"]
        elif theft_cues:
            category = "theft"
            matched_cues = theft_cues
            confidence = 0.91
            reasoning = f"Theft cues ({', '.join(theft_cues)}) activate the {role} response."
            action = self._ACTIONS[role]["theft"]
        elif approach_cues:
            category = "approach"
            matched_cues = approach_cues
            confidence = 0.72
            reasoning = "A social approach was observed; use a neutral greeting."
            action = "greet"
        else:
            category = "unknown"
            matched_cues = []
            confidence = 0.55
            reasoning = "No configured event cue matched; use the conservative observe action."
            action = "observe"

        evidence = [self._event]
        if matched_cues:
            evidence.append(f"Matched {category} cues: {', '.join(matched_cues)}")
        decision = {
            "action": action,
            "confidence": confidence,
            "reasoning": [reasoning],
            "evidence": evidence,
        }
        self._pending_decision = decision
        self._pending_record_id = self._audit.record_decision(self._event, decision)
        return deepcopy(decision)

    def act(self, decision: Dict[str, Any]) -> None:
        if not isinstance(decision, dict):
            raise TypeError("decision must be the dictionary returned by think().")
        if self._pending_decision is None or self._pending_record_id is None:
            raise RuntimeError("Think about an event before acting on its decision.")
        if decision != self._pending_decision:
            raise ValueError("decision does not match the latest pending decision.")

        self._audit.mark_acted(self._pending_record_id)
        self._pending_decision = None
        self._pending_record_id = None

    def audit_trail(self) -> List[Dict[str, Any]]:
        """Return detached decision history; ``decided`` means generated, not pending.

        Only the latest decision for the current observation can be passed to
        ``act``. Older ``decided`` records remain historical and are not
        implicitly executed or marked cancelled when a newer thought is made.
        """
        return self._audit.to_list()


def observe(brain: Brain, event: str) -> None:
    brain.observe(event)


def think(brain: Brain) -> Dict[str, Any]:
    return brain.think()


def act(brain: Brain, decision: Dict[str, Any]) -> None:
    brain.act(decision)
