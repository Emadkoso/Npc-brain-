// Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. Licensed under the Apache License, Version 2.0.

using System;
using System.Collections.Generic;

namespace Sentience.CognitiveAI
{
    public class PredictionEngine
    {
        private PredictionRecord _pending;
        private readonly HashSet<string> _adjustedCausesThisEpisode = new HashSet<string>();

        public float LearnedHazardCost { get; private set; } = 5.0f;
        public float LearnedCrackCost { get; private set; } = 3.0f;
        public List<PredictionErrorResult> ErrorsHistory { get; } = new List<PredictionErrorResult>();

        public void ResetEpisode()
        {
            _pending = null;
            _adjustedCausesThisEpisode.Clear();
        }

        public void RecordPrediction(
            int step,
            ActionType action,
            Coord currentPos,
            Coord expectedPos,
            bool expectedPassable,
            float expectedDamage = 0f,
            string usedSource = null,
            float expectedConfidence = 0.8f)
        {
            _pending = new PredictionRecord
            {
                Step = step,
                Action = action,
                CurrentPos = currentPos,
                ExpectedPos = expectedPos,
                ExpectedPassable = expectedPassable,
                ExpectedDamage = expectedDamage,
                UsedSource = usedSource,
                ExpectedConfidence = expectedConfidence
            };
        }

        public PredictionErrorResult EvaluateObservation(
            int step,
            Coord actualPos,
            string lastActionEvent,
            float actualDamage,
            TileType? observedTile = null)
        {
            if (_pending == null) return null;

            var pred = _pending;
            _pending = null;

            bool posMismatch = actualPos != pred.ExpectedPos;
            float dmgDiff = Math.Max(0f, actualDamage - pred.ExpectedDamage);

            string cause = "none";
            float errorVal = 0f;

            if (posMismatch && (lastActionEvent == "blocked" ||
                                observedTile == TileType.Wall ||
                                observedTile == TileType.Gate ||
                                observedTile == TileType.Door))
            {
                cause = !string.IsNullOrEmpty(pred.UsedSource) ? "source_error" : "belief_error";
                errorVal = 1.0f;
            }
            else if (dmgDiff > 0.5f)
            {
                cause = "cost_error";
                errorVal = Math.Min(1.0f, dmgDiff / 10.0f);
            }
            else if (posMismatch && pred.Action != ActionType.Wait && pred.Action != ActionType.Interact)
            {
                cause = "belief_error";
                errorVal = 0.8f;
            }

            string repairedParam = null;
            if (cause != "none" && !_adjustedCausesThisEpisode.Contains(cause))
            {
                if (cause == "belief_error")
                {
                    repairedParam = "cell_confidence";
                }
                else if (cause == "cost_error")
                {
                    if (lastActionEvent == "crack")
                    {
                        LearnedCrackCost = Math.Max(LearnedCrackCost, actualDamage + 1.0f);
                        repairedParam = "learned_crack_cost";
                    }
                    else
                    {
                        LearnedHazardCost = Math.Max(LearnedHazardCost, actualDamage + 1.0f);
                        repairedParam = "learned_hazard_cost";
                    }
                }
                else if (cause == "source_error")
                {
                    repairedParam = "source_trust";
                }
                _adjustedCausesThisEpisode.Add(cause);
            }

            var result = new PredictionErrorResult
            {
                Step = step,
                PredictionError = errorVal,
                Cause = cause,
                ExpectedPos = pred.ExpectedPos,
                ActualPos = actualPos,
                ExpectedDamage = pred.ExpectedDamage,
                ActualDamage = actualDamage,
                SourceId = pred.UsedSource,
                RepairedParam = repairedParam
            };
            ErrorsHistory.Add(result);
            return result;
        }
    }
}
