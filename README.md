# SENTIENCE — Game NPC Cognitive SDK (v1.2.0)

[![Tests](https://img.shields.io/badge/tests-58%2F58-brightgreen)]()
[![Benchmark](https://img.shields.io/badge/benchmark-3360%20episodes-blue)]()
[![License](https://img.shields.io/badge/license-Proprietary-orange)]()

A **zero-dependency** (`stdlib` only for Python 3.9+, `.NET Standard 2.1` for Unity, typed GDScript for Godot 4.3+) behavioral cognitive brain for game NPCs: partial-observability belief mapping, structured sign deception detection with claim aging, operational homeostasis, anti-stuck escape recovery, budgeted A*/BFS planning, prediction-error learning, save/load serialization, and meta-monitoring.

> **Deterministic & Bounded**: 100,000-tick single-NPC run confirmed `0.0 KB` process RSS growth between tick 10,000 and tick 100,000 (`291,868 KB` steady RSS).  
> **Measured Python Throughput**: Results vary substantially with instrumentation and workload; the current full benchmark measured `32.8 FPS` at 200 NPCs over 50 ticks. See `docs/LIMITATIONS.md` for native and Python measurements and their conditions.

## Documentation & Quickstart
- **API Reference**: `docs/API_REFERENCE.md`
- **Universal NPC Adapter ABI**: `docs/UNIVERSAL_NPC_ADAPTER.md`
- **Production Integration Status**: `docs/PRODUCTION_INTEGRATION.md`
- **Known Limitations & Compatibility**: `docs/KNOWN_LIMITATIONS.md`
- **ABI & Decision Lifecycle**: `docs/ABI_LIFECYCLE_REFERENCE.md`
- **Performance Evidence**: `docs/PERFORMANCE_SCALABILITY_REPORT.md`
- **Engine Existing-NPC Tutorials**: `docs/UNITY_EXISTING_NPC_TUTORIAL.md`, `docs/UNREAL_EXISTING_NPC_TUTORIAL.md`, `docs/GODOT_EXISTING_NPC_TUTORIAL.md`
- **Engine Quickstarts & Troubleshooting**: `docs/QUICKSTART_ENGINES.md`
- **Honest Limitations**: `docs/LIMITATIONS.md`
- **Unity Demo Project**: `integrations/unity/SentienceDemo/` (`IMPLEMENTED BUT NOT FULLY VERIFIED`)
- **Godot 4.3+ Demo Project**: `integrations/godot/SentienceDemo/` (`IMPLEMENTED BUT NOT FULLY VERIFIED`)

## TII 2.0 Cognitive Engine

`sentience.tii` provides the domain-independent TII 2.0 memory, knowledge graph,
evidence, temporal, prediction, decision, execution, and self-evaluation layers.
It is integrated into `NPCBrain` and is included in JSON save/load snapshots:

```python
from sentience import NPCBrain, TIIEngine

brain = NPCBrain(seed=0)
tii = TIIEngine(seed=0)
tii.observe("gate", {"open": True}, source="sensor", evidence_level="verified_fact")
decision = tii.make_decision(
    goal="cross",
    alternatives=[{"name": "wait"}, {"name": "cross"}],
    chosen_option="cross",
)
```

## Reproduce All Verified Checks
```bash
make -C native
python3 -m pytest tests/ -v
python3 -m benchmarks.v11_real_game_experiment
python3 -m benchmarks.v11_scalability
sh ./run_full_benchmark.sh
```
