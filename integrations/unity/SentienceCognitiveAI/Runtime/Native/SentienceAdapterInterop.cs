using System;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

namespace Sentience.CognitiveAI.Native
{
    public enum SentienceAdapterStatus
    {
        Ok = 0,
        InvalidArgument = 1,
        AbiMismatch = 2,
        StructTooSmall = 3,
        InvalidState = 4,
        StaleObservation = 5,
        UnknownDecision = 6,
        DuplicateFeedback = 7,
        InvalidTransition = 8,
        BufferTooSmall = 9,
        UnsupportedStateVersion = 10,
        CorruptState = 11,
        AllocationFailure = 12
    }

    public enum SentienceAdapterFeedbackStatus : uint
    {
        Accepted = 0,
        Rejected = 1,
        Completed = 2,
        Interrupted = 3,
        Failed = 4
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct SentienceDecisionId : IEquatable<SentienceDecisionId>
    {
        public ulong high;
        public ulong low;

        public bool Equals(SentienceDecisionId other)
        {
            return high == other.high && low == other.low;
        }

        public override bool Equals(object obj)
        {
            return obj is SentienceDecisionId && Equals((SentienceDecisionId)obj);
        }

        public override int GetHashCode()
        {
            unchecked { return (high.GetHashCode() * 397) ^ low.GetHashCode(); }
        }
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct SentienceAdapterConfig
    {
        public uint struct_size;
        public uint abi_major;
        public ulong seed;
        public float max_energy;
        public SentienceBudgetConfig budget;
        public byte reserved0;
        public byte reserved1;
        public byte reserved2;
        public byte reserved3;

        public static SentienceAdapterConfig Create(
            ulong seed,
            float maxEnergy,
            SentienceBudgetConfig budget)
        {
            return new SentienceAdapterConfig
            {
                struct_size = (uint)Marshal.SizeOf(typeof(SentienceAdapterConfig)),
                abi_major = 1,
                seed = seed,
                max_energy = maxEnergy,
                budget = budget
            };
        }
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct SentienceAdapterObservation
    {
        public uint struct_size;
        public uint abi_major;
        public ulong observation_sequence;
        public SentienceDecisionId caused_by_decision;
        public byte has_caused_by_decision;
        public byte reserved0;
        public byte reserved1;
        public byte reserved2;
        public byte reserved3;
        public byte reserved4;
        public byte reserved5;
        public byte reserved6;
        public SentienceObservationInput world;
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct SentienceAdapterDecision
    {
        public uint struct_size;
        public uint abi_major;
        public SentienceDecisionId decision_id;
        public SentienceDecisionId supersedes_decision_id;
        public ulong observation_sequence;
        public byte has_superseded_decision;
        public byte reserved0;
        public byte reserved1;
        public byte reserved2;
        public byte reserved3;
        public byte reserved4;
        public byte reserved5;
        public byte reserved6;
        public SentienceCommandOutput command;
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct SentienceAdapterFeedback
    {
        public uint struct_size;
        public uint abi_major;
        public SentienceDecisionId decision_id;
        public uint status;
        public uint reserved;
    }

    internal sealed class SentienceAdapterSafeHandle : SafeHandleZeroOrMinusOneIsInvalid
    {
        internal SentienceAdapterSafeHandle() : base(true) { }

        internal SentienceAdapterSafeHandle(IntPtr value) : base(true)
        {
            SetHandle(value);
        }

        protected override bool ReleaseHandle()
        {
            try
            {
                IntPtr value = handle;
                return AdapterNativeMethods.Destroy(ref value) == SentienceAdapterStatus.Ok;
            }
            catch (DllNotFoundException) { return false; }
            catch (EntryPointNotFoundException) { return false; }
            catch (BadImageFormatException) { return false; }
        }
    }

    internal static class AdapterNativeMethods
    {
        private const string Library = "sentience_core";

        [DllImport(Library, CallingConvention = CallingConvention.Cdecl,
            EntryPoint = "sentience_adapter_get_abi_version")]
        internal static extern uint GetAbiVersion();

        [DllImport(Library, CallingConvention = CallingConvention.Cdecl,
            EntryPoint = "sentience_adapter_create")]
        internal static extern SentienceAdapterStatus Create(
            ref SentienceAdapterConfig config,
            out IntPtr adapter);

        [DllImport(Library, CallingConvention = CallingConvention.Cdecl,
            EntryPoint = "sentience_adapter_observe")]
        internal static extern SentienceAdapterStatus Observe(
            SentienceAdapterSafeHandle adapter,
            ref SentienceAdapterObservation observation);

        [DllImport(Library, CallingConvention = CallingConvention.Cdecl,
            EntryPoint = "sentience_adapter_decide")]
        internal static extern SentienceAdapterStatus Decide(
            SentienceAdapterSafeHandle adapter,
            ref SentienceAdapterDecision decision);

        [DllImport(Library, CallingConvention = CallingConvention.Cdecl,
            EntryPoint = "sentience_adapter_request_cancel")]
        internal static extern SentienceAdapterStatus RequestCancel(
            SentienceAdapterSafeHandle adapter,
            SentienceDecisionId decisionId);

        [DllImport(Library, CallingConvention = CallingConvention.Cdecl,
            EntryPoint = "sentience_adapter_feedback")]
        internal static extern SentienceAdapterStatus Feedback(
            SentienceAdapterSafeHandle adapter,
            ref SentienceAdapterFeedback feedback);

        [DllImport(Library, CallingConvention = CallingConvention.Cdecl,
            EntryPoint = "sentience_adapter_save")]
        internal static extern SentienceAdapterStatus Save(
            SentienceAdapterSafeHandle adapter,
            IntPtr buffer,
            ulong capacity,
            out ulong requiredSize);

        [DllImport(Library, CallingConvention = CallingConvention.Cdecl,
            EntryPoint = "sentience_adapter_load")]
        internal static extern SentienceAdapterStatus Load(
            IntPtr buffer,
            ulong bufferSize,
            out IntPtr adapter);

        [DllImport(Library, CallingConvention = CallingConvention.Cdecl,
            EntryPoint = "sentience_adapter_destroy")]
        internal static extern SentienceAdapterStatus Destroy(ref IntPtr adapter);
    }

    public sealed class SentienceUniversalAdapter : IDisposable
    {
        private readonly SentienceAdapterSafeHandle _handle;

        private SentienceUniversalAdapter(IntPtr handle)
        {
            _handle = new SentienceAdapterSafeHandle(handle);
        }

        public static bool TryCreate(
            SentienceAdapterConfig config,
            out SentienceUniversalAdapter adapter,
            out SentienceAdapterStatus status,
            out string error)
        {
            adapter = null;
            error = null;
            try
            {
                uint version = AdapterNativeMethods.GetAbiVersion();
                if ((version >> 16) != config.abi_major)
                {
                    status = SentienceAdapterStatus.AbiMismatch;
                    error = "Loaded native library has an incompatible adapter ABI.";
                    return false;
                }

                config.struct_size = (uint)Marshal.SizeOf(typeof(SentienceAdapterConfig));
                IntPtr handle;
                status = AdapterNativeMethods.Create(ref config, out handle);
                if (status != SentienceAdapterStatus.Ok)
                {
                    error = "Native adapter creation failed: " + status;
                    return false;
                }
                if (handle == IntPtr.Zero)
                {
                    status = SentienceAdapterStatus.InvalidState;
                    error = "Native adapter creation returned a null handle.";
                    return false;
                }
                adapter = new SentienceUniversalAdapter(handle);
                return true;
            }
            catch (DllNotFoundException ex)
            {
                status = SentienceAdapterStatus.InvalidState;
                error = ex.Message;
            }
            catch (EntryPointNotFoundException ex)
            {
                status = SentienceAdapterStatus.AbiMismatch;
                error = ex.Message;
            }
            catch (BadImageFormatException ex)
            {
                status = SentienceAdapterStatus.InvalidState;
                error = ex.Message;
            }
            return false;
        }

        public SentienceAdapterStatus Observe(
            ulong sequence,
            SentienceObservationInput world,
            SentienceCellInput[] cells,
            bool hasCause,
            SentienceDecisionId causedBy)
        {
            if (IsUnavailable) return SentienceAdapterStatus.InvalidState;
            cells = cells ?? new SentienceCellInput[0];
            GCHandle pin = default(GCHandle);
            try
            {
                if (cells.Length > 0) pin = GCHandle.Alloc(cells, GCHandleType.Pinned);
                world.visible_cell_count = cells.Length;
                world.visible_cells = cells.Length > 0 ? pin.AddrOfPinnedObject() : IntPtr.Zero;
                SentienceAdapterObservation observation = new SentienceAdapterObservation
                {
                    struct_size = (uint)Marshal.SizeOf(typeof(SentienceAdapterObservation)),
                    abi_major = 1,
                    observation_sequence = sequence,
                    caused_by_decision = causedBy,
                    has_caused_by_decision = hasCause ? (byte)1 : (byte)0,
                    world = world
                };
                return AdapterNativeMethods.Observe(_handle, ref observation);
            }
            finally
            {
                if (pin.IsAllocated) pin.Free();
            }
        }

        public SentienceAdapterStatus Decide(out SentienceAdapterDecision decision)
        {
            decision = new SentienceAdapterDecision
            {
                struct_size = (uint)Marshal.SizeOf(typeof(SentienceAdapterDecision)),
                abi_major = 1
            };
            if (IsUnavailable) return SentienceAdapterStatus.InvalidState;
            return AdapterNativeMethods.Decide(_handle, ref decision);
        }

        public SentienceAdapterStatus RequestCancel(SentienceDecisionId decisionId)
        {
            if (IsUnavailable) return SentienceAdapterStatus.InvalidState;
            return AdapterNativeMethods.RequestCancel(_handle, decisionId);
        }

        public SentienceAdapterStatus ReportFeedback(
            SentienceDecisionId decisionId,
            SentienceAdapterFeedbackStatus feedbackStatus)
        {
            if (IsUnavailable) return SentienceAdapterStatus.InvalidState;
            SentienceAdapterFeedback feedback = new SentienceAdapterFeedback
            {
                struct_size = (uint)Marshal.SizeOf(typeof(SentienceAdapterFeedback)),
                abi_major = 1,
                decision_id = decisionId,
                status = (uint)feedbackStatus
            };
            return AdapterNativeMethods.Feedback(_handle, ref feedback);
        }

        public SentienceAdapterStatus Save(out byte[] state)
        {
            state = null;
            if (IsUnavailable) return SentienceAdapterStatus.InvalidState;
            ulong required;
            SentienceAdapterStatus status = AdapterNativeMethods.Save(
                _handle, IntPtr.Zero, 0, out required);
            if (status != SentienceAdapterStatus.BufferTooSmall || required == 0 ||
                required > 64UL * 1024UL * 1024UL)
                return status == SentienceAdapterStatus.BufferTooSmall
                    ? SentienceAdapterStatus.InvalidState
                    : status;

            state = new byte[(int)required];
            GCHandle pin = GCHandle.Alloc(state, GCHandleType.Pinned);
            try
            {
                status = AdapterNativeMethods.Save(
                    _handle, pin.AddrOfPinnedObject(), required, out required);
                if (status != SentienceAdapterStatus.Ok) state = null;
                return status;
            }
            finally
            {
                pin.Free();
            }
        }

        public static bool TryLoad(
            byte[] state,
            out SentienceUniversalAdapter adapter,
            out SentienceAdapterStatus status)
        {
            adapter = null;
            if (state == null || state.Length == 0)
            {
                status = SentienceAdapterStatus.InvalidArgument;
                return false;
            }
            GCHandle pin = GCHandle.Alloc(state, GCHandleType.Pinned);
            try
            {
                IntPtr handle;
                status = AdapterNativeMethods.Load(
                    pin.AddrOfPinnedObject(), (ulong)state.Length, out handle);
                if (status != SentienceAdapterStatus.Ok || handle == IntPtr.Zero)
                    return false;
                adapter = new SentienceUniversalAdapter(handle);
                return true;
            }
            finally
            {
                pin.Free();
            }
        }

        private bool IsUnavailable
        {
            get { return _handle == null || _handle.IsClosed || _handle.IsInvalid; }
        }

        public void Dispose()
        {
            if (_handle != null) _handle.Dispose();
        }
    }
}
