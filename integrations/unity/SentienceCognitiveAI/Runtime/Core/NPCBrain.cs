// Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. All Rights Reserved.

using System;
using System.Collections.Generic;
using System.Diagnostics;

namespace Sentience.CognitiveAI
{
    /// <summary>
    /// NPCBrain: Main unified cognitive interface for SENTIENCE C# SDK (.NET Standard 2.1).
    /// Execution loop:
    /// RECEIVE -> OBSERVE -> DETECT ERROR -> BELIEVE -> UNDERSTAND -> PLAN -> META -> EXECUTE -> LEARN
    /// </summary>
    public class NPCBrain
    {
        private readonly Random _rng;
        private readonly HashSet<Coord> _demotedGoals = new HashSet<Coord>();
        private float _lastEnergy;
        private Coord? _lastTarget;
        private int _episodeFalseTrust;

        public int Seed { get; }
        public BudgetConfig Budget { get; set; }
        public bool PersistTrust { get; }

        public BeliefStore Beliefs { get; private set; }
        public HomeostasisController Homeostasis { get; private set; }
        public Navigator Navigator { get; }
        public AntiStuckMonitor AntiStuck { get; private set; }
        public PredictionEngine Prediction { get; }
        public SelfModel SelfModel { get; }
        public MetaMonitor Meta { get; }

        public float LastTickTimeMs { get; private set; }
        public List<float> TickTimesMs { get; } = new List<float>();

        public NPCBrain(
            int seed = 0,
            float maxEnergy = 100f,
            BudgetConfig budget = null,
            bool persistTrust = true)
        {
            Seed = seed;
            _rng = new Random(seed);
            Budget = budget ?? new BudgetConfig();
            PersistTrust = persistTrust;

            Beliefs = new BeliefStore(Budget);
            Homeostasis = new HomeostasisController(maxEnergy);
            Navigator = new Navigator(Budget);
            AntiStuck = new AntiStuckMonitor();
            Prediction = new PredictionEngine();
            SelfModel = new SelfModel();
            Meta = new MetaMonitor();
            _lastEnergy = maxEnergy;
        }

        public float ComputeLocalUnknownRatio(WorldObservation obs)
        {
            int r = Math.Max(1, Budget.LocalUncertaintyRadius);
            int localTotal = (2 * r + 1) * (2 * r + 1);
            if (Beliefs.Cells.Count == 0) return 1.0f;
            int localKnown = 0;
            foreach (var coord in Beliefs.Cells.Keys)
            {
                if (Math.Abs(coord.X - obs.Position.X) <= r && Math.Abs(coord.Y - obs.Position.Y) <= r)
                    localKnown++;
            }
            if (obs.VisibleCells.Count == 0 && localKnown == 0) return 1.0f;
            return Math.Max(0f, Math.Min(1f, 1.0f - (localKnown / (float)localTotal)));
        }

        public void ResetEpisode(float maxEnergy = 100f, bool? preserveSources = null)
        {
            bool keep = preserveSources ?? PersistTrust;
            var savedSources = keep ? new Dictionary<string, SourceTrust>(Beliefs.Evidence.Sources) : null;

            Beliefs = new BeliefStore(Budget);
            if (keep && savedSources != null)
            {
                foreach (var kv in savedSources)
                    Beliefs.Evidence.Sources[kv.Key] = kv.Value;
            }

            Homeostasis = new HomeostasisController(maxEnergy);
            Navigator.ResetEpisode();
            AntiStuck = new AntiStuckMonitor();
            Prediction.ResetEpisode();
            Meta.ResetEpisode();
            _demotedGoals.Clear();
            _lastEnergy = maxEnergy;
            _lastTarget = null;
            _episodeFalseTrust = 0;
        }

