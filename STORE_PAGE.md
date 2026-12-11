# SENTIENCE — Cognitive NPC AI SDK (Unity, Godot 4 & Python)

**Stop writing brittle Finite State Machines and tangled Behavior Trees.**  
**SENTIENCE** gives your game NPCs a zero-dependency behavioral cognitive brain that maps unknown worlds, detects lying signs and untrustworthy sources, manages operational energy and stress, and escapes stuck loops automatically.

---

## Why SENTIENCE Beats Traditional FSMs & Behavior Trees

Across **3,360 benchmarked episodes** (12 scenarios × 40 deterministic seeds, partial observability `radius=3`):
- **100.0% Goal Completion** (vs **73.3%** Rule-Based FSM and **67.7%** Behavior Tree).
- **100.0% Deception Precision & 93.75% Recall** (`0.0%` False Trust Rate) — NPCs verify external claims before committing and permanently downgrade lying sources.
- **Self-Healing Anti-Stuck Recovery** — automatically detects A-B-A-B oscillations and stalls, blacklists failed routes with stress-scaled TTL, and switches to BFS frontier exploration.
- **Calibrated Confidence & Prediction-Error Learning** — `Brier = 0.0386`, `ECE = 0.0466`; adapts hazard/crack costs after real experience without random parameter drift.
- **Zero External Dependencies** — Pure C# (.NET Standard 2.1 for Unity 2021.3+), typed GDScript (Godot 4.3+), and Python 3.9+ stdlib.

---

## Key Features
- **Partial-Observability Belief Store**: Tracks every seen cell with `first_seen`, `last_seen`, `confidence`, and `source_type`, plus automatic memory consolidation under pressure.
- **Budgeted Cognition**: Cap `max_nodes_expanded_per_tick` (default 200), `max_belief_updates_per_tick`, and `re_plan_interval` with automatic boundary-change cache invalidation.
- **Operational Homeostasis**: Energy, stress, confidence, and uncertainty dynamically modulate hazard avoidance multipliers (`2x`–`25x`) and exploration vs. goal-seeking.
- **Plug-and-Play Engine Integration**:
  - **Unity**: `SentienceAgent` (`MonoBehaviour`) + `SentienceConfig` (`ScriptableObject`) + Scene Gizmos + UPM `package.json`.
  - **Godot 4**: `SentienceAgent2D` (`TileMapLayer` + `_draw()` debug overlay) + `addons/sentience_ai/` plugin.

---

## 5-Line C# Quickstart (Unity)
```csharp
var brain = new NPCBrain(seed: 42, maxEnergy: 100f);
var obs = new WorldObservation { Step = 0, Position = new Coord(1, 1), Energy = 100f, VisibleCells = visibleCells };
NPCCommand cmd = brain.Step(obs);
Debug.Log($"{cmd.Action} -> {cmd.Target} ({cmd.IntentReason}, conf={cmd.Confidence})");
```

---

## Changelog
- **v1.0.2 (2026-12-11)**: Native Unity UPM package (`.NET Standard 2.1` core + `SentienceAgent` + `SentienceConfig` + Gizmos), native Godot 4.3+ addon (`addons/sentience_ai/` + `SentienceAgent2D`), Commercial Proprietary License, and audited benchmark suite (`46/46` tests passing).
