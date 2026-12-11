# SENTIENCE — Game NPC Cognitive SDK (v1.1.0)

[![Tests](https://img.shields.io/badge/tests-51%2F51-brightgreen)]()
[![Benchmark](https://img.shields.io/badge/benchmark-3360%20episodes-blue)]()
[![License](https://img.shields.io/badge/license-Proprietary-orange)]()

A **zero-dependency** (`stdlib` only for Python 3.9+, `.NET Standard 2.1` for Unity, typed GDScript for Godot 4.3+) behavioral cognitive brain for game NPCs: partial-observability belief mapping, structured sign deception detection with claim aging, operational homeostasis, anti-stuck escape recovery, budgeted A*/BFS planning, prediction-error learning, save/load serialization, and meta-monitoring.

> **Deterministic & Bounded**: 100,000-tick single-NPC run confirmed `0.0 KB` process RSS growth between tick 10,000 and tick 100,000 (`291,868 KB` steady RSS).  
> **Measured Python Throughput**: `38.09 FPS` at 200 NPCs without `tracemalloc` (`14.38 FPS` at 100 NPCs, `7.09 FPS` at 200 NPCs, `1.38 FPS` at 1000 NPCs under `tracemalloc` instrumentation; see `docs/LIMITATIONS.md`).

## Documentation & Quickstart
- **API Reference**: `docs/API_REFERENCE.md`
- **Engine Quickstarts & Troubleshooting**: `docs/QUICKSTART_ENGINES.md`
- **Honest Limitations**: `docs/LIMITATIONS.md`
- **Unity Demo Project**: `integrations/unity/SentienceDemo/` (`IMPLEMENTED BUT NOT FULLY VERIFIED`)
- **Godot 4.3+ Demo Project**: `integrations/godot/SentienceDemo/` (`IMPLEMENTED BUT NOT FULLY VERIFIED`)

## Reproduce All Verified Checks
```bash
python3 -m pytest tests/ -v
python3 -m benchmarks.v11_real_game_experiment
python3 -m benchmarks.v11_scalability
sh ./run_full_benchmark.sh
```
