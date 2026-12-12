using System;
using System.Collections.Concurrent;
using Sentience.CognitiveAI.Integration;
using Sentience.CognitiveAI.Native;
using UnityEngine;

namespace Sentience.CognitiveAI
{
    public sealed class SentienceExistingNpcBridge : MonoBehaviour
    {
        [SerializeField] private MonoBehaviour observationSourceComponent;
        [SerializeField] private MonoBehaviour actionExecutorComponent;
        [SerializeField] private SentienceConfig config;
        [SerializeField] private int seed;
        [SerializeField] private float tickIntervalSeconds = 0.15f;

        private readonly ConcurrentQueue<SentienceAdapterFeedback> _feedbackQueue =
            new ConcurrentQueue<SentienceAdapterFeedback>();
        private SentienceUniversalAdapter _adapter;
        private ISentienceObservationSource _observationSource;
        private ISentienceActionExecutor _actionExecutor;
        private readonly SentiencePendingDecisionRegistry _pendingDecisions =
            new SentiencePendingDecisionRegistry();
        private float _elapsed;
        private bool _shuttingDown;

        public bool CognitiveLayerAvailable => _adapter != null;
        public int PendingDecisionCount => _pendingDecisions.Count;
        public SentiencePendingDecision[] PendingDecisions => _pendingDecisions.Snapshot();

        private void Awake()
        {
            _observationSource = observationSourceComponent as ISentienceObservationSource;
            _actionExecutor = actionExecutorComponent as ISentienceActionExecutor;
            if (_observationSource == null || _actionExecutor == null)
            {
                Debug.LogError(
                    "SENTIENCE bridge needs an observation source and an action executor. " +
                    "The existing NPC components are left untouched.",
                    this);
                return;
            }

            float maxEnergy = config != null ? config.maxEnergy : 100.0f;
            SentienceBudgetConfig budget = config != null
                ? config.ToBudgetConfig()
                : SentienceNative.sentience_default_config();
            SentienceAdapterConfig nativeConfig =
                SentienceAdapterConfig.Create((ulong)(uint)seed, maxEnergy, budget);
            SentienceAdapterStatus status;
            string error;
            if (!SentienceUniversalAdapter.TryCreate(
                    nativeConfig, out _adapter, out status, out error))
            {
                Debug.LogWarning(
                    "SENTIENCE cognitive layer unavailable (" + status + "): " + error +
                    ". The existing NPC remains under its original game systems.",
                    this);
            }
        }

        private void Update()
        {
            DrainFeedback();
            if (_adapter == null || _observationSource == null || _actionExecutor == null)
                return;

            _elapsed += Time.deltaTime;
            if (_elapsed < Mathf.Max(0.01f, tickIntervalSeconds)) return;
            _elapsed = 0.0f;

            SentienceObservationFrame frame;
            if (!_observationSource.TryCapture(out frame) || frame == null)
                return;

            SentienceAdapterStatus status = _adapter.Observe(
                frame.Sequence, frame.World, frame.Cells, frame.HasCause, frame.CausedBy);
            if (status != SentienceAdapterStatus.Ok)
            {
                Debug.LogError("SENTIENCE observation rejected: " + status, this);
                return;
            }

            SentienceAdapterDecision decision;
            status = _adapter.Decide(out decision);
            if (status != SentienceAdapterStatus.Ok)
            {
                Debug.LogError("SENTIENCE decision failed: " + status, this);
                return;
            }

            if (!_pendingDecisions.RegisterIssued(
                    decision.decision_id, decision.observation_sequence))
            {
                Debug.LogError(
                    "SENTIENCE returned a duplicate or invalid decision ID.", this);
                return;
            }

            if (decision.has_superseded_decision != 0)
                RequestCancellation(decision.supersedes_decision_id);

            var request = new SentienceActionRequest
            {
                DecisionId = decision.decision_id,
                Action = decision.command.action,
                TargetX = decision.command.target_x,
                TargetY = decision.command.target_y,
                HasTarget = decision.command.has_target != 0,
                Confidence = decision.command.confidence,
                Uncertainty = decision.command.uncertainty
            };

            try
            {
                SentienceAdapterFeedbackStatus initialResult =
                    _actionExecutor.Submit(request);
                if (initialResult < SentienceAdapterFeedbackStatus.Accepted ||
                    initialResult > SentienceAdapterFeedbackStatus.Failed)
                {
                    Debug.LogError("Game executor returned an invalid feedback status.", this);
                    EnqueueFeedback(request.DecisionId, SentienceAdapterFeedbackStatus.Failed);
                    return;
                }
                EnqueueFeedback(request.DecisionId, initialResult);
            }
            catch (Exception ex)
            {
                Debug.LogException(ex, this);
                EnqueueFeedback(request.DecisionId, SentienceAdapterFeedbackStatus.Failed);
            }
        }

