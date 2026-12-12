// Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. Licensed under the Apache License, Version 2.0.

using System.Collections.Generic;
using NUnit.Framework;
using Sentience.CognitiveAI;

namespace Sentience.Demo.Tests
{
    public class SentienceDemoTests
    {
        [Test]
        public void MultipleNpcsMaintainIsolatedCognitiveStates()
        {
            var brainA = new NPCBrain(seed: 1);
            var brainB = new NPCBrain(seed: 2);

            brainA.Step(new WorldObservation
            {
                Step = 0,
                Position = new Coord(1, 1),
                Energy = 100f,
                MaxEnergy = 100f,
                VisibleCells = new List<CellPerception>
                {
                    new CellPerception { X = 2, Y = 1, TileType = TileType.Wall }
                }
            });

            Assert.IsTrue(brainA.Beliefs.Cells.ContainsKey(new Coord(2, 1)));
            Assert.IsFalse(brainB.Beliefs.Cells.ContainsKey(new Coord(2, 1)));
        }

        [Test]
        public void CrossCellConfidenceIsIsolatedOnContradiction()
        {
            var bs = new BeliefStore();
            bs.UpdateFromObservation(0, new List<CellPerception>
            {
                new CellPerception { X = 1, Y = 1, TileType = TileType.Empty },
                new CellPerception { X = 2, Y = 2, TileType = TileType.Empty }
            });
            bs.UpdateFromObservation(1, new List<CellPerception>
            {
                new CellPerception { X = 1, Y = 1, TileType = TileType.Wall },
                new CellPerception { X = 2, Y = 2, TileType = TileType.Empty }
            });

            Assert.AreEqual(0.7f, bs.Get(new Coord(1, 1)).Confidence, 0.001f);
            Assert.AreEqual(1.0f, bs.Get(new Coord(2, 2)).Confidence, 0.001f);
        }
    }
}
