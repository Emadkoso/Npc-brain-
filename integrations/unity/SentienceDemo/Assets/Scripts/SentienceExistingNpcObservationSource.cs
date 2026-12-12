using System.Collections.Generic;
using Sentience.CognitiveAI.Integration;
using Sentience.CognitiveAI.Native;
using UnityEngine;

namespace Sentience.Demo
{
    [DisallowMultipleComponent]
    public sealed class SentienceExistingNpcObservationSource : MonoBehaviour,
        ISentienceObservationSource
    {
        [SerializeField] private Transform goalTransform;
        [SerializeField] private float maxEnergy = 100.0f;
        [SerializeField] private float currentEnergy = 100.0f;
        [SerializeField] private int visionRadius = 3;
        [SerializeField] private float worldUnitsPerGridCell = 1.0f;
        [SerializeField] private LayerMask blockedLayers;

        private ulong _sequence;

        public bool TryCapture(out SentienceObservationFrame frame)
        {
            frame = null;
            _sequence++;

            Vector3 position = transform.position;
            var world = new SentienceObservationInput
            {
                step = (int)(_sequence & 0x7fffffff),
                pos_x = Mathf.RoundToInt(position.x / worldUnitsPerGridCell),
                pos_y = Mathf.RoundToInt(position.z / worldUnitsPerGridCell),
                energy = Mathf.Max(0.0f, currentEnergy),
                max_energy = Mathf.Max(0.01f, maxEnergy),
                has_goal = goalTransform != null ? (byte)1 : (byte)0,
                goal_x = goalTransform != null
                    ? Mathf.RoundToInt(goalTransform.position.x / worldUnitsPerGridCell)
                    : 0,
                goal_y = goalTransform != null
                    ? Mathf.RoundToInt(goalTransform.position.z / worldUnitsPerGridCell)
                    : 0,
                has_key = 0,
                goal_reached = goalTransform != null &&
                    Vector3.Distance(transform.position, goalTransform.position) <
                    worldUnitsPerGridCell * 0.6f
                        ? (byte)1
                        : (byte)0
            };

            var cells = new List<SentienceCellInput>();
            for (int dx = -visionRadius; dx <= visionRadius; dx++)
            {
                for (int dz = -visionRadius; dz <= visionRadius; dz++)
                {
                    Vector3 sample = position +
                        new Vector3(dx * worldUnitsPerGridCell, 0.5f,
                                    dz * worldUnitsPerGridCell);
                    bool blocked = Physics.CheckSphere(
                        sample, worldUnitsPerGridCell * 0.25f, blockedLayers);
                    cells.Add(new SentienceCellInput
                    {
                        x = world.pos_x + dx,
                        y = world.pos_y + dz,
                        tile_type = blocked
                            ? (byte)SentienceTileType.Wall
                            : (byte)SentienceTileType.Empty,
                        sign_source_id = -1
                    });
                }
            }

            frame = new SentienceObservationFrame
            {
                Sequence = _sequence,
                World = world,
                Cells = cells.ToArray()
            };
            return true;
        }

        public void SetCurrentEnergy(float energy)
        {
            currentEnergy = Mathf.Clamp(energy, 0.0f, maxEnergy);
        }

        public void ConsumeEnergy(float amount)
        {
            SetCurrentEnergy(currentEnergy - Mathf.Max(0.0f, amount));
        }
    }
}
