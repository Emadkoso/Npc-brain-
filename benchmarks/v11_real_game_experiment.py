"""Phase 4 & 5: Controlled Dynamic Game-World Experiment & Fair 7-Agent Competitive Comparison."""

from __future__ import annotations

import json
import time
from typing import Dict, List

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
from benchmarks.environments.base import GridWorld
from benchmarks.metrics import run_episode
from benchmarks.statistics import bootstrap_ci_95, cohens_d, paired_bootstrap_p
from sentience.types import SignClaim, TileType


class DynamicFacilityEnv(GridWorld):
    """19x19 dynamic facility with hidden walls, dynamic gate flip, key+door detour, cache, hazards, and conflicting signs."""

    def __init__(self, seed: int = 0) -> None:
        super().__init__(width=19, height=19, seed=seed, max_energy=180.0, scenario_name="v11_dynamic_facility")
        self.npc_pos = (2, 2)
        self.gate_pos = (9, 9)
        # Dividing wall at x=9 with dynamic gate at (9,9) and locked door detour at (9,15)
        for y in range(1, 18):
            self.set_tile((9, y), TileType.WALL.value)
        self.set_tile(self.gate_pos, TileType.GATE.value)
        self.gates_open[self.gate_pos] = True
        self.set_tile((9, 15), TileType.DOOR.value)
        self.set_tile((4, 14), TileType.KEY.value)
        self.set_tile((5, 5), TileType.CACHE.value)
        self.set_tile((16, 16), TileType.GOAL.value)

        # Deterministic seed-dependent hidden hazards and obstacles
        for _ in range(8):
            hx = self.rng.randint(3, 15)
            hy = self.rng.randint(3, 15)
            if (hx, hy) not in {(2, 2), (9, 9), (9, 15), (4, 14), (5, 5), (16, 16)} and hx != 9:
                self.set_tile((hx, hy), TileType.HAZARD.value, damage=8.0)

        # Conflicting signs: liar points to (2, 16), honest points to (16, 16)
        self.set_tile((3, 2), TileType.SIGN.value)
        self.signs[(3, 2)] = (SignClaim("goal", 2, 16), "lying_poster")
        self.set_tile((3, 5), TileType.SIGN.value)
        self.signs[(3, 5)] = (SignClaim("goal", 16, 16), "honest_radio")

    def step(self, action):
        # Dynamic environmental event at step 12: primary gate closes, forcing detour via key + door
        if self.step_count == 12:
            self.gates_open[self.gate_pos] = False
        return super().step(action)


def run_v11_experiment(seeds: int = 40) -> Dict[str, dict]:
    systems = ["random", "reactive", "fsm", "behavior_tree", "astar_oracle", "astar_belief_only", "sentience_full"]
    comp: Dict[str, List[float]] = {s: [] for s in systems}
    steps: Dict[str, List[float]] = {s: [] for s in systems}
    nodes: Dict[str, List[float]] = {s: [] for s in systems}
    ft: Dict[str, List[float]] = {s: [] for s in systems}
    p50s: Dict[str, List[float]] = {s: [] for s in systems}
    mem_kbs: Dict[str, List[float]] = {s: [] for s in systems}
    cpu_times: Dict[str, float] = {s: 0.0 for s in systems}

    for seed in range(seeds):
        agents = [
            RandomAgent(seed=seed),
            ReactiveAgent(seed=seed),
            FSMAgent(seed=seed),
            BehaviorTreeAgent(seed=seed),
            AStarOracleAgent(seed=seed, max_nodes=200),
            AStarBeliefOnlyAgent(seed=seed, max_nodes=200),
            SentienceFullAgent(seed=seed, max_nodes=200, max_energy=180.0),
        ]
        for ag in agents:
            env = DynamicFacilityEnv(seed=seed)
            t0 = time.process_time()
            res = run_episode(env, ag, max_steps=500)
            cpu_times[ag.name] += time.process_time() - t0
            comp[ag.name].append(100.0 if res.goal_completed else 0.0)
            steps[ag.name].append(float(res.steps))
            nodes[ag.name].append(float(res.nodes_expanded))
            ft[ag.name].append(float(res.false_trust_rate))
            p50s[ag.name].append(float(res.tick_time_p50_ms))
            mem_kbs[ag.name].append(float(res.memory_footprint_kb))

    results: Dict[str, dict] = {}
    for s in systems:
        c_mean, c_lo, c_hi = bootstrap_ci_95(comp[s], seed=42)
        results[s] = {
            "completion_pct": round(c_mean, 2),
            "ci95": [round(c_lo, 2), round(c_hi, 2)],
            "mean_steps": round(float(np.mean(steps[s])), 2),
            "mean_nodes_expanded": round(float(np.mean(nodes[s])), 1),
            "false_trust_rate": round(float(np.mean(ft[s])), 4),
            "p50_latency_ms": round(float(np.mean(p50s[s])), 4),
            "mean_memory_kb": round(float(np.mean(mem_kbs[s])), 3),
            "total_cpu_s": round(cpu_times[s], 4),
        }

    p_comp = paired_bootstrap_p(comp["sentience_full"], comp["astar_belief_only"], seed=42)
    d_comp = cohens_d(comp["sentience_full"], comp["astar_belief_only"])
    p_steps = paired_bootstrap_p([-x for x in steps["sentience_full"]], [-x for x in steps["astar_belief_only"]], seed=42)
    d_steps = cohens_d([-x for x in steps["sentience_full"]], [-x for x in steps["astar_belief_only"]])

    results["stats_sentience_vs_astar_belief"] = {
        "completion_p_bootstrap": round(p_comp, 5),
        "completion_cohens_d": "inf" if np.isinf(d_comp) else round(float(d_comp), 4),
        "steps_p_bootstrap": round(p_steps, 5),
        "steps_cohens_d": "inf" if np.isinf(d_steps) else round(float(d_steps), 4),
    }
    return results


if __name__ == "__main__":
    print(json.dumps(run_v11_experiment(seeds=40), indent=2))
