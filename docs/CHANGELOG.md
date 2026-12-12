# Changelog

Historical entries record prior source changes, not engine support. Unreal and
Godot code is community-maintained, source-level only, and has no runtime
verification. Unity is the only officially supported engine.

## ملخص بالعربية

يسجل هذا الملف تاريخ التغييرات السابقة، وليس ادعاءً بدعم المحركات. Unity هو المحرك المدعوم رسميًا الوحيد؛ شيفرات Unreal وGodot مجتمعية ومصدرية فقط دون تحقق وقت التشغيل.

## Unreleased
- **[RESOURCE SAFETY]** Native planning now replans when newly observed hazards or overlays change route costs, uses observed hazard damage for lethal-risk weighting, redirects low-energy NPCs toward known caches, and avoids stale cached continuations when observations reveal critical changes.
- **[NATIVE PERFORMANCE]** Cached native paths now use a movement cursor instead of scanning from the start on each fast step. The bundled Unity x86_64 library was rebuilt from the corrected core.
- **[UNITY VALIDATION]** Added a portable `.NET Standard 2.1` compile target and runnable C# regression checks for cache diversion and hazard-driven replanning; Unity Editor integration remains unverified.
- **[BENCHMARK QUALITY]** The resource-pressure map generator now protects the intended safe crossing from random-wall placement, and the 1,000-NPC scale harness advances each NPC using its prior command. The native agent completed all 30 deterministic resource seeds after the map correction; historic results used maps that could accidentally seal the crossing.
- **[TESTS]** Added regression checks for cached-route diversion to energy caches, map-generation invariants, and resource-pressure completion.

## v1.2.0 (2026-12-12) — AAA Native C++17 Core, Engine Plugins & Stress Suite
- **[NATIVE CORE] `sentience/core/native/include/sentience_c_api.h`, `sentience/core/native/src/sentience_core.{hpp,cpp}`**: Zero-dependency C++17 cognitive core behind a pure C99 ABI (`libsentience_core.so`, 58 KB) with flat open-addressing `FlatCoordMap<BeliefCell>`, generation-stamped zero-alloc A*/BFS `Navigator` pools, deterministic `SplitMix64` PRNG, `lite_mode` for background crowd NPCs, and microsecond `sentience_brain_step_batch_sliced` time-slicing.
- **[PYTHON BINDINGS] `sentience/native_bridge.py`**: Zero-dependency `ctypes` bindings (`NativeNPCBrain`, `NativeBatchRunner`, `is_native_available()`) achieving **1,321.84 FPS** (`0.757 ms/frame`) for 1,000 NPCs in full `step` mode, **8,080.49 FPS** (`0.124 ms/frame`) with `step_cached_fast`, and **2,089.58 FPS** (`0.479 ms/frame`) for 2,000 NPCs on a single CPU thread.
- **[ENGINE INTEGRATIONS]**:
  - **Unity**: Added `SentienceNativeInterop.cs` (32-byte blittable structs matching C ABI), `SentienceNativeCrowdManager.cs` (zero-GC sync, time-sliced, and async worker-thread execution), `Plugins/x86_64/libsentience_core.so`, and `SentienceNativeInteropTests.cs`.
  - **Community source only (Unreal Engine 5)**: Added `sentience/community/unreal/SentienceUE5/`; no runtime verification or official support.
  - **Community source only (Godot 4)**: Added `sentience/community/godot/SentienceGDExtension/`; no runtime verification or official support.
- **[STRESS SUITE] `benchmarks/v12_aaa_stress_suite.py`**: Added 4 non-trivial dynamic scenarios (30 seeds each) comparing `sentience_native` against `astar_belief`, `behavior_tree`, and `goap`:
  - `DynamicOpenWorld`: `100.0%` completion (`0.0515 ms/step`, 6.2× faster than `astar_belief`).
  - `ResourcePressure`: `33.3%` completion vs `0.0%` for all 3 baselines (homeostasis lethal-hazard avoidance).
  - `MultiSourceDeception`: `100.0%` completion with `0.00` false trust vs `13.73` for `astar_belief`.
  - `DisruptionRecovery`: `100.0%` completion (`0.0361 ms/step`).

## v1.1.0 (2026-12-11) — Real Game Validation & Commercial Readiness
- **[CORE] `sentience/brain.py` & `sentience/scheduler.py`**: Added deterministic `to_dict()` / `from_dict()` cognitive state save/load, `get_debug_snapshot()`, optional `thread_safe=True` (`RLock`), `NaN`/invalid observation sanitization, and `StaggeredScheduler` for multi-NPC tick scheduling.
- **[FIX] `sentience/beliefs.py` & `sentience/navigator.py`**: Fixed `max_belief_size` consolidation ratio when single-tick additions exceed cap; fixed `find_frontier_bfs` to honor `BudgetConfig.max_nodes_expanded_per_tick` (200) instead of hardcoded `120` (fixing 19x19 dynamic facility completion from `40.0%` to `100.0%`).
- **[DEMOS]**: Added Unity and Godot source examples; Unity runtime verification is pending, while Godot is community-maintained, source-level only, and has no runtime verification or official support.
- **[BENCHMARKS]**: Added `benchmarks/v11_real_game_experiment.py` (19x19 dynamic facility, 7 baselines, 40 seeds) and `benchmarks/v11_scalability.py` (1..1000 NPCs + actual `VmRSS`/`tracemalloc` memory + 100,000-tick stability).
- **[DOCS & CI]**: Added `docs/API_REFERENCE.md`, the Unity quickstart, Python examples, and CI checks.

## v1.0.2 (2026-12-11) — Memory, Belief Integrity, Local Uncertainty & Throughput
- Bounded `tick_times_ms`, `errors_history`, `prediction_outcomes`, and `pending_claims` with exact cumulative Brier/accuracy tracking.
- Fixed cross-cell belief confidence contamination, separated local `(2r+1)^2` uncertainty from global memory, added evidence aging and `MetaMonitor` source contradiction signals, and improved 200-NPC throughput to `38.09 FPS`.

## v1.0.1 (2026-12-11) — Audit, Repair, and Honesty Pass
- Repaired `astar_belief_only`, `fsm_agent`, `behavior_tree_agent`, and statistical metrics (`cohens_d`, `paired_bootstrap_p`, `brier_score`, `ECE`).
