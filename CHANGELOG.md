# SENTIENCE Changelog

## 1.5.0-RC1

- Added a public Universal NPC Adapter lifecycle around an opaque per-NPC C handle.
- Added unique decision IDs, supersession, cancellation, and terminal feedback states.
- Added independent native adapter handles and save/load state support.
- Added Unity managed P/Invoke bindings and a `SafeHandle` resource wrapper.
- Added Unity pending-decision registry, shutdown interruption signaling, and
  fallback behavior for unavailable native libraries.
- Added Unity NavMesh action-executor and observation-source source examples.
- Added Unreal universal NPC component source and native dependency path fallback.
- Added Godot 2D GDExtension/GDScript bridge source.
- Added production, ABI, lifecycle, engine, compatibility, and benchmark documentation.

## Known release-candidate limitations

- Unity, Unreal, and Godot runtime validation depends on engine toolchains that
  are not available in this verification environment.
- Unity has source examples, but no existing-NPC scene runtime evidence.
- Unreal is source-level only.
- Godot 2D is source-level only; 3D support is not implemented.
- Pending-action teardown is not demonstrated in an engine runtime.
