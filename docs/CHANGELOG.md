# Changelog

## v1.1.0 (2026-12-11) — Real Game Validation & Commercial Readiness
- **[CORE] `sentience/brain.py` & `sentience/scheduler.py`**: Added deterministic `to_dict()` / `from_dict()` cognitive state save/load, `get_debug_snapshot()`, optional `thread_safe=True` (`RLock`), `NaN`/invalid observation sanitization, and `StaggeredScheduler` for multi-NPC tick scheduling.
- **[FIX] `sentience/beliefs.py` & `sentience/navigator.py`**: Fixed `max_belief_size` consolidation ratio when single-tick additions exceed cap; fixed `find_frontier_bfs` to honor `BudgetConfig.max_nodes_expanded_per_tick` (200) instead of hardcoded `120` (fixing 19x19 dynamic facility completion from `40.0%` to `100.0%`).
- **[DEMOS]**: Added complete Unity 2021.3+ demo (`integrations/unity/SentienceDemo/`) and Godot 4.3+ demo (`integrations/godot/SentienceDemo/`) with 3 autonomous NPCs and live debug HUDs (`IMPLEMENTED BUT NOT FULLY VERIFIED` — engine binaries unavailable in Linux container).
- **[BENCHMARKS]**: Added `benchmarks/v11_real_game_experiment.py` (19x19 dynamic facility, 7 baselines, 40 seeds) and `benchmarks/v11_scalability.py` (1..1000 NPCs + actual `VmRSS`/`tracemalloc` memory + 100,000-tick stability).
- **[DOCS & CI]**: Added `docs/API_REFERENCE.md`, `docs/QUICKSTART_ENGINES.md`, `examples/05_multi_npc_and_save_load.py`, `examples/06_memory_and_belief_debug.py`, and upgraded `.github/workflows/ci.yml`.

## v1.0.2 (2026-12-11) — Memory, Belief Integrity, Local Uncertainty & Throughput
- Bounded `tick_times_ms`, `errors_history`, `prediction_outcomes`, and `pending_claims` with exact cumulative Brier/accuracy tracking.
- Fixed cross-cell belief confidence contamination, separated local `(2r+1)^2` uncertainty from global memory, added evidence aging and `MetaMonitor` source contradiction signals, and improved 200-NPC throughput to `38.09 FPS`.

## v1.0.1 (2026-12-11) — Audit, Repair, and Honesty Pass
- **[AUDIT]**: Added `AUDIT_REPORT.md` documenting statistical errors (`Cohen's d=999`, `p=0.0`), strawman baselines (`astar_belief_only` lacking energy/replan), and missing metrics in `v1.0.0`.
- **[FIX] `benchmarks/statistics.py`**: Fixed `cohens_d` to return `float('inf')` (reported as `"perfect_separation"`) instead of `999`; fixed `paired_bootstrap_p` to enforce minimum `1 / n_iterations` (`0.0001`, never `0.0`); updated `wilcoxon_test` to `zero_method="zsplit"`; added `brier_score` and `expected_calibration_error` (ECE) with 5 new unit tests.
- **[FIX] `benchmarks/baselines/`**: Repaired `astar_belief_only.py` (energy-aware hazard cost, cache/key/relay targeting, rule-change replanning), `fsm_agent.py` (replan & energy check), and `behavior_tree_agent.py` (energy-aware selector & fallback).
- **[FEAT] `benchmarks/metrics.py` & `run_all.py`**: Added `deception_metrics` (Precision, Recall, F1), `false_trust_rate`, real wall-clock `measure_fps`, and 10-bin Confidence Calibration Curve (`ECE = 0.0466`).
- **[DOCS]**: Rewrote `results/REPORT.md` and `docs/LIMITATIONS.md` with honest parity findings and real `16.02–22.14 FPS` at 200 NPCs.

## v1.0.0 (2026-12-11)
- Initial release of `sentience-npc` zero-dependency SDK.
