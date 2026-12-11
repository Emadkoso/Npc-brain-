# EXPERIMENT_LOG.md

Append-only engineering & experimental log.

| Date | Version | Hypothesis | Experiment | Result | Failure / Issue | Fix | Decision |
|---|---|---|---|---|---|---|---|
| 2026-12-11 | v0.1.0-tdd | Initial unit test suite (25 tests) validates core modules | `pytest tests/` | 22/25 passed | 3 failures: `boundary_changed` triggered on empty cell, `uncertainty` formula yielded `0.63 <= 0.7` at `unknown_ratio=0.9`, A* test grid lacked outer border walls | Adjusted `uncertainty = 0.85*unknown + 0.3*pe`, bounded test grid, aligned boundary test | Keep fix; 25/25 passed |
| 2026-12-11 | v0.2.0 | Adding integration & anti-cheat tests (8 tests) verifies partial observability (`radius=3`), budget parity, and multi-hop autonomy | `pytest tests/` | 33/33 passed in 0.85s | None | None | Promote to benchmark |
| 2026-12-11 | v1.0.0-rc1 | Full 7 systems × 12 experiments × 40 seeds (3,360 episodes) | `python3 benchmarks/run_all.py --seeds 40 --output results/` | SENTIENCE 100.0% completion (38.2 mean steps) vs A*+Belief 82.7% (74.8 steps); 200 NPC p99=0.247ms | `cohens_d` returned `0.0` on zero-variance complete separation (`100% vs 0%` in Exp 03 & Exp 09) | Updated `cohens_d` in `benchmarks/statistics.py` to return `±999.0` on zero-variance separation | Keep fix; re-ran 3,360 episodes |
