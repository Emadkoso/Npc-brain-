# Changelog

## v1.0.1 (2026-12-11) — Audit, Repair, and Honesty Pass
- **[AUDIT]**: Added `AUDIT_REPORT.md` documenting statistical errors (`Cohen's d=999`, `p=0.0`), strawman baselines (`astar_belief_only` lacking energy/replan), and missing metrics in `v1.0.0`.
- **[FIX] `benchmarks/statistics.py`**: Fixed `cohens_d` to return `float('inf')` (reported as `"perfect_separation"`) instead of `999`; fixed `paired_bootstrap_p` to enforce minimum `1 / n_iterations` (`0.0001`, never `0.0`); updated `wilcoxon_test` to `zero_method="zsplit"`; added `brier_score` and `expected_calibration_error` (ECE) with 5 new unit tests.
- **[FIX] `benchmarks/baselines/`**: Repaired `astar_belief_only.py` (energy-aware hazard cost, cache/key/relay targeting, rule-change replanning), `fsm_agent.py` (replan & energy check), and `behavior_tree_agent.py` (energy-aware selector & fallback).
- **[FEAT] `benchmarks/metrics.py` & `run_all.py`**: Added `deception_metrics` (Precision, Recall, F1), `false_trust_rate`, real wall-clock `measure_fps`, and 10-bin Confidence Calibration Curve (`ECE = 0.0466`).
- **[DOCS]**: Rewrote `results/REPORT.md` and `docs/LIMITATIONS.md` with honest parity findings and real `16.02–22.14 FPS` at 200 NPCs.

## v1.0.0 (2026-12-11)
- Initial release of `sentience-npc` zero-dependency SDK.
