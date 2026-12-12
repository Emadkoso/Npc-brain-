# Godot Existing-NPC Integration

## Verification classification: SOURCE ONLY

The GDExtension and GDScript adapter have not been built or run. Godot, CMake,
and `godot-cpp` are unavailable in this environment. No existing-NPC scene has
been demonstrated.

## Current source entry points

- `integrations/godot/SentienceGDExtension/CMakeLists.txt`
- `integrations/godot/SentienceGDExtension/src/sentience_gdextension.cpp`
- `integrations/godot/SentienceGDExtension/src/register_types.cpp`
- `integrations/godot/SentienceGDExtension/src/sentience_npc_adapter.cpp`
- `integrations/godot/SentienceDemo/addons/sentience_ai/nodes/sentience_existing_npc_bridge.gd`
- `integrations/godot/SentienceDemo/addons/sentience_ai/sentience_native.gdextension`

The current GDScript bridge exports `existing_npc: Node2D`, so it is suitable
at source level for a `Node2D` / `CharacterBody2D` hierarchy. It does **not**
currently support a `Node3D` / `CharacterBody3D` typed attachment. A separate
3D path and scene are not implemented.

The observation source and action executor are game-owned Nodes. No concrete
executor is present. It must route requests into the NPC's current movement
implementation; SENTIENCE must not modify the body, velocity, collision, or
animation itself.

## GDExtension build command

With an installed, matching Godot 4.3+ `godot-cpp` checkout:

```sh
cmake -S integrations/godot/SentienceGDExtension \
  -B integrations/godot/SentienceGDExtension/build \
  -DGODOT_CPP_PATH=/path/to/godot-cpp \
  -DCMAKE_BUILD_TYPE=Release
cmake --build integrations/godot/SentienceGDExtension/build --config Release
godot4 --headless --path integrations/godot/SentienceDemo --quit
```

Those are instructions, not results from this environment. Both 2D and 3D
engine builds, script parsing, native loading, action feedback, and NPC
preservation remain unverified.
