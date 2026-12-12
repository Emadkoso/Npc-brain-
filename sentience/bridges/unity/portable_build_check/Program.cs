using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using Sentience.CognitiveAI;
using Sentience.CognitiveAI.Integration;
using Sentience.CognitiveAI.Native;

internal static class Program
{
    private static void Require(bool condition, string message)
    {
        if (!condition)
            throw new InvalidOperationException(message);
    }

    private static WorldObservation Observe(
        int step,
        Coord position,
        float energy,
        List<CellPerception> cells,
        Coord goal)
    {
        return new WorldObservation
        {
            Step = step,
            Position = position,
            Energy = energy,
            MaxEnergy = 100.0f,
            VisibleCells = cells,
            ActiveGoal = goal
        };
    }

    private static void CheckLowEnergyCacheDiversion()
    {
        var brain = new NPCBrain(seed: 5, maxEnergy: 100.0f);
        var cells = new List<CellPerception>();
        for (int x = 0; x <= 5; x++)
        {
            cells.Add(new CellPerception
            {
                X = x,
                Y = 0,
                TileType = x == 5 ? TileType.Goal : TileType.Empty
            });
        }
        cells.Add(new CellPerception { X = 1, Y = 1, TileType = TileType.Cache });

        var first = brain.Step(Observe(1, new Coord(0, 0), 100.0f, cells, new Coord(5, 0)));
        Require(first.Action == ActionType.MoveE, "Expected goal-directed first move.");

        var lowEnergy = brain.Step(Observe(2, new Coord(1, 0), 60.0f, cells, new Coord(5, 0)));
        Require(lowEnergy.Action == ActionType.MoveS, "Expected diversion to the known cache.");
        Require(lowEnergy.Target.HasValue && lowEnergy.Target.Value == new Coord(1, 1),
            "Expected the cache cell as the next target.");
    }

    private static void CheckNewHazardInvalidatesCachedRoute()
    {
        var brain = new NPCBrain(seed: 6, maxEnergy: 100.0f);
        var safeCells = new List<CellPerception>();
        for (int x = 0; x < 5; x++)
        {
            safeCells.Add(new CellPerception
            {
                X = x,
                Y = 0,
                TileType = x == 4 ? TileType.Goal : TileType.Empty
            });
        }
        var first = brain.Step(Observe(1, new Coord(0, 0), 100.0f, safeCells, new Coord(4, 0)));
        Require(first.Action == ActionType.MoveE, "Expected initial route along the direct corridor.");

        var changedCells = new List<CellPerception>();
        for (int y = 0; y <= 1; y++)
        {
            for (int x = 0; x < 5; x++)
            {
                bool hazard = x == 2 && y == 0;
                changedCells.Add(new CellPerception
                {
                    X = x,
                    Y = y,
                    TileType = hazard
                        ? TileType.Hazard
                        : (x == 4 && y == 0 ? TileType.Goal : TileType.Empty),
                    HazardDamage = hazard ? 45.0f : (float?)null
                });
            }
        }
        var changed = brain.Step(Observe(2, new Coord(1, 0), 100.0f, changedCells, new Coord(4, 0)));
        Require(changed.Action == ActionType.MoveS, "Expected replanning around the new hazard.");
        Require(changed.Target.HasValue && changed.Target.Value == new Coord(1, 1),
            "Expected a safe detour as the next target.");
    }

    private static void CheckPendingDecisionRegistry()
    {
        SentiencePendingDecisionRegistry registry =
            new SentiencePendingDecisionRegistry();
        SentienceDecisionId first = new SentienceDecisionId { high = 91, low = 1 };
        SentienceDecisionId second = new SentienceDecisionId { high = 91, low = 2 };
        Require(registry.RegisterIssued(first, 1), "First pending decision was not registered.");
        Require(registry.RegisterIssued(second, 2), "Second pending decision was not registered.");
        Require(registry.TrySetCancelRequested(first),
            "Pending cancellation did not update registry.");
        Require(registry.TryResolveTerminal(
                    first, SentienceAdapterFeedbackStatus.Completed),
            "Late completion after cancellation was not resolved.");
        Require(!registry.Contains(first), "Completed decision remained pending.");
        Require(!registry.TryResolveTerminal(
                    first, SentienceAdapterFeedbackStatus.Failed),
            "Duplicate terminal feedback resolved an unknown decision.");

        Require(registry.TryResolveAccepted(second),
            "Accepted decision did not update pending registry.");
        Require(registry.TryResolveTerminal(
                    second, SentienceAdapterFeedbackStatus.Interrupted),
            "Interrupted decision did not clear pending registry.");
        Require(registry.Count == 0, "Pending registry did not reach a closed state.");

        SentienceDecisionId destroyOne = new SentienceDecisionId { high = 92, low = 1 };
        Require(registry.RegisterIssued(destroyOne, 3),
            "Shutdown test decision was not registered.");
        SentiencePendingDecision[] unresolved = registry.ResolveAllForShutdown();
        Require(unresolved.Length == 1 &&
                unresolved[0].DecisionId.Equals(destroyOne),
            "Shutdown did not return the unresolved decision.");
        Require(registry.Count == 0, "Shutdown left a decision pending.");
    }

