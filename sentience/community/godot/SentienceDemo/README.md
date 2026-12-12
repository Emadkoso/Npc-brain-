# SENTIENCE Godot 4.3+ Demo Project (v1.1)

Community-maintained source example only; it has no runtime verification and is
not officially supported. Unity is the only officially supported engine.

## ملخص بالعربية

هذا مثال Godot مجتمعي ومصدري فقط، ولم يُتحقق من تشغيله ولا يحظى بدعم رسمي. Unity هو المحرك المدعوم رسميًا الوحيد.

> **Verification Status:** `IMPLEMENTED BUT NOT FULLY VERIFIED` — Typed GDScript addon, scene, and HUD were authored and audited, but **have not been executed inside Godot Engine** (no `godot`/`godot4` binary in the Linux verification container).

## Attach to an existing NPC (C ABI adapter)

`SentienceExistingNpcBridge` is an additive bridge for an existing `Node2D` or
`CharacterBody2D`; it never writes the NPC transform or animation state. Add
the bridge as a child of the existing NPC, assign an observation-source node
and an action-executor node, and implement:

- `capture_sentience_observation() -> Dictionary` using only the currently
  supported grid/energy/goal/event fields.
- `request_sentience_action(decision: Dictionary) -> int`, which validates
  the request, hands it to the NPC's existing movement or behavior system,
  and returns the initial ABI feedback code (`0` accepted, `1` rejected, or a
  terminal result if the game can determine it immediately).
- Optional `cancel_sentience_action(high, low)` to ask that system to stop a
  superseded action.
- Call `report_execution_result(high, low, status)` with actual terminal
  status (`1` rejected, `2` completed, `3` interrupted, `4` failed).
- `save_cognitive_state()` returns `{status, state}`; pass that dictionary to
  `restore_cognitive_state()` and check the returned ABI status before treating
  the save or restore as successful.

The bridge reports `ACCEPTED` only when the game executor accepts the request.
It does not interpret acceptance as completion. If the GDExtension is absent,
the bridge logs a warning and leaves the existing NPC in control.

Build the GDExtension with a matching Godot 4.3+ `godot-cpp` checkout:

```sh
cmake -S sentience/community/godot/SentienceGDExtension \
  -B sentience/community/godot/SentienceGDExtension/build \
  -DGODOT_CPP_PATH=/path/to/godot-cpp \
  -DCMAKE_BUILD_TYPE=Release
cmake --build sentience/community/godot/SentienceGDExtension/build --config Release
```

The build writes the extension library into
`SentienceDemo/addons/sentience_ai/bin`; the `.gdextension` manifest is included
in the demo addon and loads that library.

The adapter and this existing-NPC wiring are source-level only in this
environment; they have not been compiled or run in Godot.

## Setup Instructions (Godot 4.3 or Newer)
1. Copy `sentience/community/godot/addons/sentience_ai/` into `sentience/community/godot/SentienceDemo/addons/sentience_ai/` (or symlink it on Linux/macOS).
2. Open **Godot 4.3+** → **Import** → select `sentience/community/godot/SentienceDemo/project.godot`.
3. Press **F5** (Run Project) to launch `scenes/SentienceDemo.tscn`.
4. Headless verification command (locally):
   ```bash
   godot4 --headless --path sentience/community/godot/SentienceDemo --quit
   ```
