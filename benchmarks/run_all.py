"""Master benchmark runner (v1.0.1): 7 systems x 12 experiments x N seeds + ECE + real FPS + stats."""

from __future__ import annotations

import argparse
import csv
import json
from dataclasses import asdict
from pathlib import Path
from typing import Callable, Dict, List, Tuple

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
from benchmarks.statistics import (
    bootstrap_ci_95,
    cohens_d,
    expected_calibration_error,
    holm_bonferroni,
    paired_bootstrap_p,
    wilcoxon_test,
)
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
    for y in range(1, 14):
        env.set_tile((9, y), TileType.WALL.value)
    env.set_tile((9, 7), TileType.DOOR.value)
    env.set_tile((3, 11), TileType.KEY.value)
    env.set_tile((13, 13), TileType.GOAL.value)
    return env


def make_stuck_recovery_env(seed: int) -> GridWorld:
    env = GridWorld(width=15, height=15, seed=seed, max_energy=140.0, scenario_name="12_recovery_after_stuck")
    env.npc_pos = (2, 7)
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


def generate_figures(
    results: List[EpisodeResult],
    calib_bins: List[Tuple[float, float, int]],
    ece: float,
    out_dir: Path,
) -> None:
    fig_dir = out_dir / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    systems = ["random", "reactive", "fsm", "behavior_tree", "astar_oracle", "astar_belief_only", "sentience_full"]

    # 1. Goal completion per system
    rates = [np.mean([100.0 if r.goal_completed else 0.0 for r in results if r.system == s]) for s in systems]
    plt.figure(figsize=(9, 4.5))
    plt.bar(systems, rates, color=["#999999", "#8da0cb", "#fc8d62", "#e78ac3", "#66c2a5", "#ffd92f", "#1b9e77"])
    plt.ylabel("Goal Completion Rate (%)")
    plt.title("SENTIENCE v1.0.1: Goal Completion Rate Across 7 Systems")
    plt.xticks(rotation=25, ha="right")
    plt.ylim(0, 105)
    plt.tight_layout()
    plt.savefig(fig_dir / "goal_completion_per_system.png", dpi=150)
    plt.close()

    # 2. Steps to completion per system
    steps_avg = [np.mean([float(r.steps) for r in results if r.system == s]) for s in systems]
    plt.figure(figsize=(9, 4.5))
    plt.bar(systems, steps_avg, color="#4c72b0")
    plt.ylabel("Mean Steps per Episode")
    plt.title("Steps to Completion / Episode Length per System")
    plt.xticks(rotation=25, ha="right")
    plt.tight_layout()
    plt.savefig(fig_dir / "steps_to_completion.png", dpi=150)
    plt.close()

    # 3. Tick time p50 / p99
    p50s = [np.mean([r.tick_time_p50_ms for r in results if r.system == s]) for s in systems]
    p99s = [np.mean([r.tick_time_p99_ms for r in results if r.system == s]) for s in systems]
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

    # 5. Real 10-bin Confidence Calibration Curve (reliability diagram)
    plt.figure(figsize=(6, 6))
    plt.plot([0, 1], [0, 1], "k--", label="Perfect calibration (y=x)")
    if calib_bins:
        confs = [b[0] for b in calib_bins]
        accs = [b[1] for b in calib_bins]
        plt.plot(confs, accs, marker="o", linewidth=2, color="#1b9e77", label=f"SENTIENCE (ECE={ece:.3f})")
    plt.xlabel("Mean Predicted Confidence")
    plt.ylabel("Empirical Accuracy")
    plt.title("Confidence Calibration Curve (10 Bins)")
    plt.xlim(0, 1)
    plt.ylim(0, 1.05)
    plt.legend()
    plt.tight_layout()
    plt.savefig(fig_dir / "confidence_calibration_curve.png", dpi=150)
    plt.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=40)
    parser.add_argument("--output", type=str, default="results")
    parser.add_argument("--benchmark", type=str, default="all", choices=["all", "scale_200npc"])
    parser.add_argument("--fps-mode", type=str, default="real", choices=["real"])
    args = parser.parse_args()

    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.benchmark == "scale_200npc":
        scale_stats = run_scale_200npc(seed=0, ticks=50, num_npcs=200)
        print(json.dumps(scale_stats, indent=2))
        return

    experiments = get_experiments()
    all_results: List[EpisodeResult] = []
    sentience_confs: List[float] = []
    sentience_outs: List[bool] = []

    for exp_name, env_fn in experiments.items():
        for seed in range(args.seeds):
            sample_env = env_fn(seed)
            agents = make_agents(seed=seed, max_energy=sample_env.max_energy)
            for agent in agents:
                env = env_fn(seed)
                res = run_episode(env, agent, max_steps=500)
                all_results.append(res)
                if agent.name == "sentience_full":
                    for p, y in agent.brain.self_model.prediction_outcomes:
                        sentience_confs.append(p)
                        sentience_outs.append(y)

    ece, calib_bins = expected_calibration_error(sentience_confs, sentience_outs, n_bins=10)
    scale_stats = run_scale_200npc(seed=0, ticks=20, num_npcs=200)

    csv_path = out_dir / "benchmark_results.csv"
    fieldnames = list(asdict(all_results[0]).keys())
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in all_results:
            writer.writerow(asdict(r))

    p_vals: Dict[str, float] = {}
    stats_summary: Dict[str, dict] = {}
    systems = ["random", "reactive", "fsm", "behavior_tree", "astar_oracle", "astar_belief_only", "sentience_full"]

    for exp_name in experiments:
        s_vals = [100.0 if r.goal_completed else 0.0 for r in all_results if r.experiment == exp_name and r.system == "sentience_full"]
        b_vals = [100.0 if r.goal_completed else 0.0 for r in all_results if r.experiment == exp_name and r.system == "astar_belief_only"]
        p_boot = paired_bootstrap_p(s_vals, b_vals, n_boot=10000)
        p_wil = wilcoxon_test(s_vals, b_vals)
        d_eff = cohens_d(s_vals, b_vals)
        p_vals[exp_name] = p_boot
        stats_summary[exp_name] = {
            "sentience_mean_pct": round(float(np.mean(s_vals)), 2),
            "belief_only_mean_pct": round(float(np.mean(b_vals)), 2),
            "p_bootstrap": round(p_boot, 5),
            "p_wilcoxon": round(p_wil, 5),
            "cohens_d": "perfect_separation" if np.isinf(d_eff) else round(d_eff, 3),
        }

    holm = holm_bonferroni(p_vals)
    for exp_name, adj_p in holm.items():
        stats_summary[exp_name]["p_holm_bonferroni"] = round(adj_p, 5)

    dec_rows = [r for r in all_results if r.experiment == "07_contradiction_liars" and r.system == "sentience_full"]
    dec_prec = float(np.mean([r.deception_precision for r in dec_rows])) * 100.0
    dec_rec = float(np.mean([r.deception_recall for r in dec_rows])) * 100.0
    dec_f1 = float(np.mean([r.deception_f1 for r in dec_rows])) * 100.0
    dec_ftr = float(np.mean([r.false_trust_rate for r in dec_rows])) * 100.0
    mean_brier = float(np.mean([r.brier_score for r in all_results if r.system == "sentience_full"]))

    json_path = out_dir / "benchmark_results.json"
    with json_path.open("w", encoding="utf-8") as f:
        json.dump(
            {
                "version": "1.0.1",
                "seeds": args.seeds,
                "total_episodes": len(all_results),
                "scale_200npc": scale_stats,
                "deception_summary_exp07": {
                    "precision_pct": round(dec_prec, 2),
                    "recall_pct": round(dec_rec, 2),
                    "f1_pct": round(dec_f1, 2),
                    "false_trust_rate_pct": round(dec_ftr, 2),
                },
                "calibration": {
                    "brier_score": round(mean_brier, 4),
                    "ece": round(ece, 4),
                    "bins": [{"mean_conf": round(c, 4), "mean_acc": round(a, 4), "count": n} for c, a, n in calib_bins],
                },
                "sentience_vs_belief_only_stats": stats_summary,
                "episodes": [asdict(r) for r in all_results],
            },
            f,
            indent=2,
        )

    generate_figures(all_results, calib_bins, ece, out_dir)
    print(f"Benchmark complete: {len(all_results)} episodes saved to {out_dir}/")


if __name__ == "__main__":
    main()
