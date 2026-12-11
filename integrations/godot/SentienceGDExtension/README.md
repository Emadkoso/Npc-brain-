# SENTIENCE Godot 4 Native GDExtension Bridge

Secondary C++ native bridge for Godot 4.3+ wrapping `native/include/sentience_c_api.h` (`libsentience_core.so` / `sentience_core.dll`).

- Use `integrations/godot/SentienceDemo/` (GDScript) for zero-compile prototyping.
- Use `src/sentience_gdext_bridge.h` inside your `godot-cpp` GDExtension module when scaling to 1,000+ NPCs in Godot 4.

> **Verification Note**: `godot` / `godot-cpp` are not installed in this Linux CI container, so Godot GDExtension compilation has not been executed in-engine.
