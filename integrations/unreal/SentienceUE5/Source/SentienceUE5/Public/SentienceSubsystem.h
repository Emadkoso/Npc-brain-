#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "sentience_c_api.h"
#include "SentienceSubsystem.generated.h"

UCLASS()
class SENTIENCEUE5_API USentienceSubsystem : public UTickableWorldSubsystem
{
    GENERATED_BODY()

public:
    virtual void Initialize(FSubsystemCollectionBase& Collection) override;
    virtual void Deinitialize() override;
    virtual void Tick(float DeltaTime) override;
    virtual TStatId GetStatId() const override;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE|Crowd")
    bool bUseTimeSlicing = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE|Crowd")
    double MaxFrameBudgetMicroseconds = 1500.0;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE|Crowd")
    bool bUseCachedFast = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE|Crowd")
    bool bRunAsync = false;

    int32 RegisterAgent(SentienceBrainHandle* Handle);
    void UnregisterAgent(int32 SlotIndex);
    void UpdateObservation(int32 SlotIndex, const SentienceObservationInput& Obs);
    bool GetCommand(int32 SlotIndex, SentienceCommandOutput& OutCmd) const;

private:
    TArray<SentienceBrainHandle*> Handles;
    TArray<SentienceObservationInput> Observations;
    TArray<SentienceCommandOutput> Commands;
    int32 Cursor = 0;
    TFuture<void> ActiveAsyncFuture;
};
