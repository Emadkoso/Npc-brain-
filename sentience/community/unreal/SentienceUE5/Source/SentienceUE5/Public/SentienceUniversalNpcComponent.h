#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "sentience_c_api.h"
#include "SentienceUniversalNpcComponent.generated.h"

UENUM(BlueprintType)
enum class ESentienceNpcAction : uint8
{
    MoveN = SENTIENCE_ACTION_MOVE_N,
    MoveS = SENTIENCE_ACTION_MOVE_S,
    MoveE = SENTIENCE_ACTION_MOVE_E,
    MoveW = SENTIENCE_ACTION_MOVE_W,
    Wait = SENTIENCE_ACTION_WAIT,
    Interact = SENTIENCE_ACTION_INTERACT
};

UENUM(BlueprintType)
enum class ESentienceExecutionResult : uint8
{
    Accepted = SENTIENCE_FEEDBACK_ACCEPTED,
    Rejected = SENTIENCE_FEEDBACK_REJECTED,
    Completed = SENTIENCE_FEEDBACK_COMPLETED,
    Interrupted = SENTIENCE_FEEDBACK_INTERRUPTED,
    Failed = SENTIENCE_FEEDBACK_FAILED
};

USTRUCT(BlueprintType)
struct FSentienceNpcCell
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    int32 X = 0;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    int32 Y = 0;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    uint8 TileType = SENTIENCE_TILE_EMPTY;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    uint8 Overlay = SENTIENCE_OVERLAY_NONE;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    bool bHasSignClaim = false;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    uint8 SignKind = SENTIENCE_TILE_UNKNOWN;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    int32 SignX = 0;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    int32 SignY = 0;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    int32 SignSourceId = -1;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    float HazardDamage = 0.0f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    bool bRelayActive = false;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    bool bGateOpen = false;
};

USTRUCT(BlueprintType)
struct FSentienceNpcObservation
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    int64 Sequence = 1;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    int32 Step = 0;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    FIntPoint Position = FIntPoint::ZeroValue;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    float Energy = 100.0f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    float MaxEnergy = 100.0f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    FIntPoint Goal = FIntPoint::ZeroValue;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    bool bHasGoal = false;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    bool bHasKey = false;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    bool bGoalReached = false;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    uint8 LastActionEvent = SENTIENCE_EVENT_NONE;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    float LastDamage = 0.0f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    TArray<FSentienceNpcCell> VisibleCells;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    bool bHasCause = false;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    int64 CauseHigh = 0;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE")
    int64 CauseLow = 0;
};

USTRUCT(BlueprintType)
struct FSentienceNpcActionRequest
{
    GENERATED_BODY()

    UPROPERTY(BlueprintReadOnly, Category = "SENTIENCE")
    int64 DecisionHigh = 0;
    UPROPERTY(BlueprintReadOnly, Category = "SENTIENCE")
    int64 DecisionLow = 0;
    UPROPERTY(BlueprintReadOnly, Category = "SENTIENCE")
    int64 SupersedesHigh = 0;
    UPROPERTY(BlueprintReadOnly, Category = "SENTIENCE")
    int64 SupersedesLow = 0;
    UPROPERTY(BlueprintReadOnly, Category = "SENTIENCE")
    bool bHasSupersededDecision = false;
    UPROPERTY(BlueprintReadOnly, Category = "SENTIENCE")
    ESentienceNpcAction Action = ESentienceNpcAction::Wait;
    UPROPERTY(BlueprintReadOnly, Category = "SENTIENCE")
    FIntPoint Target = FIntPoint::ZeroValue;
    UPROPERTY(BlueprintReadOnly, Category = "SENTIENCE")
    bool bHasTarget = false;
    UPROPERTY(BlueprintReadOnly, Category = "SENTIENCE")
    float Confidence = 0.0f;
    UPROPERTY(BlueprintReadOnly, Category = "SENTIENCE")
    float Uncertainty = 1.0f;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(
    FSentienceActionRequested, const FSentienceNpcActionRequest&, Request);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(
    FSentienceCancelRequested, int64, DecisionHigh, int64, DecisionLow);

UCLASS(ClassGroup=(AI), meta=(BlueprintSpawnableComponent))
class SENTIENCEUE5_API USentienceUniversalNpcComponent : public UActorComponent
{
    GENERATED_BODY()

public:
    USentienceUniversalNpcComponent();

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE|Config")
    int64 Seed = 42;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE|Config")
    float MaxEnergy = 100.0f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE|Config")
    bool bLiteMode = false;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "SENTIENCE|Config")
    int32 MaxNodesPerTick = 200;

    UPROPERTY(BlueprintAssignable, Category = "SENTIENCE|Execution")
    FSentienceActionRequested OnActionRequested;
    UPROPERTY(BlueprintAssignable, Category = "SENTIENCE|Execution")
    FSentienceCancelRequested OnCancelRequested;

    UFUNCTION(BlueprintCallable, Category = "SENTIENCE")
    bool ObserveAndRequestAction(const FSentienceNpcObservation& Observation);

    UFUNCTION(BlueprintCallable, Category = "SENTIENCE|Execution")
    bool ReportExecutionFeedback(
        int64 DecisionHigh,
        int64 DecisionLow,
        ESentienceExecutionResult Result);

    UFUNCTION(BlueprintCallable, Category = "SENTIENCE|Execution")
    bool RequestDecisionCancellation(int64 DecisionHigh, int64 DecisionLow);

    UFUNCTION(BlueprintCallable, Category = "SENTIENCE|Persistence")
    bool SaveCognitiveState(TArray<uint8>& OutState) const;

    UFUNCTION(BlueprintCallable, Category = "SENTIENCE|Persistence")
    bool RestoreCognitiveState(const TArray<uint8>& State);

    UFUNCTION(BlueprintPure, Category = "SENTIENCE")
    bool IsCognitiveLayerAvailable() const { return NativeHandle != nullptr; }

protected:
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
    SentienceAdapterHandle* NativeHandle = nullptr;
    TArray<SentienceCellInput> NativeCells;
    bool bLoggedUnavailable = false;

    bool EnsureNativeHandle();
    void DestroyNativeHandle();
};
