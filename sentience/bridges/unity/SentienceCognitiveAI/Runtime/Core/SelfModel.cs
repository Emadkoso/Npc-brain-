// Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. Licensed under the Apache License, Version 2.0.

using System;
using System.Collections.Generic;

namespace Sentience.CognitiveAI
{
    public class ScenarioStats
    {
        public int Episodes;
        public int Successes;
        public int TotalStepsOnSuccess;
    }

    public class SelfModel
    {
        public Dictionary<string, ScenarioStats> Scenarios { get; } = new Dictionary<string, ScenarioStats>();
        public int StuckEventsCount { get; private set; }
        public int EscapeSuccessesCount { get; private set; }
        public int DeceptionDetectedCount { get; private set; }
        public int DeceptionEncounteredCount { get; private set; }
        public int FalseTrustCount { get; private set; }
        public List<(float PredictedProb, bool ActualSuccess)> PredictionOutcomes { get; } = new List<(float, bool)>();

        public void RecordPredictionOutcome(float predictedProb, bool actualSuccess)
        {
            float p = Math.Max(0f, Math.Min(1f, predictedProb));
            PredictionOutcomes.Add((p, actualSuccess));
        }

        public void RecordEpisode(
            string scenario,
            bool success,
            int steps,
            int stuckEvents,
            int escapeSuccesses,
            int deceptionsDetected,
            int deceptionsEncountered,
            int falseTrust)
        {
            if (!Scenarios.TryGetValue(scenario, out var st))
            {
                st = new ScenarioStats();
                Scenarios[scenario] = st;
            }
            st.Episodes++;
            if (success)
            {
                st.Successes++;
                st.TotalStepsOnSuccess += steps;
            }

            StuckEventsCount += stuckEvents;
            EscapeSuccessesCount += escapeSuccesses;
            DeceptionDetectedCount += deceptionsDetected;
            DeceptionEncounteredCount += deceptionsEncountered;
            FalseTrustCount += falseTrust;
        }

        public float BrierScore()
        {
            if (PredictionOutcomes.Count == 0) return 0f;
            float total = 0f;
            foreach (var (p, y) in PredictionOutcomes)
            {
                float diff = p - (y ? 1f : 0f);
                total += diff * diff;
            }
            return total / PredictionOutcomes.Count;
        }

        public float PredictionAccuracy()
        {
            if (PredictionOutcomes.Count == 0) return 1f;
            int correct = 0;
            foreach (var (p, y) in PredictionOutcomes)
            {
                if ((p >= 0.5f) == y) correct++;
            }
            return (float)correct / PredictionOutcomes.Count;
        }
    }

    public class MetaIntervention
    {
        public bool ShouldActivateEscape;
        public bool ShouldDemoteGoal;
        public bool ShouldReorderSubgoals;
        public bool ShouldRaiseHazardCost;
        public bool EnergyCritical;
        public bool LowConfidenceAlert;
    }

    public class MetaMonitor
    {
        public int ConsecutiveAStarFailures { get; private set; }
        public int TotalInterventions { get; private set; }

        public void ResetEpisode() => ConsecutiveAStarFailures = 0;

        public MetaIntervention Evaluate(
            bool isStuck,
            bool hasContradiction,
            bool astarFailed,
            float energy,
            float maxEnergy,
            float energyDropRate,
            int estimatedStepsToGoal,
            float confidence)
        {
            ConsecutiveAStarFailures = astarFailed ? ConsecutiveAStarFailures + 1 : 0;

            bool energyCritical =
                (energyDropRate > 0f && estimatedStepsToGoal > 0 && (energy / energyDropRate) < estimatedStepsToGoal) ||
                (maxEnergy > 0f && (energy / maxEnergy) < 0.25f);

            bool lowConf = confidence < 0.35f;
            bool interveneEscape = isStuck || ConsecutiveAStarFailures >= 2;
            bool demoteGoal = ConsecutiveAStarFailures >= 2;
            bool reorder = demoteGoal || energyCritical || lowConf;
            bool raiseHazard = hasContradiction || energyCritical;

            if (interveneEscape || demoteGoal || reorder || raiseHazard)
                TotalInterventions++;

            return new MetaIntervention
            {
                ShouldActivateEscape = interveneEscape,
                ShouldDemoteGoal = demoteGoal,
                ShouldReorderSubgoals = reorder,
                ShouldRaiseHazardCost = raiseHazard,
                EnergyCritical = energyCritical,
                LowConfidenceAlert = lowConf
            };
        }
    }
}