        private void RequestCancellation(SentienceDecisionId decisionId)
        {
            SentienceAdapterStatus status = _adapter.RequestCancel(decisionId);
            if (status != SentienceAdapterStatus.Ok)
            {
                Debug.LogWarning("SENTIENCE cancel request rejected: " + status, this);
                return;
            }
            if (!_pendingDecisions.TrySetCancelRequested(decisionId))
            {
                Debug.LogWarning(
                    "SENTIENCE cancellation could not update the pending registry.", this);
            }

            try
            {
                if (!_actionExecutor.TryCancel(decisionId))
                    Debug.LogWarning("Game executor did not confirm cancellation request.", this);
            }
            catch (Exception ex)
            {
                Debug.LogException(ex, this);
                EnqueueFeedback(decisionId, SentienceAdapterFeedbackStatus.Failed);
            }
        }

        private void EnqueueFeedback(
            SentienceDecisionId decisionId,
            SentienceAdapterFeedbackStatus status)
        {
            if (_shuttingDown) return;
            _feedbackQueue.Enqueue(new SentienceAdapterFeedback
            {
                struct_size = (uint)System.Runtime.InteropServices.Marshal.SizeOf(
                    typeof(SentienceAdapterFeedback)),
                abi_major = 1,
                decision_id = decisionId,
                status = (uint)status
            });
        }

        private void DrainFeedback()
        {
            if (_adapter == null) return;
            SentienceAdapterFeedback feedback;
            while (_feedbackQueue.TryDequeue(out feedback))
            {
                SentienceAdapterStatus status = _adapter.ReportFeedback(
                    feedback.decision_id,
                    (SentienceAdapterFeedbackStatus)feedback.status);
                if (status != SentienceAdapterStatus.Ok)
                {
                    Debug.LogWarning("SENTIENCE feedback rejected: " + status, this);
                    continue;
                }

                SentienceAdapterFeedbackStatus result =
                    (SentienceAdapterFeedbackStatus)feedback.status;
                if (result == SentienceAdapterFeedbackStatus.Accepted)
                    _pendingDecisions.TryResolveAccepted(feedback.decision_id);
                else
                    _pendingDecisions.TryResolveTerminal(feedback.decision_id, result);
            }
        }

        public bool TrySaveCognitiveState(out byte[] state)
        {
            state = null;
            if (_adapter == null) return false;
            SentienceAdapterStatus status = _adapter.Save(out state);
            if (status != SentienceAdapterStatus.Ok)
            {
                Debug.LogError("SENTIENCE state save failed: " + status, this);
                return false;
            }
            return true;
        }

        public bool TryRestoreCognitiveState(byte[] state)
        {
            SentienceUniversalAdapter restored;
            SentienceAdapterStatus status;
            try
            {
                if (!SentienceUniversalAdapter.TryLoad(state, out restored, out status))
                {
                    Debug.LogError("SENTIENCE state restore failed: " + status, this);
                    return false;
                }
            }
            catch (Exception ex)
            {
                Debug.LogException(ex, this);
                return false;
            }

            _adapter?.Dispose();
            _adapter = restored;
            return true;
        }

        public void ReportExecutionFeedback(
            SentienceDecisionId decisionId,
            SentienceAdapterFeedbackStatus terminalStatus)
        {
            if (terminalStatus < SentienceAdapterFeedbackStatus.Rejected ||
                terminalStatus > SentienceAdapterFeedbackStatus.Failed)
            {
                Debug.LogError(
                    "Only a terminal game execution result can be reported here.",
                    this);
                return;
            }
            if (!_pendingDecisions.Contains(decisionId))
            {
                Debug.LogWarning(
                    "Ignoring late or unknown SENTIENCE execution feedback.", this);
                return;
            }
            EnqueueFeedback(decisionId, terminalStatus);
        }

        public void DetachCognitiveLayer()
        {
            if (_adapter == null) return;
            _shuttingDown = true;

            SentiencePendingDecision[] unresolved =
                _pendingDecisions.ResolveAllForShutdown();
            foreach (SentiencePendingDecision entry in unresolved)
            {
                SentienceAdapterStatus status = _adapter.ReportFeedback(
                    entry.DecisionId,
                    SentienceAdapterFeedbackStatus.Interrupted);
                if (status != SentienceAdapterStatus.Ok)
                {
                    Debug.LogWarning(
                        "SENTIENCE could not mark pending decision interrupted during shutdown: " +
                        status, this);
                }
            }

            _adapter.Dispose();
            _adapter = null;
            while (_feedbackQueue.TryDequeue(out _)) { }
        }

        private void OnDestroy()
        {
            DetachCognitiveLayer();
        }
    }
}
