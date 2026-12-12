# SENTIENCE v1.0.0 — Independent Audit Report (`AUDIT_REPORT.md`)

## ملخص بالعربية

هذا تقرير تدقيق تاريخي للإصدار 1.0.0، ويعرض الادعاءات التي جرى فحصها والفجوات التي وُجدت حينها. لا يمثل حالة الإصدار الحالي أو تحقق المحركات الحالي.

**Date**: 2026-12-11  
**Target**: `SENTIENCE v1.0.0` (commit `ad804dd`)  
**Scope**: Code, tests, baselines, statistical functions, missing metrics, and clean-room reproducibility.

---

## 1. Claims vs. Verified Reality

| Claim (v1.0.0) | Claimed Value | Verified Reality | Delta / Discrepancy | Verdict |
|---|---|---|---|---|
| `sentience/` LOC | 1,740 | 1,740 (11 `.py` files) | 0 | Verified |
| `TODO`/`FIXME`/`pass$` | 0 | 0 `TODO/FIXME`, 0 `pass$`, 2 `return None` | 0 | Verified |
| Unit + Integration Tests | 33/33 pass | 33/33 pass (`audit_tests.log`), 3–19 asserts/file | 0 | Verified |
| `Cohen's d` (Exp 03, Exp 09) | `999.0` | Mathematically invalid placeholder for zero-variance separation | Should be `inf` / `"perfect_separation"` | **Statistical Error** |
| `p_bootstrap` (Exp 03, Exp 09) | `0.0` | Impossible (`min = 1/10000 = 0.0001`) | Floor missing | **Statistical Error** |
| `astar_belief_only` Exp 03 (`dynamic_rules`) | 0.0% | 0.0% (`steps=500, energy_left=8.5` on seed 0) — no replan on gate/relay change | Strawman baseline | **Broken Baseline** |
| `astar_belief_only` Exp 09 (`energy_starvation`) | 0.0% | 0.0% (`steps=16, energy_left=0.0` on seed 0) — no energy/cache awareness | Strawman baseline | **Broken Baseline** |
| `fsm_agent` Exp 01–05, 07–08, 10 | 100.0% | 100% because right-hand-wall/seek-goal hit open diagonal, 0% on multi_hop/energy/stuck | No replanning or energy check | **Weak Baseline** |
| `Deception Precision` | Not reported in `REPORT.md` | Hardcoded `1.0 if dec_det > 0` in `metrics.py`; `false_positive` not tracked | Missing real FP tracking | **Missing Metric** |
| `False Trust Rate` | Not in `REPORT.md` | Tracked only per-source count, not against `true_liars` set | Incomplete metric | **Incomplete Metric** |
| `FPS @ 200 NPC` | `21.63 FPS` | Derived from `1000.0 / avg_frame` over 20 ticks; below 60 FPS real-time target | Omitted from `LIMITATIONS.md` | **Undisclosed Limitation** |
| `Brier score` | `0.039` | Computed on `self_model.prediction_outcomes`; ECE & reliability curve missing | No ECE / calibration bins | **Incomplete Metric** |

---

## 2. Detailed Findings

### 2.1 Code & Tests (`2.1` & `2.2`)
- `sentience/` contains 1,740 lines across 11 Python files with zero `TODO`/`FIXME`/`HACK` markers and zero empty `pass` stubs.
- `tests/` contains 33 tests across 10 files (`test_meta.py` has 3 asserts; others have 5–19 asserts). All 33 pass in 0.88s.

### 2.2 Baselines (`2.3`)
- `benchmarks/baselines/astar_belief_only.py`:
  - `grep` for `replan`, `dynamic`, `rule_change`, `energy` returned **0 matches**.
  - It never checks `obs.energy`, never avoids hazards when low on energy, never seeks `cache` or `relay`, and never invalidates its path when gates/rules change.
- `benchmarks/baselines/fsm_agent.py`:
  - Only checks `obs.energy < 2.0` (too late to survive) and rotates fixed direction list without pathfinding or replanning.
- `benchmarks/baselines/behavior_tree_agent.py`:
  - Has cache check at `energy < 50`, but lacks a hazard-avoidance selector when `energy < 20%` and lacks a fallback planner.

### 2.3 Statistics (`2.4`)
- `benchmarks/statistics.py`:
  - `cohens_d` returns `math.copysign(999.0, diff_mean)` when `pooled == 0`. This must return `float("inf")` (or `float("-inf")`) and be rendered as `"perfect_separation"` in reports.
  - `paired_bootstrap_p` can return `0.0`, violating the `1 / n_iterations` floor (`0.0001` for `n=10000`).
  - `wilcoxon_test` uses `zero_method="wilcox"` instead of `zero_method="zsplit"`.

### 2.4 Missing Metrics (`2.5`)
- `deception_precision` in `metrics.py` does not track false positives (`detected_liars - true_liars`).
- `expected_calibration_error` (ECE) and 10-bin calibration curve are missing (v1.0.0 plotted Brier score per experiment instead of confidence-vs-accuracy reliability curve).
- `measure_fps` using `time.perf_counter()` over `n_ticks=1000` is missing.
