# SENTIENCE — Game NPC Cognitive SDK

[![Tests](https://img.shields.io/badge/tests-38%2F38-brightgreen)]()
[![Benchmark](https://img.shields.io/badge/benchmark-reproducible-blue)]()
[![Honesty](https://img.shields.io/badge/reports-audited-blue)]()

A **zero-dependency** (`stdlib` only) behavioral cognitive brain for game NPCs: partial-observability belief mapping, structured sign deception detection, operational homeostasis, anti-stuck escape recovery, budgeted A*/BFS planning, prediction-error learning, and meta-monitoring.

> **Deterministic**: Same seed = same behavioral result across all 3,360 episodes, verified on **2026-12-11**.  
> **Performance note**: Real wall-clock throughput at 200 concurrent NPCs in Python is **16.02–22.14 FPS** (see `docs/LIMITATIONS.md`).

## 5-Minute Quickstart

### 1. Install
```bash
git clone <repo-url> sentience && cd sentience
pip install -e .
```
For running tests, statistics, and plots:
```bash
pip install -r requirements-dev.txt
```

### 2. Run Tests & Full Benchmark (3,360 Episodes)
```bash
pytest tests/ -v
python benchmarks/run_all.py --seeds 40 --output results/
sh ./run_full_benchmark.sh
```

### 3. Engine Integrations
- **Python Headless**: `integrations/python_headless/runner.py`
- **Unity (C#)**: `integrations/unity/SentienceBridge.cs` (39 LOC, skeleton — not tested in Unity Editor)
- **Godot 4 (GDScript)**: `integrations/godot/sentience_bridge.gd` (26 LOC, skeleton — not tested in Godot Engine)

See `AUDIT_REPORT.md`, `results/REPORT.md`, `docs/ARCHITECTURE.md`, `docs/BENCHMARK.md`, and `docs/LIMITATIONS.md`.
