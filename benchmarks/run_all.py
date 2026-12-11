"""Master benchmark runner: 7 systems x 12 experiments x N seeds (default 40) + figures + stats."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Callable, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from benchmarks.baselines import (
    AStarBeliefOnlyAgent,
    AStarOracleAgent,
    BehaviorTreeAgent,
    FSMAgent,
    RandomAgent,
    ReactiveAgent,
    SentienceFullAgent,
)
from benchmarks.environments import (
    deception,
    delayed_consequences,
    dynamic_rules,
    energy_starvation,
    goal_switching,
    grid_unknown,
    multi_npc,
)
from benchmarks.environments.base import GridWorld
from benchmarks.environments.scale_200npc import run_scale_200npc
from benchmarks.metrics import EpisodeResult, run_episode
from benchmarks.statistics import bootstrap_ci_95, cohens_d, holm_bonferroni, paired_bootstrap_p, wilcoxon_test
from sentience.types import BudgetConfig, TileType


def make_hidden_obstacles_env(seed: int) -> GridWorld:
    env = grid_unknown.make_env(seed=seed, size=15)
    env.scenario_name = "02_hidden_obstacles"
    for x in range(2, 13):
        if x != 7 and env.rng.random() < 0.65:
            env.set_tile((x, 7), TileType.WALL.value)
    return env


def make_multi_hop_env(seed: int) -> GridWorld:
    env = GridWorld(width=15, height=15, seed=seed, max_energy=150.0, scenario_name="06_multi_hop")
    env.npc_pos = (1, 1)
    # Wall across x=9 with a locked DOOR at (9, 7)
    for y in range(1, 14):
        env.set_tile((9, y), TileType.WALL.value)
    env.set_tile((9, 7), TileType.DOOR.value)
    env.set_tile((3, 11), TileType.KEY.value)
    env.set_tile((13, 13), TileType.GOAL.value)
    return env


def make_stuck_recovery_env(seed: int) -> GridWorld:
    env = GridWorld(width=15, height=15, seed=seed, max_energy=140.0, scenario_name="12_recovery_after_stuck")
    env.npc_pos = (2, 7)
    # U-shaped trap facing the goal at (13, 7)
    for y in range(4, 11):
        env.set_tile((7, y), TileType.WALL.value)
    for x in range(4, 8):
        env.set_tile((x, 4), TileType.WALL.value)
        env.set_tile((x, 10), TileType.WALL.value)
    env.set_tile((13, 7), TileType.GOAL.value)
    return env


def get_experiments() -> Dict[str, Callable[[int], GridWorld]]:
    def wrap(name: str, fn: Callable[[int], GridWorld]) -> Callable[[int], GridWorld]:
        def _f(seed: int) -> GridWorld:
            e = fn(seed)
            e.scenario_name = name
            return e
        return _f

    return {
        "01_unknown_nav": wrap("01_unknown_nav", grid_unknown.make_env),
        "02_hidden_obstacles": make_hidden_obstacles_env,
        "03_dynamic_rules": wrap("03_dynamic_rules", dynamic_rules.make_env),
        "04_prediction_recovery": wrap("04_prediction_recovery", delayed_consequences.make_env),
        "05_belief_recall": wrap("05_belief_recall", grid_unknown.make_env),
        "06_multi_hop": make_multi_hop_env,
        "07_contradiction_liars": wrap("07_contradiction_liars", deception.make_env),
        "08_budgeted_cognition": wrap("08_budgeted_cognition", multi_npc.make_env),
        "09_energy_starvation": wrap("09_energy_starvation", energy_starvation.make_env),
        "10_delayed_consequences": wrap("10_delayed_consequences", delayed_consequences.make_env),
        "11_goal_switching": wrap("11_goal_switching", goal_switching.make_env),
        "12_recovery_after_stuck": make_stuck_recovery_env,
    }


def make_agents(seed: int, max_energy: float) -> list:
    return [
        RandomAgent(seed=seed),
        ReactiveAgent(seed=seed),
        FSMAgent(seed=seed),
        BehaviorTreeAgent(seed=seed),
        AStarOracleAgent(seed=seed, max_nodes=200),
        AStarBeliefOnlyAgent(seed=seed, max_nodes=200),
        SentienceFullAgent(seed=seed, max_nodes=200, max_energy=max_energy),
    ]


def generate_figures(results: List[EpisodeResult], out_dir: Path) -> None:
    fig_dir = out_dir / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    systems = ["random", "reactive", "fsm", "behavior_tree", "astar_oracle", "astar_belief_only", "sentience_full"]

    # 1. Goal completion per system
    rates = []
    for s in systems:
        sub = [100.0 if r.goal_completed else 0.0 for r in results if r.system == s]
        rates.append(np.mean(sub) if sub else 0.0)
    plt.figure(figsize=(9, 4.5))
    plt.bar(systems, rates, color=["#999999", "#8da0cb", "#fc8d62", "#e78ac3", "#66c2a5", "#ffd92f", "#1b9e77"])
    plt.ylabel("Goal Completion Rate (%)")
    plt.title("SENTIENCE Benchmark: Goal Completion Rate Across 7 Systems")
    plt.xticks(rotation=25, ha="right")
    plt.ylim(0, 105)
    plt.tight_layout()
    plt.savefig(fig_dir / "goal_completion_per_system.png", dpi=150)
    plt.close()

    # 2. Steps to completion per system (on completed episodes, else max_steps)
    steps_avg = []
    for s in systems:
        sub = [float(r.steps) for r in results if r.system == s]
        steps_avg.append(np.mean(sub) if sub else 0.0)
    plt.figure(figsize=(9, 4.5))
    plt.bar(systems, steps_avg, color="#4c72b0")
    plt.ylabel("Mean Steps per Episode")
    plt.title("Steps to Completion / Episode Length per System")
    plt.xticks(rotation=25, ha="right")
    plt.tight_layout()
    plt.savefig(fig_dir / "steps_to_completion.png", dpi=150)
    plt.close()

    # 3. Tick time p50 / p99
    p50s, p99s = [], []
    for s in systems:
        sub50 = [r.tick_time_p50_ms for r in results if r.system == s]
        sub99 = [r.tick_time_p99_ms for r in results if r.system == s]
        p50s.append(np.mean(sub50) if sub50 else 0.0)
        p99s.append(np.mean(sub99) if sub99 else 0.0)
    x = np.arange(len(systems))
    w = 0.35
    plt.figure(figsize=(9, 4.5))
    plt.bar(x - w / 2, p50s, w, label="p50 (ms)")
    plt.bar(x + w / 2, p99s, w, label="p99 (ms)")
    plt.xticks(x, systems, rotation=25, ha="right")
    plt.ylabel("Latency (ms)")
    plt.title("Tick Time Latency (p50 & p99)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(fig_dir / "tick_time_p50_p99.png", dpi=150)
    plt.close()

    # 4. Deception precision / recall on 07_contradiction_liars
    dec_res = [r for r in results if r.experiment == "07_contradiction_liars"]
    prec = [np.mean([r.deception_precision for r in dec_res if r.system == s]) * 100 for s in systems]
    rec = [np.mean([r.deception_recall for r in dec_res if r.system == s]) * 100 for s in systems]
    plt.figure(figsize=(9, 4.5))
    plt.bar(x - w / 2, prec, w, label="Precision (%)")
    plt.bar(x + w / 2, rec, w, label="Recall (%)")
    plt.xticks(x, systems, rotation=25, ha="right")
    plt.ylabel("Percentage (%)")
    plt.title("Deception Detection Precision & Recall (Exp 07)")
    plt.ylim(0, 105)
    plt.legend()
    plt.tight_layout()
    plt.savefig(fig_dir / "deception_precision_recall.png", dpi=150)
    plt.close()

    # 5. Confidence calibration curve (Brier score across experiments for SENTIENCE)
    exps = sorted(set(r.experiment for r in results))
    briers = [np.mean([r.brier_score for r in results if r.system == "sentience_full" and r.experiment == e]) for e in exps]
    plt.figure(figsize=(10, 4.5))
    plt.plot(exps, briers, marker="o", linewidth=2, color="#1b9e77")
    plt.xticks(rotation=30, ha="right")
    plt.ylabel("Brier Score (lower is better)")
    plt.title("SENTIENCE Confidence Calibration (Brier Score) Across 12 Experiments")
    plt.ylim(0, max(0.3, max(briers) + 0.05))
    plt.tight_layout()
    plt.savefig(fig_dir / "confidence_calibration_curve.png", dpi=150)
    plt.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=40)
    parser.add_argument("--output", type=str, default="results")
    args = parser.parse_args()

    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)
    experiments = get_experiments()
    all_results: List[EpisodeResult] = []

    for exp_name, env_fn in experiments.items():
        for seed in range(args.seeds):
            sample_env = env_fn(seed)
            agents = make_agents(seed=seed, max_energy=sample_env.max_energy)
            for agent in agents:
                env = env_fn(seed)
                res = run_episode(env, agent, max_steps=500)
                all_results.append(res)

    # Budgeted vs Unbounded comparison on 08_budgeted_cognition
    budgeted_nodes, unbounded_nodes = [], []
    budgeted_comp, unbounded_comp = [], []
    for seed in range(min(args.seeds, 20)):
        e1 = experiments["08_budgeted_cognition"](seed)
        a1 = SentienceFullAgent(seed=seed, max_nodes=200, max_energy=e1.max_energy)
        r1 = run_episode(e1, a1, max_steps=500)
        budgeted_nodes.append(r1.nodes_expanded)
        budgeted_comp.append(1.0 if r1.goal_completed else 0.0)

        e2 = experiments["08_budgeted_cognition"](seed)
        a2 = SentienceFullAgent(seed=seed, max_nodes=200, max_energy=e2.max_energy)
        a2.brain.budget = BudgetConfig(unbounded=True)
        a2.brain.beliefs.budget = a2.brain.budget
        a2.brain.navigator.budget = a2.brain.budget
        r2 = run_episode(e2, a2, max_steps=500)
        unbounded_nodes.append(r2.nodes_expanded)
        unbounded_comp.append(1.0 if r2.goal_completed else 0.0)

    scale_stats = run_scale_200npc(seed=0, ticks=20, num_npcs=200)

    # Save CSV
    csv_path = out_dir / "benchmark_results.csv"
    fieldnames = list(asdict(all_results[0]).keys())
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in all_results:
            writer.writerow(asdict(r))

    # Statistical comparisons: sentience_full vs astar_belief_only per experiment
    p_vals: Dict[str, float] = {}
    stats_summary: Dict[str, dict] = {}
    systems = ["random", "reactive", "fsm", "behavior_tree", "astar_oracle", "astar_belief_only", "sentience_full"]

    for exp_name in experiments:
        s_vals = [100.0 if r.goal_completed else 0.0 for r in all_results if r.experiment == exp_name and r.system == "sentience_full"]
        b_vals = [100.0 if r.goal_completed else 0.0 for r in all_results if r.experiment == exp_name and r.system == "astar_belief_only"]
        p_boot = paired_bootstrap_p(s_vals, b_vals)
        p_wil = wilcoxon_test(s_vals, b_vals)
        d_eff = cohens_d(s_vals, b_vals)
        p_vals[exp_name] = p_boot
        stats_summary[exp_name] = {
            "sentience_mean_pct": round(float(np.mean(s_vals)), 2),
            "belief_only_mean_pct": round(float(np.mean(b_vals)), 2),
            "p_bootstrap": round(p_boot, 5),
            "p_wilcoxon": round(p_wil, 5),
            "cohens_d": round(d_eff, 3),
        }

    holm = holm_bonferroni(p_vals)
    for exp_name, adj_p in holm.items():
        stats_summary[exp_name]["p_holm_bonferroni"] = round(adj_p, 5)

    json_path = out_dir / "benchmark_results.json"
    with json_path.open("w", encoding="utf-8") as f:
        json.dump(
            {
                "seeds": args.seeds,
                "total_episodes": len(all_results),
                "scale_200npc": scale_stats,
                "budgeted_vs_unbounded": {
                    "budgeted_mean_nodes": round(float(np.mean(budgeted_nodes)), 2),
                    "unbounded_mean_nodes": round(float(np.mean(unbounded_nodes)), 2),
                    "budgeted_completion_pct": round(float(np.mean(budgeted_comp)) * 100, 2),
                    "unbounded_completion_pct": round(float(np.mean(unbounded_comp)) * 100, 2),
                },
                "sentience_vs_belief_only_stats": stats_summary,
                "episodes": [asdict(r) for r in all_results],
            },
            f,
            indent=2,
        )

    generate_figures(all_results, out_dir)

    # Write REPORT.md
    lines = [
        "# SENTIENCE Benchmark Report",
        "",
        f"- **Seeds per experiment**: {args.seeds}",
        f"- **Total episodes evaluated**: {len(all_results)} (7 systems × 12 experiments × {args.seeds} seeds)",
        f"- **Scale Test (200 NPCs on 100×100)**: p50={scale_stats['tick_time_p50_ms']} ms, p99={scale_stats['tick_time_p99_ms']} ms, FPS={scale_stats['fps_impact_at_200_npc']}, Avg Memory={scale_stats['avg_memory_kb_per_npc']} KB/NPC",
        f"- **Budgeted vs Unbounded (200 nodes/tick)**: Budgeted {round(float(np.mean(budgeted_comp))*100,1)}% ({round(float(np.mean(budgeted_nodes)),1)} nodes) vs Unbounded {round(float(np.mean(unbounded_comp))*100,1)}% ({round(float(np.mean(unbounded_nodes)),1)} nodes)",
        "",
        "## Goal Completion Rate (%) with 95% Bootstrap CI (7 Systems × 12 Experiments)",
        "",
        "| Experiment | " + " | ".join(systems) + " |",
        "|---|" + "|".join(["---"] * len(systems)) + "|",
    ]
    for exp_name in experiments:
        row = [exp_name]
        for s in systems:
            vals = [100.0 if r.goal_completed else 0.0 for r in all_results if r.experiment == exp_name and r.system == s]
            m, lo, hi = bootstrap_ci_95(vals, n_boot=2000)
            row.append(f"{m:.1f}% [{lo:.1f}, {hi:.1f}]")
        lines.append("| " + " | ".join(row) + " |")

    lines.extend([
        "",
        "## SENTIENCE vs A* + Belief Only (Statistical Significance)",
        "",
        "| Experiment | SENTIENCE | A*+Belief | p (Bootstrap) | p (Holm-Bonf) | p (Wilcoxon) | Cohen's d |",
        "|---|---|---|---|---|---|---|",
    ])
    for exp_name, st in stats_summary.items():
        lines.append(
            f"| {exp_name} | {st['sentience_mean_pct']}% | {st['belief_only_mean_pct']}% | {st['p_bootstrap']} | {st['p_holm_bonferroni']} | {st['p_wilcoxon']} | {st['cohens_d']} |"
        )

    (out_dir / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Benchmark complete: {len(all_results)} episodes saved to {out_dir}/")


if __name__ == "__main__":
    main()
