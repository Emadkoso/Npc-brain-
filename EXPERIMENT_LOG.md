# EXPERIMENT_LOG.md

## ملخص بالعربية

يسجل هذا الملف نتائج تجارب وقياسات تاريخية وإصلاحات مرتبطة بها. النتائج تخص إعدادات الاختبار المذكورة ولا تمثل ضمانًا للأداء أو تحققًا لتكامل محرك.

Append-only engineering & experimental log.

| Date | Version | Hypothesis | Experiment | Result | Failure / Issue | Fix | Decision |
|---|---|---|---|---|---|---|---|
| 2026-12-11 | v0.1.0-tdd | Initial unit test suite (25 tests) validates core modules | `pytest tests/` | 22/25 passed | 3 failures: `boundary_changed` triggered on empty cell, `uncertainty` formula yielded `0.63 <= 0.7` at `unknown_ratio=0.9`, A* test grid lacked outer border walls | Adjusted `uncertainty = 0.85*unknown + 0.3*pe`, bounded test grid, aligned boundary test | Keep fix; 25/25 passed |
| 2026-12-11 | v0.2.0 | Adding integration & anti-cheat tests (8 tests) verifies partial observability (`radius=3`), budget parity, and multi-hop autonomy | `pytest tests/` | 33/33 passed in 0.85s | None | None | Promote to benchmark |
| 2026-12-11 | v1.0.0-rc1 | Full 7 systems × 12 experiments × 40 seeds (3,360 episodes) | `python3 benchmarks/run_all.py --seeds 40 --output results/` | SENTIENCE 100.0% completion (38.2 mean steps) vs A*+Belief 82.7% (74.8 steps); 200 NPC p99=0.247ms | `cohens_d` returned `0.0` on zero-variance complete separation (`100% vs 0%` in Exp 03 & Exp 09) | Updated `cohens_d` in `benchmarks/statistics.py` to return `±999.0` on zero-variance separation | Keep fix; re-ran 3,360 episodes |

## v1.0.2 Upgrade Validation (2026-12-11)
- **Pytest Suite**: 46/46 passed (38 existing + 8 regression tests in `tests/test_v102_regressions.py`).
- **Full Benchmark (`./run_full_benchmark.sh`)**: 3,360 episodes + 4 examples passed.
- **Scaling Matrix (`benchmarks/v102_validation.py`, 50 ticks, 100x100 grid)**:
  - 1 NPC: `9622.17 FPS` (`p50=0.0591ms`, `mem=65.57 KB`)
  - 10 NPCs: `862.62 FPS` (`p50=0.0671ms`, `mem=87.11 KB/NPC`)
  - 50 NPCs: `168.39 FPS` (`p50=0.0689ms`, `mem=90.24 KB/NPC`)
  - 100 NPCs: `78.35 FPS` (`p50=0.0699ms`, `mem=91.34 KB/NPC`)
  - 200 NPCs: `38.09 FPS` (`p50=0.0723ms`, `p99=0.0883ms`, `mem=91.56 KB/NPC`) — improved from `14.91 FPS` pre-upgrade
  - 500 NPCs: `13.94 FPS` (`p50=0.0774ms`, `mem=88.64 KB/NPC`)

## v1.1.0 Real-Game Validation (2026-12-11)
- **Pytest Suite**: 51/51 passed (`tests/test_v11_architecture.py` added).
- **Dynamic Facility Experiment (19x19, 40 seeds, 7 baselines)**: `sentience_full` `100.0%` completion (`0.0` false trust rate, `0.0707 ms` p50 latency) vs `astar_belief_only` `100.0%` (`1.0` false trust rate, `30.0` mean steps vs `100.05` cautious exploration).
- **Scalability (1..1000 NPCs with `tracemalloc` + `VmRSS`)**: 100,000 ticks on 1 NPC showed `0.0 KB` RSS growth between ticks 10,000 and 100,000.
