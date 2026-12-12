# Godot Example Project

Community-maintained source example only; it has no runtime verification and
is not officially supported. Unity is the only officially supported engine.

## ملخص بالعربية

هذا مثال Godot مجتمعي ومصدري فقط، ولم يُتحقق من تشغيله ولا يحظى بدعم رسمي. Unity هو المحرك المدعوم رسميًا الوحيد.

- **Integration mode**: Subprocess JSON pipe bridge (`sentience_bridge.gd`, 29 LOC, Godot 4.x).
- **Status**: Interface provided; **not executed inside Godot Engine** (Godot is unavailable in this Linux container).
- **Setup**:
  1. Add `sentience_bridge.gd` to your Godot 4 project.
  2. Attach it as a child Node of your NPC scene.
  3. Call `step_brain(obs_dict)` in `_physics_process` or your AI tick timer.
