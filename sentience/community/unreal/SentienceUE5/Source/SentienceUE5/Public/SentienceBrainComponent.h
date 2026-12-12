#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "sentience_c_api.h"
#include "SentienceBrainComponent.generated.h"

UENUM(BlueprintType)
enum class ESentienceAction : uint8
{
    MoveN    = 0,
    MoveS    = 1,
    MoveE    = 2,
    MoveW    = 3,
    Wait     = 4,
    Interact = 5
};

USTRUCT(BlueprintType)
struct FSentienceCommandResult
{
    GENERATED_BODY()

    UPROPERTY(BlueprintReadOnly, Category = "SENTIENCE")
    ESentienceAction Action = ESentienceAction::Wait;

    UPROPERTY(BlueprintReadOnly, Category = "SENTIENCE")
    FIntPoint TargetCell = FIntPoint::ZeroValue;

    UPROPERTY(BlueprintReadOnly, Category = "SENTIENCE")
    bool bHasTarget = false;

    UPROPERTY(BlueprintReadOnly, Category = "SENTIENCE")
    bool bIsEscapingStuck = false;

    UPROPERTY(BlueprintReadOnly, Category = "SENTIENCE")
    float Confidence = 0.7f;

    UPROPERTY(BlueprintReadOnly, Category = "SENTIENCE")
    float Stress = 0.0f;

    UPROPERTY(BlueprintReadOnly, Category = "SENTIENCE")
    float Uncertainty = 0.5f;

    UPROPERTY(BlueprintReadOnly, Category = "SENTIENCE")
    int32 NodesExpanded = 0;
};

UCLASS(ClassGroup=(AI), meta=(BlueprintSpawnableComponent))
class SENTIENCEUE5_API USentienceBrainComponent : public UActorComponent
{
    GENERATED_BODY()

public:
    USentienceBrainComponent();

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE|Config")
    int64 Seed = 42;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE|Config")
    float MaxEnergy = 100.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE|Config")
    bool bLiteMode = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE|Config")
    bool bUseCachedFast = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE|Config")
    int32 MaxNodesPerTick = 200;

    UFUNCTION(BlueprintCallable, Category = "SENTIENCE")
    FSentienceCommandResult StepBrain(
        int32 StepIndex,
        FIntPoint Position,
        float Energy,
        FIntPoint ActiveGoal,
        bool bHasGoal,
        bool bHasKey,
        bool bGoalReached
    );

    UFUNCTION(BlueprintCallable, Category = "SENTIENCE")
    void ResetEpisode(float NewMaxEnergy = 100.0f, bool bPreserveSources = true);

    SentienceBrainHandle* GetNativeHandle() const { return NativeHandle; }

protected:
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
    SentienceBrainHandle* NativeHandle = nullptr;
    TArray<SentienceCellInput> ReusableCells;
};
