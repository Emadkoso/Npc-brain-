# Limitations & Honest Scope (v1.2.0)

1. **Python Marshaling Overhead vs. Native C++ Core**:
   - In pure C++ (`NativeBatchRunner`), 1,000 concurrent NPCs run at **1,321.84 FPS** (`0.757 ms/frame`) in full `step` mode and **8,080.49 FPS** (`0.124 ms/frame`) with `step_cached_fast`.
   - When driving 1,000–2,000 NPCs from Python loops (`E2E Py+C++`), Python `ctypes` observation-packing drops end-to-end throughput to **230–248 FPS** at 1,000 NPCs and **57.26 FPS** at 2,000 NPCs. Production games with 1,000+ NPCs should call `sentience_core` directly from C++/C# rather than per-tick Python loops.
2. **ResourcePressure Partial Completion (33.3%)**:
   - In `ResourcePressure` (24×24, starting energy `35.0`, lethal hazards `45.0`), `sentience_native` achieved `33.3%` completion (vs. `0.0%` for `astar_belief`, `behavior_tree`, and `goap`). On seeds where random walls blocked the narrow safe detour before energy depleted, the agent still ran out of energy.
3. **Engine-Level Compilation Pending**:
   - Unity (`SentienceNativeInterop.cs`, `SentienceNativeCrowdManager.cs`), Unreal Engine 5 (`SentienceUE5`), and Godot 4 (`SentienceGDExtension`) are `IMPLEMENTED BUT NOT FULLY VERIFIED` because Unity Editor, UnrealBuildTool, and Godot binaries are not installed in the Linux verification container. C ABI struct byte sizes (`32B` / `24B` / `48B` / `40B`) were verified programmatically.
4. **Structured Signs Only**: Deception detection works strictly on structured `SignClaim(kind, x, y)` perceptions, not natural-language dialogue.
5. **Operational Telemetry Only**: `stress`, `confidence`, `uncertainty`, `meta_awareness`, and `self_model` are strictly engineering control/telemetry variables, not claims of subjective experience.
