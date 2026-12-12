// Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. Licensed under the Apache License, Version 2.0.

using System;
using System.Collections.Generic;

namespace Sentience.CognitiveAI
{
    public readonly struct Coord : IEquatable<Coord>
    {
        public readonly int X;
        public readonly int Y;

        public Coord(int x, int y)
        {
            X = x;
            Y = y;
        }

        public int ManhattanDistance(Coord other) => Math.Abs(X - other.X) + Math.Abs(Y - other.Y);

        public bool Equals(Coord other) => X == other.X && Y == other.Y;

        public override bool Equals(object obj) => obj is Coord other && Equals(other);

        public override int GetHashCode()
        {
            unchecked
            {
                return (X * 397) ^ Y;
            }
        }

        public static bool operator ==(Coord left, Coord right) => left.Equals(right);
        public static bool operator !=(Coord left, Coord right) => !left.Equals(right);

        public override string ToString() => $"({X}, {Y})";
    }

    public enum TileType
    {
        Empty,
        Wall,
        Hazard,
        Goal,
        Key,
        Door,
        Cache,
        Sign,
        Pit,
        Relay,
        Gate,
        Unknown
    }

    public enum OverlayType
    {
        None,
        Crack,
        Fire,
        Trap
    }

    public enum SourceType
    {
        Direct,
        Sign,
        Rumor,
        Inferred
    }

    public enum ActionType
    {
        MoveN,
        MoveS,
        MoveE,
        MoveW,
        Wait,
        Interact
    }

    public static class ActionHelper
    {
        public static Coord GetDelta(ActionType action)
        {
            switch (action)
            {
                case ActionType.MoveN: return new Coord(0, -1);
                case ActionType.MoveS: return new Coord(0, 1);
                case ActionType.MoveE: return new Coord(1, 0);
                case ActionType.MoveW: return new Coord(-1, 0);
                default: return new Coord(0, 0);
            }
        }

        public static ActionType DeltaToAction(int dx, int dy)
        {
            if (dx == 0 && dy == -1) return ActionType.MoveN;
            if (dx == 0 && dy == 1) return ActionType.MoveS;
            if (dx == 1 && dy == 0) return ActionType.MoveE;
            if (dx == -1 && dy == 0) return ActionType.MoveW;
            return ActionType.Wait;
        }
    }

    [Serializable]
    public class SignClaim
    {
        public string Kind;
        public int X;
        public int Y;

        public SignClaim(string kind, int x, int y)
        {
            Kind = kind;
            X = x;
            Y = y;
        }
    }

    [Serializable]
    public class CellPerception
    {
        public int X;
        public int Y;
        public TileType TileType = TileType.Empty;
        public OverlayType Overlay = OverlayType.None;
        public SignClaim SignClaim;
        public string SignSource;
        public float? HazardDamage;
        public bool? RelayActive;
        public bool? GateOpen;
    }

    [Serializable]
    public class WorldObservation
    {
        public int Step;
        public Coord Position;
        public float Energy;
        public float MaxEnergy = 100f;
        public List<CellPerception> VisibleCells = new List<CellPerception>();
        public string LastActionEvent = "none";
        public float LastDamage;
        public Coord? ActiveGoal;
        public bool HasKey;
        public bool GoalReached;
        public string ScenarioName = "default";
    }

    public class BeliefCell
    {
        public Coord Coord;
        public TileType TileType;
        public OverlayType Overlay;
        public SignClaim SignClaim;
        public string SignSource;
        public int FirstSeenStep;
        public int LastSeenStep;
        public float Confidence = 1.0f;
        public SourceType SourceType = SourceType.Direct;
        public float ObservedDamage;
        public bool? GateOpen;
        public bool? RelayActive;
    }

    public class SourceTrust
    {
        public string SourceId;
        public float TrustScore = 0.35f;
        public int ClaimsMade;
        public int ClaimsSupported;
        public int ClaimsContradicted;

        public SourceTrust(string sourceId, float trustScore = 0.35f)
        {
            SourceId = sourceId;
            TrustScore = trustScore;
        }
    }

    [Serializable]
    public class BudgetConfig
    {
        public int MaxNodesExpandedPerTick = 200;
        public int MaxBeliefUpdatesPerTick = 50;
        public int MaxBeliefSize = 10000;
        public int RePlanInterval = 5;
        public bool Unbounded = false;
        public int MaxTickHistory = 1000;
        public int MaxErrorHistory = 500;
        public int MaxPredictionOutcomes = 2000;
        public int MaxPendingClaims = 500;
        public int ClaimMaxAgeSteps = 200;
        public int LocalUncertaintyRadius = 5;
    }

    public class PredictionRecord
    {
        public int Step;
        public ActionType Action;
        public Coord CurrentPos;
        public Coord ExpectedPos;
        public bool ExpectedPassable;
        public float ExpectedDamage;
        public string UsedSource;
        public float ExpectedConfidence = 0.5f;
    }

    public class PredictionErrorResult
    {
        public int Step;
        public float PredictionError;
        public string Cause; // belief_error | cost_error | source_error | none
        public Coord ExpectedPos;
        public Coord ActualPos;
        public float ExpectedDamage;
        public float ActualDamage;
        public string SourceId;
        public string RepairedParam;
    }

    public class NPCCommand
    {
        public ActionType Action;
        public Coord? Target;
        public string IntentReason;
        public float Confidence;
        public float Stress;
        public bool IsEscapingStuck;
        public string AlgorithmUsed = "A*";
        public int NodesExpanded;
        public float TickTimeMs;
        public string Subgoal = "unknown";
        public bool InfoLoss;
    }
}
