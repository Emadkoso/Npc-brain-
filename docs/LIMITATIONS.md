# Limitations & Honest Scope (v1.0.1)

1. **16.02–22.14 FPS at 200 NPCs (Below 60 FPS)**: Measured wall-clock throughput for 200 concurrent NPCs in pure Python is `22.14 FPS` (20 ticks) / `16.02 FPS` (50 ticks), well below the 60 FPS required for real-time action games. A C++/Rust port or multi-process/frame-sliced scheduling would be required for AAA real-time use.
2. **No Statistical Superiority Over Fair A*+Belief on Goal Completion**: Once `astar_belief_only` was fixed to be energy-aware and replan on rule changes, SENTIENCE (`100.0%`) and `astar_belief_only` (`99.2%`) show no statistically significant difference in goal completion (`p_holm >= 0.5184` across all 12 experiments) or mean steps (`38.19` vs `39.52`, `p = 0.0588`).
3. **Simplified Baselines**: Our `fsm`, `behavior_tree`, and `astar_belief_only` agents are simplified 2D grid baselines. Real Unity/Unreal NPC architectures are more complex; comparisons are indicative, not definitive.
4. **Structured Signs Only**: Deception detection works only on structured `SignClaim(kind, x, y)` perceptions. It does **not** detect lies in free-form dialogue or natural language.
5. **Scale Tested at 200 NPCs, Not 2,000**: Multi-NPC scaling was benchmarked at 200 NPCs on a 100×100 grid, not 2,000+ NPCs.
6. **Unity & Godot Bridges Untested in Engine Binaries**: `integrations/unity/SentienceBridge.cs` (39 LOC) and `integrations/godot/sentience_bridge.gd` (26 LOC) are minimal subprocess skeletons and have **not** been compiled or executed inside Unity Editor or Godot Engine.
7. **Operational Telemetry Only**: `stress`, `confidence`, `uncertainty`, `meta_awareness (mu_t)`, and `self_model (sigma_t)` are strictly control/telemetry variables, not claims of subjective experience.
