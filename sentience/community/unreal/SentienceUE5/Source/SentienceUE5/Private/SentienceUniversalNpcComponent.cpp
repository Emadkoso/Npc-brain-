#include "SentienceUniversalNpcComponent.h"

USentienceUniversalNpcComponent::USentienceUniversalNpcComponent()
{
    PrimaryComponentTick.bCanEverTick = false;
}

void USentienceUniversalNpcComponent::BeginPlay()
{
    Super::BeginPlay();
    EnsureNativeHandle();
}

void USentienceUniversalNpcComponent::EndPlay(
    const EEndPlayReason::Type EndPlayReason)
{
    DestroyNativeHandle();
    Super::EndPlay(EndPlayReason);
}

bool USentienceUniversalNpcComponent::EnsureNativeHandle()
{
    if (NativeHandle) return true;

    SentienceBudgetConfig Budget = sentience_default_config();
    Budget.max_nodes_expanded_per_tick = FMath::Max(0, MaxNodesPerTick);
    Budget.lite_mode = bLiteMode ? 1 : 0;
    SentienceAdapterConfig Config{};
    Config.struct_size = sizeof(Config);
    Config.abi_major = SENTIENCE_ADAPTER_ABI_MAJOR;
    Config.seed = static_cast<uint64>(Seed);
    Config.max_energy = MaxEnergy;
    Config.budget = Budget;

    const SentienceStatus Status = sentience_adapter_create(&Config, &NativeHandle);
    if (Status != SENTIENCE_STATUS_OK)
    {
        NativeHandle = nullptr;
        if (!bLoggedUnavailable)
        {
            UE_LOG(LogTemp, Warning,
                TEXT("SENTIENCE adapter unavailable (%d); the owning NPC remains in control."),
                static_cast<int32>(Status));
            bLoggedUnavailable = true;
        }
        return false;
    }
    return true;
}

void USentienceUniversalNpcComponent::DestroyNativeHandle()
{
    if (NativeHandle)
    {
        sentience_adapter_destroy(&NativeHandle);
    }
}

bool USentienceUniversalNpcComponent::ObserveAndRequestAction(
    const FSentienceNpcObservation& Observation)
{
    if (Observation.Sequence <= 0 || !FMath::IsFinite(Observation.Energy) ||
        !FMath::IsFinite(Observation.MaxEnergy) || Observation.MaxEnergy <= 0.0f)
    {
        UE_LOG(LogTemp, Warning, TEXT("SENTIENCE rejected malformed game observation."));
        return false;
    }
    if (!EnsureNativeHandle()) return false;

    NativeCells.SetNumUninitialized(Observation.VisibleCells.Num());
    for (int32 Index = 0; Index < Observation.VisibleCells.Num(); ++Index)
    {
        const FSentienceNpcCell& Source = Observation.VisibleCells[Index];
        SentienceCellInput& Target = NativeCells[Index];
        FMemory::Memzero(&Target, sizeof(Target));
        Target.x = Source.X;
        Target.y = Source.Y;
        Target.tile_type = Source.TileType;
        Target.overlay = Source.Overlay;
        Target.has_sign_claim = Source.bHasSignClaim ? 1 : 0;
        Target.sign_kind = Source.SignKind;
        Target.sign_x = Source.SignX;
        Target.sign_y = Source.SignY;
        Target.sign_source_id = Source.SignSourceId;
        Target.hazard_damage = Source.HazardDamage;
        Target.relay_active = Source.bRelayActive ? 1 : 0;
        Target.gate_open = Source.bGateOpen ? 1 : 0;
    }

    SentienceAdapterObservation Input{};
    Input.struct_size = sizeof(Input);
    Input.abi_major = SENTIENCE_ADAPTER_ABI_MAJOR;
    Input.observation_sequence = static_cast<uint64>(Observation.Sequence);
    Input.has_caused_by_decision = Observation.bHasCause ? 1 : 0;
    Input.caused_by_decision.high = static_cast<uint64>(Observation.CauseHigh);
    Input.caused_by_decision.low = static_cast<uint64>(Observation.CauseLow);
    Input.world.step = Observation.Step;
    Input.world.pos_x = Observation.Position.X;
    Input.world.pos_y = Observation.Position.Y;
    Input.world.energy = Observation.Energy;
    Input.world.max_energy = Observation.MaxEnergy;
    Input.world.goal_x = Observation.Goal.X;
    Input.world.goal_y = Observation.Goal.Y;
    Input.world.has_goal = Observation.bHasGoal ? 1 : 0;
    Input.world.has_key = Observation.bHasKey ? 1 : 0;
    Input.world.goal_reached = Observation.bGoalReached ? 1 : 0;
    Input.world.last_action_event = Observation.LastActionEvent;
    Input.world.last_damage = Observation.LastDamage;
    Input.world.visible_cell_count = NativeCells.Num();
    Input.world.visible_cells = NativeCells.IsEmpty() ? nullptr : NativeCells.GetData();

    SentienceStatus Status = sentience_adapter_observe(NativeHandle, &Input);
    if (Status != SENTIENCE_STATUS_OK)
    {
        UE_LOG(LogTemp, Warning, TEXT("SENTIENCE observation failed (%d)."),
            static_cast<int32>(Status));
        return false;
    }

    SentienceAdapterDecision Decision{};
    Decision.struct_size = sizeof(Decision);
    Decision.abi_major = SENTIENCE_ADAPTER_ABI_MAJOR;
    Status = sentience_adapter_decide(NativeHandle, &Decision);
    if (Status != SENTIENCE_STATUS_OK)
    {
        UE_LOG(LogTemp, Warning, TEXT("SENTIENCE decision failed (%d)."),
            static_cast<int32>(Status));
        return false;
    }

    if (Decision.has_superseded_decision)
    {
        const SentienceStatus CancelStatus = sentience_adapter_request_cancel(
            NativeHandle, Decision.supersedes_decision_id);
        if (CancelStatus == SENTIENCE_STATUS_OK)
        {
            OnCancelRequested.Broadcast(
                static_cast<int64>(Decision.supersedes_decision_id.high),
                static_cast<int64>(Decision.supersedes_decision_id.low));
        }
        else
        {
            UE_LOG(LogTemp, Warning, TEXT("SENTIENCE supersession cancel failed (%d)."),
                static_cast<int32>(CancelStatus));
        }
    }

    FSentienceNpcActionRequest Request;
    Request.DecisionHigh = static_cast<int64>(Decision.decision_id.high);
    Request.DecisionLow = static_cast<int64>(Decision.decision_id.low);
    Request.SupersedesHigh = static_cast<int64>(Decision.supersedes_decision_id.high);
    Request.SupersedesLow = static_cast<int64>(Decision.supersedes_decision_id.low);
    Request.bHasSupersededDecision = Decision.has_superseded_decision != 0;
    Request.Action = static_cast<ESentienceNpcAction>(Decision.command.action);
    Request.Target = FIntPoint(Decision.command.target_x, Decision.command.target_y);
    Request.bHasTarget = Decision.command.has_target != 0;
    Request.Confidence = Decision.command.confidence;
    Request.Uncertainty = Decision.command.uncertainty;

    if (OnActionRequested.IsBound())
    {
        OnActionRequested.Broadcast(Request);
    }
    else
    {
        ReportExecutionFeedback(
            Request.DecisionHigh,
            Request.DecisionLow,
            ESentienceExecutionResult::Rejected);
        return false;
    }
    return true;
}

