// Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. Licensed under the Apache License, Version 2.0.

using System;
using System.Collections.Generic;

namespace Sentience.CognitiveAI
{
    public class PendingClaim
    {
        public Coord Coord;
        public string ClaimedKind;
        public string SourceId;
        public int StepReceived;
    }

    public class EvidenceTracker
    {
        public const float DefaultTrust = 0.35f;

        public readonly Dictionary<string, SourceTrust> Sources = new Dictionary<string, SourceTrust>();
        public readonly Dictionary<Coord, List<PendingClaim>> PendingClaims = new Dictionary<Coord, List<PendingClaim>>();
        public int DeceptionsDetected { get; private set; }
        public int DeceptionsEncountered { get; private set; }
        public int StaleClaimsExpired { get; private set; }
        public int LastSourceContradictions { get; private set; }
        public int ClaimMaxAgeSteps { get; set; } = 200;

        public SourceTrust GetSource(string sourceId)
        {
            if (!Sources.TryGetValue(sourceId, out var trust))
            {
                trust = new SourceTrust(sourceId, DefaultTrust);
                Sources[sourceId] = trust;
            }
            return trust;
        }

        public void RegisterClaim(SignClaim claim, string sourceId, int step)
        {
            var src = GetSource(sourceId);
            src.ClaimsMade++;
            var coord = new Coord(claim.X, claim.Y);
            if (!PendingClaims.TryGetValue(coord, out var list))
            {
                list = new List<PendingClaim>();
                PendingClaims[coord] = list;
            }
            list.Add(new PendingClaim
            {
                Coord = coord,
                ClaimedKind = claim.Kind,
                SourceId = sourceId,
                StepReceived = step
            });
        }

        public void ContradictSource(string sourceId)
        {
            var src = GetSource(sourceId);
            src.ClaimsContradicted++;
            src.TrustScore = Math.Max(0.02f, src.TrustScore * 0.4f - 0.05f);
            DeceptionsDetected++;
        }

        public void SupportSource(string sourceId)
        {
            var src = GetSource(sourceId);
            src.ClaimsSupported++;
            src.TrustScore = Math.Min(0.98f, src.TrustScore + 0.15f * (1.0f - src.TrustScore));
        }

        public int PruneStaleClaims(int currentStep)
        {
            if (ClaimMaxAgeSteps <= 0 || PendingClaims.Count == 0) return 0;
            int expired = 0;
            var emptyCoords = new List<Coord>();
            foreach (var kv in PendingClaims)
            {
                var list = kv.Value;
                int before = list.Count;
                list.RemoveAll(pc => (currentStep - pc.StepReceived) > ClaimMaxAgeSteps);
                expired += before - list.Count;
                if (list.Count == 0) emptyCoords.Add(kv.Key);
            }
            foreach (var c in emptyCoords) PendingClaims.Remove(c);
            StaleClaimsExpired += expired;
            return expired;
        }

        public List<(string SourceId, bool Supported)> VerifyAgainstObservation(CellPerception cell, int? currentStep = null)
        {
            var results = new List<(string, bool)>();
            var coord = new Coord(cell.X, cell.Y);
            if (!PendingClaims.TryGetValue(coord, out var claims))
                return results;

            PendingClaims.Remove(coord);
            foreach (var pc in claims)
            {
                if (currentStep.HasValue && ClaimMaxAgeSteps > 0 && (currentStep.Value - pc.StepReceived) > ClaimMaxAgeSteps)
                {
                    StaleClaimsExpired++;
                    continue;
                }
                bool supported = ClaimMatchesCell(pc.ClaimedKind, cell);
                if (supported)
                {
                    SupportSource(pc.SourceId);
                }
                else
                {
                    DeceptionsEncountered++;
                    ContradictSource(pc.SourceId);
                }
                results.Add((pc.SourceId, supported));
            }
            return results;
        }

