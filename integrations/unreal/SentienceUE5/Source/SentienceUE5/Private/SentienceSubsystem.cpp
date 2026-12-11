#include "SentienceSubsystem.h"
#include "Async/Async.h"

void USentienceSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
    Super::Initialize(Collection);
    Handles.Reserve(1024);
    Observations.Reserve(1024);
    Commands.Reserve(1024);
}

void USentienceSubsystem::Deinitialize()
{
    if (ActiveAsyncFuture.IsValid())
    {
        ActiveAsyncFuture.Wait();
    }
    Handles.Empty();
    Observations.Empty();
    Commands.Empty();
    Super::Deinitialize();
}

TStatId USentienceSubsystem::GetStatId() const
{
    RETURN_QUICK_DECLARE_CYCLE_STAT(USentienceSubsystem, STATGROUP_Tickables);
}

int32 USentienceSubsystem::RegisterAgent(SentienceBrainHandle* Handle)
{
    int32 Idx = Handles.Add(Handle);
    Observations.AddZeroed(1);
    Commands.AddZeroed(1);
    return Idx;
}

void USentienceSubsystem::UnregisterAgent(int32 SlotIndex)
{
    if (Handles.IsValidIndex(SlotIndex))
    {
        Handles[SlotIndex] = nullptr;
    }
}

void USentienceSubsystem::UpdateObservation(int32 SlotIndex, const SentienceObservationInput& Obs)
{
    if (Observations.IsValidIndex(SlotIndex))
    {
        Observations[SlotIndex] = Obs;
    }
}

bool USentienceSubsystem::GetCommand(int32 SlotIndex, SentienceCommandOutput& OutCmd) const
{
    if (!Commands.IsValidIndex(SlotIndex)) return false;
    OutCmd = Commands[SlotIndex];
    return true;
}

void USentienceSubsystem::Tick(float DeltaTime)
{
    Super::Tick(DeltaTime);
    const int32 Count = Handles.Num();
    if (Count <= 0) return;

    const uint8 FastFlag = bUseCachedFast ? 1 : 0;

    auto ExecuteStep = [this, Count, FastFlag]()
    {
        if (bUseTimeSlicing)
        {
            sentience_brain_step_batch_sliced(
                Handles.GetData(),
                Observations.GetData(),
                Commands.GetData(),
                Count,
                &Cursor,
                MaxFrameBudgetMicroseconds,
                FastFlag
            );
        }
        else
        {
            sentience_brain_step_batch(
                Handles.GetData(),
                Observations.GetData(),
                Commands.GetData(),
                Count,
                FastFlag
            );
        }
    };

    if (bRunAsync)
    {
        if (!ActiveAsyncFuture.IsValid() || ActiveAsyncFuture.IsReady())
        {
            ActiveAsyncFuture = Async(EAsyncExecution::ThreadPool, ExecuteStep);
        }
    }
    else
    {
        ExecuteStep();
    }
}
