# SENTIENCE Godot 4 Native GDExtension Bridge

Community-maintained source only; this project has no runtime verification and
is not officially supported. Unity is the only officially supported engine.

## ملخص بالعربية

هذا جسر Godot مجتمعي ومصدري فقط، ولم يُتحقق من تشغيله ولا يحظى بدعم رسمي. Unity هو المحرك المدعوم رسميًا الوحيد.

Godot 4.3+ GDExtension wrapping the versioned Universal NPC Adapter ABI.

- `SentienceNpcAdapter` exposes Observe, Decide, Cancel, Feedback, Save, and
  Restore through a registered `RefCounted` class.
- `SentienceExistingNpcBridge.gd` attaches as a child of an existing NPC and
  delegates actions to a game-owned executor. It never writes transforms.
- Build with CMake and a matching godot-cpp checkout; see
  `../SentienceDemo/README.md`.

> **Verification Note**: `godot` / `godot-cpp` are not installed in this Linux CI container, so Godot GDExtension compilation has not been executed in-engine.