        private static bool ClaimMatchesCell(string claimedKind, CellPerception cell)
        {
            string k = (claimedKind ?? string.Empty).ToLowerInvariant();
            string t = cell.TileType.ToString().ToLowerInvariant();
            if (k == "safe")
            {
                return (cell.TileType == TileType.Empty ||
                        cell.TileType == TileType.Goal ||
                        cell.TileType == TileType.Key ||
                        cell.TileType == TileType.Cache) &&
                       cell.Overlay == OverlayType.None;
            }
            return k == t;
        }
    }

    public class BeliefStore
    {
        private static readonly HashSet<TileType> PassableTiles = new HashSet<TileType>
        {
            TileType.Empty,
            TileType.Goal,
            TileType.Key,
            TileType.Cache,
            TileType.Sign,
            TileType.Hazard,
            TileType.Relay
        };

        public BudgetConfig Budget { get; set; }
        public Dictionary<Coord, BeliefCell> Cells { get; private set; } = new Dictionary<Coord, BeliefCell>();
        public EvidenceTracker Evidence { get; } = new EvidenceTracker();
        public bool BoundaryChanged { get; private set; }
        public int ContradictionsDetected { get; private set; }
        public int TotalUpdatesApplied { get; private set; }
        public int TotalUpdatesDroppedByBudget { get; private set; }

        public BeliefStore(BudgetConfig budget = null)
        {
            Budget = budget ?? new BudgetConfig();
        }

        public int DeceptionsDetected => Evidence.DeceptionsDetected;

        public BeliefCell Get(Coord coord)
        {
            Cells.TryGetValue(coord, out var cell);
            return cell;
        }

        public SourceTrust GetSourceTrust(string sourceId) => Evidence.GetSource(sourceId);

        public bool HasPendingClaim(Coord coord) =>
            Evidence.PendingClaims.TryGetValue(coord, out var list) && list.Count > 0;

        public void AcknowledgeBoundaryChange() => BoundaryChanged = false;

        public bool IsPassable(Coord coord, bool hasKey = false)
        {
            if (!Cells.TryGetValue(coord, out var cell))
                return true;
            if (cell.TileType == TileType.Wall || cell.TileType == TileType.Pit)
                return false;
            if (cell.TileType == TileType.Door)
                return hasKey;
            if (cell.TileType == TileType.Gate)
                return cell.GateOpen.HasValue && cell.GateOpen.Value;
            return true;
        }

        public void LowerConfidence(Coord coord, float factor = 0.5f)
        {
            if (Cells.TryGetValue(coord, out var cell))
                cell.Confidence = Math.Max(0.05f, cell.Confidence * factor);
        }

