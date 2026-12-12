# SENTIENCE Unity Demo Project (v1.1)

Unity is the only officially supported engine. Unity Editor/Play Mode runtime
verification for this demo remains pending.

## ملخص بالعربية

هذا مشروع مثال Unity، وهو المحرك المدعوم رسميًا الوحيد. لم يكتمل التحقق من تشغيل هذا المشروع داخل محرر Unity أو وضع Play.

> **Verification Status:** `IMPLEMENTED BUT NOT FULLY VERIFIED` — C# scripts, UPM package reference, scene, and NUnit tests were authored and audited, but **have not been compiled or executed inside Unity Editor** (no Unity/`dotnet` binary in the Linux verification container).

## Setup Instructions (Unity 2021.3 LTS or Newer)
1. Open **Unity Hub** → **Add** → select `examples/unity/SentienceDemo/`.
2. Unity resolves `com.entity8.sentience-cognitive-ai` automatically from `Packages/manifest.json`.
3. Open `Assets/Scenes/SentienceDemo.unity`.
4. Attach `SentienceDemoController` and `SentienceDebugHUD` to `SentienceDemoRoot` (if not already bound by GUID in your local Unity version).
5. Press **Play** to observe 3 autonomous NPCs (`Guard_Alpha`, `Scout_Beta`, `Runner_Gamma`) navigating the dynamic 15×15 world, handling the lying sign, collecting key/cache, and replanning when the gate closes at step 12.
6. Run **Window → General → Test Runner → EditMode → Run All** to execute `SentienceDemoTests.cs`.

## Attach SENTIENCE to an existing NPC

The demo above uses the original `SentienceAgent` and its own demonstration
movement code; it is not evidence that an existing game's movement system has
been preserved. For an existing NPC, add `SentienceExistingNpcBridge` to its
GameObject, assign components implementing `ISentienceObservationSource` and
`ISentienceActionExecutor`, and keep the existing controller/`NavMeshAgent`
responsible for validation and movement. The bridge only publishes action
requests and forwards actual feedback; it never changes the transform.

The packaged native adapter binary currently covers Linux x86_64 only. Other
platforms must package a matching build of `libsentience_core`; an absent
library or old library without adapter symbols is reported and leaves the
existing NPC under its original systems. This integration is not runtime
validated in Unity in this environment.

Source examples for an existing NavMesh NPC are provided in:

- `Assets/Scripts/SentienceExistingNpcObservationSource.cs`
- `Assets/Scripts/SentienceExistingNpcNavMeshExecutor.cs`

The bridge also exposes `PendingDecisionCount`, `PendingDecisions`, and
`DetachCognitiveLayer()` for visibility and shutdown interruption. These source
components are not evidence of a Unity runtime test or existing-NPC validation.