        public NPCCommand Step(WorldObservation obs)
        {
            var sw = Stopwatch.StartNew();

            // 1. RECEIVE & OBSERVE: Evaluate previous prediction
            TileType? observedTile = null;
            for (int i = 0; i < obs.VisibleCells.Count; i++)
            {
                var c = obs.VisibleCells[i];
                if (c.X == obs.Position.X && c.Y == obs.Position.Y)
                {
                    observedTile = c.TileType;
                    break;
                }
            }

            var predErr = Prediction.EvaluateObservation(
                obs.Step,
                obs.Position,
                obs.LastActionEvent,
                obs.LastDamage,
                observedTile);

            // 2. DETECT ERROR & REPAIR / LEARN
            float errVal = 0f;
            if (predErr != null)
            {
                errVal = predErr.PredictionError;
                SelfModel.RecordPredictionOutcome(Homeostasis.State.Confidence, predErr.Cause == "none");
                if (predErr.Cause == "belief_error")
                {
                    Beliefs.LowerConfidence(predErr.ExpectedPos, 0.5f);
                }
                else if (predErr.Cause == "source_error" && !string.IsNullOrEmpty(predErr.SourceId))
                {
                    Beliefs.Evidence.ContradictSource(predErr.SourceId);
                    _episodeFalseTrust++;
                }
            }

            // 3. BELIEVE: Update BeliefStore from visible_cells only
            var bStats = Beliefs.UpdateFromObservation(obs.Step, obs.VisibleCells);
            bool hasContradiction = bStats.Contradictions > 0;

            // 4. UNDERSTAND: Update Homeostasis
            float energyDrop = Math.Max(0f, _lastEnergy - obs.Energy);
            _lastEnergy = obs.Energy;
            float unknownRatio = ComputeLocalUnknownRatio(obs);
            float goalProgress = obs.GoalReached ? 1.0f : (obs.HasKey ? 0.5f : 0.1f);

            Homeostasis.Update(
                obs.Energy,
                obs.LastActionEvent,
                obs.LastDamage,
                Beliefs.MemoryPressure(),
                unknownRatio,
                goalProgress,
                errVal);

            if (Homeostasis.NeedsConsolidation())
                Beliefs.Consolidate(obs.ActiveGoal, 0.7f);

            bool blocked = obs.LastActionEvent == "blocked";
            AntiStuck.RecordStep(obs.Step, obs.Position, blocked, false);

            // 5. Subgoal Selection
            var (subgoalName, targetCoord) = SelectSubgoal(obs);

            float hazardDmg = Prediction.LearnedHazardCost;
            if (targetCoord.HasValue)
            {
                var tc = Beliefs.Get(targetCoord.Value);
                if (tc != null && tc.ObservedDamage > 0f)
                    hazardDmg = Math.Max(hazardDmg, tc.ObservedDamage);
            }
            float hazardMult = Homeostasis.HazardMultiplier(
                Homeostasis.State.Energy <= hazardDmg ? hazardDmg : 0f);

            // 6. PLAN: Budgeted A* or INTERACT
            PlanResult planRes = null;
            if (targetCoord.HasValue)
            {
                if (targetCoord.Value == obs.Position)
                {
                    return BuildCommand(
                        ActionType.Interact,
                        targetCoord,
                        $"interact_{subgoalName}",
                        false,
                        "INTERACT",
                        0,
                        subgoalName,
                        false,
                        sw,
                        obs);
                }

                planRes = Navigator.Plan(
                    obs.Position,
                    targetCoord.Value,
                    Beliefs,
                    obs.Step,
                    obs.HasKey,
                    Prediction.LearnedHazardCost,
                    Prediction.LearnedCrackCost,
                    hazardMult,
                    AntiStuck);
            }

            bool astarFailed = targetCoord.HasValue && (planRes == null || planRes.Path == null || planRes.Path.Count < 2);

            // 7. META-AWARENESS (mu_t)
            int estSteps = targetCoord.HasValue ? obs.Position.ManhattanDistance(targetCoord.Value) : 10;
            var metaInt = Meta.Evaluate(
                AntiStuck.IsStuck(),
                hasContradiction,
                astarFailed,
                obs.Energy,
                Homeostasis.State.MaxEnergy,
                Math.Max(1.0f, energyDrop),
                estSteps,
                Homeostasis.State.Confidence);

            if (metaInt.ShouldDemoteGoal && targetCoord.HasValue)
            {
                _demotedGoals.Add(targetCoord.Value);
                Navigator.CachedPath = null;
            }

            bool isEscaping = false;
            if (metaInt.ShouldActivateEscape)
            {
                int ttl = Homeostasis.RecommendedBlacklistTtl(5);
                AntiStuck.TriggerEscape(obs.Position, _lastTarget, obs.Step, ttl);
                isEscaping = true;

                var escBfs = Navigator.FindFrontierBfs(obs.Position, Beliefs, obs.HasKey, AntiStuck, obs.Step);
                if (escBfs.Path != null && escBfs.Path.Count >= 2)
                {
                    var nextPos = escBfs.Path[1];
                    var act = ActionHelper.DeltaToAction(nextPos.X - obs.Position.X, nextPos.Y - obs.Position.Y);
                    return BuildCommand(
                        act,
                        nextPos,
                        "escape_stuck_bfs_frontier",
                        true,
                        "ESCAPE",
                        escBfs.NodesExpanded + (planRes?.NodesExpanded ?? 0),
                        "frontier",
                        false,
                        sw,
                        obs);
                }

                var safeEsc = SafeNeighbors(obs.Position, obs.HasKey, obs.Step);
                if (safeEsc.Count > 0)
                {
                    var nextPos = safeEsc[_rng.Next(safeEsc.Count)];
                    var act = ActionHelper.DeltaToAction(nextPos.X - obs.Position.X, nextPos.Y - obs.Position.Y);
                    return BuildCommand(
                        act,
                        nextPos,
                        "escape_stuck_random_safe",
                        true,
                        "ESCAPE",
                        planRes?.NodesExpanded ?? 0,
                        "escape",
                        false,
                        sw,
                        obs);
                }
            }

            // 8. Normal A* Execution
            if (planRes?.Path != null && planRes.Path.Count >= 2)
            {
                var nextPos = planRes.Path[1];
                var act = ActionHelper.DeltaToAction(nextPos.X - obs.Position.X, nextPos.Y - obs.Position.Y);
                Beliefs.AcknowledgeBoundaryChange();
                return BuildCommand(
                    act,
                    nextPos,
                    $"navigate_to_{subgoalName}",
                    isEscaping,
                    planRes.Algorithm,
                    planRes.NodesExpanded,
                    subgoalName,
                    planRes.InfoLoss,
                    sw,
                    obs);
            }

            // 9. Fallback: BFS Frontier
            var bfsRes = Navigator.FindFrontierBfs(obs.Position, Beliefs, obs.HasKey, AntiStuck, obs.Step);
            if (bfsRes.Path != null && bfsRes.Path.Count >= 2)
            {
                var nextPos = bfsRes.Path[1];
                var act = ActionHelper.DeltaToAction(nextPos.X - obs.Position.X, nextPos.Y - obs.Position.Y);
                Beliefs.AcknowledgeBoundaryChange();
                return BuildCommand(
                    act,
                    nextPos,
                    "explore_unknown_frontier",
                    isEscaping,
                    "BFS",
                    bfsRes.NodesExpanded + (planRes?.NodesExpanded ?? 0),
                    "frontier",
                    false,
                    sw,
                    obs);
            }

            // 10. Safe Neighbor or WAIT
            var safeNeighbors = SafeNeighbors(obs.Position, obs.HasKey, obs.Step);
            if (safeNeighbors.Count > 0)
            {
                var nextPos = safeNeighbors[_rng.Next(safeNeighbors.Count)];
                var act = ActionHelper.DeltaToAction(nextPos.X - obs.Position.X, nextPos.Y - obs.Position.Y);
                return BuildCommand(
                    act,
                    nextPos,
                    "fallback_safe_step",
                    isEscaping,
                    "BFS",
                    planRes?.NodesExpanded ?? 0,
                    "unknown",
                    false,
                    sw,
                    obs);
            }

            return BuildCommand(
                ActionType.Wait,
                obs.Position,
                "wait_no_valid_move",
                isEscaping,
                "WAIT",
                planRes?.NodesExpanded ?? 0,
                "wait",
                false,
                sw,
                obs);
        }

