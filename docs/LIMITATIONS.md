# Limitations & Honest Scope (v1.1.0)

1. **Python Throughput at Scale (1–1000 NPCs)**:
   - Without `tracemalloc` instrumentation (100×100 grid, 50 ticks): `78.35 FPS` at 100 NPCs, `38.09 FPS` at 200 NPCs, and `13.94 FPS` at 500 NPCs.
   - With `tracemalloc` heap profiling active (100 ticks): `1,757.57 FPS` (1 NPC), `148.17 FPS` (10 NPCs), `28.85 FPS` (50 NPCs), `14.38 FPS` (100 NPCs), `7.09 FPS` (200 NPCs), `2.76 FPS` (500 NPCs), and `1.38 FPS` (1000 NPCs).
   - Pure Python is below 60 FPS for 200+ concurrent NPCs; native C# (Unity) or C++ execution is required for large-scale real-time action games.
2. **StaggeredScheduler Scope**: `StaggeredScheduler` skips full `step()` only when an NPC has a valid cached A* path and no critical event occurs; during frontier-BFS exploration (no cached path), it falls back to full `step()`.
3. **No Statistical Superiority Over Fair A*+Belief on Step Count**: In `DynamicFacilityEnv` (19×19, 40 seeds), both `sentience_full` and `astar_belief_only` achieved `100.0%` completion, while `sentience_full` took more steps (`100.05` vs `30.0`, `p = 0.0001`) because it refuses to trust unverified signs (`false_trust_rate = 0.0` vs `1.0` for `astar_belief_only`).
4. **Structured Signs Only**: Deception detection works strictly on structured `SignClaim(kind, x, y)` perceptions, not natural-language dialogue.
5. **Unity & Godot Engine-Level Execution Pending**: Both `integrations/unity/SentienceDemo/` and `integrations/godot/SentienceDemo/` (plus their underlying packages/addons) are `IMPLEMENTED BUT NOT FULLY VERIFIED` because Unity Editor (`dotnet`/Unity) and Godot 4 binaries are absent from the Linux verification container.
6. **Operational Telemetry Only**: `stress`, `confidence`, `uncertainty`, `meta_awareness (mu_t)`, and `self_model (sigma_t)` are strictly engineering control/telemetry variables, not claims of subjective experience.
