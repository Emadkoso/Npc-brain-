# Unity Example Project

Unity is the only officially supported engine. Runtime verification in Unity
Editor/Play Mode remains pending.

## ملخص بالعربية

هذا مشروع مثال Unity، وهو المحرك المدعوم رسميًا الوحيد. لم يكتمل التحقق من التشغيل داخل محرر Unity أو وضع Play.

- **Integration mode**: Subprocess JSON bridge (`SentienceBridge.cs`, 39 LOC).
- **Status**: Interface provided; **not compiled or executed inside Unity Editor** (Unity is unavailable in this Linux container).
- **Setup**:
  1. Copy `SentienceBridge.cs` into `Assets/Scripts/`.
  2. Attach `SentienceBridge` to an NPC GameObject.
  3. Set `runnerScript` to the path of `examples/python/headless/runner.py`.
  4. Call `StepBrainJson(obsJson)` once per decision tick.