        private (string Subgoal, Coord? Target) SelectSubgoal(WorldObservation obs)
        {
            var keys = new List<Coord>();
            var caches = new List<Coord>();
            var goals = new List<Coord>();
            var relays = new List<Coord>();

            foreach (var kv in Beliefs.Cells)
            {
                var coord = kv.Key;
                var cell = kv.Value;
                if (_demotedGoals.Contains(coord)) continue;

                if (cell.TileType == TileType.Key && !obs.HasKey)
                    keys.Add(coord);
                else if (cell.TileType == TileType.Cache)
                    caches.Add(coord);
                else if (cell.TileType == TileType.Goal)
                    goals.Add(coord);
                else if (cell.TileType == TileType.Relay && cell.RelayActive == false)
                    relays.Add(coord);
            }

            if (obs.ActiveGoal.HasValue && !_demotedGoals.Contains(obs.ActiveGoal.Value) && !goals.Contains(obs.ActiveGoal.Value))
                goals.Add(obs.ActiveGoal.Value);

            Coord? Nearest(List<Coord> coords)
            {
                if (coords.Count == 0) return null;
                Coord best = coords[0];
                int bestDist = best.ManhattanDistance(obs.Position);
                for (int i = 1; i < coords.Count; i++)
                {
                    int d = coords[i].ManhattanDistance(obs.Position);
                    if (d < bestDist) { bestDist = d; best = coords[i]; }
                }
                return best;
            }

            if (Homeostasis.State.EnergyRatio < 0.45f && caches.Count > 0)
                return ("cache", Nearest(caches));

            if (!obs.HasKey && keys.Count > 0)
                return ("key", Nearest(keys));

            if (Homeostasis.ShouldPreferExplore() && goals.Count == 0)
                return ("frontier", null);

            if (caches.Count > 0 && Homeostasis.State.EnergyRatio < 0.7f)
                return ("cache", Nearest(caches));

            if (goals.Count > 0)
                return ("goal", Nearest(goals));

            if (relays.Count > 0)
                return ("relay", Nearest(relays));

            var trusted = Beliefs.GetTrustedClaims(0.45f);
            foreach (var pc in trusted)
            {
                string k = (pc.ClaimedKind ?? string.Empty).ToLowerInvariant();
                if ((k == "goal" || k == "key" || k == "cache") && !_demotedGoals.Contains(pc.Coord))
                    return ($"trusted_claim_{k}", pc.Coord);
            }

            return ("frontier", null);
        }

