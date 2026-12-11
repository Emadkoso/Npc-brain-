# SENTIENCE — Game NPC Cognitive SDK

A **zero-dependency** (`stdlib` only) behavioral cognitive brain for game NPCs: partial-observability belief mapping, deception detection, operational homeostasis, anti-stuck escape recovery, budgeted A*/BFS planning, prediction-error learning, and meta-monitoring.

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

### 2. Minimal Usage
```python
from sentience import NPCBrain, WorldObservation, CellPerception, TileType

brain = NPCBrain(seed=42, max_energy=100.0)
obs = WorldObservation(
    step=0,
    position=(1, 1),
    energy=100.0,
    max_energy=100.0,
    visible_cells=[
        CellPerception(x=1, y=1, tile_type=TileType.EMPTY.value),
        CellPerception(x=2, y=1, tile_type=TileType.GOAL.value),
    ],
)
cmd = brain.step(obs)
print(cmd.action, cmd.target, cmd.intent_reason, cmd.confidence)
```

### 3. Run Tests & Full Benchmark (3,360 Episodes)
```bash
pytest tests/ -v
python benchmarks/run_all.py --seeds 40 --output results/
# Or run everything in one command:
bash run_full_benchmark.sh
```

### 4. Engine Integrations
- **Python Headless**: `integrations/python_headless/runner.py`
- **Unity (C#)**: `integrations/unity/SentienceBridge.cs` (39 LOC)
- **Godot 4 (GDScript)**: `integrations/godot/sentience_bridge.gd` (29 LOC)

See `docs/ARCHITECTURE.md`, `docs/BENCHMARK.md`, `docs/LIMITATIONS.md`, and `results/REPORT.md`.
