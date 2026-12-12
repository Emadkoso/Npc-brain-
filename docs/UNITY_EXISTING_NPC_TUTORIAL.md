# Unity Existing-NPC Integration

## ملخص بالعربية

يشرح الدليل ربط ملاحظات NPC موجودة بجسر Unity مع إبقاء الحركة والتنفيذ داخل اللعبة. اختبارات .NET المحمولة لا تثبت تشغيل Unity؛ يلزم التحقق داخل المحرر واللعبة.

## Verification classification: SOURCE ONLY

The repository contains a Unity-facing bridge and portable managed ABI tests,
but no Unity Editor executable, real existing-NPC executor, or runtime-tested
scene. The existing demo creates its visual NPCs in `SentienceDemoController`
and directly moves them; that is not evidence of attaching SENTIENCE to an
already-existing NPC while retaining its movement system.

## Current source entry points

- `sentience/bridges/unity/SentienceCognitiveAI/Runtime/Native/SentienceAdapterInterop.cs`
- `sentience/bridges/unity/SentienceCognitiveAI/Runtime/Integration/SentienceExecutionContract.cs`
- `sentience/bridges/unity/SentienceCognitiveAI/Runtime/Unity/SentienceExistingNpcBridge.cs`
- `sentience/bridges/unity/portable_build_check/Program.cs`

Add `SentienceExistingNpcBridge` to an existing NPC GameObject and assign
components implementing `ISentienceObservationSource` and
`ISentienceActionExecutor`. The bridge does not move the NPC. The assigned
executor must validate requests and delegate them to the NPC's existing
movement or controller system.

The repository does not currently include those concrete components. Therefore
there is no honest copy/paste `NavMeshAgent` or `CharacterController` executor
in this tutorial and no claim that either system has been exercised.

## Requirements for a game-side executor

The executor must return `Accepted` only after it accepts a request, return an
actual terminal status later using that request's decision ID, and make
cancellation asynchronous where required. `TryCancel` returning `false` is
not proof that an action stopped. Unresolved actions at NPC destruction or
scene unload are a known reliability gap in the current bridge.

## Portable checks (not Unity tests)

```sh
dotnet build sentience/bridges/unity/portable_build_check/Sentience.PortableBuildCheck.csproj \
  --framework netstandard2.1
LD_LIBRARY_PATH=sentience/core/native/build dotnet run \
  --project sentience/bridges/unity/portable_build_check/Sentience.PortableBuildCheck.csproj \
  --framework net11.0
env -u LD_LIBRARY_PATH dotnet run --no-build \
  --project sentience/bridges/unity/portable_build_check/Sentience.PortableBuildCheck.csproj \
  --framework net11.0 -- --verify-native-fallback
```

These compile/test the portable runtime ABI consumer only. They do not compile
the Unity `MonoBehaviour` bridge, open a Unity project, load the plugin in
Editor, or validate an existing NPC. Unity Editor build and Play Mode evidence
remain required.
