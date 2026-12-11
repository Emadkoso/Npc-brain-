# Changelog

## v1.0.0 (2026-12-11)
- Initial release of `sentience-npc` zero-dependency SDK.
- Implemented `NPCBrain`, `BeliefStore`, `EvidenceTracker`, `HomeostasisController`, `Navigator` (budgeted A* + BFS), `AntiStuckMonitor`, `PredictionEngine`, `SelfModel`, `MetaMonitor`, and `ToolRegistry`.
- Added 8 benchmark environments, 7 baseline agents, 12 experiments across 40 seeds (3,360 episodes).
- Added 33 unit, integration, and anti-cheat tests.
- Added Unity C# bridge, Godot 4 GDScript bridge, and Python headless JSONL runner.
