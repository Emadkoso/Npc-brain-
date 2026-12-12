// Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. Licensed under the Apache License, Version 2.0.

using System;

namespace Sentience.CognitiveAI
{
    public class HomeostasisState
    {
        public float Energy = 100f;
        public float MaxEnergy = 100f;
        public float Stress;
        public float Confidence = 0.7f;
        public float Uncertainty = 0.5f;
        public float MemoryPressure;
        public float GoalProgress;

        public float EnergyRatio => MaxEnergy <= 0f ? 0f : Math.Max(0f, Math.Min(1f, Energy / MaxEnergy));
    }

    public class HomeostasisController
    {
        public HomeostasisState State { get; }

        public HomeostasisController(float maxEnergy = 100f)
        {
            State = new HomeostasisState { Energy = maxEnergy, MaxEnergy = maxEnergy };
        }

        public HomeostasisState Update(
            float energy,
            string lastEvent,
            float lastDamage,
            float beliefRatio,
            float unknownRatio,
            float goalProgress,
            float predictionError = 0f)
        {
            State.Energy = Math.Max(0f, energy);
            State.MemoryPressure = Clamp01(beliefRatio);
            State.Uncertainty = Clamp01(0.85f * unknownRatio + 0.30f * predictionError);
            State.GoalProgress = Clamp01(goalProgress);

            float stressDelta = -0.06f;
            if (lastDamage > 0f)
                stressDelta += Math.Min(0.35f, 0.12f + lastDamage / Math.Max(1f, State.MaxEnergy));
            if (lastEvent == "blocked")
                stressDelta += 0.15f;
            if (State.EnergyRatio < 0.3f)
                stressDelta += 0.12f;
            if (predictionError > 0.3f)
                stressDelta += 0.10f * predictionError;
            State.Stress = Clamp01(State.Stress + stressDelta);

            float confDelta = 0.03f;
            if (lastEvent == "blocked" || lastEvent == "hazard" || lastEvent == "crack" || lastEvent == "trap")
                confDelta = -0.12f;
            else if (predictionError > 0.3f)
                confDelta = -0.08f;
            else if (lastEvent == "picked_key" || lastEvent == "unlocked_door" || lastEvent == "collected_cache" || lastEvent == "goal_reached")
                confDelta = 0.12f;

            State.Confidence = Math.Max(0.05f, Math.Min(0.98f, State.Confidence + confDelta));
            return State;
        }

        public float HazardMultiplier(float documentedHazardDamage = 0f)
        {
            if (documentedHazardDamage >= State.Energy && documentedHazardDamage > 0f)
                return 25.0f;
            float mult = 1.0f;
            if (State.EnergyRatio < 0.3f) mult *= 2.0f;
            if (State.Stress > 0.8f) mult *= 1.5f;
            return mult;
        }

        public bool ShouldPreferExplore() => State.Uncertainty > 0.7f;
        public bool NeedsConsolidation() => State.MemoryPressure > 0.8f;
        public int RecommendedBlacklistTtl(int baseTtl = 5) => State.Stress > 0.8f ? baseTtl * 2 : baseTtl;
        public int RecommendedRelayConsecutiveMax(int baseMax = 3) => State.Stress > 0.8f ? Math.Max(1, baseMax - 1) : baseMax;

        private static float Clamp01(float v) => Math.Max(0f, Math.Min(1f, v));
    }
}