        private List<Coord> SafeNeighbors(Coord pos, bool hasKey, int step)
        {
            var result = new List<Coord>(4);
            Coord[] dirs = { new Coord(0, -1), new Coord(0, 1), new Coord(1, 0), new Coord(-1, 0) };
            for (int i = 0; i < dirs.Length; i++)
            {
                var nxt = new Coord(pos.X + dirs[i].X, pos.Y + dirs[i].Y);
                if (Beliefs.IsPassable(nxt, hasKey) && !AntiStuck.IsBlacklisted(nxt, step))
                    result.Add(nxt);
            }
            return result;
        }

        private NPCCommand BuildCommand(
            ActionType action,
            Coord? target,
            string intentReason,
            bool isEscaping,
            string algorithm,
            int nodesExpanded,
            string subgoal,
            bool infoLoss,
            Stopwatch sw,
            WorldObservation obs)
        {
            var delta = ActionHelper.GetDelta(action);
            var expectedPos = new Coord(obs.Position.X + delta.X, obs.Position.Y + delta.Y);
            var expectedCell = Beliefs.Get(expectedPos);
            float expectedDmg = expectedCell?.ObservedDamage ?? 0f;
            string usedSource = expectedCell?.SignSource;

            Prediction.RecordPrediction(
                obs.Step,
                action,
                obs.Position,
                expectedPos,
                Beliefs.IsPassable(expectedPos, obs.HasKey),
                expectedDmg,
                usedSource,
                Homeostasis.State.Confidence);

            _lastTarget = expectedPos;

            sw.Stop();
            float dtMs = (float)sw.Elapsed.TotalMilliseconds;
            LastTickTimeMs = dtMs;
            if (!Budget.Unbounded && Budget.MaxTickHistory > 0 && TickTimesMs.Count >= Budget.MaxTickHistory)
                TickTimesMs.RemoveAt(0);
            TickTimesMs.Add(dtMs);

            return new NPCCommand
            {
                Action = action,
                Target = target,
                IntentReason = intentReason,
                Confidence = (float)Math.Round(Homeostasis.State.Confidence, 4),
                Stress = (float)Math.Round(Homeostasis.State.Stress, 4),
                IsEscapingStuck = isEscaping,
                AlgorithmUsed = algorithm,
                NodesExpanded = nodesExpanded,
                TickTimeMs = (float)Math.Round(dtMs, 4),
                Subgoal = subgoal,
                InfoLoss = infoLoss
            };
        }

        public void FinalizeEpisode(string scenario, bool success, int steps)
        {
            SelfModel.RecordEpisode(
                scenario,
                success,
                steps,
                AntiStuck.StuckEvents,
                AntiStuck.EscapeSuccesses,
                Beliefs.Evidence.DeceptionsDetected,
                Beliefs.Evidence.DeceptionsEncountered,
                _episodeFalseTrust);
        }

        public float MemoryFootprintKb()
        {
            long totalBytes =
                Beliefs.Cells.Count * 160L +
                Beliefs.Evidence.Sources.Count * 96L +
                TickTimesMs.Count * 4L;
            return (float)Math.Round(totalBytes / 1024.0, 3);
        }
    }
}
