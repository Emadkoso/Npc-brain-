"""SENTIENCE v1.0.2 Comprehensive Validation: Scaling Matrix, Learning Ablation, and 5-Agent Intelligence Suite."""

from __future__ import annotations

import json
import time
from typing import Dict, List

import numpy as np

from benchmarks.baselines import (
    AStarBeliefOnlyAgent,
    BehaviorTreeAgent,
    FSMAgent,
    ReactiveAgent,
    SentienceFullAgent,
)
from benchmarks.environments import (
    deception,
    delayed_consequences,
    dynamic_rules,
    energy_starvation,
    grid_unknown,
)
from benchmarks.environments.base import GridWorld
from benchmarks.metrics import run_episode
from benchmarks.run_all import make_hidden_obstacles_env, make_stuck_recovery_env
from benchmarks.statistics import bootstrap_ci_95, cohens_d, holm_bonferroni, paired_bootstrap_p
from sentience.brain import NPCBrain
from sentience.types import BudgetConfig, TileType


def run_scaling_matrix(ticks: int = 50) -> List[Dict[str, float]]:
    counts = [1, 10, 50, 100, 200, 500]
    rows: List[Dict[str, float]] = []
    for num_npcs in counts:
        env = GridWorld(width=100, height=100, seed=0, max_energy=200.0, scenario_name=f"scale_{num_npcs}")
        env.set_tile((98, 98), TileType.GOAL.value)
        brains = [
            NPCBrain(seed=i, max_energy=200.0, budget=BudgetConfig(max_nodes_expanded_per_tick=200))
            for i in range(num_npcs)
        ]
        positions = [(1 + (i % 25), 1 + (i // 25)) for i in range(num_npcs)]
        tick_times: List[float] = []

        cpu_start = time.process_time()
        wall_start = time.perf_counter()
        for step in range(ticks):
            for i, brain in enumerate(brains):
                env.npc_pos = positions[i]
                env.step_count = step
                obs = env.get_observation()
                t0 = time.perf_counter()
                cmd = brain.step(obs)
                tick_times.append((time.perf_counter() - t0) * 1000.0)
                if cmd.target is not None and env.grid.get(cmd.target) != TileType.WALL.value:
                    positions[i] = cmd.target
        wall_elapsed = time.perf_counter() - wall_start
        cpu_elapsed = time.process_time() - cpu_start

        tick_times.sort()
        n = len(tick_times)
        p50 = tick_times[n // 2]
        p95 = tick_times[min(n - 1, int(n * 0.95))]
        p99 = tick_times[min(n - 1, int(n * 0.99))]
        mem_per_npc = sum(b.memory_footprint_kb() for b in brains) / num_npcs
        total_mem = sum(b.memory_footprint_kb() for b in brains)
        total_nodes = sum(b.navigator.total_nodes_expanded for b in brains)

        rows.append(
            {
                "num_npcs": num_npcs,
                "ticks": ticks,
                "fps": round(ticks / max(1e-9, wall_elapsed), 2),
                "p50_ms": round(p50, 4),
                "p95_ms": round(p95, 4),
                "p99_ms": round(p99, 4),
                "mem_per_npc_kb": round(mem_per_npc, 3),
                "total_mem_kb": round(total_mem, 2),
                "cpu_time_s": round(cpu_elapsed, 4),
                "wall_time_s": round(wall_elapsed, 4),
                "nodes_expanded": int(total_nodes),
            }
        )
    return rows


def run_learning_ablation(seeds: int = 40) -> Dict[str, dict]:
    configs = {
        "sentience_default_cap1": 1,
        "sentience_multi_adj_cap5": 5,
        "sentience_no_cost_adapt_cap0": 0,
    }
    out: Dict[str, dict] = {}
    for name, cap in configs.items():
        completions = []
        steps_list = []
        final_hazard_costs = []
        for seed in range(seeds):
            env = delayed_consequences.make_env(seed)
            agent = SentienceFullAgent(seed=seed, max_nodes=200, max_energy=env.max_energy)
            agent.brain.prediction.max_adjustments_per_cause_per_episode = cap
            res = run_episode(env, agent, max_steps=500)
            completions.append(100.0 if res.goal_completed else 0.0)
            steps_list.append(float(res.steps))
            final_hazard_costs.append(agent.brain.prediction.learned_hazard_cost)
        out[name] = {
            "completion_pct": round(float(np.mean(completions)), 2),
            "mean_steps": round(float(np.mean(steps_list)), 2),
            "mean_learned_hazard_cost": round(float(np.mean(final_hazard_costs)), 2),
        }
    return out


def run_intelligence_validation(seeds: int = 40) -> Dict[str, dict]:
    scenarios = {
        "05_belief_recall": lambda s: grid_unknown.make_env(seed=s),
        "03_dynamic_rules": lambda s: dynamic_rules.make_env(seed=s),
        "07_contradiction_liars": lambda s: deception.make_env(seed=s),
        "09_energy_starvation": lambda s: energy_starvation.make_env(seed=s),
        "12_recovery_after_stuck": make_stuck_recovery_env,
        "02_hidden_obstacles": make_hidden_obstacles_env,
    }
    agent_names = ["reactive", "fsm", "behavior_tree", "astar_belief_only", "sentience_full"]
    summary: Dict[str, dict] = {}

    raw_p_vs_astar: Dict[str, float] = {}
    for sc_name, env_fn in scenarios.items():
        sc_data: Dict[str, dict] = {}
        comp_by_sys: Dict[str, List[float]] = {a: [] for a in agent_names}
        steps_by_sys: Dict[str, List[float]] = {a: [] for a in agent_names}
        nodes_by_sys: Dict[str, List[float]] = {a: [] for a in agent_names}
        ft_by_sys: Dict[str, List[float]] = {a: [] for a in agent_names}

        for seed in range(seeds):
            sample_env = env_fn(seed)
            agents = [
                ReactiveAgent(seed=seed),
                FSMAgent(seed=seed),
                BehaviorTreeAgent(seed=seed),
                AStarBeliefOnlyAgent(seed=seed, max_nodes=200),
                SentienceFullAgent(seed=seed, max_nodes=200, max_energy=sample_env.max_energy),
            ]
            for ag in agents:
                env = env_fn(seed)
                res = run_episode(env, ag, max_steps=500)
                comp_by_sys[ag.name].append(100.0 if res.goal_completed else 0.0)
                steps_by_sys[ag.name].append(float(res.steps))
                nodes_by_sys[ag.name].append(float(res.nodes_expanded))
                ft_by_sys[ag.name].append(float(res.false_trust_rate))

        for a in agent_names:
            c_mean, c_lo, c_hi = bootstrap_ci_95(comp_by_sys[a], seed=42)
            sc_data[a] = {
                "completion_pct": round(c_mean, 2),
                "ci95": [round(c_lo, 2), round(c_hi, 2)],
                "mean_steps": round(float(np.mean(steps_by_sys[a])), 2),
                "mean_nodes": round(float(np.mean(nodes_by_sys[a])), 1),
                "false_trust_rate": round(float(np.mean(ft_by_sys[a])), 4),
            }

        p_val = paired_bootstrap_p(comp_by_sys["sentience_full"], comp_by_sys["astar_belief_only"], seed=42)
        d_val = cohens_d(comp_by_sys["sentience_full"], comp_by_sys["astar_belief_only"])
        raw_p_vs_astar[sc_name] = p_val
        sc_data["sentience_vs_astar_belief"] = {
            "p_bootstrap": round(p_val, 5),
            "cohens_d": "inf" if np.isinf(d_val) else round(float(d_val), 4),
        }
        summary[sc_name] = sc_data

    adj_p = holm_bonferroni(raw_p_vs_astar)
    for sc_name, p_h in adj_p.items():
        summary[sc_name]["sentience_vs_astar_belief"]["p_holm"] = round(p_h, 5)
    return summary


if __name__ == "__main__":
    report = {
        "scaling_matrix": run_scaling_matrix(ticks=50),
        "learning_ablation": run_learning_ablation(seeds=40),
        "intelligence_validation": run_intelligence_validation(seeds=40),
    }
    print(json.dumps(report, indent=2))
