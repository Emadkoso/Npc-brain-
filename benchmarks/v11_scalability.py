"""Phase 6: Scalability (1..1000 NPCs) & Actual Process/Heap Memory Measurement."""

from __future__ import annotations

import gc
import json
import os
import platform
import time
import tracemalloc
from typing import Dict, List

from benchmarks.environments.base import GridWorld
from sentience import NPCBrain, StaggeredScheduler
from sentience.types import BudgetConfig, TileType


def _process_rss_kb() -> float:
    try:
        with open("/proc/self/status", "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("VmRSS:"):
                    return float(line.split()[1])
    except OSError:
        pass
    return 0.0


def benchmark_group(num_npcs: int, ticks: int, stagger_groups: int = 1) -> Dict[str, float]:
    gc.collect()
    tracemalloc.start()
    rss_before = _process_rss_kb()
    heap_before, _ = tracemalloc.get_traced_memory()

    env = GridWorld(width=100, height=100, seed=0, max_energy=500.0, scenario_name=f"scale_{num_npcs}")
    env.set_tile((98, 98), TileType.GOAL.value)

    brains = [
        NPCBrain(seed=i, max_energy=500.0, budget=BudgetConfig(max_nodes_expanded_per_tick=200))
        for i in range(num_npcs)
    ]
    sched = StaggeredScheduler(stagger_groups=stagger_groups) if stagger_groups > 1 else None
    if sched is not None:
        for i, b in enumerate(brains):
            sched.register(f"npc_{i}", b)

    positions = [(1 + (i % 30), 1 + (i // 30)) for i in range(num_npcs)]
    tick_times: List[float] = []

    gc_before = gc.get_count()
    cpu_start = time.process_time()
    wall_start = time.perf_counter()

    for step in range(ticks):
        if sched is None:
            for i, brain in enumerate(brains):
                env.npc_pos = positions[i]
                env.step_count = step
                obs = env.get_observation()
                t0 = time.perf_counter()
                cmd = brain.step(obs)
                tick_times.append((time.perf_counter() - t0) * 1000.0)
                if cmd.target is not None and env.grid.get(cmd.target) != TileType.WALL.value:
                    positions[i] = cmd.target
        else:
            obs_map = {}
            for i in range(num_npcs):
                env.npc_pos = positions[i]
                env.step_count = step
                obs_map[f"npc_{i}"] = env.get_observation()
            t0 = time.perf_counter()
            cmds, _ = sched.step_all(obs_map, tick=step)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            tick_times.append(dt_ms / max(1, num_npcs))
            for i in range(num_npcs):
                cmd = cmds[f"npc_{i}"]
                if cmd.target is not None and env.grid.get(cmd.target) != TileType.WALL.value:
                    positions[i] = cmd.target

    wall_elapsed = time.perf_counter() - wall_start
    cpu_elapsed = time.process_time() - cpu_start
    gc_after = gc.get_count()

    heap_current, heap_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    rss_after = _process_rss_kb()

    tick_times.sort()
    n = len(tick_times)
    avg_ms = sum(tick_times) / max(1, n)
    p50 = tick_times[n // 2]
    p95 = tick_times[min(n - 1, int(n * 0.95))]
    p99 = tick_times[min(n - 1, int(n * 0.99))]
    max_ms = tick_times[-1] if tick_times else 0.0
    est_mem_per_npc = sum(b.memory_footprint_kb() for b in brains) / num_npcs

    return {
        "num_npcs": num_npcs,
        "ticks": ticks,
        "stagger_groups": stagger_groups,
        "fps": round(ticks / max(1e-9, wall_elapsed), 2),
        "wall_time_s": round(wall_elapsed, 4),
        "cpu_time_s": round(cpu_elapsed, 4),
        "cpu_util_pct": round((cpu_elapsed / max(1e-9, wall_elapsed)) * 100.0, 1),
        "avg_latency_ms": round(avg_ms, 4),
        "p50_ms": round(p50, 4),
        "p95_ms": round(p95, 4),
        "p99_ms": round(p99, 4),
        "max_ms": round(max_ms, 4),
        "est_mem_per_npc_kb": round(est_mem_per_npc, 3),
        "tracemalloc_delta_kb": round((heap_current - heap_before) / 1024.0, 2),
        "tracemalloc_peak_kb": round(heap_peak / 1024.0, 2),
        "process_rss_before_kb": round(rss_before, 1),
        "process_rss_after_kb": round(rss_after, 1),
        "process_rss_delta_kb": round(rss_after - rss_before, 1),
        "gc_gen0_delta": gc_after[0] - gc_before[0],
    }


def run_v11_scalability() -> Dict[str, object]:
    matrix_100 = [benchmark_group(n, ticks=100, stagger_groups=1) for n in (1, 10, 50, 100, 200, 500, 1000)]
    staggered = [
        benchmark_group(200, ticks=100, stagger_groups=4),
        benchmark_group(1000, ticks=100, stagger_groups=4),
    ]
    long_runs = [
        benchmark_group(1, ticks=1000, stagger_groups=1),
        benchmark_group(1, ticks=10000, stagger_groups=1),
        benchmark_group(1, ticks=100000, stagger_groups=1),
    ]
    return {
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "cpu_count": os.cpu_count(),
        },
        "matrix_100_ticks": matrix_100,
        "staggered_4_groups": staggered,
        "long_running_1_npc": long_runs,
    }


if __name__ == "__main__":
    print(json.dumps(run_v11_scalability(), indent=2))