        public (int UpdatesApplied, int Contradictions) UpdateFromObservation(int step, List<CellPerception> visibleCells)
        {
            int maxUpdates = Budget.Unbounded ? visibleCells.Count : Budget.MaxBeliefUpdatesPerTick;
            int updatesApplied = 0;
            int contradictions = 0;
            Evidence.ClaimMaxAgeSteps = Budget.ClaimMaxAgeSteps;
            Evidence.PruneStaleClaims(step);

            foreach (var cp in visibleCells)
            {
                if (updatesApplied >= maxUpdates)
                {
                    TotalUpdatesDroppedByBudget += visibleCells.Count - updatesApplied;
                    break;
                }

                var coord = new Coord(cp.X, cp.Y);
                Evidence.VerifyAgainstObservation(cp, step);

                if (cp.SignClaim != null && !string.IsNullOrEmpty(cp.SignSource))
                    Evidence.RegisterClaim(cp.SignClaim, cp.SignSource, step);

                if (!Cells.TryGetValue(coord, out var prev))
                {
                    Cells[coord] = new BeliefCell
                    {
                        Coord = coord,
                        TileType = cp.TileType,
                        Overlay = cp.Overlay,
                        SignClaim = cp.SignClaim,
                        SignSource = cp.SignSource,
                        FirstSeenStep = step,
                        LastSeenStep = step,
                        Confidence = 1.0f,
                        SourceType = SourceType.Direct,
                        ObservedDamage = cp.HazardDamage ?? 0.0f,
                        GateOpen = cp.GateOpen,
                        RelayActive = cp.RelayActive
                    };

                    if (cp.TileType == TileType.Wall ||
                        cp.TileType == TileType.Gate ||
                        cp.TileType == TileType.Door ||
                        cp.TileType == TileType.Hazard ||
                        cp.Overlay != OverlayType.None)
                    {
                        BoundaryChanged = true;
                    }
                }
                else
                {
                    bool cellContradiction = false;
                    if (prev.TileType != cp.TileType || prev.GateOpen != cp.GateOpen || prev.Overlay != cp.Overlay)
                    {
                        BoundaryChanged = true;
                        if (PassableTiles.Contains(prev.TileType) &&
                            (cp.TileType == TileType.Wall || cp.TileType == TileType.Pit))
                        {
                            cellContradiction = true;
                            contradictions++;
                            ContradictionsDetected++;
                        }
                    }

                    prev.TileType = cp.TileType;
                    prev.Overlay = cp.Overlay;
                    if (cp.SignClaim != null) prev.SignClaim = cp.SignClaim;
                    if (cp.SignSource != null) prev.SignSource = cp.SignSource;
                    prev.LastSeenStep = step;
                    prev.Confidence = cellContradiction ? 0.7f : (prev.Confidence >= 0.99f ? 1.0f : Math.Min(1.0f, prev.Confidence + 0.15f));
                    prev.SourceType = SourceType.Direct;
                    if (cp.HazardDamage.HasValue)
                        prev.ObservedDamage = Math.Max(prev.ObservedDamage, cp.HazardDamage.Value);
                    prev.GateOpen = cp.GateOpen;
                    prev.RelayActive = cp.RelayActive;
                }

                updatesApplied++;
                TotalUpdatesApplied++;
            }

            if (!Budget.Unbounded && Cells.Count > Budget.MaxBeliefSize)
                Consolidate(null, 0.9f);

            return (updatesApplied, contradictions);
        }

        public int Consolidate(Coord? goal, float keepRatio = 0.75f)
        {
            if (Cells.Count == 0) return 0;
            int targetLen = Math.Max(1, (int)(Cells.Count * keepRatio));
            if (Cells.Count <= targetLen) return 0;

            var items = new List<KeyValuePair<Coord, BeliefCell>>(Cells);
            items.Sort((a, b) =>
            {
                int impA = IsImportant(a.Key, a.Value, goal) ? 1 : 0;
                int impB = IsImportant(b.Key, b.Value, goal) ? 1 : 0;
                int cmp = impB.CompareTo(impA);
                return cmp != 0 ? cmp : b.Value.LastSeenStep.CompareTo(a.Value.LastSeenStep);
            });

            var kept = new Dictionary<Coord, BeliefCell>(targetLen);
            for (int i = 0; i < targetLen; i++)
                kept[items[i].Key] = items[i].Value;

            int pruned = Cells.Count - kept.Count;
            Cells = kept;
            return pruned;
        }

        private static bool IsImportant(Coord c, BeliefCell b, Coord? goal)
        {
            if (goal.HasValue && c == goal.Value) return true;
            return b.TileType == TileType.Goal ||
                   b.TileType == TileType.Key ||
                   b.TileType == TileType.Door ||
                   b.TileType == TileType.Hazard ||
                   b.TileType == TileType.Gate ||
                   b.TileType == TileType.Relay;
        }

        public float MemoryPressure()
        {
            if (Budget.MaxBeliefSize <= 0) return 0.0f;
            return Math.Min(1.0f, Cells.Count / (float)Budget.MaxBeliefSize);
        }

        public List<PendingClaim> GetTrustedClaims(float minTrust = 0.45f)
        {
            var trusted = new List<PendingClaim>();
            foreach (var list in Evidence.PendingClaims.Values)
            {
                foreach (var pc in list)
                {
                    if (Evidence.GetSource(pc.SourceId).TrustScore >= minTrust)
                        trusted.Add(pc);
                }
            }
            return trusted;
        }
    }
}
