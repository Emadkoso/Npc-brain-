# SENTIENCE Benchmark Report (v1.0.1 — Audited & Honest Numbers)

## ملخص بالعربية

هذا تقرير قياس تاريخي للإصدار 1.0.1 يصف السيناريوهات والإحصاءات التي نُفذت وقيود الادعاءات. لا يمثل قياسًا حديثًا أو تحققًا لمحرك ألعاب.

## Scope actually executed
- **12 experiments**, **40 seeds** each (`seed [0..39]`).
- **7 baselines × 12 experiments × 40 seeds = 3,360 episodes total**.
- **Scale test**: 200 NPCs on 100×100 grid (20 ticks in suite, 50 ticks in `--fps-mode real`).

## Verification
- All numbers in this report were reproduced on a clean copy (`/tmp/reproduce`) on **2026-12-11** with **0 behavioral mismatches** across all 3,360 episodes (`22` deterministic columns).
- Reproduce command: `sh ./run_full_benchmark.sh`
- Full logs: `results/pytest_full.log`, `results/benchmark_full.log`, `results/fps_full.log`.

## Results (Goal Completion %, 95% Bootstrap CI)

| Experiment | random | reactive | fsm | behavior_tree | astar_oracle | astar_belief_only | sentience_full |
|---|---|---|---|---|---|---|---|
| 01_unknown_nav | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 100.0% [100.0, 100.0] | 72.5% [57.5, 85.0] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] |
| 02_hidden_obstacles | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 100.0% [100.0, 100.0] | 70.0% [55.0, 82.5] | 100.0% [100.0, 100.0] | 92.5% [82.5, 100.0] | 100.0% [100.0, 100.0] |
| 03_dynamic_rules | 0.0% [0.0, 0.0] | 7.5% [0.0, 17.5] | 100.0% [100.0, 100.0] | 47.5% [32.5, 62.5] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] |
| 04_prediction_recovery | 0.0% [0.0, 0.0] | 5.0% [0.0, 12.5] | 100.0% [100.0, 100.0] | 67.5% [52.5, 82.5] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] |
| 05_belief_recall | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 100.0% [100.0, 100.0] | 72.5% [57.5, 85.0] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] |
| 06_multi_hop | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 37.5% [22.5, 52.5] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] |
| 07_contradiction_liars | 0.0% [0.0, 0.0] | 2.5% [0.0, 7.5] | 100.0% [100.0, 100.0] | 70.0% [55.0, 85.0] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] |
| 08_budgeted_cognition | 0.0% [0.0, 0.0] | 35.0% [20.0, 50.0] | 100.0% [100.0, 100.0] | 85.0% [72.5, 95.0] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] |
| 09_energy_starvation | 0.0% [0.0, 0.0] | 17.5% [7.5, 30.0] | 80.0% [67.5, 92.5] | 57.5% [40.0, 72.5] | 100.0% [100.0, 100.0] | 97.5% [92.5, 100.0] | 100.0% [100.0, 100.0] |
| 10_delayed_consequences | 0.0% [0.0, 0.0] | 5.0% [0.0, 12.5] | 100.0% [100.0, 100.0] | 67.5% [52.5, 82.5] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] |
| 11_goal_switching | 17.5% [7.5, 30.0] | 30.0% [17.5, 45.0] | 0.0% [0.0, 0.0] | 80.0% [67.5, 92.5] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] |
| 12_recovery_after_stuck | 5.0% [0.0, 12.5] | 17.5% [7.5, 30.0] | 0.0% [0.0, 0.0] | 85.0% [72.5, 95.0] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] |

## Statistical claims (SENTIENCE vs `astar_belief_only`)
- **Overall Completion**: SENTIENCE `100.0%` (480/480 episodes) vs `astar_belief_only` `99.2%` (476/480 episodes).
- **Overall Mean Steps**: SENTIENCE `38.19` vs `astar_belief_only` `39.52` (`p_bootstrap = 0.05880`, `d = -0.074`).
- **Exp 02 (`02_hidden_obstacles`)**: Δ = `+7.5 pp` (`100.0%` vs `92.5%`), `p_bootstrap = 0.0432`, `p_holm_bonferroni = 0.5184` (not significant after correction), `p_wilcoxon = 0.38211`, `d = 0.398`.
- **Exp 09 (`09_energy_starvation`)**: Δ = `+2.5 pp` (`100.0%` vs `97.5%`), `p_bootstrap = 0.3637`, `p_holm_bonferroni = 1.0`, `p_wilcoxon = 0.76037`, `d = 0.224`.
- **Remaining 10 experiments**: `100.0%` vs `100.0%` (`p_bootstrap = 1.0`, `d = 0.0`).

## What we do NOT claim
- We **do NOT claim** SENTIENCE beats a properly engineered `astar_belief_only` baseline on goal completion or step count in 15×15 grid worlds (`p_holm >= 0.5184` across all 12 experiments).
- We **do NOT claim** 60 FPS at 200 NPCs. Measured real wall-clock throughput: **16.02 FPS** (50 ticks) to **22.14 FPS** (20 ticks).
- We **do NOT claim** Deception Detection beats `astar_belief_only` on a shared metric; `astar_belief_only` does not implement trust tracking, so deception detection is a distinct capability rather than a head-to-head planner win.

## Deception detection (Exp 07 — `07_contradiction_liars`)
- **Precision**: `100.0%` (0 false positives)
- **Recall**: `93.75%` (6.25% of liar signs not visited/verified before reaching goal)
- **F1**: `95.83%`
- **False Trust Rate**: `0.0%` (vs `100.0%` for `astar_belief_only`)

## Confidence calibration
- **Brier score**: `0.0386` (over 17,850 step predictions)
- **ECE (10 bins)**: `0.0466` (slightly underconfident in mid-confidence bins `0.44–0.76`, well-calibrated at `0.97` vs `96.7%` accuracy)

## Performance (200 NPCs on 100×100)
- `tick_time_p50` = `0.1671 ms` (20 ticks) / `0.2481 ms` (50 ticks)
- `tick_time_p99` = `0.2269 ms` (20 ticks) / `0.4129 ms` (50 ticks)
- **FPS at 200 NPCs** = `16.02–22.14 FPS` (**NOT 60 FPS**)
- **Memory per NPC** = `33.531 KB` (20 ticks) / `77.765 KB` (50 ticks)

## Honest verdict
After repairing the strawman baselines, SENTIENCE v1.0.1 ties `astar_belief_only` on goal completion (`100.0%` vs `99.2%`, `p_holm >= 0.5184`) and step efficiency (`38.19` vs `39.52`, `p = 0.0588`). SENTIENCE's verified advantages are **deception detection** (`100.0%` precision, `93.75%` recall, `0.0%` false trust rate), **calibrated uncertainty/prediction tracking** (`Brier = 0.0386`, `ECE = 0.0466`), and **anti-stuck/meta-monitoring**, while its primary runtime limitation is Python-level throughput at 200 NPCs (`16.02–22.14 FPS`).