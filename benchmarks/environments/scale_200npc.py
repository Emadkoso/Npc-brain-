"""8. scale_200npc — 200 NPCs on a 100x100 grid for latency/memory/FPS benchmarking."""

from __future__ import annotations

import time
from typing import Dict, List

from benchmarks.environments.base import GridWorld
from sentience.brain import NPCBrain
from sentience.types import BudgetConfig, TileType


def run_scale_200npc(seed: int = 0, ticks: int = 20, num_npcs: int = 200) -> Dict[str, float]:
    env = GridWorld(width=100, height=100, seed=seed, max_energy=200.0, scenario_name="scale_200npc")
    env.set_tile((98, 98), TileType.GOAL.value)

    brains: List[NPCBrain] = [
        NPCBrain(seed=seed + i, max_energy=200.0, budget=BudgetConfig(max_nodes_expanded_per_tick=200))
        for i in range(num_npcs)
    ]
    positions = [(1 + (i % 20), 1 + (i // 20)) for i in range(num_npcs)]

    tick_times: List[float] = []
    frame_times_ms: List[float] = []

    for step in range(ticks):
        frame_t0 = time.perf_counter()
        for i, brain in enumerate(brains):
            env.npc_pos = positions[i]
            env.step_count = step
            obs = env.get_observation()
            t0 = time.perf_counter()
            cmd = brain.step(obs)
            tick_times.append((time.perf_counter() - t0) * 1000.0)
            # Simple position update for scale test
            if cmd.target is not None and env.grid.get(cmd.target) != TileType.WALL.value:
                positions[i] = cmd.target
        frame_times_ms.append((time.perf_counter() - frame_t0) * 1000.0)

    tick_times.sort()
    p50 = tick_times[len(tick_times) // 2] if tick_times else 0.0
    p99 = tick_times[min(len(tick_times) - 1, int(len(tick_times) * 0.99))] if tick_times else 0.0
    avg_frame = sum(frame_times_ms) / len(frame_times_ms) if frame_times_ms else 0.0
    mem_kb = sum(b.memory_footprint_kb() for b in brains) / len(brains)
    return {
        "num_npcs": float(num_npcs),
        "ticks": float(ticks),
        "tick_time_p50_ms": round(p50, 4),
        "tick_time_p99_ms": round(p99, 4),
        "frame_time_200npc_ms": round(avg_frame, 4),
        "fps_impact_at_200_npc": round(1000.0 / max(0.01, avg_frame), 2),
        "avg_memory_kb_per_npc": round(mem_kb, 3),
    }
