# SENTIENCE Godot 4.3+ Demo Project (v1.1)

> **Verification Status:** `IMPLEMENTED BUT NOT FULLY VERIFIED` — Typed GDScript addon, scene, and HUD were authored and audited, but **have not been executed inside Godot Engine** (no `godot`/`godot4` binary in the Linux verification container).

## Setup Instructions (Godot 4.3 or Newer)
1. Copy `integrations/godot/addons/sentience_ai/` into `integrations/godot/SentienceDemo/addons/sentience_ai/` (or symlink it on Linux/macOS).
2. Open **Godot 4.3+** → **Import** → select `integrations/godot/SentienceDemo/project.godot`.
3. Press **F5** (Run Project) to launch `scenes/SentienceDemo.tscn`.
4. Headless verification command (locally):
   ```bash
   godot4 --headless --path integrations/godot/SentienceDemo --quit
   ```
