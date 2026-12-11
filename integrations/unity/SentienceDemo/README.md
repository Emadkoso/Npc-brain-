# SENTIENCE Unity Demo Project (v1.1)

> **Verification Status:** `IMPLEMENTED BUT NOT FULLY VERIFIED` — C# scripts, UPM package reference, scene, and NUnit tests were authored and audited, but **have not been compiled or executed inside Unity Editor** (no Unity/`dotnet` binary in the Linux verification container).

## Setup Instructions (Unity 2021.3 LTS or Newer)
1. Open **Unity Hub** → **Add** → select `integrations/unity/SentienceDemo/`.
2. Unity resolves `com.entity8.sentience-cognitive-ai` automatically from `Packages/manifest.json`.
3. Open `Assets/Scenes/SentienceDemo.unity`.
4. Attach `SentienceDemoController` and `SentienceDebugHUD` to `SentienceDemoRoot` (if not already bound by GUID in your local Unity version).
5. Press **Play** to observe 3 autonomous NPCs (`Guard_Alpha`, `Scout_Beta`, `Runner_Gamma`) navigating the dynamic 15×15 world, handling the lying sign, collecting key/cache, and replanning when the gate closes at step 12.
6. Run **Window → General → Test Runner → EditMode → Run All** to execute `SentienceDemoTests.cs`.
