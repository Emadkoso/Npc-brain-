// Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. Licensed under the Apache License, Version 2.0.

using System.Collections.Generic;
using UnityEngine;

namespace Sentience.CognitiveAI.Samples
{
    public class QuickstartSample : MonoBehaviour
    {
        private void Start()
        {
            var brain = new NPCBrain(seed: 42, maxEnergy: 100f);
            var obs = new WorldObservation
            {
                Step = 0,
                Position = new Coord(1, 1),
                Energy = 100f,
                MaxEnergy = 100f,
                VisibleCells = new List<CellPerception>
                {
                    new CellPerception { X = 1, Y = 1, TileType = TileType.Empty },
                    new CellPerception { X = 2, Y = 1, TileType = TileType.Goal }
                }
            };
            var cmd = brain.Step(obs);
            Debug.Log($"Action={cmd.Action}, Target={cmd.Target}, Reason={cmd.IntentReason}, Conf={cmd.Confidence}");
        }
    }
}
