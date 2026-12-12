# SENTIENCE Godot 4 Native GDExtension Bridge

Godot 4.3+ GDExtension wrapping the versioned Universal NPC Adapter ABI.

- `SentienceNpcAdapter` exposes Observe, Decide, Cancel, Feedback, Save, and
  Restore through a registered `RefCounted` class.
- `SentienceExistingNpcBridge.gd` attaches as a child of an existing NPC and
  delegates actions to a game-owned executor. It never writes transforms.
- Build with CMake and a matching godot-cpp checkout; see
  `../SentienceDemo/README.md`.

> **Verification Note**: `godot` / `godot-cpp` are not installed in this Linux CI container, so Godot GDExtension compilation has not been executed in-engine.
