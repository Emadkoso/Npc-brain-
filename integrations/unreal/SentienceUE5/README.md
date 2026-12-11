# SENTIENCE Unreal Engine 5 Plugin (`SentienceUE5`)

Zero-dependency C++17 cognitive AI plugin for Unreal Engine 5 (5.1+).

## Features
- **Direct C++17 Compilation**: `SentienceCoreBridge.cpp` compiles `native/src/sentience_core.cpp` directly into your UE5 module with zero external dependencies.
- **`USentienceBrainComponent`**: Blueprint-callable `UActorComponent` exposing `StepBrain`, `ResetEpisode`, `bLiteMode`, and `bUseCachedFast`.
- **`USentienceSubsystem`**: `UTickableWorldSubsystem` supporting synchronous batch stepping, microsecond time-slicing (`MaxFrameBudgetMicroseconds`), and background thread execution (`bRunAsync` via `Async(EAsyncExecution::ThreadPool)`).

## Setup
1. Copy `integrations/unreal/SentienceUE5/` into `<YourUE5Project>/Plugins/SentienceUE5/` (ensuring `native/` is accessible or copied into `Source/ThirdParty/sentience/`).
2. Regenerate Visual Studio / Xcode / Rider project files and compile.
3. Attach `SentienceBrainComponent` to any `AActor` or `ACharacter`, or register handles with `USentienceSubsystem` for 1,000+ NPC crowds.

> **Verification Note**: UE5 Editor/UnrealBuildTool is not installed in this Linux CI container, so UE5 compilation has not yet been executed in-engine.
