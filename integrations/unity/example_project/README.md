# Unity Example Project

- **Integration mode**: Subprocess JSON bridge (`SentienceBridge.cs`, 39 LOC).
- **Status**: Interface provided; **not compiled or executed inside Unity Editor** (Unity is unavailable in this Linux container).
- **Setup**:
  1. Copy `SentienceBridge.cs` into `Assets/Scripts/`.
  2. Attach `SentienceBridge` to an NPC GameObject.
  3. Set `runnerScript` to the path of `integrations/python_headless/runner.py`.
  4. Call `StepBrainJson(obsJson)` once per decision tick.
