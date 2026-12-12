using System;
using System.Collections.Generic;
using System.Threading;
using Sentience.CognitiveAI.Native;

namespace Sentience.CognitiveAI.Integration
{
    public sealed class SentiencePendingDecisionRegistry
    {
        private readonly Dictionary<SentienceDecisionId, SentiencePendingDecision> _pending =
            new Dictionary<SentienceDecisionId, SentiencePendingDecision>();
        private readonly object _gate = new object();

        public int Count
        {
            get
            {
                lock (_gate) { return _pending.Count; }
            }
        }

        public bool RegisterIssued(
            SentienceDecisionId decisionId,
            ulong observationSequence)
        {
            if (decisionId.high == 0 || decisionId.low == 0) return false;
            lock (_gate)
            {
                if (_pending.ContainsKey(decisionId)) return false;
                _pending.Add(decisionId, new SentiencePendingDecision
                {
                    DecisionId = decisionId,
                    State = SentiencePendingDecisionState.Issued,
                    ObservationSequence = observationSequence
                });
                return true;
            }
        }

        public bool TrySetAccepted(SentienceDecisionId decisionId)
        {
            lock (_gate)
            {
                SentiencePendingDecision entry;
                if (!_pending.TryGetValue(decisionId, out entry)) return false;
                if (entry.State != SentiencePendingDecisionState.Issued) return false;
                entry.State = SentiencePendingDecisionState.Accepted;
                return true;
            }
        }

        public bool TrySetCancelRequested(SentienceDecisionId decisionId)
        {
            lock (_gate)
            {
                SentiencePendingDecision entry;
                if (!_pending.TryGetValue(decisionId, out entry)) return false;
                if (entry.State == SentiencePendingDecisionState.Rejected ||
                    entry.State == SentiencePendingDecisionState.Completed ||
                    entry.State == SentiencePendingDecisionState.Interrupted ||
                    entry.State == SentiencePendingDecisionState.Failed ||
                    entry.State == SentiencePendingDecisionState.CancelRequested)
                    return false;
                entry.State = SentiencePendingDecisionState.CancelRequested;
                return true;
            }
        }

        public bool TryResolveTerminal(
            SentienceDecisionId decisionId,
            SentienceAdapterFeedbackStatus status)
        {
            lock (_gate)
            {
                SentiencePendingDecision entry;
                if (!_pending.TryGetValue(decisionId, out entry)) return false;

                switch (status)
                {
                    case SentienceAdapterFeedbackStatus.Rejected:
                        entry.State = SentiencePendingDecisionState.Rejected;
                        break;
                    case SentienceAdapterFeedbackStatus.Completed:
                        entry.State = SentiencePendingDecisionState.Completed;
                        break;
                    case SentienceAdapterFeedbackStatus.Interrupted:
                        entry.State = SentiencePendingDecisionState.Interrupted;
                        break;
                    case SentienceAdapterFeedbackStatus.Failed:
                        entry.State = SentiencePendingDecisionState.Failed;
                        break;
                    default:
                        return false;
                }
                _pending.Remove(decisionId);
                return true;
            }
        }

        public bool TryResolveAccepted(SentienceDecisionId decisionId)
        {
            lock (_gate)
            {
                SentiencePendingDecision entry;
                if (!_pending.TryGetValue(decisionId, out entry)) return false;
                if (entry.State != SentiencePendingDecisionState.Issued &&
                    entry.State != SentiencePendingDecisionState.Accepted)
                    return false;
                entry.State = SentiencePendingDecisionState.Accepted;
                return true;
            }
        }

        public bool Contains(SentienceDecisionId decisionId)
        {
            lock (_gate) { return _pending.ContainsKey(decisionId); }
        }

        public SentiencePendingDecision[] Snapshot()
        {
            lock (_gate)
            {
                var copy = new SentiencePendingDecision[_pending.Count];
                int index = 0;
                foreach (SentiencePendingDecision entry in _pending.Values)
                {
                    copy[index++] = new SentiencePendingDecision
                    {
                        DecisionId = entry.DecisionId,
                        State = entry.State,
                        ObservationSequence = entry.ObservationSequence
                    };
                }
                return copy;
            }
        }

        public SentiencePendingDecision[] ResolveAllForShutdown()
        {
            lock (_gate)
            {
                var unresolved = new SentiencePendingDecision[_pending.Count];
                int index = 0;
                foreach (SentiencePendingDecision entry in _pending.Values)
                {
                    unresolved[index++] = new SentiencePendingDecision
                    {
                        DecisionId = entry.DecisionId,
                        State = entry.State,
                        ObservationSequence = entry.ObservationSequence
                    };
                }
                _pending.Clear();
                return unresolved;
            }
        }
    }
}
