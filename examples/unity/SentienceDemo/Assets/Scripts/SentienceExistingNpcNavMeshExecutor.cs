using Sentience.CognitiveAI;
using Sentience.CognitiveAI.Integration;
using Sentience.CognitiveAI.Native;
using UnityEngine;
using UnityEngine.AI;

namespace Sentience.Demo
{
    [DisallowMultipleComponent]
    [RequireComponent(typeof(NavMeshAgent))]
    public sealed class SentienceExistingNpcNavMeshExecutor : MonoBehaviour,
        ISentienceActionExecutor
    {
        [SerializeField] private SentienceExistingNpcBridge bridge;
        [SerializeField] private float worldUnitsPerGridCell = 1.0f;
        [SerializeField] private float completionDistance = 0.35f;

        private NavMeshAgent _agent;
        private SentienceDecisionId _pendingId;
        private bool _hasPending;
        private bool _cancelled;

        private void Awake()
        {
            _agent = GetComponent<NavMeshAgent>();
        }

        public SentienceAdapterFeedbackStatus Submit(
            SentienceActionRequest request)
        {
            if (_agent == null || !_agent.isOnNavMesh) return
                SentienceAdapterFeedbackStatus.Rejected;

            Vector3 destination = transform.position;
            switch ((SentienceActionType)request.Action)
            {
                case SentienceActionType.MoveN:
                    destination += Vector3.forward * worldUnitsPerGridCell;
                    break;
                case SentienceActionType.MoveS:
                    destination += Vector3.back * worldUnitsPerGridCell;
                    break;
                case SentienceActionType.MoveE:
                    destination += Vector3.right * worldUnitsPerGridCell;
                    break;
                case SentienceActionType.MoveW:
                    destination += Vector3.left * worldUnitsPerGridCell;
                    break;
                case SentienceActionType.Wait:
                    _agent.ResetPath();
                    _pendingId = request.DecisionId;
                    _hasPending = true;
                    _cancelled = false;
                    return SentienceAdapterFeedbackStatus.Completed;
                case SentienceActionType.Interact:
                    _agent.ResetPath();
                    _pendingId = request.DecisionId;
                    _hasPending = true;
                    _cancelled = false;
                    return SentienceAdapterFeedbackStatus.Completed;
                default:
                    return SentienceAdapterFeedbackStatus.Rejected;
            }

            NavMeshPath path = new NavMeshPath();
            if (!_agent.CalculatePath(destination, path) ||
                path.status != NavMeshPathStatus.PathComplete)
                return SentienceAdapterFeedbackStatus.Rejected;

            if (!_agent.SetDestination(destination))
                return SentienceAdapterFeedbackStatus.Rejected;

            _pendingId = request.DecisionId;
            _hasPending = true;
            _cancelled = false;
            return SentienceAdapterFeedbackStatus.Accepted;
        }

        public bool TryCancel(SentienceDecisionId decisionId)
        {
            if (!_hasPending || !_pendingId.Equals(decisionId)) return false;
            _cancelled = true;
            _agent.ResetPath();
            if (bridge != null)
            {
                bridge.ReportExecutionFeedback(
                    decisionId, SentienceAdapterFeedbackStatus.Interrupted);
            }
            _hasPending = false;
            return true;
        }

        private void Update()
        {
            if (!_hasPending || _cancelled || _agent == null ||
                !_agent.isOnNavMesh || _agent.pathPending)
                return;

            if (_agent.remainingDistance <= completionDistance)
            {
                if (bridge != null)
                {
                    bridge.ReportExecutionFeedback(
                        _pendingId, SentienceAdapterFeedbackStatus.Completed);
                }
                _hasPending = false;
            }
        }
    }
}
