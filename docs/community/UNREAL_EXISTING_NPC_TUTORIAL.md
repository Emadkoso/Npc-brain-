# Unreal Existing-NPC Integration

## ملخص بالعربية

هذا دليل مجتمعي لشيفرة مصدرية فقط؛ لم تُبنَ أو تُشغّل باستخدام أدوات Unreal، ولا يوجد دعم رسمي أو تحقق وقت التشغيل. Unity هو المحرك المدعوم رسميًا الوحيد.

## Verification classification: SOURCE ONLY

`USentienceUniversalNpcComponent` is source code only in this environment.
Neither UnrealBuildTool nor UnrealEditor is available. The component has not
passed Unreal Header Tool, module compilation, plugin loading, or an
existing-actor runtime test.

## Current source entry points

- `sentience/community/unreal/SentienceUE5/Source/SentienceUE5/Public/SentienceUniversalNpcComponent.h`
- `sentience/community/unreal/SentienceUE5/Source/SentienceUE5/Private/SentienceUniversalNpcComponent.cpp`
- `sentience/community/unreal/SentienceUE5/Source/SentienceUE5/SentienceUE5.Build.cs`
- `sentience/community/unreal/SentienceUE5/SentienceUE5.uplugin`

Attach the component additively to an existing actor. The game's perception
code calls `ObserveAndRequestAction`; bind `OnActionRequested` to the game's
own validator/executor and `OnCancelRequested` to its interruption mechanism.
The game must call `ReportExecutionFeedback` with the actual result.

The repository does not provide a concrete AIController/Behavior Tree
executor, observation producer, or sample existing NPC scene. No movement,
physics, collision, or animation preservation has been runtime-proven.

## Build configuration and blocker

The module declares `Core`, `CoreUObject`, and `Engine`, uses C++17, and
references `sentience/core/native/include` and `sentience/core/native/src`. `Build.cs` first checks the
repository-relative `sentience/core/native/` directory, then falls back to
`Source/ThirdParty/sentience`. It fails with a `BuildException` if neither
layout exists. This path selection is source-reviewed only; UBT has not run.

No build or runtime command can be reported as successful here: UnrealBuildTool
and UnrealEditor are unavailable. A release validation must run UHT and a
target build against a named UE version, then exercise the component on an
existing `ACharacter` or `APawn` using its original controller and movement
system.