bool USentienceUniversalNpcComponent::ReportExecutionFeedback(
    int64 DecisionHigh,
    int64 DecisionLow,
    ESentienceExecutionResult Result)
{
    if (!NativeHandle) return false;
    if (static_cast<uint8>(Result) >
        static_cast<uint8>(ESentienceExecutionResult::Failed))
    {
        UE_LOG(LogTemp, Warning, TEXT("SENTIENCE execution feedback has an invalid result."));
        return false;
    }
    SentienceAdapterFeedback Feedback{};
    Feedback.struct_size = sizeof(Feedback);
    Feedback.abi_major = SENTIENCE_ADAPTER_ABI_MAJOR;
    Feedback.decision_id.high = static_cast<uint64>(DecisionHigh);
    Feedback.decision_id.low = static_cast<uint64>(DecisionLow);
    Feedback.status = static_cast<uint32>(Result);

    const SentienceStatus Status = sentience_adapter_feedback(NativeHandle, &Feedback);
    if (Status != SENTIENCE_STATUS_OK)
    {
        UE_LOG(LogTemp, Warning, TEXT("SENTIENCE execution feedback failed (%d)."),
            static_cast<int32>(Status));
        return false;
    }
    return true;
}

bool USentienceUniversalNpcComponent::RequestDecisionCancellation(
    int64 DecisionHigh,
    int64 DecisionLow)
{
    if (!NativeHandle) return false;
    SentienceDecisionId Id{};
    Id.high = static_cast<uint64>(DecisionHigh);
    Id.low = static_cast<uint64>(DecisionLow);
    const SentienceStatus Status = sentience_adapter_request_cancel(NativeHandle, Id);
    if (Status != SENTIENCE_STATUS_OK)
    {
        UE_LOG(LogTemp, Warning, TEXT("SENTIENCE cancellation request failed (%d)."),
            static_cast<int32>(Status));
        return false;
    }
    OnCancelRequested.Broadcast(DecisionHigh, DecisionLow);
    return true;
}

bool USentienceUniversalNpcComponent::SaveCognitiveState(TArray<uint8>& OutState) const
{
    OutState.Reset();
    if (!NativeHandle) return false;

    uint64 Required = 0;
    SentienceStatus Status = sentience_adapter_save(NativeHandle, nullptr, 0, &Required);
    if (Status != SENTIENCE_STATUS_BUFFER_TOO_SMALL || Required == 0 ||
        Required > static_cast<uint64>(MAX_int32))
    {
        UE_LOG(LogTemp, Warning, TEXT("SENTIENCE save sizing failed (%d)."),
            static_cast<int32>(Status));
        return false;
    }
    OutState.SetNumUninitialized(static_cast<int32>(Required));
    Status = sentience_adapter_save(
        NativeHandle, OutState.GetData(), Required, &Required);
    if (Status != SENTIENCE_STATUS_OK)
    {
        OutState.Reset();
        UE_LOG(LogTemp, Warning, TEXT("SENTIENCE state save failed (%d)."),
            static_cast<int32>(Status));
        return false;
    }
    return true;
}

bool USentienceUniversalNpcComponent::RestoreCognitiveState(const TArray<uint8>& State)
{
    if (State.IsEmpty()) return false;
    SentienceAdapterHandle* Restored = nullptr;
    const SentienceStatus Status = sentience_adapter_load(
        State.GetData(), static_cast<uint64>(State.Num()), &Restored);
    if (Status != SENTIENCE_STATUS_OK)
    {
        UE_LOG(LogTemp, Warning, TEXT("SENTIENCE state restore failed (%d)."),
            static_cast<int32>(Status));
        return false;
    }

    DestroyNativeHandle();
    NativeHandle = Restored;
    return true;
}
