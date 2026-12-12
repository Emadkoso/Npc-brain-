using Sentience.CognitiveAI.Native;

namespace Sentience.CognitiveAI.Integration
{
    public enum SentiencePendingDecisionState
    {
        Issued,
        Accepted,
        CancelRequested,
        Rejected,
        Completed,
        Interrupted,
        Failed
    }

    public sealed class SentiencePendingDecision
    {
        public SentienceDecisionId DecisionId;
        public SentiencePendingDecisionState State;
        public ulong ObservationSequence;
    }

    public sealed class SentienceObservationFrame
    {
        public ulong Sequence;
        public SentienceObservationInput World;
        public SentienceCellInput[] Cells;
        public bool HasCause;
        public SentienceDecisionId CausedBy;
    }

    public sealed class SentienceActionRequest
    {
        public SentienceDecisionId DecisionId;
        public byte Action;
        public int TargetX;
        public int TargetY;
        public bool HasTarget;
        public float Confidence;
        public float Uncertainty;
    }

    public interface ISentienceObservationSource
    {
        bool TryCapture(out SentienceObservationFrame frame);
    }

    public interface ISentienceActionExecutor
    {
        SentienceAdapterFeedbackStatus Submit(SentienceActionRequest request);

        bool TryCancel(SentienceDecisionId decisionId);
    }
}
