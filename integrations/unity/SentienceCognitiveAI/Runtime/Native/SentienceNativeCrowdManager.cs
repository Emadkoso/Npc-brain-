using System;
using System.Runtime.InteropServices;
using System.Threading.Tasks;
using UnityEngine;

namespace Sentience.CognitiveAI.Native
{
    /// <summary>
    /// High-performance AAA crowd manager for Unity.
    /// Pre-allocates pinned buffers for 1,000+ NPCs with zero per-frame GC allocations,
    /// supporting synchronous, time-sliced, and async worker-thread execution.
    /// </summary>
    public class SentienceNativeCrowdManager : MonoBehaviour
    {
        [Header("Crowd Configuration")]
        public int maxNpcCount = 1000;
        public int cellsPerNpc = 25;
        public bool liteMode = false;
        public bool useCachedFast = true;

        [Header("Frame Budget")]
        public bool useTimeSlicing = true;
        public double maxFrameBudgetMicroseconds = 1500.0;
        public bool runAsyncOnWorkerThread = false;

        private IntPtr[] _handles;
        private SentienceObservationInput[] _observations;
        private SentienceCommandOutput[] _commands;
        private SentienceCellInput[] _cellPool;
        private GCHandle _cellPoolPin;
        private int _cursor;
        private Task _activeAsyncTask;
        private bool _initialized;

        public SentienceCommandOutput[] Commands => _commands;
        public SentienceObservationInput[] Observations => _observations;

        public void InitializeCrowd(ulong baseSeed = 1000)
        {
            if (_initialized) DisposeCrowd();

            SentienceBudgetConfig cfg = SentienceNative.sentience_default_config();
            cfg.lite_mode = (byte)(liteMode ? 1 : 0);

            _handles = new IntPtr[maxNpcCount];
            _observations = new SentienceObservationInput[maxNpcCount];
            _commands = new SentienceCommandOutput[maxNpcCount];
            _cellPool = new SentienceCellInput[maxNpcCount * cellsPerNpc];
            _cellPoolPin = GCHandle.Alloc(_cellPool, GCHandleType.Pinned);

            IntPtr basePtr = _cellPoolPin.AddrOfPinnedObject();
            int cellSize = Marshal.SizeOf<SentienceCellInput>();

            for (int i = 0; i < maxNpcCount; i++)
            {
                _handles[i] = SentienceNative.sentience_brain_create(baseSeed + (ulong)i, 100.0f, ref cfg);
                _observations[i].visible_cells = IntPtr.Add(basePtr, i * cellsPerNpc * cellSize);
                _observations[i].visible_cell_count = cellsPerNpc;
                _observations[i].max_energy = 100.0f;
                _observations[i].energy = 100.0f;
            }

            _cursor = 0;
            _initialized = true;
        }

        public int StepCrowd(int activeCount)
        {
            if (!_initialized || activeCount <= 0) return 0;
            int count = Mathf.Min(activeCount, maxNpcCount);
            byte fastFlag = (byte)(useCachedFast ? 1 : 0);

            if (runAsyncOnWorkerThread)
            {
                if (_activeAsyncTask == null || _activeAsyncTask.IsCompleted)
                {
                    _activeAsyncTask = Task.Run(() => ExecuteNativeStep(count, fastFlag));
                }
                return count;
            }

            return ExecuteNativeStep(count, fastFlag);
        }

        private int ExecuteNativeStep(int count, byte fastFlag)
        {
            if (useTimeSlicing)
            {
                return SentienceNative.sentience_brain_step_batch_sliced(
                    _handles, _observations, _commands, count,
                    ref _cursor, maxFrameBudgetMicroseconds, fastFlag
                );
            }

            SentienceNative.sentience_brain_step_batch(_handles, _observations, _commands, count, fastFlag);
            return count;
        }

        public void DisposeCrowd()
        {
            if (_activeAsyncTask != null && !_activeAsyncTask.IsCompleted)
            {
                _activeAsyncTask.Wait();
            }
            if (_handles != null)
            {
                for (int i = 0; i < _handles.Length; i++)
                {
                    if (_handles[i] != IntPtr.Zero)
                    {
                        SentienceNative.sentience_brain_destroy(_handles[i]);
                        _handles[i] = IntPtr.Zero;
                    }
                }
            }
            if (_cellPoolPin.IsAllocated)
            {
                _cellPoolPin.Free();
            }
            _initialized = false;
        }

        private void OnDestroy()
        {
            DisposeCrowd();
        }
    }
}