    private static void CheckUniversalAdapterInterop()
    {
        Require(Marshal.SizeOf(typeof(SentienceAdapterConfig)) == 48,
            "Adapter config layout must match the C ABI.");
        Require(Marshal.SizeOf(typeof(SentienceAdapterObservation)) == 88,
            "Adapter observation layout must match the C ABI.");
        Require(Marshal.SizeOf(typeof(SentienceAdapterDecision)) == 96,
            "Adapter decision layout must match the C ABI.");
        Require(Marshal.SizeOf(typeof(SentienceAdapterFeedback)) == 32,
            "Adapter feedback layout must match the C ABI.");

        SentienceBudgetConfig budget = SentienceNative.sentience_default_config();
        SentienceAdapterConfig config =
            SentienceAdapterConfig.Create(42, 100.0f, budget);
        SentienceUniversalAdapter adapter;
        SentienceAdapterStatus status;
        string error;
        Require(SentienceUniversalAdapter.TryCreate(
                config, out adapter, out status, out error),
            "Could not load adapter ABI: " + status + " " + error);

        try
        {
            var world = new SentienceObservationInput
            {
                step = 1,
                energy = 100.0f,
                max_energy = 100.0f
            };
            Require(adapter.Observe(1, world, null, false, default(SentienceDecisionId)) ==
                    SentienceAdapterStatus.Ok,
                "Adapter rejected a valid observation.");

            SentienceAdapterDecision decision;
            Require(adapter.Decide(out decision) == SentienceAdapterStatus.Ok,
                "Adapter failed to return a decision.");
            Require(adapter.RequestCancel(decision.decision_id) == SentienceAdapterStatus.Ok,
                "Adapter failed to register a cancellation request.");
            Require(adapter.ReportFeedback(
                    decision.decision_id,
                    SentienceAdapterFeedbackStatus.Completed) == SentienceAdapterStatus.Ok,
                "Adapter failed to record actual completion after cancellation.");

            byte[] state;
            Require(adapter.Save(out state) == SentienceAdapterStatus.Ok && state.Length > 0,
                "Adapter failed to save cognitive state.");
            SentienceUniversalAdapter restored;
            Require(SentienceUniversalAdapter.TryLoad(state, out restored, out status),
                "Adapter failed to restore state: " + status);
            try
            {
                byte[] restoredState;
                Require(restored.Save(out restoredState) == SentienceAdapterStatus.Ok,
                    "Restored adapter could not be saved.");
                Require(state.Length == restoredState.Length,
                    "Round-trip state size changed.");
                for (int i = 0; i < state.Length; i++)
                    Require(state[i] == restoredState[i], "Round-trip state changed.");
            }
            finally
            {
                restored.Dispose();
            }
        }
        finally
        {
            adapter.Dispose();
        }
    }

    private static void CheckNativeUnavailableFallback()
    {
        SentienceAdapterConfig config = SentienceAdapterConfig.Create(
            1, 100.0f, new SentienceBudgetConfig());
        SentienceUniversalAdapter adapter;
        SentienceAdapterStatus status;
        string error;
        bool created = SentienceUniversalAdapter.TryCreate(
            config, out adapter, out status, out error);
        Require(!created && adapter == null && !string.IsNullOrEmpty(error),
            "Missing native adapter must be reported without creating a fake handle.");
        Console.WriteLine("Missing native adapter fallback check passed.");
    }

    private static void Main(string[] args)
    {
        if (args.Length > 0 && args[0] == "--verify-native-fallback")
        {
            CheckNativeUnavailableFallback();
            return;
        }
        CheckLowEnergyCacheDiversion();
        CheckNewHazardInvalidatesCachedRoute();
        CheckPendingDecisionRegistry();
        CheckUniversalAdapterInterop();
        Console.WriteLine("Portable Unity core checks passed.");
    }
}
