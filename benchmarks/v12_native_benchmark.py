"""Single-thread native C++17 scalability benchmark for SENTIENCE v1.2."""

import time
import resource
from sentience.native_bridge import NativeBatchRunner


def run_benchmark(npc_count: int, ticks: int, lite_mode: bool, use_cached_fast: bool) -> dict:
    runner = NativeBatchRunner(
        count=npc_count,
        seed_base=1000,
        lite_mode=lite_mode,
        cells_per_npc=25,
    )

    # Populate a 5x5 visible neighborhood per NPC (with a wall to force real pathfinding)
    for i in range(npc_count):
        base = i * 25
        idx = 0
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                c = runner.cell_pool[base + idx]
                c.x = dx
                c.y = dy
                c.tile_type = 1 if (dx == 2 and dy in (-1, 0, 1)) else 0
                c.overlay = 0
                c.has_sign_claim = 0
                c.sign_source_id = -1
                c.hazard_damage = 0.0
                c.gate_open = 1
                idx += 1
        obs = runner.observations[i]
        obs.has_goal = 1
        obs.goal_x = 12
        obs.goal_y = 0

    # Warmup
    for t in range(5):
        for i in range(npc_count):
            runner.observations[i].step = t
            runner.observations[i].pos_x = (t % 3)
            runner.observations[i].pos_y = 0
        runner.step_all(use_cached_fast=use_cached_fast)

    rss_before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    t0 = time.perf_counter()
    for t in range(5, 5 + ticks):
        for i in range(npc_count):
            runner.observations[i].step = t
            runner.observations[i].pos_x = (t % 3)
        runner.step_all(use_cached_fast=use_cached_fast)
    t1 = time.perf_counter()
    rss_after = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss

    # Also measure pure C++ batch call time excluding Python observation loop
    t_cpp0 = time.perf_counter()
    for _ in range(ticks):
        runner.step_all(use_cached_fast=use_cached_fast)
    t_cpp1 = time.perf_counter()

    total_s = t1 - t0
    cpp_s = t_cpp1 - t_cpp0
    return {
        "npcs": npc_count,
        "ticks": ticks,
        "lite_mode": lite_mode,
        "cached_fast": use_cached_fast,
        "e2e_fps": round(ticks / total_s, 2),
        "cpp_only_fps": round(ticks / cpp_s, 2),
        "cpp_frame_ms": round((cpp_s / ticks) * 1000.0, 3),
        "rss_kb": rss_after,
        "rss_delta_kb": rss_after - rss_before,
    }


if __name__ == "__main__":
    configs = [
        (200, 100, False, False),
        (1000, 100, False, False),
        (1000, 100, False, True),
        (1000, 100, True, True),
        (2000, 100, True, True),
    ]
    for npcs, ticks, lite, fast in configs:
        r = run_benchmark(npcs, ticks, lite, fast)
        print(
            f"NPCs={r['npcs']:4d} | lite={str(r['lite_mode']):5s} | fast={str(r['cached_fast']):5s} "
            f"| C++ FPS={r['cpp_only_fps']:8.2f} ({r['cpp_frame_ms']:6.3f} ms/frame) "
            f"| E2E(Py+C++) FPS={r['e2e_fps']:7.2f} | RSS={r['rss_kb']} KB"
        )
