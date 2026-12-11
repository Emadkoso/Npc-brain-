# SENTIENCE — Game NPC Cognitive SDK (v1.0.2)

[![Tests](https://img.shields.io/badge/tests-46%2F46-brightgreen)]()
[![Benchmark](https://img.shields.io/badge/benchmark-3360%20episodes-blue)]()
[![License](https://img.shields.io/badge/license-Proprietary-orange)]()

A **zero-dependency** (`stdlib` only for Python 3.9+, `.NET Standard 2.1` for Unity, typed GDScript for Godot 4.3+) behavioral cognitive brain for game NPCs: partial-observability belief mapping, structured sign deception detection with claim aging, operational homeostasis, anti-stuck escape recovery, budgeted A*/BFS planning, prediction-error learning, and meta-monitoring.

> **Deterministic**: Same seed = same behavioral result across all 3,360 benchmark episodes.  
> **Bounded Memory**: Configurable ring buffers (`BudgetConfig`) keep per-NPC memory stable over 10,000+ ticks.  
> **Measured Python Throughput**: `78.35 FPS` at 100 NPCs, `38.09 FPS` at 200 NPCs, `13.94 FPS` at 500 NPCs on a 100×100 grid (50 ticks; see `docs/LIMITATIONS.md`).

## 5-Minute Quickstart

### 1. Install
```bash
git clone https://github.com/Emadkoso/Npc-brain-.git sentience && cd sentience
pip install -e .
```
For running tests, statistics, and plots:
```bash
pip install -r requirements-dev.txt
```

### 2. Run Tests & Full Benchmark (3,360 Episodes)
```bash
python3 -m pytest tests/ -v
python3 -m benchmarks.run_all --seeds 40 --output results/
python3 -m benchmarks.v102_validation
sh ./run_full_benchmark.sh
```

### 3. Engine Integrations
- **Python Headless JSON-Lines Bridge**: `integrations/python_headless/runner.py` (supports multi-NPC `npc_id` isolation, `reset`/`stats` commands, and structured JSON error responses; tested).
- **Unity UPM Package (`.NET Standard 2.1`)**: `integrations/unity/SentienceCognitiveAI/` + `integrations/unity/SentienceBridge.cs` (**not compiled or executed inside Unity Editor** — no C#/Unity runtime in build container).
- **Godot 4.3+ Addon (`GDScript`)**: `integrations/godot/addons/sentience_ai/` + `integrations/godot/sentience_bridge.gd` (**not executed inside Godot Engine** — no Godot binary in build container).

See `AUDIT_REPORT.md`, `results/REPORT.md`, `docs/ARCHITECTURE.md`, `docs/BENCHMARK.md`, `docs/LIMITATIONS.md`, and `LICENSE_COMMERCIAL.txt`.
