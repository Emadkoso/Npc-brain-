// Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. Licensed under the Apache License, Version 2.0.

using UnityEngine;

namespace Sentience.CognitiveAI
{
    [CreateAssetMenu(fileName = "SentienceConfig", menuName = "SENTIENCE/NPC Cognitive Config")]
    public class SentienceConfig : ScriptableObject
    {
        [Header("Energy & Homeostasis")]
        public float maxEnergy = 100f;
        public float startEnergy = 100f;

        [Header("Budgeted Cognition")]
        public int maxNodesExpandedPerTick = 200;
        public int maxBeliefUpdatesPerTick = 50;
        public int maxBeliefSize = 10000;
        public int rePlanInterval = 5;
        public bool unbounded = false;

        [Header("Perception & Trust")]
        [Range(1, 10)]
        public int visionRadius = 3;
        [Range(0f, 1f)]
        public float minTrustedClaimScore = 0.45f;
        public bool persistSourceTrustAcrossEpisodes = true;

        public BudgetConfig ToBudgetConfig()
        {
            return new BudgetConfig
            {
                MaxNodesExpandedPerTick = maxNodesExpandedPerTick,
                MaxBeliefUpdatesPerTick = maxBeliefUpdatesPerTick,
                MaxBeliefSize = maxBeliefSize,
                RePlanInterval = rePlanInterval,
                Unbounded = unbounded
            };
        }
    }
}
