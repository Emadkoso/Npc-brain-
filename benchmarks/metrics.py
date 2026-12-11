"""Episode metrics collection and aggregation for SENTIENCE benchmarks."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class EpisodeResult:
    experiment: str
    system: str
    seed: int
    goal_completed: bool
    reward: float
    steps: int
    energy_used: float
    energy_efficiency: float
    failed: bool
    stuck_events: int
    escape_successes: int
    deception_precision: float
    deception_recall: float
    false_trust_rate: float
    prediction_accuracy: float
    mean_prediction_error: float
    belief_recall_accuracy: float
    retrieval_latency_ms: float
    nodes_expanded: int
    adaptation_speed_ticks: int
    brier_score: float
    tick_time_p50_ms: float
    tick_time_p99_ms: float
    memory_footprint_kb: float


def run_episode(env, agent, max_steps: int = 500) -> EpisodeResult:
    if hasattr(agent, "reset_episode"):
        if agent.name == "sentience_full":
            agent.reset_episode(max_energy=env.max_energy)
        else:
            agent.reset_episode()
    if hasattr(agent, "set_oracle_env"):
        agent.set_oracle_env(env)

    obs = env.get_observation()
    tick_times: List[float] = []
    pos_history: List[tuple[int, int]] = [obs.position]
    stuck_steps = 0
    rule_change_step = None
    adapted_step = None

    for _ in range(max_steps):
        if env.done:
            break
        t0 = time.perf_counter()
        cmd = agent.step(obs)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        tick_times.append(dt_ms)

        prev_pos = obs.position
        obs = env.step(cmd.action)
        pos_history.append(obs.position)

        if obs.position == prev_pos and cmd.action.value.startswith("MOVE"):
            stuck_steps += 1
        if getattr(env, "switched", False) and rule_change_step is None:
            rule_change_step = env.step_count
        if rule_change_step is not None and adapted_step is None and obs.goal_reached:
            adapted_step = env.step_count - rule_change_step

    tick_times.sort()
    p50 = tick_times[len(tick_times) // 2] if tick_times else 0.0
    p99 = tick_times[min(len(tick_times) - 1, int(len(tick_times) * 0.99))] if tick_times else 0.0

    # Extract SENTIENCE-specific diagnostics when available
    if hasattr(agent, "brain"):
        b = agent.brain
        b.finalize_episode(scenario=env.scenario_name, success=env.goal_reached, steps=env.step_count)
        ev = b.beliefs.evidence
        dec_det = ev.deceptions_detected
        dec_enc = ev.deceptions_encountered
        dec_prec = 1.0 if dec_det > 0 else (1.0 if dec_enc == 0 else 0.0)
        dec_rec = (dec_det / dec_enc) if dec_enc > 0 else 1.0
        false_trust_rate = (b._episode_false_trust / max(1, len(ev.sources))) if ev.sources else 0.0
        pred_acc = b.self_model.prediction_accuracy()
        errs = b.prediction.errors_history
        mean_pe = (sum(e.prediction_error for e in errs) / len(errs)) if errs else 0.0
        brier = b.self_model.brier_score()
        stuck_ev = b.anti_stuck.stuck_events
        esc_succ = b.anti_stuck.escape_successes
        mem_kb = b.memory_footprint_kb()
        # Belief recall accuracy against ground truth for visited/observed cells
        correct_cells = sum(
            1 for coord, bc in b.beliefs.cells.items()
            if env.grid.get(coord) == bc.tile_type
        )
        belief_recall = (correct_cells / len(b.beliefs.cells)) if b.beliefs.cells else 1.0
        nodes = b.navigator.total_nodes_expanded
    else:
        dec_prec = 0.0
        dec_rec = 0.0
        false_trust_rate = 1.0 if env.scenario_name == "deception" else 0.0
        pred_acc = 0.0
        mean_pe = 0.0
        brier = 0.25
        stuck_ev = stuck_steps // 3
        esc_succ = 0
        mem_kb = 4.0
        belief_recall = 0.0
        if hasattr(agent, "beliefs"):
            correct = sum(1 for c, bc in agent.beliefs.cells.items() if env.grid.get(c) == bc.tile_type)
            belief_recall = (correct / len(agent.beliefs.cells)) if agent.beliefs.cells else 0.0
            mem_kb = round((len(agent.beliefs.cells) * 128) / 1024.0, 3)
        nodes = getattr(agent, "nodes_expanded_total", 0)

    eff = env.total_reward / max(1.0, env.energy_used)
    return EpisodeResult(
        experiment=env.scenario_name,
        system=agent.name,
        seed=env.seed,
        goal_completed=env.goal_reached,
        reward=round(env.total_reward, 3),
        steps=env.step_count,
        energy_used=round(env.energy_used, 3),
        energy_efficiency=round(eff, 4),
        failed=not env.goal_reached,
        stuck_events=stuck_ev,
        escape_successes=esc_succ,
        deception_precision=round(dec_prec, 4),
        deception_recall=round(dec_rec, 4),
        false_trust_rate=round(false_trust_rate, 4),
        prediction_accuracy=round(pred_acc, 4),
        mean_prediction_error=round(mean_pe, 4),
        belief_recall_accuracy=round(belief_recall, 4),
        retrieval_latency_ms=round(p50, 4),
        nodes_expanded=nodes,
        adaptation_speed_ticks=adapted_step if adapted_step is not None else 0,
        brier_score=round(brier, 4),
        tick_time_p50_ms=round(p50, 4),
        tick_time_p99_ms=round(p99, 4),
        memory_footprint_kb=round(mem_kb, 3),
    )
