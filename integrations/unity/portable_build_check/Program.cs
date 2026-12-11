using System;
using System.Collections.Generic;
using Sentience.CognitiveAI;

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

    private static void Main()
    {
        CheckLowEnergyCacheDiversion();
        CheckNewHazardInvalidatesCachedRoute();
        Console.WriteLine("Portable Unity core checks passed.");
    }
}
